"""Сигналы: автозаполнение пула вопросов защиты для новых практических работ."""
import logging
import os
import threading

from django.db import transaction
from django.db.models.signals import post_save
from django.dispatch import receiver

logger = logging.getLogger('ollama')

# id работ, для которых генерация уже запущена (защита от дублей при массовом создании)
_filling = set()
_filling_lock = threading.Lock()


def fill_work_pool(work_id: int, force: bool = False) -> int:
    """Генерирует пул вопросов защиты для работы через ИИ.
    Возвращает число добавленных вопросов. Идемпотентно: не дублирует вопросы."""
    from .models import PracticalWork, WorkQuestion
    from .ai_checker import ai_generate_work_questions

    work = PracticalWork.objects.filter(id=work_id).first()
    if not work:
        return 0
    with _filling_lock:
        if work_id in _filling:
            return 0
        _filling.add(work_id)
    try:
        if not force and WorkQuestion.objects.filter(work=work, is_active=True).exists():
            return 0
        logger.info('[ПУЛ] Генерация вопросов защиты для работы id=%s «%s»...', work_id, work.title)
        questions = ai_generate_work_questions(work)
        created = 0
        for q in questions:
            _, new = WorkQuestion.objects.get_or_create(
                work=work, text=q['text'], defaults={'accepted': q['accepted']})
            created += new
        logger.info('[ПУЛ] Работа id=%s: добавлено вопросов: %d (получено от ИИ: %d).',
                    work_id, created, len(questions))
        return created
    except Exception as e:
        logger.warning('[ПУЛ] Ошибка генерации пула для работы id=%s: %s', work_id, e)
        return 0
    finally:
        with _filling_lock:
            _filling.discard(work_id)


def fill_work_tests(work_id: int, force: bool = False) -> int:
    """Генерирует тест-кейсы авто-проверки кода для консольной Python-работы.
    Идемпотентно: не перезаписывает существующие тесты без force.
    Возвращает число сохранённых тестов."""
    from .models import PracticalWork
    from .ai_checker import ai_generate_work_tests, load_work_tests, looks_like_console_task, save_work_tests

    work = PracticalWork.objects.filter(id=work_id).first()
    if not work or not looks_like_console_task(work):
        return 0
    with _filling_lock:
        if ('tests', work_id) in _filling:
            return 0
        _filling.add(('tests', work_id))
    try:
        if not force and load_work_tests(work_id):
            return 0
        logger.info('[ТЕСТЫ] Генерация тест-кейсов для работы id=%s «%s»...', work_id, work.title)
        tests = ai_generate_work_tests(work)
        if tests:
            save_work_tests(work_id, tests)
        logger.info('[ТЕСТЫ] Работа id=%s: сохранено тестов: %d.', work_id, len(tests))
        return len(tests)
    except Exception as e:
        logger.warning('[ТЕСТЫ] Ошибка генерации тестов для работы id=%s: %s', work_id, e)
        return 0
    finally:
        with _filling_lock:
            _filling.discard(('tests', work_id))


def auto_fill_work(work_id: int):
    """Фоновое автозаполнение новой работы: пул вопросов защиты + тест-кейсы."""
    fill_work_pool(work_id)
    fill_work_tests(work_id)


@receiver(post_save, sender='works.PracticalWork')
def practical_work_created(sender, instance, created, **kwargs):
    """При создании новой практической работы ИИ сам заполняет пул вопросов
    защиты и тест-кейсы авто-проверки (в фоне)."""
    if not created:
        return
    if os.environ.get('DISABLE_AUTO_POOL') == '1':
        return
    # Отдельное соединение должно видеть уже сохранённую работу.
    work_id = instance.pk
    transaction.on_commit(
        lambda: threading.Thread(target=auto_fill_work, args=(work_id,), daemon=True).start(),
        using=kwargs.get('using'),
    )
