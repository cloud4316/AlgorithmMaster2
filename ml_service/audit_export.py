"""Локальная сверка выгрузки. Протокол содержит только сводные показатели.

Дополнительный модуль подготовлен с помощью Codex. Работает без сети.
"""
import argparse
import hashlib
import io
import json
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path

import pandas as pd
from sklearn.model_selection import GroupKFold

from .snapshot import extract
from .train_model import ROOT, COLS, read

LEVELS = {'easy': 0, 'medium': 1, 'hard': 2}
ACCEPTED = ('correct', 'incorrect', 'partially_correct')


def checksum(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def summary(frame):
    return {
        'rows': len(frame),
        'students': int(frame.group_id.nunique()),
        'correct': int(frame.target_correct.sum()),
        'other': int((frame.target_correct == 0).sum()),
        'levels': {
            label: int((frame.difficulty == key).sum())
            for label, key in LEVELS.items()
        },
    }


def check_folds(frame):
    """Проверить возможность обучения тем же способом, что в train_model."""
    sizes = []
    observed = set()
    for train, test in GroupKFold(5).split(frame, groups=frame.group_id):
        left = frame.iloc[train]
        right = frame.iloc[test]
        ids = set(right.group_id)
        if observed.intersection(ids) or set(left.group_id).intersection(ids):
            raise ValueError('Один студент попал в разные проверочные блоки.')
        observed.update(ids)
        if left.target_correct.nunique() != 2 or right.target_correct.nunique() != 2:
            raise ValueError('Для ROC-AUC в каждом блоке нужны оба класса ответов.')
        sizes.append(len(right))
    if sum(sizes) != len(frame) or len(observed) != frame.group_id.nunique():
        raise ValueError('При разбиении потеряны строки или группы.')
    return sizes


def check_csv(content, expected):
    frame = read(io.BytesIO(content))
    result = summary(frame)
    if result != expected:
        raise ValueError('Число строк, студентов, исходов или уровней не совпадает с источником.')
    result['fold_rows'] = check_folds(frame)
    result['csv_sha256'] = hashlib.sha256(content).hexdigest()
    return result


def sqlite_counts(db):
    """Сводка непосредственно из SQL без извлечения идентификаторов в протокол."""
    tables = dict(db.execute("SELECT name,type FROM sqlite_master WHERE name IN ('works_solution','works_practicalwork')"))
    if any(tables.get(name) != 'table' for name in ('works_solution','works_practicalwork')):
        raise ValueError('В копии нет таблиц решений и практических работ AlgorithmMaster.')
    if db.execute('PRAGMA quick_check(1)').fetchone() != ('ok',):
        raise ValueError('Проверка целостности SQLite не пройдена.')
    total = db.execute('SELECT COUNT(*) FROM works_solution').fetchone()[0]
    grouped = db.execute("""
        SELECT COUNT(*), COUNT(DISTINCT s.student_id),
               COUNT(DISTINCT s.work_id), COUNT(s.student_id),
               COUNT(CASE WHEN s.status='correct' THEN 1 END),
               COUNT(CASE WHEN w.difficulty='easy' THEN 1 END),
               COUNT(CASE WHEN w.difficulty='medium' THEN 1 END),
               COUNT(CASE WHEN w.difficulty='hard' THEN 1 END)
        FROM works_solution AS s
        JOIN works_practicalwork AS w ON w.id = s.work_id
        WHERE w.language='python' AND s.status IN (?,?,?)
    """, ACCEPTED).fetchone()
    n, students, works, known, correct, easy, medium, hard = grouped
    if n != known or n != easy + medium + hard:
        raise ValueError('У части решений нет студента или неизвестна сложность задания.')
    if not 50 <= n <= 10000:
        raise ValueError(f'В базе всего решений: {total}. Для обучения подходит {n}. Требуется 50–10 000.')
    return dict(rows=n, students=students, correct=correct, other=n-correct,
                levels=dict(easy=easy, medium=medium, hard=hard)), works, total


def ensure_closed_copy(source):
    for suffix in ('-wal','-shm','-journal'):
        if Path(str(source) + suffix).exists():
            raise ValueError('Нужна отдельная согласованная резервная копия без служебных файлов SQLite.')


def audit_database(source):
    """Отклонить меняющийся снимок и сопоставить SQL с преобразованными данными."""
    source = Path(source).resolve(strict=True)
    ensure_closed_copy(source)
    before = checksum(source)
    with closing(sqlite3.connect(source.as_uri()+'?mode=ro', uri=True)) as db:
        db.execute('PRAGMA query_only=ON')
        db.execute('PRAGMA trusted_schema=OFF')
        db.execute('BEGIN')
        counts, works, total = sqlite_counts(db)
        content = extract(source).encode('utf-8')
        result = check_csv(content, counts)
    ensure_closed_copy(source)
    if checksum(source) != before:
        raise ValueError('Файл изменился в ходе проверки. Повторите на другой копии.')
    result.update(source='sqlite', works=works, all_solutions=total,
                  excluded=total-counts['rows'], unchanged=True)
    return content, result


def audit_history(source, prepared):
    """Повторить преобразование исторического CSV и сравнить все признаки."""
    raw = pd.read_csv(source, sep=';', encoding='utf-8-sig', nrows=10001)
    required = (set(COLS) - {'group_id'}) | {'student_hash','work_id','submitted_date','language'}
    if not required.issubset(raw.columns) or len(raw) > 10000:
        raise ValueError('Историческая таблица не соответствует ожидаемой схеме.')
    if raw[['student_hash','work_id','submitted_date']].isna().any().any():
        raise ValueError('В исходной таблице пропущены обязательные поля.')
    if not raw.language.eq('python').all():
        raise ValueError('В историческом наборе найдены другие языки.')
    dates = pd.to_datetime(raw.submitted_date, format='%Y-%m-%d', errors='raise')
    raw['group_id'] = pd.factorize(raw.student_hash)[0] + 1
    raw['difficulty'] = raw.difficulty.map(LEVELS)
    expected = raw[COLS].sample(frac=1, random_state=42).reset_index(drop=True)
    content = Path(prepared).read_bytes()
    actual = read(io.BytesIO(content))
    result = check_csv(content, summary(expected))
    if not expected.equals(actual):
        raise ValueError('Есть расхождения в значениях признаков или порядке строк.')
    result.update(source='historical_csv', works=int(raw.work_id.nunique()),
                  start=str(dates.min().date()), end=str(dates.max().date()),
                  source_sha256=checksum(Path(source)), columns=len(COLS))
    return result


def report(info):
    historic = info['source'] == 'historical_csv'
    lines = ['AlgorithmMaster2. Протокол сверки данных', '']
    if historic:
        lines.extend(['Источник — исторический CSV из репозитория.',
                      'Сверка с действующей базой колледжа не выполнялась.',
                      f"Период с {info['start']} по {info['end']}.",
                      f"Совпали все значения в {info['columns']} столбцах подготовленной таблицы.",
                      'SHA-256 исходного CSV: '+info['source_sha256']])
    else:
        lines.extend(['Источник — предоставленная локальная копия SQLite.',
                      'Целостность проверена. Содержимое исходного файла не изменилось.',
                      f"Всего решений в базе: {info['all_solutions']}. Исключено: {info['excluded']}.",
                      'Сверены результаты SQL и CSV по числу строк, студентов, исходов и уровням сложности.'])
    lines.extend(['', f"Проверенных решений Python: {info['rows']}",
                  f"Студентов: {info['students']}. Заданий: {info['works']}.",
                  f"Верных решений: {info['correct']}. Остальных: {info['other']}.",
                  f"Доля верных: {100*info['correct']/info['rows']:.2f} %".replace('.',','),
                  'Количество решений по сложности (низкая, средняя, высокая): '+
                  ', '.join(str(info['levels'][level]) for level in LEVELS),
                  'Размеры пяти проверочных блоков: '+', '.join(map(str,info['fold_rows'])),
                  'Студенты между блоками не пересекаются. В каждом блоке есть оба класса.',
                  'SHA-256 подготовленного CSV: '+info['csv_sha256'],
                  '', 'Протокол описывает данные. Качество модели оценивается отдельно.'])
    return '\n'.join(lines)+'\n'


def save(result, content=None):
    """Отдельная директория для каждого запуска. Не заменяем прежние эксперименты."""
    folder = Path(tempfile.mkdtemp(prefix='audit-',dir=ROOT))
    if content is not None:
        path = folder / 'data.csv'
        path.write_bytes(content)
        if checksum(path) != result['csv_sha256']:
            raise OSError('Записанный файл не прошёл контрольную проверку.')
    (folder/'summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
    (folder/'protocol.txt').write_text(report(result),encoding='utf8')
    return folder


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--database',type=Path,help='Согласованная копия SQLite')
    mode.add_argument('--history',action='store_true',help='Проверить исторический CSV после prepare.py')
    args = parser.parse_args()
    try:
        if args.history:
            result = audit_history(ROOT.parent/'data/solution_outcomes.csv', ROOT/'data.csv')
            folder = save(result)
        else:
            data, result = audit_database(args.database)
            folder = save(result,data)
    except (OSError, sqlite3.Error, ValueError, KeyError, TypeError) as error:
        parser.error(str(error))
    print(report(result))
    print('Папка результатов:',folder)


if __name__ == '__main__':
    main()
