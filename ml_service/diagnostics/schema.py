"""Проверка входного CSV и семантики признаков; идентификаторы никогда не экспортируются."""
from __future__ import annotations

from dataclasses import dataclass
import csv
import json
import math
import re
from pathlib import Path
from collections import Counter

import numpy as np

from ..build_dataset import CSV_FIELDS, FEATURE_NAMES, PROJECT_ROOT, sha256_file
from ..train_model import MAX_ROWS, MAX_BYTES

LOCAL_ROOT = PROJECT_ROOT / "ml_service" / "local_data"
ARTIFACT_ROOT = PROJECT_ROOT / "ml_service" / "artifacts"
MAX_JSON = 10 * 1024 * 1024

# -1 обозначает отсутствие истории, а не физически отрицательную оценку.
SENTINEL_FEATURES = {
    "hours_since_last_submission", "prior_auto_mean_score", "prior_auto_last_score",
    "prior_same_work_mean_score", "prior_quiz_mean_score", "prior_quiz_pass_rate",
}
SCORE_FEATURES = {
    "prior_auto_mean_score", "prior_auto_last_score", "prior_same_work_mean_score",
    "prior_quiz_mean_score",
}
COUNT_FEATURES = set(FEATURE_NAMES) - SENTINEL_FEATURES
COL = {name: index for index, name in enumerate(FEATURE_NAMES)}


def restricted_path(path, root, *, must_exist=True):
    """Проверка реального пути, включая symlink. Не читает каталог выше рабочей копии."""
    candidate = Path(path).resolve(strict=must_exist)
    resolved_root = Path(root).resolve()
    if not resolved_root.is_relative_to(PROJECT_ROOT) or not candidate.is_relative_to(resolved_root):
        raise ValueError("Разрешены только файлы локального каталога ML.")
    return candidate


def read_json(path, root):
    path = restricted_path(path, root)
    if not path.is_file() or path.suffix.lower() != ".json" or path.stat().st_size > MAX_JSON:
        raise ValueError("Ожидается ограниченный локальный JSON.")
    try:
        record = json.loads(path.read_text(encoding="utf-8"),
                            object_pairs_hook=_unique_dict)
    except (OSError, UnicodeError, json.JSONDecodeError):
        raise ValueError("Некорректный JSON.") from None
    if not isinstance(record, dict):
        raise ValueError("Ожидается JSON object.")
    return record


def _unique_dict(values):
    result = {}
    for key, value in values:
        if key in result:
            raise ValueError("Повторяющийся ключ JSON.")
        result[key] = value
    return result


@dataclass(frozen=True)
class Dataset:
    """Массивы остаются только в оперативной памяти локального процесса."""
    x: np.ndarray
    labels: np.ndarray
    days: np.ndarray
    groups: np.ndarray
    digest: str
    source_kind: str

    def feature(self, name):
        return self.x[:, COL[name]]

    @property
    def rows(self):
        return len(self.labels)

    @property
    def student_count(self):
        return len(set(self.groups))


def _provenance(path, digest):
    sidecar = path.with_name(path.stem + "_metadata.json")
    if not sidecar.exists():
        return "local_csv_unverified"
    try:
        # Не следуем за метаданными, если ссылка ведёт за пределы private root.
        sidecar = restricted_path(sidecar, LOCAL_ROOT)
        if sidecar.stat().st_size > 100_000:
            return "local_csv_unverified"
        doc = read_json(sidecar, LOCAL_ROOT)
    except (OSError, ValueError):
        return "local_csv_unverified"
    if doc.get("dataset_sha256") != digest:
        return "local_csv_unverified"
    declared = doc.get("source_kind")
    if declared in ("synthetic_demo", "local_snapshot_unverified"):
        return declared
    if declared == "local_snapshot_real":
        source = doc.get("source_sha256")
        if (isinstance(source, str) and re.fullmatch(r"[a-f0-9]{64}", source)
            and doc.get("source_kind_basis") == "operator_selected_hash_verified"
            and doc.get("operator_verified_snapshot_sha256") == source):
            return declared
        return "local_snapshot_unverified"
    return "local_csv_unverified"


def _read_rows(path):
    """Строгий CSV: одинаковая схема v1; metadata не читается внешним парсером."""
    if path.suffix.lower() != ".csv" or not path.is_file() or path.stat().st_size > MAX_BYTES:
        raise ValueError("Ожидается локальный CSV не более 20 МБ.")
    rows = []
    try:
        with path.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.reader(stream, strict=True)
            if tuple(next(reader, ())) != CSV_FIELDS:
                raise ValueError("Столбцы CSV не совпадают со схемой.")
            for row in reader:
                if len(rows) >= MAX_ROWS:
                    raise ValueError("Превышено допустимое число строк CSV.")
                if len(row) != len(CSV_FIELDS):
                    raise ValueError("Неполная или избыточная строка CSV.")
                key, day = row[:2]
                label = row[-1]
                if not re.fullmatch(r"[a-f0-9]{64}", key) or not re.fullmatch(r"\d{1,5}", day) or label not in ("0", "1"):
                    raise ValueError("Некорректный HMAC, день или label.")
                try:
                    values = list(map(float, row[2:-1]))
                except ValueError:
                    raise ValueError("Некорректное числовое значение признака.") from None
                if any(not math.isfinite(value) or not -1 <= value <= 1e8 for value in values):
                    raise ValueError("Нечисловые или неограниченные значения запрещены.")
                rows.append((key, int(day), values, int(label)))
    except (csv.Error, UnicodeError):
        raise ValueError("Некорректный формат CSV.") from None
    if not rows:
        raise ValueError("CSV не содержит наблюдений.")
    return rows


def load_csv(path):
    path = restricted_path(path, LOCAL_ROOT)
    if not path.is_file() or path.stat().st_size > MAX_BYTES:
        raise ValueError("Ожидается ограниченный локальный CSV.")
    before = sha256_file(path)
    rows = _read_rows(path)
    source = _provenance(path, before)
    if before != sha256_file(path):
        raise ValueError("Dataset изменился во время чтения.")
    x = np.asarray([r[2] for r in rows], dtype=float)
    labels = np.asarray([r[3] for r in rows], dtype=int)
    days = np.asarray([r[1] for r in rows], dtype=int)
    groups = np.asarray([r[0] for r in rows], dtype=str)
    for values in (x, labels, days, groups):
        values.flags.writeable = False
    return Dataset(x, labels, days, groups, before, source)


def _stat(values):
    if not len(values):
        return {"minimum": None, "maximum": None, "median": None,
                "q1": None, "q3": None, "constant": None}
    q1, median, q3 = np.quantile(values, [0.25, 0.5, 0.75])
    return {"minimum": float(np.min(values)), "maximum": float(np.max(values)),
            "median": float(median), "q1": float(q1), "q3": float(q3),
            "constant": bool(np.min(values) == np.max(values))}


def _range_invalid(name, data):
    if name in COUNT_FEATURES:
        return (data < 0) | (data != np.floor(data))
    lower = (-1 == data) | (data >= 0)
    upper = np.ones(len(data), dtype=bool)
    if name in SCORE_FEATURES:
        upper = data <= 100
    elif name == "prior_quiz_pass_rate":
        upper = data <= 1
    elif name == "hours_since_last_submission":
        upper = data <= 24 * 365
    return ~(lower & upper)


def _violations(dataset):
    get = dataset.feature
    checks = Counter()
    for lower, upper in (
        ("prior_same_work_submissions", "prior_submissions"),
        ("prior_distinct_works", "prior_submissions"),
        ("submissions_1d", "submissions_7d"),
        ("submissions_7d", "submissions_30d"),
        ("submissions_30d", "prior_submissions"),
        ("prior_auto_checks", "prior_submissions"),
        ("prior_same_work_checks", "prior_auto_checks"),
        ("prior_same_work_checks", "prior_same_work_submissions"),
        ("quiz_attempts_7d", "prior_quiz_attempts"),
        ("pageviews_1d", "pageviews_7d"),
        ("pageviews_7d", "pageviews_30d"),
        ("session_starts_7d", "session_starts_30d"),
    ):
        checks[lower + "_exceeds_" + upper] = int(np.sum(get(lower) > get(upper)))
    for feature, history in (
        ("hours_since_last_submission", "prior_submissions"),
        ("prior_auto_mean_score", "prior_auto_checks"),
        ("prior_auto_last_score", "prior_auto_checks"),
        ("prior_same_work_mean_score", "prior_same_work_checks"),
        ("prior_quiz_mean_score", "prior_quiz_attempts"),
        ("prior_quiz_pass_rate", "prior_quiz_attempts"),
    ):
        checks[feature + "_history_mismatch"] = int(np.sum((get(feature) == -1) != (get(history) == 0)))
    # Предыдущие задания могли быть отправлены раньше выбранного окна. Проверка
    # монотонности по дням — предупреждение, но не доказательство утечки.
    bad = 0
    history = get("prior_submissions")
    rows_by_group = {}
    for i, group in enumerate(dataset.groups):
        rows_by_group.setdefault(group, {}).setdefault(int(dataset.days[i]), []).append(i)
    for daily in rows_by_group.values():
        previous_max = -1
        for day in sorted(daily):
            values = history[daily[day]]
            bad += int(np.sum(values < previous_max))
            previous_max = max(previous_max, float(max(values)))
    checks["prior_submissions_decrease_across_days"] = bad
    return {name: value for name, value in checks.items() if value}


def valid_for_analysis(dataset):
    """Блокирует вторичный анализ при ошибках диапазонов/предыстории."""
    for name in FEATURE_NAMES:
        data = dataset.feature(name)
        if not np.isfinite(data).all() or np.any(_range_invalid(name, data)):
            return False
    return not _violations(dataset)


def quality_report(dataset):
    """Только агрегаты; exact-dupes — кандидаты на повтор, не автоматическое удаление."""
    count = dataset.rows
    features = []
    for name in FEATURE_NAMES:
        data = dataset.feature(name)
        finite = np.isfinite(data)
        sentinel = (data == -1) if name in SENTINEL_FEATURES else np.zeros(count, dtype=bool)
        invalid = finite & _range_invalid(name, data)
        present = data[finite & ~sentinel & ~invalid]
        features.append({
            "name": name, "available": int(len(present)), "missing_history": int(sentinel.sum()),
            "non_finite": int((~finite).sum()), "invalid_range": int(invalid.sum()),
            "coverage": float(len(present) / count), **_stat(present),
        })
    # Идентичность полного ряда в псевдонимизированной выборке не доказывает
    # дубликат отправки: день округлён, исходный идентификатор события отсутствует.
    repeated_rows = len(dataset.labels) - len({
        (group, int(day), tuple(row), int(label))
        for group, day, row, label in zip(dataset.groups, dataset.days, dataset.x, dataset.labels)
    })
    feature_repeats = len(dataset.x) - len({tuple(row) for row in dataset.x})
    groups = Counter(dataset.groups)
    return {
        "rows": count, "students": dataset.student_count,
        "distinct_days": len(set(dataset.days)),
        "class_balance": {"negative": int(np.sum(dataset.labels == 0)),
                          "positive": int(np.sum(dataset.labels == 1))},
        "source_kind": dataset.source_kind,
        "provenance": "Метаданные оператора не являются независимой аттестацией происхождения.",
        "feature_counts": features,
        "range_error_cells": sum(v["invalid_range"] + v["non_finite"] for v in features),
        "semantic_warnings": _violations(dataset),
        "candidate_duplicate_rows": repeated_rows,
        "identical_feature_rows": feature_repeats,
        "group_coverage": {
            "one_observation": sum(n == 1 for n in groups.values()),
            "2_to_4_observations": sum(2 <= n <= 4 for n in groups.values()),
            "5_or_more_observations": sum(n >= 5 for n in groups.values()),
        },
        "method_limit": "Отсутствие нарушений в CSV не доказывает корректное время происхождения признаков.",
    }
