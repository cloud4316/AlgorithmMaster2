"""Проверка фиксированных разбиений без вывода индексов или псевдонимов."""
from __future__ import annotations

from collections import Counter
import numpy as np

from .schema import ARTIFACT_ROOT, Dataset, read_json


def _indices(name, values, n):
    if not isinstance(values, list) or not values:
        raise ValueError("Отсутствует непустое разбиение: " + name)
    if any(type(x) is not int or not 0 <= x < n for x in values):
        raise ValueError("Некорректные индексы: " + name)
    if len(set(values)) != len(values):
        raise ValueError("Повтор индекса: " + name)
    return np.asarray(values, dtype=int)


def _summary(dataset, a, b):
    groups_a = set(dataset.groups[a])
    groups_b = set(dataset.groups[b])
    return {
        "train_rows": len(a), "test_rows": len(b),
        "train_students": len(groups_a), "test_students": len(groups_b),
        "index_overlap": len(set(a) & set(b)),
        "group_overlap": len(groups_a & groups_b),
        "train_has_both_classes": len(set(dataset.labels[a])) == 2,
        "test_has_both_classes": len(set(dataset.labels[b])) == 2,
    }


def _checks(summary, name, violations):
    if summary["group_overlap"] or summary["index_overlap"]:
        violations.append(name + ": пересечение строк или студентов.")
    if not summary["train_has_both_classes"] or not summary["test_has_both_classes"]:
        violations.append(name + ": не представлены оба класса.")


def audit_split(dataset: Dataset, path):
    record = read_json(path, ARTIFACT_ROOT)
    if record.get("dataset_sha256") != dataset.digest:
        raise ValueError("SHA-256 разбиения не соответствует текущему CSV.")
    if type(record.get("row_index_base")) is not int or record["row_index_base"] != 0:
        raise ValueError("Поддерживаются только нулевые индексы.")
    n = dataset.rows
    train = _indices("outer_train", record.get("outer_train"), n)
    test = _indices("outer_test", record.get("outer_test"), n)
    outer = _summary(dataset, train, test)
    violations = []
    _checks(outer, "outer", violations)
    if set(train) | set(test) != set(range(n)):
        violations.append("outer: не все наблюдения вошли в разбиение.")
    folds = record.get("inner_folds")
    if not isinstance(folds, list) or len(folds) != 4:
        raise ValueError("Требуются четыре фиксированных внутренних разбиения.")
    validation_counts = Counter()
    inner = []
    for index, fold in enumerate(folds, 1):
        if not isinstance(fold, dict):
            raise ValueError("Некорректный внутренний fold.")
        tr = _indices("inner train", fold.get("train"), n)
        va = _indices("inner validation", fold.get("validation"), n)
        summary = _summary(dataset, tr, va)
        _checks(summary, "inner " + str(index), violations)
        if set(tr) | set(va) != set(train):
            violations.append("inner " + str(index) + ": выходит за outer train либо неполное покрытие.")
        validation_counts.update(va)
        inner.append({"fold": index, **summary})
    if set(validation_counts) != set(train) or any(v != 1 for v in validation_counts.values()):
        violations.append("Каждая строка outer train должна встретиться в validation один раз.")
    cutoff = record.get("prospective_cutoff_day")
    if type(cutoff) is not int or cutoff < 0:
        raise ValueError("Некорректный временной cutoff.")
    prospective = None
    future_train = record.get("prospective_train")
    future_test = record.get("prospective_test")
    # Пустой prospective holdout допустим как отсутствие оценки, но не как
    # успешно пройденный тест модели на будущем периоде.
    if future_train == [] or future_test == []:
        if future_train != []:
            a = _indices("prospective train", future_train, n)
            if set(a) != set(train[dataset.days[train] < cutoff]):
                violations.append("prospective: train не соответствует cutoff.")
        if future_test != []:
            b = _indices("prospective test", future_test, n)
            if set(b) != set(test[dataset.days[test] >= cutoff]):
                violations.append("prospective: test не соответствует cutoff.")
        if future_train == [] and np.any(dataset.days[train] < cutoff):
            violations.append("prospective: пропущены допустимые train наблюдения.")
        if future_test == [] and np.any(dataset.days[test] >= cutoff):
            violations.append("prospective: пропущены допустимые test наблюдения.")
    else:
        a = _indices("prospective train", future_train, n)
        b = _indices("prospective test", future_test, n)
        prospective = _summary(dataset, a, b)
        _checks(prospective, "prospective", violations)
        if set(a) != set(train[dataset.days[train] < cutoff]) or set(b) != set(test[dataset.days[test] >= cutoff]):
            violations.append("prospective: разбиение не согласовано с outer и cutoff.")
        prospective["time_order_ok"] = bool(max(dataset.days[a]) < min(dataset.days[b]))
        if not prospective["time_order_ok"]:
            violations.append("prospective: нарушение временной границы.")
    return {
        "digest_match": True, "outer": outer, "inner_folds": inner,
        "prospective": prospective, "prospective_arises": prospective is not None,
        "violations": violations, "passed": not violations,
        "limit": "Проверка разбиения не подтверждает независимость повторно использованного holdout.",
    }
