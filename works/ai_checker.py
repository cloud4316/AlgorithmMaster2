# Иванников Алексей Антонович
# ВКР «Разработка интеллектуальной веб-платформы для обучения с автоматической проверкой заданий на основе методов искусственного интеллекта и анализа данных успеваемости»
"""
Проверка кода студентов.
AST-анализ + тест-кейсы + Ollama LLM (локальный, бесплатный).
"""
import ast as _ast
import os
import json
import re
import threading
import requests
import logging

logger = logging.getLogger(__name__)
ollama_logger = logging.getLogger('ollama')

# ── Ollama ────────────────────────────────────────────────────────────────────

_OLLAMA_MODEL = 'qwen2.5:14b-instruct'
_ollama_available = None  # None=не проверено, True/False
_ollama_lock = threading.Lock()

# Кеш живого статуса для отображения в интерфейсе (ollama_status)
_status_cache = {'at': 0.0, 'data': None}


def ollama_status(ttl: int = 30) -> dict:
    """
    Живой статус Ollama для индикатора в интерфейсе.
    Возвращает {'ok', 'model', 'installed', 'error', 'checked_at'}.
    Результат кешируется на ttl секунд, чтобы не дёргать сервер на каждый запрос.
    """
    import time
    now = time.time()
    cached = _status_cache['data']
    if cached is not None and now - _status_cache['at'] < ttl:
        return cached
    from django.conf import settings
    model = getattr(settings, 'OLLAMA_MODEL', _OLLAMA_MODEL)
    base_url = getattr(settings, 'OLLAMA_BASE_URL', 'http://localhost:11434')
    from django.utils import timezone
    data = {
        'ok': False, 'model': model, 'installed': None, 'error': None,
        'checked_at': timezone.localtime().strftime('%H:%M:%S'),
    }
    try:
        resp = requests.get(f'{base_url}/api/tags', timeout=3)
        models = [m['name'] for m in resp.json().get('models', [])]
        found = [m for m in models if m == model] or [m for m in models if model in m]
        if found:
            data['ok'] = True
            data['installed'] = found[0]
        else:
            data['error'] = f'модель {model} не скачана (есть: {", ".join(models[:4]) or "нет ни одной"})'
    except Exception as e:
        data['error'] = f'сервер не отвечает ({e.__class__.__name__})'
    _status_cache['at'] = now
    _status_cache['data'] = data
    return data


def _check_ollama() -> bool:
    """Проверяет доступность Ollama сервера (кешируется)."""
    global _ollama_available
    if _ollama_available is not None:
        return _ollama_available
    with _ollama_lock:
        if _ollama_available is not None:
            return _ollama_available
        try:
            from django.conf import settings
            model = getattr(settings, 'OLLAMA_MODEL', _OLLAMA_MODEL)
            base_url = getattr(settings, 'OLLAMA_BASE_URL', 'http://localhost:11434')
            resp = requests.get(f'{base_url}/api/tags', timeout=3)
            models = [m['name'] for m in resp.json().get('models', [])]
            _ollama_available = any(model in m for m in models)
            if not _ollama_available:
                logger.warning('Ollama: модель %s не найдена. Доступны: %s', model, models)
        except Exception as e:
            logger.warning('Ollama недоступен: %s', e)
            _ollama_available = None  # не кэшируем False — перепроверим при следующем вызове
    return bool(_ollama_available)


def _ollama_request(prompt: str, num_predict: int = 400) -> str | None:
    """Отправляет запрос в Ollama и возвращает текст ответа или None."""
    from django.conf import settings
    model = getattr(settings, 'OLLAMA_MODEL', _OLLAMA_MODEL)
    base_url = getattr(settings, 'OLLAMA_BASE_URL', 'http://localhost:11434')
    import time as _time
    t0 = _time.time()
    ollama_logger.info('[ИИ] Запрос к модели %s (лимит %d токенов)...', model, num_predict)
    try:
        # Родной /api/chat: здесь работают num_predict и keep_alive
        # (модель не выгружается между запросами — нет долгой повторной загрузки)
        resp = requests.post(
            f'{base_url}/api/chat',
            json={
                'model': model,
                'messages': [{'role': 'user', 'content': prompt}],
                'stream': False,
                'think': False,  # qwen3.5: иначе весь лимит уходит на размышления, ответ пустой
                'keep_alive': getattr(settings, 'OLLAMA_KEEP_ALIVE', '2h'),
                'options': {'num_predict': num_predict, 'temperature': 0.1},
            },
            timeout=360,
        )
        resp.raise_for_status()
        text = resp.json()['message']['content'].strip()
        ollama_logger.info('[ИИ] Ответ получен за %.1f с (%d символов).', _time.time() - t0, len(text))
        return text
    except Exception as e:
        ollama_logger.warning('[ИИ] Ошибка запроса к %s после %.1f с: %s', model, _time.time() - t0, e)
        return None


def _clean_llm_text(text: str) -> str:
    """Удаляет артефакты токенизатора: слова с Кириллицей и Латиницей вперемешку (нevegu и т.п.)."""
    import re
    # Слово содержит одновременно кирилл. и лат. символы → артефакт
    text = re.sub(r'\S*(?:[а-яёА-ЯЁ][a-zA-Z]|[a-zA-Z][а-яёА-ЯЁ])\S*', '', text)
    text = re.sub(r'[ \t]{2,}', ' ', text)
    return text.strip()


def _parse_json(text: str) -> dict | list | None:
    """Извлекает первый JSON-объект или массив из текста."""
    if not text:
        return None
    # ищем объект {...}
    s = text.find('{')
    e = text.rfind('}') + 1
    if s >= 0 and e > s:
        try:
            return json.loads(text[s:e])
        except Exception:
            pass
    # ищем массив [...]
    s = text.find('[')
    e = text.rfind(']') + 1
    if s >= 0 and e > s:
        try:
            return json.loads(text[s:e])
        except Exception:
            pass
    return None


def _clean_llm_dict(d: dict) -> dict:
    """Рекурсивно чистит строковые поля dict от артефактов токенизатора."""
    out = {}
    for k, v in d.items():
        if isinstance(v, str):
            out[k] = _clean_llm_text(v)
        elif isinstance(v, list):
            out[k] = [_clean_llm_text(i) if isinstance(i, str) else i for i in v]
        else:
            out[k] = v
    return out


def ai_generate_test_inputs(code: str, work_title: str) -> list[str]:
    """
    Просит LLM сгенерировать тестовые входные данные для кода с input().
    Возвращает список строк (каждая = одна сессия stdin, строки разделены \\n).
    """
    if not _check_ollama():
        return []

    prompt = (
        f'Task: "{work_title}"\n\n'
        f'Python code:\n{code[:2000]}\n\n'
        'This code uses input(). Generate 3 realistic test input sequences.\n'
        'Each sequence simulates one complete run (multiple input() calls = multiple lines).\n'
        'Respond ONLY with JSON array of strings. Each string = one test run inputs joined by newline.\n'
        'Example for a guessing game needing 3 guesses: ["5\\n3\\n7", "10\\n1\\n4", "2\\n8\\n6"]\n'
        'If code needs no input, return [].'
    )

    text = _ollama_request(prompt, num_predict=200)
    result = _parse_json(text)
    if isinstance(result, list):
        return [str(x) for x in result if x]
    return []


# Шаблонные советы, которые модель выдаёт не глядя в код — отбрасываем
_GENERIC_ADVICE = re.compile(
    r'комментари|try|except|исключени|проверк\w* (диапазона|ввода|входных)|'
    r'обработк\w* ошиб|документац|docstring|pep ?8|улучшить читаемость|'
    r'код корректно решает задачу\.?$',
    re.IGNORECASE,
)


def _sanitize_advice(text: str) -> str:
    text = (text or '').strip()
    if len(text) < 12 or not re.search(r'[а-яё]', text, re.IGNORECASE):
        return ''
    if _GENERIC_ADVICE.search(text):
        return ''
    return text


def ai_review_code(code: str, work, language: str = 'python',
                   run_results: list[dict] | None = None) -> dict | None:
    """
    ИИ-разбор кода для работ без автотестов. Модель отвечает только
    «решает / частично / нет» и даёт конкретные замечания; оценку она не ставит.
    """
    if not _check_ollama():
        return None

    description = re.sub(r'<[^>]+>', ' ', getattr(work, 'description', '') or '')
    description = re.sub(r'\s+', ' ', description).strip()[:1500]
    numbered = '\n'.join(f'{i:>3}| {line}' for i, line in enumerate(code[:3000].splitlines(), 1))

    run_note = ''
    if run_results:
        samples = '\n'.join(
            f'  ввод: {r["input"]!r} → вывод: {r["actual"][:150]!r}' for r in run_results[:3]
        )
        run_note = f'Программа запускалась без ошибок. Примеры:\n{samples}\n'

    prompt = (
        'Ты — преподаватель программирования в колледже. Проверь решение студента.\n\n'
        f'Задание: «{work.title}»\n'
        + (f'Условие: {description}\n' if description else '')
        + f'Язык: {language}\n{run_note}\n'
        f'Код студента (с номерами строк):\n{numbered}\n\n'
        'Верни один JSON-объект с полями:\n'
        '"solves_task": "yes", "partially" или "no" — выполняет ли код именно это задание;\n'
        '"feedback": 1–2 предложения о том, что делает ЭТОТ код, с упоминанием его конкретных конструкций;\n'
        '"issue": конкретная ошибка с номером строки, либо "" если ошибок нет. Не выдумывай ошибки;\n'
        '"suggestion": одно конкретное улучшение этого кода, либо "". '
        'Не советуй комментарии, try/except и проверку ввода, если условие их не требует.\n'
        'Пиши только по-русски. Ничего, кроме JSON.'
    )

    result = _parse_json(_ollama_request(prompt, num_predict=350))
    if not isinstance(result, dict):
        logger.warning('Ollama code review: не удалось разобрать JSON')
        return None
    result = _clean_llm_dict(result)

    solves = str(result.get('solves_task', '')).strip().lower()
    if solves not in ('yes', 'partially', 'no'):
        return None
    feedback = (result.get('feedback') or '').strip()
    if len(feedback) < 12 or not re.search(r'[а-яё]', feedback, re.IGNORECASE):
        feedback = ''
    return {
        'solves': solves,
        'feedback': feedback,
        'issue': _sanitize_advice(result.get('issue')),
        'suggestion': _sanitize_advice(result.get('suggestion')),
    }


def ai_review_theory_answer(question_text: str, answer: str) -> dict | None:
    """
    ИИ-проверка устного/теоретического ответа студента на вопрос.
    Модель выносит вердикт «верно / частично / неверно» и комментарий.
    """
    if not _check_ollama():
        return None

    q = re.sub(r'<[^>]+>', ' ', question_text or '')
    q = re.sub(r'\s+', ' ', q).strip()[:800]
    a = (answer or '').strip()[:3000]

    prompt = (
        'Ты — преподаватель программирования в колледже. Проверь теоретический ответ студента.\n\n'
        f'Вопрос: «{q}»\n\n'
        f'Ответ студента:\n{a}\n\n'
        'Верни один JSON-объект с полями:\n'
        '"verdict": "correct", "partial" или "wrong" — насколько ответ раскрывает вопрос по существу;\n'
        '"comment": 1–2 предложения: что в ответе хорошо и чего не хватает. Если ответ неверный — '
        'укажи, в чём именно ошибка. Будь строг, но справедлив: краткий, но верный по сути ответ — это correct.\n'
        'Пиши только по-русски. Ничего, кроме JSON.'
    )

    result = _parse_json(_ollama_request(prompt, num_predict=250))
    if not isinstance(result, dict):
        logger.warning('Ollama theory review: не удалось разобрать JSON')
        return None
    result = _clean_llm_dict(result)

    verdict = str(result.get('verdict', '')).strip().lower()
    if verdict not in ('correct', 'partial', 'wrong'):
        return None
    comment = (result.get('comment') or '').strip()
    if len(comment) < 12 or not re.search(r'[а-яё]', comment, re.IGNORECASE):
        comment = ''
    return {'verdict': verdict, 'comment': comment}


def ai_check_final_exam(exam) -> dict | None:
    """
    Полная ИИ-проверка итоговой работы: код задачи + ответы на оба вопроса.
    Возвращает dict {code, answer1, answer2, summary} или None, если ИИ недоступен.
    """
    if not _check_ollama():
        ollama_logger.warning('[ИИ] Проверка работы #%s отменена: Ollama недоступна.', exam.id)
        return None

    import time as _time
    t0 = _time.time()
    student = exam.student.get_full_name() or exam.student.username
    ollama_logger.info('[ИИ] Начата проверка итоговой работы #%s (%s)...', exam.id, student)

    code_review = None
    if (exam.code or '').strip():
        code_review = ai_review_code(exam.code, exam.task, 'python')

    answer1_review = None
    if (exam.answer1 or '').strip():
        answer1_review = ai_review_theory_answer(exam.question1.text, exam.answer1)

    answer2_review = None
    if (exam.answer2 or '').strip():
        answer2_review = ai_review_theory_answer(exam.question2.text, exam.answer2)

    # Сводный вердикт по всей работе
    parts = []
    if code_review:
        parts.append('код ' + {'yes': 'решает задачу', 'partially': 'частично решает задачу',
                               'no': 'не решает задачу'}[code_review['solves']])
    if answer1_review:
        parts.append('ответ 1 ' + {'correct': 'верный', 'partial': 'частично верный',
                                   'wrong': 'неверный'}[answer1_review['verdict']])
    if answer2_review:
        parts.append('ответ 2 ' + {'correct': 'верный', 'partial': 'частично верный',
                                   'wrong': 'неверный'}[answer2_review['verdict']])
    summary = '; '.join(parts) + '.' if parts else 'Работа не содержит ответов для проверки.'

    from django.utils import timezone
    ollama_logger.info('[ИИ] Работа #%s проверена за %.1f с. Итог: %s', exam.id, _time.time() - t0, summary)
    return {
        'code': code_review,
        'answer1': answer1_review,
        'answer2': answer2_review,
        'summary': summary,
        'checked_at': timezone.localtime().strftime('%d.%m.%Y %H:%M'),
    }


def ai_grade_final_exam(exam) -> dict | None:
    """
    Полная ИИ-проверка итоговой работы с проставлением оценки.
    Возвращает {'verdict': {...}, 'grade': int|None, 'justification': str}
    или None, если Ollama недоступна.
    """
    if not _check_ollama():
        ollama_logger.warning('[ИИ] ИИ-оценка работы #%s отменена: Ollama недоступна.', exam.id)
        return None

    import time as _time
    t0 = _time.time()
    ollama_logger.info('[ИИ] Начата ИИ-оценка работы #%s...', exam.id)
    verdict = ai_check_final_exam(exam)
    if verdict is None:
        return None

    code_part = ''
    if (exam.code or '').strip():
        code_part = f'Задача: {exam.task.description[:600]}\nКод студента:\n{exam.code[:2500]}\n'
        if verdict.get('code'):
            code_part += f'Результат разбора кода: {verdict["code"].get("solves")} — ' \
                         f'{verdict["code"].get("feedback", "")}'
    a1_part = ''
    if (exam.answer1 or '').strip():
        a1_part = (f'Вопрос 1: {exam.question1.text[:400]}\nОтвет: {exam.answer1[:1200]}\n'
                   f'Вердикт: {verdict["answer1"].get("verdict")} — {verdict["answer1"].get("comment", "")}')
    a2_part = ''
    if (exam.answer2 or '').strip():
        a2_part = (f'Вопрос 2: {exam.question2.text[:400]}\nОтвет: {exam.answer2[:1200]}\n'
                   f'Вердикт: {verdict["answer2"].get("verdict")} — {verdict["answer2"].get("comment", "")}')

    prompt = (
        'Ты — преподаватель программирования в колледже, выставляешь итоговую оценку за экзаменационную работу. '
        'Работа состоит из практической задачи (код) и двух теоретических вопросов.\n\n'
        f'{code_part}\n{a1_part}\n{a2_part}\n\n'
        'Ориентиры для оценки (код ~50% работы, каждый теоретический вопрос ~25%):\n'
        '5 — код решает задачу, оба ответа по существу верны;\n'
        '4 — код решает задачу (или чуть не доведён), но есть заметные недочёты в теории, либо код частично решает, а теория полностью верна;\n'
        '3 — код частично решает задачу и есть ошибки в теории, либо не решает, но теория в целом верна;\n'
        '2 — код не решает задачу и теоретические ответы неверны, либо работа по существу не выполнена.\n'
        'Если студент не написал код вообще — оценка не выше 3 (при хорошей теории) или 2.\n\n'
        'Верни один JSON-объект с полями:\n'
        '"grade": число от 2 до 5 — итоговая оценка;\n'
        '"justification": 1–3 предложения для студента: за что оценка и какие главные недочёты. '
        'Спокойный, уважительный тон, без излишнего смягчения.\n'
        'Пиши только по-русски. Ничего, кроме JSON.'
    )

    result = _parse_json(_ollama_request(prompt, num_predict=350))
    grade, justification = None, ''
    if isinstance(result, dict):
        result = _clean_llm_dict(result)
        try:
            g = int(str(result.get('grade', '')).strip())
            if g in (2, 3, 4, 5):
                grade = g
        except (TypeError, ValueError):
            pass
        justification = str(result.get('justification', '')).strip()[:600]

    ollama_logger.info('[ИИ] Оценка работы #%s готова за %.1f с: %s',
                       exam.id, _time.time() - t0, f'оценка {grade}' if grade else 'оценка не определена')
    return {'verdict': verdict, 'grade': grade, 'justification': justification}


# Приоритет vision-моделей: лучшие для чтения графиков/текста — сначала
_VISION_MODEL_PRIORITY = [
    'minicpm-v',        # лучший OCR/графики
    'llava-llama3',     # хорошая точность
    'llava:13b',        # тяжёлый но точный
    'llava:7b',         # запасной вариант
]
_LLAVA_MODEL = 'llava:7b'  # дефолт, заменяется _pick_vision_model()


def _pick_vision_model() -> str:
    """Выбирает лучшую доступную vision-модель из приоритетного списка."""
    try:
        from django.conf import settings
        base_url = getattr(settings, 'OLLAMA_BASE_URL', 'http://localhost:11434')
        resp = requests.get(f'{base_url}/api/tags', timeout=3)
        available = [m['name'] for m in resp.json().get('models', [])]
        # Если задан явно в settings — использовать его
        forced = getattr(settings, 'LLAVA_MODEL', None)
        if forced:
            return forced
        # Иначе — первый из приоритетного списка что есть
        for pref in _VISION_MODEL_PRIORITY:
            if any(pref in a for a in available):
                return pref
    except Exception:
        pass
    return _LLAVA_MODEL


def _check_llava() -> bool:
    """Проверяет доступность хоть какой-то vision-модели в Ollama."""
    try:
        from django.conf import settings
        base_url = getattr(settings, 'OLLAMA_BASE_URL', 'http://localhost:11434')
        resp = requests.get(f'{base_url}/api/tags', timeout=3)
        available = [m['name'] for m in resp.json().get('models', [])]
        return any(
            any(pref in a for a in available)
            for pref in _VISION_MODEL_PRIORITY
        )
    except Exception:
        return False


def _llava_request(prompt: str, image_b64: str) -> str | None:
    """Отправляет изображение + текст в лучшую доступную vision-модель."""
    from django.conf import settings
    base_url = getattr(settings, 'OLLAMA_BASE_URL', 'http://localhost:11434')
    model = _pick_vision_model()
    try:
        resp = requests.post(
            f'{base_url}/api/generate',
            json={
                'model': model,
                'prompt': prompt,
                'images': [image_b64],
                'stream': False,
                'options': {'num_predict': 200, 'temperature': 0.1},
            },
            timeout=300,
        )
        resp.raise_for_status()
        answer = resp.json().get('response', '').strip()
        logger.info('LLaVA response (%d chars): %s', len(answer), answer[:120])
        return answer
    except Exception as e:
        logger.warning('LLaVA request error: %s', e)
        return None


def extract_images_from_file(file_path: str) -> list[str]:
    """Извлекает изображения из .docx или .pdf. Возвращает список base64-строк."""
    import base64
    ext = os.path.splitext(file_path)[1].lower()
    images = []
    try:
        if ext == '.docx':
            import docx as _docx
            doc = _docx.Document(file_path)
            for rel in doc.part.rels.values():
                if 'image' in rel.reltype:
                    blob = rel.target_part.blob
                    images.append(base64.b64encode(blob).decode('utf-8'))
        elif ext == '.pdf':
            import pdfplumber
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    for img in (page.images or []):
                        try:
                            x0, top, x1, bot = img['x0'], img['top'], img['x1'], img['bottom']
                            crop = page.crop((x0, top, x1, bot))
                            pil_img = crop.to_image(resolution=100).original
                            import io
                            buf = io.BytesIO()
                            pil_img.save(buf, format='PNG')
                            images.append(base64.b64encode(buf.getvalue()).decode('utf-8'))
                        except Exception:
                            pass
    except Exception as e:
        logger.warning('extract_images_from_file %s: %s', file_path, e)
    return images[:10]  # не больше 10 изображений


def ai_review_images(images_b64: list[str], work_title: str, task_context: str = '') -> dict:
    """
    Проверяет изображения из отчёта через LLaVA.
    Возвращает: {'score': 0-30, 'found': int, 'feedback': str, 'issues': list}
    """
    llava_ok = _check_llava()
    logger.info('ai_review_images: images=%d, llava_ok=%s', len(images_b64), llava_ok)
    if not images_b64 or not llava_ok:
        return {'score': 0, 'found': 0, 'feedback': 'Изображения не обнаружены или LLaVA недоступна.', 'issues': ['Рисунки/схемы/графики отсутствуют или не загружены']}

    # Извлекаем ключевые числовые параметры варианта из task_context
    _task_nums = ''
    if task_context:
        import re as _re
        # Ищем K=, T=, τ=, t=, коэфф и т.п. — числа варианта
        _found_params = _re.findall(
            r'(?:K|T|τ|tau|коэффициент передачи|постоянная времени|запаздывани)\s*[=:]\s*[\d.,]+\s*\w*',
            task_context, _re.IGNORECASE
        )
        if _found_params:
            _task_nums = 'Числовые параметры варианта из задания: ' + '; '.join(_found_params[:6]) + '.\n'

    task_hint = (
        f'\nКонтекст задания: {task_context[:350]}\n{_task_nums}'
        if task_context else ''
    )

    # Английский промпт — minicpm-v и llava-llama3 точнее отвечают на английском
    task_hint_en = ''
    if task_context:
        task_hint_en = f'Task context: {task_context[:300]}\n'
    if _task_nums:
        task_hint_en += f'Expected variant parameters: {_task_nums}\n'

    prompt = (
        f'You are checking an image from a student report for practical work "{work_title}".\n'
        f'{task_hint_en}\n'
        f'Read all text, numbers and labels carefully on this image.\n\n'
        f'Answer yes/no for each point:\n'
        f'1. Is this a real technical drawing, diagram, or graph with data (not an empty template/frame)?\n'
        f'2. Are axes labeled with units (for graphs) or elements labeled (for diagrams)?\n'
        f'3. Does the content match the topic of this practical work?\n'
        f'4. Do the numerical values visible on the image match the expected variant parameters listed above? '
        f'(If no parameters are listed above - answer yes)\n'
        f'5. Is the image readable and informative (not blurry, not empty)?\n\n'
        f'After the yes/no answers, list the specific numbers and labels you can read from the image. '
        f'One sentence final verdict.'
    )

    # Извлекаем конкретные числа из параметров варианта для проверки по ответу модели
    import re as _re
    _variant_nums = set(_re.findall(r'\d+[.,]\d+|\b\d{2,}\b', _task_nums)) if _task_nums else set()

    results = []
    for i, img_b64 in enumerate(images_b64):
        answer = _llava_request(prompt, img_b64)
        if answer:
            results.append(answer)
        if i >= 4:  # максимум 5 изображений
            break

    if not results:
        return {'score': 0, 'found': 0, 'feedback': 'LLaVA не смогла обработать изображения.', 'issues': ['Проверьте изображения вручную']}

    # Считаем сколько изображений прошли проверку
    good = 0
    issues = []
    feedback_parts = []
    for i, res in enumerate(results, 1):
        lower = res.lower()
        yes_count = lower.count('да') + lower.count('yes')
        no_count  = lower.count('нет') + lower.count('no')

        # Бонус: если модель прочитала числа варианта — значит они реально на графике
        nums_in_response = set(_re.findall(r'\d+[.,]\d+|\b\d{2,}\b', res))
        variant_match = bool(_variant_nums & nums_in_response) if _variant_nums else True

        passes = yes_count >= 3 and yes_count > no_count
        if passes and variant_match:
            good += 1
            feedback_parts.append(f'Рисунок {i}: принят ✓')
        elif passes and not variant_match:
            # Форма правильная но числа варианта не совпали
            issues.append(f'Рисунок {i}: числа варианта не найдены на изображении')
            feedback_parts.append(f'Рисунок {i}: числа не совпали')
        else:
            issues.append(f'Рисунок {i}: не соответствует требованиям')
            feedback_parts.append(f'Рисунок {i}: замечания')

    total = len(results)
    ratio = good / total if total else 0
    score = round(ratio * 30)  # максимум 30 баллов за изображения

    feedback = (
        f'ИИ проверил {total} рис. — {good} приняты. '
        + ' '.join(feedback_parts)
    )
    return {'score': score, 'found': total, 'feedback': feedback, 'issues': issues}


def extract_text_from_file(file_path: str) -> str:
    """Извлекает текст из .docx или .pdf. Возвращает строку или ''."""
    ext = os.path.splitext(file_path)[1].lower()
    try:
        if ext == '.docx':
            import docx as _docx
            doc = _docx.Document(file_path)
            parts = []
            for para in doc.paragraphs:
                if para.text.strip():
                    parts.append(para.text.strip())
            for table in doc.tables:
                for row in table.rows:
                    row_text = ' | '.join(c.text.strip() for c in row.cells if c.text.strip())
                    if row_text:
                        parts.append(row_text)
            return '\n'.join(parts)
        elif ext == '.pdf':
            import pdfplumber
            parts = []
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    text = page.extract_text()
                    if text:
                        parts.append(text)
            return '\n'.join(parts)
    except Exception as e:
        logger.warning('extract_text_from_file %s: %s', file_path, e)
    return ''


def ai_review_report(report_text: str, work_title: str, work_description: str, file_path: str = '') -> dict | None:
    """
    Проверяет отчёт студента (Word/PDF) через Ollama.
    Возвращает dict: score, verdict, feedback, issues, suggestions.
    """
    if not _check_ollama():
        return None

    import re

    # ── Python-проверки структурных пунктов ────────────────────────────────────
    txt = report_text.lower()

    def _found(*patterns):
        return any(re.search(p, txt, re.IGNORECASE) for p in patterns)

    checks = {
        # Титульник: ФИО И специальность — оба обязательны
        'titulny': (
            _found(r'фио|выполнил.{0,20}:|студент.{0,30}группы?') and
            _found(r'специальност')
        ),
        'goal': _found(r'цель\s*(работы|:)', r'целью.{0,20}является'),
        # Числа: любые конкретные числовые значения в тексте (≥5 вхождений)
        'numbers': len(re.findall(r'\b\d+[.,]?\d*\b', report_text)) >= 5,
        # Вывод по работе: явная фраза вывода, не просто слово "вывод"
        'conclusion_work': _found(
            r'вывод.{0,10}(по работе|работы|:)',
            r'в ходе.{0,30}(работ|выполнени)',
            r'таким образом.{0,10}(был|установлен|определён|показ)',
            r'заключени.{0,10}(можно|следует)',
        ),
    }

    # Таблица: строка содержит цифру И разделитель-таблицу (| или │), не просто пробелы
    table_lines = [
        l for l in report_text.splitlines()
        if re.search(r'\d', l) and re.search(r'[|│]', l)
    ]
    checks['table_filled'] = len(table_lines) >= 2  # минимум 2 строки таблицы

    # ── Авто-баллы: max = 40; LLM relevance max=15 + quality max=15 → text_score max=70
    auto_score = sum([
        10 if checks['titulny'] else 0,
        5  if checks['goal'] else 0,
        5  if checks['numbers'] else 0,
        10 if checks['conclusion_work'] else 0,
        10 if checks['table_filled'] else 0,
    ])  # max = 40

    # Что подтверждено / не найдено
    labels = {
        'titulny':         'Титульный лист (ФИО, группа, специальность)',
        'goal':            'Цель работы',
        'numbers':         'Числовые данные (≥5 значений)',
        'conclusion_work': 'Вывод по работе',
        'table_filled':    'Таблица с числовыми данными',
    }
    confirmed = [label for key, label in labels.items() if checks.get(key)]
    missing   = [label for key, label in labels.items() if not checks.get(key)]

    # Признаки шаблона: очень короткий текст
    is_suspiciously_short = len(report_text.strip()) < 800

    report_excerpt = report_text[:2500]
    task_clean = re.sub(r'<[^>]+>', ' ', work_description)
    task_clean = re.sub(r'\s+', ' ', task_clean).strip()[:700]

    relevance_criteria = (
        'Шкала СООТВЕТСТВИЯ заданию (relevance от 0 до 15):\n'
        '13-15: отчёт явно относится к данной работе, содержит конкретные данные варианта\n'
        '8-12: частично соответствует заданию, есть связанный материал\n'
        '3-7: общие фразы, мало связи с конкретным заданием\n'
        '0-2: шаблонная болванка / чужой отчёт / не соответствует заданию\n'
    )
    quality_criteria = (
        'Шкала КАЧЕСТВА содержания (quality от 0 до 15):\n'
        '13-15: выводы глубокие, обоснованные, числа корректны, нет ошибок\n'
        '8-12: выводы есть, но поверхностные или формальные\n'
        '3-7: выводы слабые или содержат ошибки\n'
        '0-2: содержания почти нет, скопировано без осмысления\n'
    )

    template_hint = (
        '\nВНИМАНИЕ: Текст подозрительно короткий (< 800 символов). '
        'Если это болванка или шаблон без реального содержания — relevance = 0-2.\n'
        if is_suspiciously_short else ''
    )

    prompt = (
        f'Отвечай СТРОГО ТОЛЬКО на русском языке. '
        f'ЗАПРЕЩЕНО использовать английские слова (lacks, missing, not found и т.п.) — '
        f'заменяй их русскими эквивалентами.\n\n'
        f'Ты преподаватель. Проверяешь отчёт студента по практической работе.\n\n'
        f'=== НАЗВАНИЕ РАБОТЫ ===\n{work_title}\n\n'
        f'=== ЗАДАНИЕ ===\n{task_clean}\n\n'
        f'=== УЖЕ ПОДТВЕРЖДЕНО АВТОМАТИЧЕСКИ ===\n'
        f'{chr(10).join("✓ " + c for c in confirmed) or "— ничего не подтверждено"}\n\n'
        f'=== НЕ НАЙДЕНО АВТОМАТИЧЕСКИ ===\n'
        f'{chr(10).join("✗ " + m for m in missing) or "— все пункты найдены"}\n\n'
        f'=== ФРАГМЕНТ ОТЧЁТА ===\n{report_excerpt}\n'
        f'{template_hint}\n'
        f'{relevance_criteria}\n'
        f'{quality_criteria}\n'
        f'Оцени:\n'
        f'1. Соответствие: содержит ли отчёт данные именно этой работы (не шаблон, не чужой)?\n'
        f'2. Качество: насколько глубоки и правильны выводы?\n'
        f'3. Недостатки (не дублируй "не найдено" выше).\n\n'
        f'Верни ТОЛЬКО JSON без markdown:\n'
        f'{{"relevance": <0-15>, "quality": <0-15>, '
        f'"feedback": "<2-3 предложения итогового вывода>", '
        f'"issues": ["<недостаток1>", ...], '
        f'"suggestions": ["<совет1>", ...]}}'
    )

    text = _ollama_request(prompt, num_predict=600)
    result = _clean_llm_dict(_parse_json(text) or {})

    # Два балла от LLM: relevance (0-15) + quality (0-15)
    relevance_score = max(0, min(15, int(result.get('relevance', result.get('score', 5)))))
    quality_score   = max(0, min(15, int(result.get('quality',   result.get('score', 5)))))

    # Постобработка: убираем английские слова из feedback/issues (LLM иногда подмешивает)
    _en_ru = {
        r'\blacks\b': 'не хватает', r'\bmissing\b': 'отсутствует',
        r'\bnot found\b': 'не найдено', r'\bincomplete\b': 'неполный',
        r'\bpoor\b': 'слабый', r'\bgood\b': 'хороший',
        r'\bno\b': 'нет', r'\byes\b': 'да',
    }
    def _fix_lang(s):
        if not isinstance(s, str):
            return s
        for pat, repl in _en_ru.items():
            s = re.sub(pat, repl, s, flags=re.IGNORECASE)
        return s
    result['feedback'] = _fix_lang(result.get('feedback', ''))
    result['issues'] = [_fix_lang(i) for i in result.get('issues', [])]
    result['suggestions'] = [_fix_lang(i) for i in result.get('suggestions', [])]
    text_score = min(70, auto_score + relevance_score + quality_score)

    # missing пункты → автоматически в issues
    missing_issues = [f'{m} — не обнаружено в отчёте' for m in missing]

    # Предупреждение о шаблоне если relevance низкий
    if relevance_score <= 3:
        missing_issues.insert(0, 'Отчёт не соответствует заданию — возможно шаблон или чужая работа')

    # Проверка изображений через LLaVA
    img_result = {'score': 0, 'found': 0, 'feedback': '', 'issues': []}
    if file_path:
        images = extract_images_from_file(file_path)
        img_result = ai_review_images(images, work_title, task_context=task_clean)

    has_llava = img_result['found'] > 0
    final_score = text_score + img_result['score']

    feedback_parts = []
    if result.get('feedback'):
        feedback_parts.append(result['feedback'])
    if has_llava:
        feedback_parts.append(img_result['feedback'])
    elif file_path:
        feedback_parts.append('Рисунки/схемы/графики в файле не обнаружены — проверит преподаватель.')

    all_issues = [i for i in (missing_issues + list(result.get('issues', [])) + img_result.get('issues', [])) if i and i.strip()]

    final_score = max(0, min(100, final_score))

    # Пороги с поправкой: если LLaVA не работала, оцениваем только по тексту (max=70)
    if has_llava:
        verdict = 'correct' if final_score >= 70 else ('partially_correct' if final_score >= 50 else 'incorrect')
    else:
        verdict = 'correct' if text_score >= 55 else ('partially_correct' if text_score >= 35 else 'incorrect')

    return {
        'score': final_score,
        'verdict': verdict,
        'feedback': ' '.join(feedback_parts),
        'issues': all_issues,
        'suggestions': result.get('suggestions', []),
        'image_score': img_result['score'],
        'text_score': text_score,
        'images_found': img_result['found'],
    }


def analyze_code_quality(code: str) -> dict:
    """Анализирует качество Python кода через AST."""
    issues = []
    suggestions = []
    score = 100

    try:
        tree = _ast.parse(code)
    except SyntaxError as e:
        return {
            "score": 0,
            "issues": [f"Синтаксическая ошибка: {e}"],
            "suggestions": ["Исправьте синтаксические ошибки перед отправкой"],
            "passed": False,
        }

    # Проверка 1: Есть ли функции (хороший стиль)
    functions = [n for n in _ast.walk(tree) if isinstance(n, _ast.FunctionDef)]
    if not functions and len(code) > 200:
        issues.append("Код не разбит на функции")
        suggestions.append("Разбейте код на функции для лучшей читаемости")
        score -= 10

    # Проверка 2: Комментарии — бонус если есть, штрафа нет
    if "#" in code:
        score += 3

    # Проверка 3: Имена переменных (не одиночные буквы, кроме i, j, k, n, x, y)
    ok_single = {"i", "j", "k", "n", "x", "y", "a", "b", "c", "s"}
    for node in _ast.walk(tree):
        if isinstance(node, _ast.Name) and isinstance(node.ctx, _ast.Store):
            if len(node.id) == 1 and node.id not in ok_single:
                issues.append(f"Однобуквенное имя переменной: '{node.id}'")
                score -= 3
                break

    # Проверка 4: Глобальные переменные
    globals_count = sum(1 for n in _ast.walk(tree) if isinstance(n, _ast.Global))
    if globals_count > 0:
        issues.append(f"Используются глобальные переменные ({globals_count} раз)")
        suggestions.append("Избегайте global — передавайте данные через параметры")
        score -= 5

    # Проверка 5: Вложенность
    max_depth = _get_max_depth(tree)
    if max_depth > 5:
        issues.append(f"Глубокая вложенность кода: {max_depth} уровней")
        suggestions.append("Уменьшите вложенность — разбейте на функции")
        score -= 10

    score = max(0, score)
    return {
        "score": score,
        "issues": issues,
        "suggestions": suggestions,
        "passed": score >= 60,
        "functions_count": len(functions),
        "lines_count": len(code.splitlines()),
        "max_depth": max_depth,
    }


def _get_max_depth(tree, depth=0):
    """Определяет максимальную глубину вложенности AST."""
    max_d = depth
    for child in _ast.iter_child_nodes(tree):
        if isinstance(child, (_ast.If, _ast.For, _ast.While, _ast.With, _ast.Try,
                               _ast.FunctionDef, _ast.ClassDef)):
            max_d = max(max_d, _get_max_depth(child, depth + 1))
    return max_d


# Подсказка input("Введите число") выводится отдельной строкой — иначе она склеивается
# с первым print и строка вывода не совпадает с эталоном
_TEST_PRELUDE = ("import builtins as _b, random as _r; _in = _b.input; "
                 "_b.input = lambda p='': (print(p) if p != '' else None, _in())[1]")


def load_work_tests(work_id: int) -> list:
    tests_path = os.path.join(os.path.dirname(__file__), "test_data", "auto_tests.json")
    if not os.path.exists(tests_path):
        return []
    with open(tests_path, encoding="utf-8") as f:
        return json.load(f).get(str(work_id), [])


def run_test_case(code: str, test: dict, input_override: str | None = None) -> dict:
    """Запускает один тест. Возвращает запись для test_results + ключ partial (0..1).

    seed — фиксирует «случайное» число, чтобы игру можно было проверить тестом;
    files — входные файлы, expected_files — что программа должна записать в файлы.
    input_override — свой ввод студента (кнопка «Запустить»): вывод не сравнивается.
    """
    from works.code_runner import run_python_code

    prelude = _TEST_PRELUDE + (f"; _r.seed({int(test['seed'])})" if 'seed' in test else '')
    files = dict(test.get("files") or {})
    for name in test.get("expected_files") or {}:
        files.setdefault(name, None)
    stdin = test.get("input", "") if input_override is None else input_override
    result = run_python_code(code, input_data=stdin, files=files or None, prelude=prelude)
    raw_out = (result.get("output") or "").replace('\r\n', '\n').strip()
    is_error = result.get("status") == "error"
    expected_raw = test.get("expected", "").strip()
    shown_input = stdin + "".join(f"\n[файл {n}]\n{c.strip()}" for n, c in (test.get("files") or {}).items())
    entry = {
        "input": shown_input.strip(),
        "expected": expected_raw,
        "actual": "" if is_error else raw_out[:1000],
        "error": _clean_traceback(raw_out)[:600] if is_error else "",
        "files_out": result.get("files") or {},
    }
    if input_override is not None:
        entry.update(ok=not is_error, passed=not is_error, hint=_explain_runtime_error(raw_out) if is_error else "",
                     partial=0.0)
        return entry

    ok = not is_error and _output_matches(expected_raw, raw_out)
    file_hint = ''
    if ok:
        for name, exp_text in (test.get("expected_files") or {}).items():
            got = (result.get("files") or {}).get(name)
            if got is None:
                ok, file_hint = False, f"Программа не создала файл {name}: запишите результат через open('{name}', 'w', encoding='utf-8')."
            elif not _output_matches(exp_text, got.replace('\r\n', '\n')):
                ok, file_hint = False, f"Файл {name} записан, но содержимое неверное. " + _explain_mismatch(exp_text, got)
            if not ok:
                break
    hint = ''
    if not ok:
        hint = file_hint or (_explain_runtime_error(raw_out) if is_error else
                             _uncalled_function_hint(code) if not raw_out else '') \
            or _explain_mismatch(expected_raw, raw_out)
    entry.update(
        ok=ok, passed=ok,
        partial=1.0 if ok else (0.0 if is_error else 0.8 if file_hint else _matched_ratio(expected_raw, raw_out)),
        hint=hint,
    )
    return entry


def _uncalled_function_hint(code: str) -> str:
    """Пустой вывод, потому что функции объявлены, но ни одна не вызвана на верхнем уровне."""
    try:
        tree = _ast.parse(code)
    except SyntaxError:
        return ''
    funcs = [n.name for n in tree.body if isinstance(n, _ast.FunctionDef)]
    if not funcs:
        return ''
    top_calls = {c.func.id for n in tree.body if not isinstance(n, (_ast.FunctionDef, _ast.ClassDef))
                 for c in _ast.walk(n) if isinstance(c, _ast.Call) and isinstance(c.func, _ast.Name)}
    if top_calls & set(funcs):
        return ''
    main = 'main' if 'main' in funcs else funcs[-1]
    return (f"Программа ничего не вывела: функция {main}() объявлена, но нигде не вызывается. "
            f"Добавьте в конце файла вызов {main}() (без отступа).")


def check_solution_with_tests(code: str, work_id: int) -> dict:
    """Проверяет код против тест-кейсов из auto_tests.json."""
    work_tests = load_work_tests(work_id)
    if not work_tests:
        return {"score": None, "status": "no_tests", "passed": 0, "total": 0}

    passed = 0
    partial_sum = 0.0
    results = []
    for test in work_tests:
        entry = run_test_case(code, test)
        passed += entry["ok"]
        partial_sum += entry.pop("partial")
        entry.pop("files_out", None)
        results.append(entry)

    total = len(work_tests)
    score = round(passed * 100 / total) if total else 0
    return {
        "score": score,
        "partial": round(partial_sum * 100 / total) if total else 0,
        "status": "correct" if passed == total else "partially_correct" if score >= 40 else "incorrect",
        "passed": passed,
        "total": total,
        "results": results,
    }


# ── Сравнение вывода и подсказки ─────────────────────────────────────────────

_MUL_RE = re.compile(r'(\d)\s*(?:×|\*|·|x|X|х|Х|Ã–|Ã—)\s*(\d)')
_NUM_RE = re.compile(r'-?\d+(?:[.,]\d+)?')


def _norm_line(s: str) -> str:
    """Сравнение без учёта лишних пробелов (в т.ч. вокруг = , : ;) и варианта знака умножения."""
    s = _MUL_RE.sub(r'\1 × \2', s)
    s = re.sub(r'\s*([=,:;])\s*', r'\1 ', s)
    return re.sub(r'\s+', ' ', s).strip()


def _loose(s: str) -> str:
    """Грубое сравнение: без регистра, пробелов и знаков препинания."""
    return re.sub(r'[\s.,:;!?\'"«»()\-]+', '', _norm_line(s).lower().replace('ё', 'е'))


def _line_contains(expected_line: str, actual_line: str) -> bool:
    # Граница слова/числа: «Удовлетворительно» не засчитывается внутри «Неудовлетворительно»,
    # «Индекс: 3» — внутри «Индекс: 33». Префикс-подсказка input("Введите: ") допускается.
    pre = r'(?<!\w)' if re.match(r'\w', expected_line) else r'(?<!\d)'
    post = r'(?!\w)' if re.search(r'\w$', expected_line) else r'(?!\d)'
    return re.search(pre + re.escape(expected_line) + post, actual_line) is not None


def _output_matches(expected: str, actual: str) -> bool:
    """Все строки эталона должны встретиться в выводе в том же порядке."""
    exp_lines = [_norm_line(l) for l in expected.splitlines() if l.strip()]
    act_lines = [_norm_line(l) for l in actual.splitlines() if l.strip()]
    pos = 0
    for e in exp_lines:
        while pos < len(act_lines) and not _line_contains(e, act_lines[pos]):
            pos += 1
        if pos == len(act_lines):
            return False
        pos += 1
    return True


def _matched_ratio(expected: str, actual: str) -> float:
    """Доля строк эталона, которые есть в выводе (для частичного зачёта)."""
    exp_lines = [_norm_line(l) for l in expected.splitlines() if l.strip()]
    act_lines = [_norm_line(l) for l in actual.splitlines() if l.strip()]
    if not exp_lines:
        return 0.0
    # Наибольшая подпоследовательность строк в правильном порядке (LCS):
    # «Больше/Меньше» наоборот не даёт почти полный балл.
    # Строка, отличающаяся только регистром/знаками препинания, засчитывается на 0.7:
    # логика верна, но формат вывода не тот — это не 0 баллов.
    soft_act = [_soft(a) for a in act_lines]
    prev = [0.0] * (len(act_lines) + 1)
    for e in exp_lines:
        se = _soft(e)
        cur = [0.0]
        for j, a in enumerate(act_lines):
            w = 1.0 if _line_contains(e, a) else 0.7 if se and _line_contains(se, soft_act[j]) else 0.0
            cur.append(max(prev[j] + w, prev[j + 1], cur[j]) if w else max(prev[j + 1], cur[j]))
        prev = cur
    return prev[-1] / len(exp_lines)


def _soft(s: str) -> str:
    """Строка без учёта регистра, «ё» и знаков препинания (слова и числа сохраняются)."""
    s = _norm_line(s).lower().replace('ё', 'е')
    return ' '.join(re.sub(r'[^\w]+', ' ', s).split())


_ERROR_HINTS = [
    (r"unterminated string literal|EOL while scanning|unterminated f-string",
     "Незакрытая строка: проверьте кавычки. f-строка записывается так: print(f\"Текст: {{переменная}}\")."),
    (r"IndentationError|unexpected indent|expected an indented block|unindent does not match",
     "Ошибка отступов: тело if/elif/else/for/while/def сдвигается на 4 пробела, одинаково во всём блоке."),
    (r"expected ':'",
     "После if/elif/else/for/while/def нужно двоеточие «:»."),
    (r"was never closed|unmatched '[)\]}]'|closing parenthesis",
     "Не совпадают скобки: у каждой открывающей скобки должна быть закрывающая."),
    (r"SyntaxError",
     "Синтаксическая ошибка: проверьте скобки, кавычки, двоеточия и знак «=» против «==» в указанной строке."),
    (r"NameError: name '(\w+)' is not defined",
     "Имя «{0}» не определено: проверьте опечатку, регистр букв и то, что переменная создана раньше, чем используется."),
    (r"EOFError",
     "Программа вызывает input() больше раз, чем есть строк во входных данных. Проверьте количество и порядок input()."),
    (r"ValueError: invalid literal for int\(\) with base 10: '([^']*)'",
     "int() получил «{0}» — это не целое число. Проверьте порядок input(); если несколько чисел вводятся в одной строке, используйте input().split()."),
    (r"ValueError: could not convert string to float: '([^']*)'",
     "float() получил «{0}» — это не число. Проверьте порядок input(); для нескольких чисел в строке используйте input().split()."),
    (r"not enough values to unpack|too many values to unpack",
     "Число переменных слева не совпадает с числом значений в строке ввода."),
    (r"ZeroDivisionError",
     "Деление на ноль: проверьте делитель перед делением."),
    (r"IndexError",
     "Выход за границы списка или строки: проверьте индексы и границы range()."),
    (r"KeyError: (.+)",
     "Ключа {0} нет в словаре: проверьте, что он добавлен, или используйте .get()."),
    (r"can only concatenate str|unsupported operand type\(s\) for \+: 'int' and 'str'",
     "Нельзя складывать строку и число через «+». Используйте f-строку или str()."),
    (r"not supported between instances of",
     "Сравниваются значения разных типов: преобразуйте ввод через int() или float()."),
    (r"AttributeError: '(\w+)' object has no attribute '(\w+)'",
     "У значения типа {0} нет метода «{1}»: проверьте название метода."),
    (r"TypeError",
     "Ошибка типов: проверьте, что введённые числа преобразованы через int()/float(), а функции вызываются с нужным числом аргументов."),
    (r"RecursionError",
     "Бесконечная рекурсия: проверьте базовый случай, на котором функция перестаёт вызывать себя."),
    (r"timed out|Превышено время",
     "Программа работает слишком долго — скорее всего, цикл никогда не завершается."),
    (r"(open\(\) можно вызывать только[^\n]*)",
     "{0}. Файлы лежат рядом с программой, путь указывать не нужно."),
    (r"Запрещ\w*[^\n]*\bsys\b",
     "Модуль sys на платформе недоступен. Читайте данные через input(): "
     "одно значение — int(input()), несколько чисел в строке — list(map(int, input().split()))."),
    (r"Запрещ\w*[^\n]*(?:модуль|функция|имя|атрибут)[^\n]*: (\w+)",
     "«{0}» на платформе запрещён из соображений безопасности — для этой работы он не нужен."),
    (r"Запрещено",
     "Код использует запрещённые модули или функции — для этой работы они не нужны."),
]


def _clean_traceback(err: str) -> str:
    """Убирает служебные строки traceback и пути к временным файлам."""
    err = re.sub(r'Traceback \(most recent call last\):\n?', '', err)
    err = re.sub(r'File "[^"]*", ', '', err)
    return err.strip()


def _explain_runtime_error(err: str) -> str:
    lines = re.findall(r'line (\d+)', err)
    where = f" (строка {lines[-1]})" if lines else ""
    for pattern, text in _ERROR_HINTS:
        m = re.search(pattern, err)
        if m:
            return text.format(*m.groups()) + where
    last = err.strip().splitlines()[-1] if err.strip() else "неизвестная ошибка"
    return f"Программа завершилась с ошибкой{where}: {last}"


def _explain_mismatch(expected: str, actual: str) -> str:
    import difflib
    act_lines = [l.strip() for l in actual.splitlines() if l.strip()]
    if not act_lines:
        return "Программа ничего не вывела. Проверьте, что результат выводится через print()."
    placeholder = re.search(r'\{[A-Za-z_][^{}]*\}', actual)
    if placeholder and not re.search(r'\{[A-Za-z_][^{}]*\}', expected):
        return (f"В выводе остались фигурные скобки «{placeholder.group(0)}»: перед строкой "
                f"нужна буква f — print(f\"...{placeholder.group(0)}...\").")
    act_norm = [_norm_line(l) for l in act_lines]
    # Нужные строки есть, но стоят не на своих местах (например, перепутаны «Больше»/«Меньше»)
    exp_lines = [l.strip() for l in expected.splitlines() if l.strip()]
    exp_soft = [_soft(e) for e in exp_lines]
    known = [(a, _soft(a)) for a in act_lines if _soft(a) in exp_soft]
    if len(known) == len(exp_lines) and [s for _, s in known] != exp_soft:
        for i, ((a, sa), e) in enumerate(zip(known, exp_lines), 1):
            if sa != exp_soft[i - 1]:
                return (f"Ответы выводятся не в том порядке: {i}-й ответ программы «{a}», "
                        f"а должно быть «{e}». Проверьте условие (например, не перепутаны ли ветки if/else).")
    for e in exp_lines:
        e_norm = _norm_line(e)
        if any(_line_contains(e_norm, a) for a in act_norm):
            continue
        for a in act_lines:
            if _loose(a) == _loose(e):
                if _norm_line(a).lower() == e_norm.lower():
                    what = "регистром букв (заглавные/строчные)"
                elif re.sub(r'\s', '', a) == re.sub(r'\s', '', e):
                    what = "пробелами"
                else:
                    what = "знаками препинания (кавычки, двоеточие, запятая)"
                return f"Почти верно: строка «{a}» отличается от ожидаемой «{e}» только {what}."
        close = difflib.get_close_matches(e_norm, act_norm, n=1, cutoff=0.5)
        if close:
            a = act_lines[act_norm.index(close[0])]
            if _NUM_RE.sub('#', e_norm) == _NUM_RE.sub('#', close[0]):
                ne, na = _NUM_RE.findall(e), _NUM_RE.findall(a)
                for ve, va in zip(ne, na):
                    if ve == va:
                        continue
                    try:
                        fe, fa = float(ve.replace(',', '.')), float(va.replace(',', '.'))
                        digits = len(ve.split('.')[1]) if '.' in ve else 0
                        if round(fa, digits) == fe:
                            return (f"Значение верное, но нужно округление: ожидалось «{e}», получено «{a}». "
                                    f"Используйте форматирование, например f\"{{x:.{digits}f}}\".")
                    except ValueError:
                        pass
                    break
                return (f"Формат вывода верный, но значение другое: ожидалось «{e}», получено «{a}». "
                        f"Проверьте вычисления.")
            pre = len(os.path.commonprefix([e, a]))
            e_tail, a_tail = e[pre:], a[pre:]
            if (not a_tail and 0 < len(e_tail) <= 2) or (not e_tail and 0 < len(a_tail) <= 2):
                lack = "не хватает" if not a_tail else "лишние"
                return (f"Ошибка на единицу: в конце строки {lack} символы — ожидалось «{e}», у вас «{a}». "
                        f"Срез s[a:b] и range(a, b) не включают b — проверьте границу.")
            return f"Строка вывода отличается: ожидалось «{e}», у вас «{a}»."
        return f"В выводе нет строки «{e}». Проверьте, что программа выводит её в таком формате."
    return "Все нужные строки есть, но порядок вывода отличается от ожидаемого."


_LANG_MAP = {'py': 'python', 'cpp': 'c++', 'c': 'c', 'java': 'java',
             'js': 'javascript', 'kt': 'kotlin', 'ino': 'arduino'}


def _group_hints(items: list[tuple[int, str]], label: str) -> list[str]:
    """[(номер, подсказка)] → «Тесты 1, 2: подсказка». Подсказки, отличающиеся
    только конкретными значениями в «…», склеиваются в одну."""
    groups: dict[str, tuple[str, list[int]]] = {}
    for num, hint in items:
        if hint:
            key = re.sub(r'«[^»]*»', '«»', hint)
            groups.setdefault(key, (hint, []))[1].append(num)
    out = []
    for hint, nums in groups.values():
        prefix = f"{label} {nums[0]}" if len(nums) == 1 else f"{label}ы " + ", ".join(map(str, nums))
        out.append(f"{prefix}: {hint}")
    return out


def _style_notes(code: str, work_title: str) -> list[str]:
    """Замечания по стилю из AST. «Разбейте на функции» — только для работ про функции."""
    q = analyze_code_quality(code)
    about_functions = 'функц' in work_title.lower()
    return [i for i in q['issues']
            if about_functions or not i.startswith('Код не разбит на функции')]


# Требования из условий, которые тестами по выводу не проверить (ключ — id работы, как в auto_tests.json)
_REQUIREMENTS = {
    7:  {'functions': ['add', 'subtract', 'multiply', 'divide']},
    8:  {'forbid_calls': ['sort', 'sorted']},
    9:  {'forbid_calls': ['sort', 'sorted']},
    10: {'forbid_calls': ['index', 'find']},
    11: {'forbid_calls': ['index', 'find'], 'forbid_imports': ['bisect']},
    12: {'recursive_any': True},
    13: {'recursive': ['factorial', 'power'], 'forbid_calls': ['factorial', 'pow'], 'forbid_pow_op': True},
}


def _requirement_violations(code: str, work_id: int) -> list[str]:
    req = _REQUIREMENTS.get(work_id)
    if not req:
        return []
    try:
        tree = _ast.parse(code)
    except SyntaxError:
        return []
    out = []
    funcs = {n.name: n for n in _ast.walk(tree) if isinstance(n, (_ast.FunctionDef, _ast.AsyncFunctionDef))}
    defined_here = set(funcs)

    def calls_self(fn) -> bool:
        return any(isinstance(c, _ast.Call) and isinstance(c.func, _ast.Name) and c.func.id == fn.name
                   for c in _ast.walk(fn))

    missing = [f for f in req.get('functions', []) if f not in funcs]
    if missing:
        out.append("По условию каждая операция — отдельная функция. Не найдены: "
                   + ", ".join(f"def {f}(a, b)" for f in missing) + ".")
    for name in req.get('recursive', []):
        if name not in funcs:
            out.append(f"По условию нужна рекурсивная функция {name}(...) — она не найдена.")
        elif not calls_self(funcs[name]):
            out.append(f"Функция {name} должна быть рекурсивной: она должна вызывать сама себя, а не использовать цикл.")
    if req.get('recursive_any') and not any(calls_self(f) for f in funcs.values()):
        out.append("По условию F(n) вычисляется рекурсивной функцией, которая вызывает сама себя.")

    used = set()
    for n in _ast.walk(tree):
        if isinstance(n, _ast.Call):
            f = n.func
            name = f.id if isinstance(f, _ast.Name) else f.attr if isinstance(f, _ast.Attribute) else ''
            # своя функция factorial — разрешена; запрещены встроенные / библиотечные
            if name in req.get('forbid_calls', []) and not (isinstance(f, _ast.Name) and name in defined_here):
                used.add(name)
        if req.get('forbid_pow_op') and isinstance(n, _ast.BinOp) and isinstance(n.op, _ast.Pow):
            used.add('**')
        if isinstance(n, (_ast.Import, _ast.ImportFrom)):
            mods = [a.name for a in n.names] if isinstance(n, _ast.Import) else [n.module or '']
            used.update(m for m in mods if m.split('.')[0] in req.get('forbid_imports', []))
    if used:
        out.append("По условию нельзя использовать: " + ", ".join(sorted(used))
                   + ". Реализуйте алгоритм самостоятельно.")
    return out


def evaluate_code(code: str, work, ext: str = '.py') -> dict:
    """
    Единая оценка кода. Если для работы есть автотесты — оценку ставят только они
    (детерминированно), ИИ не участвует. Без тестов — запуск + ИИ, оценка предварительная.
    """
    from works.code_runner import run_python_code

    language = _LANG_MAP.get(ext.lstrip('.').lower(), ext.lstrip('.') or 'python')
    is_python = language == 'python'

    syntax_hint = ''
    if is_python:
        try:
            _ast.parse(code)
        except SyntaxError as e:
            syntax_hint = _explain_runtime_error(f"SyntaxError: {e.msg} line {e.lineno}")

    tests = check_solution_with_tests(code, work.id) if is_python else {'status': 'no_tests'}

    # ── Есть автотесты: оценка = тесты ───────────────────────────────────────
    if tests['status'] != 'no_tests':
        n, k = tests['total'], tests['passed']
        test_results = {'tests': tests['results'], 'passed': k, 'total': n}
        violations = _requirement_violations(code, work.id) if not syntax_hint else []
        if k == n and violations:
            # Вывод верный, но нарушено условие («без sorted()», «рекурсивно»...) — не зачёт полностью
            return {
                'score': 60,
                'verdict': 'partially_correct',
                'feedback': [f"Тесты пройдены ({n} из {n}), но не выполнено требование условия задачи."],
                'issues': violations,
                'suggestions': [],
                'test_results': test_results,
            }
        if k == n:
            # Все тесты и требования выполнены — полный балл; стиль только рекомендацией
            style = _style_notes(code, work.title)
            return {
                'score': 100,
                'verdict': 'correct',
                'feedback': [f"Все тесты пройдены: {n} из {n}. Программа работает верно."],
                'issues': [],
                'suggestions': [f"Стиль: {s}" for s in style],
                'test_results': test_results,
            }
        pct = tests['partial']
        if syntax_hint:
            issues = [syntax_hint]
            feedback = ["Код не запускается из-за синтаксической ошибки — исправьте её, и тесты выполнятся."]
        else:
            issues = _group_hints([(i, r['hint']) for i, r in enumerate(tests['results'], 1) if not r['ok']], 'Тест')
            feedback = [f"Пройдено тестов: {k} из {n}. Ниже указано, что именно исправить."]
        return {
            'score': round(pct * 0.9),
            'verdict': 'partially_correct' if pct >= 40 else 'incorrect',
            'feedback': feedback,
            'issues': issues,
            'suggestions': [],
            'test_results': test_results,
        }

    # ── Нет автотестов ───────────────────────────────────────────────────────
    if syntax_hint:
        return {
            'score': 0, 'verdict': 'incorrect',
            'feedback': ["Код не запускается из-за синтаксической ошибки."],
            'issues': [syntax_hint], 'suggestions': [], 'test_results': None,
        }

    run_results = []
    if is_python:
        inputs = ai_generate_test_inputs(code, work.title)[:3] if 'input(' in code else ['']
        for inp in inputs:
            r = run_python_code(code, input_data=inp)
            out = (r.get('output') or '').replace('\r\n', '\n').strip()
            err = out if r.get('status') == 'error' else ''
            run_results.append({
                'input': inp, 'actual': '' if err else out[:400], 'expected': '',
                'ok': not err, 'error': _clean_traceback(err)[:400],
                'hint': _explain_runtime_error(err) if err else '',
            })
    test_results = None
    if run_results:
        test_results = {
            'tests': run_results,
            'passed': sum(1 for r in run_results if r['ok']),
            'total': len(run_results),
            'source': 'ai_generated',
        }

    failed = [(i, r['hint']) for i, r in enumerate(run_results, 1) if not r['ok']]
    if failed:
        return {
            'score': 30, 'verdict': 'incorrect',
            'feedback': ["Программа завершается с ошибкой при запуске."],
            'issues': _group_hints(failed, 'Запуск'),
            'suggestions': [], 'test_results': test_results,
        }

    note = "Автотестов для этой работы нет — оценка предварительная, итог выставит преподаватель."
    ai = ai_review_code(code, work, language, run_results=run_results or None)
    if not ai:
        return {
            'score': 0, 'verdict': 'submitted',
            'feedback': ["Автотестов для этой работы нет, ИИ-проверка сейчас недоступна. "
                         "Решение ожидает проверки преподавателем."],
            'issues': [], 'suggestions': [], 'test_results': test_results,
        }

    style = _style_notes(code, work.title) if is_python else []
    score = {'yes': 100 - min(5, 2 * len(style)), 'partially': 60}.get(ai['solves'], 30)
    verdict = {'yes': 'correct', 'partially': 'partially_correct'}.get(ai['solves'], 'incorrect')
    feedback = [note]
    if ai['feedback']:
        feedback.insert(0, f"ИИ: {ai['feedback']}")
    return {
        'score': score, 'verdict': verdict, 'feedback': feedback,
        'issues': [ai['issue']] if ai['issue'] else [],
        'suggestions': ([ai['suggestion']] if ai['suggestion'] else []) + [f"Стиль: {s}" for s in style],
        'test_results': test_results,
    }


class AICodeChecker:
    """Запускает автопроверку решения и сохраняет результат в CodeCheck."""

    def check_solution(self, solution_id: int, code_check_id: int) -> None:
        from django.utils import timezone
        from works.models import Solution, CodeCheck

        try:
            solution = Solution.objects.get(id=solution_id)
            code_check = CodeCheck.objects.get(id=code_check_id)
        except Exception:
            return

        try:
            file_path = solution.code_file.path
            ext = os.path.splitext(file_path)[1].lower()

            # ── Ветка: отчёт (docx/pdf) — проверяем как документ ──────────────
            if ext in ('.docx', '.pdf'):
                report_text = extract_text_from_file(file_path)
                if not report_text.strip():
                    raise ValueError('Не удалось извлечь текст из файла отчёта')

                work_description = getattr(solution.work, 'description', '') or ''
                ai_result = ai_review_report(report_text, solution.work.title, work_description, file_path=file_path)

                if ai_result:
                    final_score = ai_result['score']
                    verdict = ai_result['verdict']
                    feedback = ai_result.get('feedback', '')
                    issues = ai_result.get('issues', [])
                    suggestions = ai_result.get('suggestions', [])
                    meta = {
                        'text_score': ai_result.get('text_score', 0),
                        'image_score': ai_result.get('image_score', 0),
                        'images_found': ai_result.get('images_found', 0),
                    }
                else:
                    # Ollama недоступна — ставим "на ручную проверку"
                    final_score = 0
                    verdict = 'submitted'
                    feedback = 'ИИ недоступен. Отчёт ожидает ручной проверки преподавателем.'
                    issues = []
                    suggestions = []
                    meta = {}

                code_check.status = 'completed'
                code_check.score = final_score
                code_check.feedback = feedback
                code_check.suggestions = suggestions
                code_check.errors = issues
                code_check.warnings = [meta] if meta else []
                code_check.completed_at = timezone.now()
                code_check.save()

                solution.status = verdict
                solution.score = final_score
                solution.save()
                return

            # ── Ветка: код (py, cpp, js …) ────────────────────────────────────
            from works.utils import fix_file_encoding
            code = fix_file_encoding(file_path)
            result = evaluate_code(code, solution.work, ext)

            code_check.status = 'completed'
            code_check.score = result['score']
            code_check.feedback = "\n".join(result['feedback']) or "Проверка завершена."
            code_check.suggestions = result['suggestions']
            code_check.errors = result['issues']
            code_check.warnings = []
            code_check.completed_at = timezone.now()
            code_check.save()

            solution.status = result['verdict']
            solution.score = result['score']
            if result['test_results'] is not None:
                solution.test_results = result['test_results']
            solution.save()

        except Exception as e:
            try:
                code_check.status = 'failed'
                code_check.feedback = f"Ошибка проверки: {e}"
                code_check.completed_at = timezone.now()
                code_check.save()
            except Exception:
                pass


def ai_defense_questions(code: str, work, n: int = 4) -> list[str]:
    """Черновик вопросов для защиты по коду конкретного студента. Преподаватель их правит."""
    if not code.strip() or not _check_ollama():
        return []
    numbered = "\n".join(f"{i:>3}| {l}" for i, l in enumerate(code.splitlines()[:150], 1))
    desc = re.sub(r'<[^>]+>', ' ', work.description or '')
    desc = re.sub(r'\s+', ' ', desc)[:1200]
    prompt = (
        "Ты преподаватель программирования в колледже. Студент сдал практическую работу. "
        f"Составь {n} коротких вопроса для устной защиты, чтобы проверить, что студент сам "
        "написал код и понимает его.\n"
        "Требования:\n"
        "- вопросы по ЭТОМУ коду: ссылайся на конкретные строки, переменные и конструкции "
        "(«Зачем в строке 5 range(n - 1 - i)?», «Что выведет программа, если ввести 0?»);\n"
        "- один вопрос «что будет, если изменить…» и один про возможную ошибку или граничный случай;\n"
        "- без вопросов про комментарии, оформление и PEP 8;\n"
        "- на русском языке, каждый вопрос — одно предложение, ответ на него занимает 1–3 предложения.\n"
        "Ответь ТОЛЬКО JSON-массивом строк.\n\n"
        f"Задание «{work.title}»: {desc}\n\nКод студента:\n{numbered}"
    )
    result = _parse_json(_ollama_request(prompt, num_predict=500))
    if not isinstance(result, list):
        return []
    questions = [re.sub(r'^\s*\d+[.)]\s*', '', str(q)).strip() for q in result]
    return [q for q in questions if 10 <= len(q) <= 400][:n]


def ai_generate_work_questions(work, n: int = 8) -> list[dict]:
    """Генерирует пул вопросов быстрой защиты для работы по её условию
    (без кода студента). Возвращает список {'text': str, 'accepted': str}.
    accepted — варианты верного ответа через '|' (может быть пустым)."""
    if not _check_ollama():
        return []
    desc = re.sub(r'<[^>]+>', ' ', work.description or '')
    desc = re.sub(r'\s+', ' ', desc)[:1500]
    extra = ''
    if work.input_example:
        extra += f"\nПример входных данных: {work.input_example[:200]}"
    if work.output_example:
        extra += f"\nПример выходных данных: {work.output_example[:200]}"
    # NB: короткий «плоский» промпт — на длинных промптах с перечнем требований
    # qwen3.5:9b стабильно отвечает пустым массивом []
    prompt = (
        f"Составь {n} коротких вопросов для устной защиты практической работы "
        f"«{work.title}» (язык: {work.language}). "
        "Вопросы должны проверять понимание: что делает программа, ключевые конструкции "
        "языка, граничные случаи, типичные ошибки. Каждый вопрос — одно предложение на русском.\n"
        "Ответь ТОЛЬКО JSON-массивом объектов: "
        '[{"text": "вопрос", "accepted": "короткий верный ответ"}]\n\n'
        f"Задание: {desc}{extra}"
    )
    out = []
    for attempt in range(2):  # повтор при пустом/битом ответе
        result = _parse_json(_ollama_request(prompt, num_predict=1000))
        if isinstance(result, list):
            for item in result:
                if not isinstance(item, dict):
                    continue
                text = re.sub(r'\s+', ' ', str(item.get('text', ''))).strip()
                if not (10 <= len(text) <= 400):
                    continue
                accepted = '|'.join(
                    re.sub(r'\s+', ' ', str(a)).strip().lower()
                    for a in str(item.get('accepted', '') or '').split('|')
                    if str(a).strip()
                )[:490]
                out.append({'text': text, 'accepted': accepted})
            out = out[:n]
        if out:
            break
        ollama_logger.info('[ПУЛ] Пустой ответ модели, повтор %d/2...', attempt + 1)
    return out


_TESTS_JSON_LOCK = threading.Lock()
TESTS_JSON_PATH = os.path.join(os.path.dirname(__file__), 'test_data', 'auto_tests.json')


def save_work_tests(work_id: int, tests: list[dict]) -> None:
    """Атомарно записывает тест-кейсы работы в auto_tests.json."""
    with _TESTS_JSON_LOCK:
        data = {}
        if os.path.exists(TESTS_JSON_PATH):
            with open(TESTS_JSON_PATH, encoding='utf-8') as f:
                data = json.load(f)
        data[str(work_id)] = tests
        tmp = TESTS_JSON_PATH + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        os.replace(tmp, TESTS_JSON_PATH)


_CONSOLE_POSITIVE_RE = re.compile(
    r'input\(|\b(считывает|считайте|запрашивает|вводит|введите|выведите|вывести)\b|формат ввода')
_CONSOLE_NEGATIVE_RE = re.compile(
    r'\b(uart|gpio|avr|arduino|freertos|i2c|spi|adc|pwm|stm32|шим|таймер|прерывани'
    r'|микроконтроллер|прошивк|датчик|асутп|отчёт|docx|гост|tinkercad|wokwi|bootloader)\b')


def looks_like_console_task(work) -> bool:
    """Эвристика: похоже ли задание на консольную Python-задачу (stdin/stdout).
    Положительные маркеры ввода/вывода минус маркеры МК/отчётов/АСУТП."""
    if work.language != 'python':
        return False
    desc = (work.description or '').lower()
    if not _CONSOLE_POSITIVE_RE.search(desc):
        return False
    return not _CONSOLE_NEGATIVE_RE.search(desc)


def ai_generate_work_tests(work, n: int = 4) -> list[dict]:
    """Генерирует тест-кейсы авто-проверки: ИИ пишет эталонное решение и тесты,
    затем решение реально запускается на каждом входе — в тесты сохраняются
    только прошедшие проверку (эталон = фактический вывод эталонного решения).
    Возвращает список {'input': str, 'expected': str}."""
    if not looks_like_console_task(work) or not _check_ollama():
        return []
    desc = re.sub(r'<[^>]+>', ' ', work.description or '')
    desc = re.sub(r'\s+', ' ', desc)[:1500]
    extra = ''
    if work.input_example:
        extra += f"\nПример входных данных: {work.input_example[:200]}"
    if work.output_example:
        extra += f"\nПример выходных данных: {work.output_example[:200]}"
    # NB: короткий «плоский» промпт (см. ai_generate_work_questions)
    prompt = (
        f"Задание практической работы по Python: {desc}{extra}\n"
        "Напиши эталонное решение (читает ввод через input(), печатает ответ через print() "
        "строго в формате из задания) и тесты для автоматической проверки студенческих решений.\n"
        f"Ответь ТОЛЬКО JSON-объектом: {{\"solution\": \"код программы\", \"tests\": "
        f"[{{\"input\": \"строки ввода\\n\", \"expected\": \"точный вывод\\n\"}}]}}\n"
        f"Требования: не более {n} тестов — обычный случай, граничные случаи, "
        "некорректный ввод; код без пояснений."
    )
    parsed = None
    for attempt in range(2):
        result = _parse_json(_ollama_request(prompt, num_predict=1500))
        if isinstance(result, dict) and result.get('solution') and isinstance(result.get('tests'), list):
            parsed = result
            break
        ollama_logger.info('[ТЕСТЫ] Пустой/битый ответ, повтор %d/2...', attempt + 1)
    if not parsed:
        return []

    from works.code_runner import run_python_code

    def _clean_solution(code: str) -> str:
        code = str(code).strip()
        code = re.sub(r'^```(?:python|py)?\s*', '', code)
        code = re.sub(r'\s*```$', '', code)
        if '\\n' in code and '\n' not in code:
            code = code.replace('\\n', '\n')
        return code.strip()

    # Пробуем эталон на первом непустом входе из тестов (с пустым входом
    # корректные программы с input() падают с EOFError — это не ошибка эталона)
    solution = _clean_solution(parsed['solution'])
    first_input = next((str(t.get('input', '')) for t in parsed['tests']
                        if isinstance(t, dict) and str(t.get('input', '')).strip()), '')
    probe = run_python_code(solution, input_data=first_input)
    if probe.get('status') == 'error':
        # одна повторная генерация: возможно, модель выдала нерабочий эталон
        for retry in range(2):
            result = _parse_json(_ollama_request(prompt, num_predict=1500))
            if isinstance(result, dict) and result.get('solution'):
                parsed = result
                break
        solution = _clean_solution(parsed['solution'])
        probe = run_python_code(solution, input_data=first_input)
    if probe.get('status') == 'error':
        ollama_logger.info('[ТЕСТЫ] Эталонное решение не запускается — работа не консольная? id=%s', work.id)
        return []

    out = []
    for t in parsed['tests']:
        if not isinstance(t, dict):
            continue
        stdin = str(t.get('input', ''))
        if not stdin.strip():
            continue
        res = run_python_code(solution, input_data=stdin)
        if res.get('status') == 'error':
            continue
        expected = (res.get('output') or '').replace('\r\n', '\n').strip()
        if not expected:
            continue
        out.append({'input': stdin if stdin.endswith('\n') else stdin + '\n', 'expected': expected})
    ollama_logger.info('[ТЕСТЫ] Работа id=%s: валидных тестов %d/%d.', work.id, len(out), len(parsed['tests']))
    return out[:n]
