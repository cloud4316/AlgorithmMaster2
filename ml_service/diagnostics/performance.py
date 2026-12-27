"""Агрегированная оценка модели. Предсказания по студентам никогда не покидают память."""
from __future__ import annotations

from collections import defaultdict

import numpy as np
from sklearn.metrics import (accuracy_score, balanced_accuracy_score, brier_score_loss,
                             confusion_matrix, f1_score, precision_score, recall_score,
                             roc_auc_score)

from .schema import Dataset, valid_for_analysis
from .drift import MIN_GROUPS, MIN_ROWS


def _probabilities(model, x):
    if list(model.classes_) != [0, 1]:
        raise ValueError("Ожидается бинарная модель с классами 0 и 1.")
    result = np.asarray(model.predict_proba(x))
    if (result.shape != (len(x), 2) or not np.isfinite(result).all()
        or np.any(result < 0) or np.any(result > 1)
        or not np.allclose(result.sum(axis=1), 1.0)):
        raise ValueError("Модель вернула некорректные вероятности.")
    return result[:, 1]


def _support(y, groups):
    return min(len(set(groups[y == 0])), len(set(groups[y == 1])))


def _supported(y, groups):
    # Требуем поддержку обоих классов разными студентами;
    # большая активность одного человека не заменяет разнообразие групп.
    return len(y) >= MIN_ROWS and len(set(groups)) >= MIN_GROUPS and _support(y, groups) >= MIN_GROUPS


def _calibration(y, p):
    # Equal-width bins. Обе границы [0,1] включены (1 попадает в последний bin).
    indices = np.minimum((p * 10).astype(int), 9)
    total = len(p)
    ece = 0.0
    for i in range(10):
        mask = indices == i
        if np.any(mask):
            ece += float(np.sum(mask)) / total * abs(float(np.mean(y[mask])) - float(np.mean(p[mask])))
    return float(ece)


def _metrics(y, p, groups):
    prediction = (p >= 0.5).astype(int)
    by_group = defaultdict(list)
    for group, true, predicted in zip(groups, y, prediction):
        by_group[group].append(int(true == predicted))
    # Одинаковый вес групп, дополнительно к традиционной accuracy по строкам.
    group_accuracy = float(np.mean([np.mean(values) for values in by_group.values()]))
    matrix = confusion_matrix(y, prediction, labels=[0, 1])
    return {
        "rows": len(y), "students": len(set(groups)),
        "accuracy": float(accuracy_score(y, prediction)),
        "group_equal_weight_accuracy": group_accuracy,
        "balanced_accuracy": float(balanced_accuracy_score(y, prediction)),
        "precision": float(precision_score(y, prediction, zero_division=0)),
        "recall": float(recall_score(y, prediction, zero_division=0)),
        "f1": float(f1_score(y, prediction, zero_division=0)),
        "roc_auc": float(roc_auc_score(y, p)),
        "brier": float(brier_score_loss(y, p)),
        "ece_10": _calibration(y, p),
        "confusion_matrix": matrix.astype(int).tolist(),
    }


def _rows(dataset, indices):
    idx = np.asarray(indices)
    if (idx.ndim != 1 or len(idx) == 0 or idx.dtype.kind not in "iu"
        or np.min(idx) < 0 or np.max(idx) >= dataset.rows or len(set(idx.tolist())) != len(idx)):
        raise ValueError("Некорректная тестовая выборка.")
    return idx


def performance_report(dataset: Dataset, indices, model):
    """Одна заранее выбранная disjoint partition; исключаем раскрытие через дополнение."""
    if not valid_for_analysis(dataset):
        raise ValueError("Оценка модели запрещена: входные признаки некорректны.")
    idx = _rows(dataset, indices)
    y = dataset.labels[idx]
    groups = dataset.groups[idx]
    if not _supported(y, groups):
        return {"suppressed": True, "reason": "Недостаточная поддержка обоих классов группами.",
                "task_metrics": "Недоступны: экспорт CSV не содержит идентификатор задания."}
    p = _probabilities(model, dataset.x[idx])
    # Сегменты фиксированы до анализа метрик; произвольные фильтры по людям не поддерживаются.
    history = dataset.feature("prior_submissions")[idx]
    slices = [(0, "no_history", history == 0),
              (1, "1_to_3_submissions", (history >= 1) & (history <= 3)),
              (2, "4_or_more_submissions", history >= 4)]
    if not all(_supported(y[mask], groups[mask]) for _, _, mask in slices):
        cohorts = {"suppressed": True,
                   "reason": "Хотя бы один сегмент мал; подавлена вся разбивка, чтобы не раскрыть его через дополнение."}
    else:
        metrics = [{"cohort": label, **_metrics(y[mask], p[mask], groups[mask])}
                   for _, label, mask in slices]
        cohorts = {"suppressed": False, "items": metrics}
    return {
        "suppressed": False, "overall": _metrics(y, p, groups),
        "cohorts": cohorts, "threshold": 0.5,
        "task_metrics": "Недоступны: экспорт CSV не содержит идентификатор задания.",
        "privacy_policy": {"minimum_students_per_class": MIN_GROUPS,
                           "minimum_rows": MIN_ROWS,
                           "no_student_or_task_identifiers": True},
        "limitations": [
            "Вероятность не является оценкой студента; автоматические решения запрещены.",
            "Сегменты по истории не являются демографическими группами и не доказывают справедливость.",
            "ECE зависит от выбора bins; сравнение метрик на известном holdout — ретроспективный аудит.",
        ],
    }
