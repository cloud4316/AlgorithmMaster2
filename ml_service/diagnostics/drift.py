"""Сдвиги распределений: сравнение агрегатов без связывания HMAC между выгрузками."""
from __future__ import annotations

import numpy as np
from ..build_dataset import FEATURE_NAMES
from .schema import SENTINEL_FEATURES, valid_for_analysis

MIN_GROUPS = 10
MIN_ROWS = 30
MAX_BINS = 10
PSI_EPSILON = 0.5


def _present(dataset, feature):
    vals = dataset.feature(feature)
    valid = np.isfinite(vals)
    if feature in SENTINEL_FEATURES:
        valid &= vals != -1
    return vals[valid], len(set(dataset.groups[valid])), int((~valid).sum())


def _reference_bins(values):
    # Reference quantiles only: кандидат не определяет границы сравнения.
    cuts = np.unique(np.quantile(values, np.linspace(0, 1, MAX_BINS + 1)))
    # Для константы отдельные интервалы "ниже/равно-или-выше" и
    # "выше", иначе изменения константы могли бы скрыться в одном интервале.
    if len(cuts) == 1:
        v = float(cuts[0])
        return np.asarray([v, np.nextafter(v, np.inf)])
    return cuts


def _distribution(values, cuts, missing):
    # Отсутствие истории — собственная категория, не число -1.
    bins = np.searchsorted(cuts, values, side="right")
    counts = np.bincount(bins, minlength=len(cuts) + 1)
    return np.concatenate([counts, [missing]]).astype(float)


def _distance(a, b):
    # Additive smoothing для PSI, без бесконечности из-за пустой ячейки.
    p = (a + PSI_EPSILON) / (a.sum() + PSI_EPSILON * len(a))
    q = (b + PSI_EPSILON) / (b.sum() + PSI_EPSILON * len(b))
    psi = float(np.sum((p - q) * np.log(p / q)))
    # Jensen-Shannon divergence (base 2; 0..1). Учитывает и missing-категорию.
    p0, q0 = a / a.sum(), b / b.sum()
    mid = (p0 + q0) / 2
    positive_p = p0 > 0
    positive_q = q0 > 0
    js = 0.5 * (np.sum(p0[positive_p] * np.log2(p0[positive_p] / mid[positive_p]))
              + np.sum(q0[positive_q] * np.log2(q0[positive_q] / mid[positive_q])))
    return max(0.0, psi), max(0.0, min(1.0, float(js)))


def _ks(a, b):
    # Описательная KS-дистанция, не p-value: строки внутри группы зависимы.
    a = np.sort(a)
    b = np.sort(b)
    values = np.unique(np.concatenate([a, b]))
    cdf_a = np.searchsorted(a, values, side="right") / len(a)
    cdf_b = np.searchsorted(b, values, side="right") / len(b)
    return float(np.max(np.abs(cdf_a - cdf_b)))


def _severity(psi):
    # Практическая эвристика, не критерий статистической значимости.
    if psi >= 0.25:
        return "consider_review"
    if psi >= 0.10:
        return "monitor"
    return "small"


def drift_report(reference, candidate):
    """Сравниваем только признаки одинаковой схемы, не конкретных студентов."""
    if not valid_for_analysis(reference) or not valid_for_analysis(candidate):
        raise ValueError("Сравнение сдвига запрещено: нарушена семантика входных признаков.")
    features = []
    for name in FEATURE_NAMES:
        a, groups_a, missing_a = _present(reference, name)
        b, groups_b, missing_b = _present(candidate, name)
        if min(len(a), len(b)) < MIN_ROWS or min(groups_a, groups_b) < MIN_GROUPS:
            features.append({"name": name, "suppressed": True,
                             "reason": "Недостаточно наблюдений или студентов."})
            continue
        cuts = _reference_bins(a)
        dist_a = _distribution(a, cuts, missing_a)
        dist_b = _distribution(b, cuts, missing_b)
        psi, js = _distance(dist_a, dist_b)
        features.append({
            "name": name, "suppressed": False,
            "psi": psi, "js_divergence": js, "ks_distance": _ks(a, b),
            "missing_rate_reference": missing_a / reference.rows,
            "missing_rate_candidate": missing_b / candidate.rows,
            "missing_rate_delta": missing_b / candidate.rows - missing_a / reference.rows,
            "signal": _severity(psi), "bin_count": len(dist_a),
        })
    eligible = [feature for feature in features if not feature["suppressed"]]
    return {
        "reference_rows": reference.rows, "candidate_rows": candidate.rows,
        "reference_students": reference.student_count, "candidate_students": candidate.student_count,
        "reference_source": reference.source_kind, "candidate_source": candidate.source_kind,
        "same_dataset": reference.digest == candidate.digest,
        "features": features, "evaluated_features": len(eligible),
        "review_signals": sum(feature["signal"] == "consider_review" for feature in eligible),
        "monitor_signals": sum(feature["signal"] == "monitor" for feature in eligible),
        "policy": {"minimum_students": MIN_GROUPS, "minimum_rows": MIN_ROWS,
                   "psi_monitor": 0.1, "psi_review": 0.25,
                   "missing_is_separate_category": True},
        "limitations": [
            "Сигнал drift не доказывает падение качества, утечку или причинность.",
            "HMAC разных выгрузок не связываются; сопоставление только распределений.",
            "Порог PSI эвристический, отсутствие сигнала не гарантирует стабильность.",
        ],
    }
