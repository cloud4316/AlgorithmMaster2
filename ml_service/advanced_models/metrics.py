"""Агрегированные оценки качества, калибровки и неопределённости."""
from __future__ import annotations

import numpy as np
from sklearn.metrics import (accuracy_score, balanced_accuracy_score, brier_score_loss,
                             confusion_matrix, f1_score, log_loss, precision_score,
                             recall_score, roc_auc_score)

def reliability(y, probability, bins=10, *, min_support=10):
    """Фиксированные равные интервалы; малые ячейки не выводятся по отдельности."""
    if type(bins) is not int or bins < 2:
        raise ValueError("Нужно хотя бы два интервала калибровки.")
    y = np.asarray(y, dtype=int)
    p = np.asarray(probability, dtype=float)
    if not len(y) or len(y) != len(p) or set(y) - {0, 1}:
        raise ValueError("Некорректные данные калибровки.")
    if np.any(~np.isfinite(p)) or np.any(p < 0) or np.any(p > 1):
        raise ValueError("Вероятность вне диапазона [0, 1].")
    index = np.minimum((p * bins).astype(int), bins - 1)
    result = []
    error = 0.0
    suppressed = 0
    for b in range(bins):
        mask = index == b
        n = int(mask.sum())
        if not n:
            continue
        mean_p = float(p[mask].mean())
        fraction = float(y[mask].mean())
        error += n / len(y) * abs(mean_p - fraction)
        if n < min_support:
            suppressed += n
            continue
        result.append({"lower": b / bins, "upper": (b + 1) / bins,
                       "support": n, "mean_probability": mean_p, "observed_rate": fraction})
    return {"ece": float(error), "bins": result, "suppressed_rows": suppressed}

def evaluate(y, probability, decision):
    y = np.asarray(y, dtype=int)
    p = np.asarray(probability, dtype=float)
    labels = np.asarray(decision, dtype=int)
    if len(y) != len(labels) or len(y) != len(p) or set(y) != {0, 1} or set(labels) - {0, 1}:
        raise ValueError("Не согласованы метки, вероятности, решения.")
    calibration = reliability(y, p)
    return {
        "accuracy": float(accuracy_score(y, labels)),
        "balanced_accuracy": float(balanced_accuracy_score(y, labels)),
        "precision": float(precision_score(y, labels, zero_division=0)),
        "recall": float(recall_score(y, labels, zero_division=0)),
        "f1": float(f1_score(y, labels, zero_division=0)),
        "roc_auc": float(roc_auc_score(y, p)),
        "brier": float(brier_score_loss(y, p)),
        "log_loss": float(log_loss(y, p, labels=[0, 1])),
        "ece": calibration["ece"],
        "confusion_matrix": confusion_matrix(y, labels, labels=[0, 1]).tolist(),
        "support": len(y),
        "reliability": calibration,
    }

def group_bootstrap(y, probability, decision, groups, repeats, seed):
    """Доверительный интервал при перевыборе студентов целиком, не строк."""
    y = np.asarray(y, dtype=int)
    p = np.asarray(probability, dtype=float)
    decision = np.asarray(decision, dtype=int)
    groups = np.asarray(groups)
    if len(y) != len(groups) or len(y) != len(p) or len(y) != len(decision):
        raise ValueError("Размеры групп и predictions отличаются.")
    unique, inv = np.unique(groups, return_inverse=True)
    if len(unique) < 5 or repeats < 30:
        raise ValueError("Недостаточно групп/повторов.")
    by_group = [np.flatnonzero(inv == i) for i in range(len(unique))]
    rng = np.random.default_rng(seed)
    values = {k: [] for k in ("accuracy", "balanced_accuracy", "roc_auc", "brier")}
    skipped = 0
    for _ in range(repeats):
        sample = rng.integers(0, len(unique), size=len(unique))
        indices = np.concatenate([by_group[i] for i in sample])
        ys, ps, ds = y[indices], p[indices], decision[indices]
        if len(set(ys)) < 2:
            skipped += 1
            continue
        values["accuracy"].append(accuracy_score(ys, ds))
        values["balanced_accuracy"].append(balanced_accuracy_score(ys, ds))
        values["roc_auc"].append(roc_auc_score(ys, ps))
        values["brier"].append(brier_score_loss(ys, ps))
    if repeats - skipped < max(30, int(repeats * 0.8)):
        raise RuntimeError("Слишком много однотипных bootstrap-выборок.")
    intervals = {}
    for key, items in values.items():
        low, high = np.quantile(items, [0.025, 0.975])
        intervals[key] = {"low": float(low), "high": float(high)}
    return {"intervals": intervals, "repeats": repeats, "valid_repeats": repeats - skipped,
            "note": "conditional grouped percentile bootstrap of fixed out-of-fold predictions"}

