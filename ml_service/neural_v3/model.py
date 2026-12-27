"""Предметные преобразования, ансамбль малых MLP и групповая калибровка."""
from __future__ import annotations

import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from ..build_dataset import FEATURE_NAMES
from .protocol import SEED, INNER, CAL_INNER, CAL_FINAL, grouped_folds

COL = {name: index for index, name in enumerate(FEATURE_NAMES)}
MISSING_NAMES = {
    "hours_since_last_submission", "prior_auto_mean_score", "prior_auto_last_score",
    "prior_same_work_mean_score", "prior_quiz_mean_score", "prior_quiz_pass_rate",
}
SCORE_NAMES = {"prior_auto_mean_score", "prior_auto_last_score", "prior_same_work_mean_score", "prior_quiz_mean_score"}
ARCHITECTURES = (
    {"hidden_layer_sizes": (32, 16), "activation": "relu", "alpha": 0.08, "random_state": SEED},
    {"hidden_layer_sizes": (24, 12), "activation": "tanh", "alpha": 0.04, "random_state": SEED + 17},
)


def _checked(X):
    X = np.asarray(X, dtype=float)
    if X.ndim != 2 or X.shape[1] != len(FEATURE_NAMES) or not np.isfinite(X).all():
        raise ValueError("Некорректная схема входных данных.")
    if np.any(X < -1) or np.any(X > 1e8):
        raise ValueError("Невозможные значения признаков.")
    return X


def _divide(a, b):
    return np.divide(a, b, where=b > 0, out=np.zeros_like(a))


class HistoryTransform(TransformerMixin, BaseEstimator):
    """Предметный map без labels; масштабирование отдельно в train Pipeline."""

    def fit(self, X, y=None):
        self.n_features_in_ = _checked(X).shape[1]
        return self

    def transform(self, X):
        X = _checked(X)
        get = lambda name: X[:, COL[name]]
        vals = []
        for name in FEATURE_NAMES:
            raw = get(name)
            if name in MISSING_NAMES:
                absent = raw == -1
                present = np.where(absent, 0.0, raw)
                if np.any(present < 0):
                    raise ValueError("Некорректная история.")
                if name in SCORE_NAMES:
                    vals.append(present / 100.0)
                elif name == "prior_quiz_pass_rate":
                    vals.append(present)
                else:
                    vals.append(np.log1p(present))
                vals.append(absent.astype(float))
            else:
                if np.any(raw < 0):
                    raise ValueError("Отрицательный счётчик.")
                vals.append(np.log1p(raw))
        pairs = (
            ("prior_same_work_submissions", "prior_submissions"),
            ("prior_distinct_works", "prior_submissions"),
            ("submissions_1d", "submissions_7d"),
            ("submissions_7d", "submissions_30d"),
            ("submissions_30d", "prior_submissions"),
            ("prior_auto_checks", "prior_submissions"),
            ("prior_same_work_checks", "prior_same_work_submissions"),
            ("quiz_attempts_7d", "prior_quiz_attempts"),
            ("session_starts_7d", "session_starts_30d"),
        )
        for first, second in pairs:
            vals.append(_divide(get(first), get(second)))
        vals.append(np.log1p(_divide(get("pageviews_7d"), get("session_starts_7d") + 1)))
        vals.append(np.log1p(_divide(get("pageviews_30d"), get("session_starts_30d") + 1)))
        for first, second in (
            ("prior_auto_last_score", "prior_auto_mean_score"),
            ("prior_same_work_mean_score", "prior_auto_mean_score"),
            ("prior_quiz_mean_score", "prior_auto_mean_score"),
        ):
            a, b = get(first), get(second)
            gate = (a != -1) & (b != -1)
            vals.append(np.where(gate, (a - b) / 100.0, 0.0))
            vals.append(gate.astype(float))
        return np.column_stack(vals)


def _binary(y, groups):
    y = np.asarray(y, dtype=int)
    groups = np.asarray(groups)
    if y.ndim != 1 or groups.ndim != 1 or len(y) != len(groups) or set(y) != {0, 1}:
        raise ValueError("Несогласованные классы или группы.")
    return y, groups


def _prob(model, X):
    p = np.asarray(model.predict_proba(X), dtype=float)
    if list(model.classes_) != [0, 1] or p.shape != (len(X), 2) or not np.isfinite(p).all() or np.any(p < 0) or np.any(p > 1) or not np.allclose(p.sum(axis=1), 1):
        raise ValueError("Недопустимый прогноз вероятностей.")
    return p[:, 1]


def _members():
    for config in ARCHITECTURES:
        yield Pipeline([
            ("history", HistoryTransform()),
            ("scale", StandardScaler()),
            ("mlp", MLPClassifier(**config, solver="adam", learning_rate_init=0.001,
                                  batch_size=64, max_iter=160, early_stopping=False, n_iter_no_change=20)),
        ])


class Ensemble:
    """Фиксированные 2 члена ансамбля; нет отбора лучшего seed/архитектуры."""
    def fit(self, X, y):
        X = _checked(X)
        self.members_ = [member.fit(X, y) for member in _members()]
        self.classes_ = np.asarray([0, 1])
        self.n_features_in_ = X.shape[1]
        return self

    def predict_proba(self, X):
        X = _checked(X)
        p = np.mean([_prob(model, X) for model in self.members_], axis=0)
        return np.column_stack([1 - p, p])


def _logit(raw):
    p = np.clip(np.asarray(raw, dtype=float), 1e-6, 1 - 1e-6)
    return (np.log(p) - np.log1p(-p)).reshape(-1, 1)


class Calibrated:
    """Каждый calibration прогноз вне группы; финальный base fit на всём train."""
    def fit(self, X, y, groups, *, folds, seed):
        X = _checked(X)
        y, groups = _binary(y, groups)
        split = grouped_folds(y, groups, folds, seed)
        raw = np.full(len(y), np.nan)
        self.calibration_support_ = []
        for tr, va in split:
            base = Ensemble().fit(X[tr], y[tr])
            raw[va] = _prob(base, X[va])
            self.calibration_support_.append({
                "fit_rows": len(tr), "calibration_rows": len(va),
                "fit_groups": len(set(groups[tr])), "calibration_groups": len(set(groups[va])),
                "group_overlap": len(set(groups[tr]) & set(groups[va])),
            })
        if not np.isfinite(raw).all():
            raise ValueError("Неполные OOF calibration predictions.")
        self.calibrator_ = LogisticRegression(C=1.0, max_iter=300, random_state=SEED).fit(_logit(raw), y)
        self.ensemble_ = Ensemble().fit(X, y)
        self.classes_ = np.asarray([0, 1])
        return self

    def probabilities(self, X):
        raw = _prob(self.ensemble_, X)
        return raw, _prob(self.calibrator_, _logit(raw))

    def predict_proba(self, X):
        p = self.probabilities(X)[1]
        return np.column_stack([1 - p, p])


def thresholds(y, p):
    y = np.asarray(y, dtype=int)
    p = np.asarray(p, dtype=float)
    if set(y) != {0, 1} or len(y) != len(p) or not np.isfinite(p).all() or np.any(p < 0) or np.any(p > 1):
        raise ValueError("Некорректные данные для порога.")
    candidates = np.arange(10, 91) / 100
    decisions = p[:, None] >= candidates
    acc = np.mean(decisions == y[:, None], axis=0)
    bal = (np.mean(decisions[y == 1], axis=0) + np.mean(~decisions[y == 0], axis=0)) / 2
    result = {}
    for key, scores in (("balanced", bal), ("accuracy", acc)):
        maximum = float(max(scores))
        tied = candidates[np.isclose(scores, maximum, atol=1e-12, rtol=0)]
        result[key] = {"threshold": float(min(tied, key=lambda x: (round(abs(x - 0.5), 10), x))),
                       "train_oof_objective": maximum}
    return result


def fit_on_train(X, y, groups, seed):
    """Пороги: crossfit калибровки внутри каждого complement inner train."""
    X = _checked(X)
    y, groups = _binary(y, groups)
    outer_inner = grouped_folds(y, groups, INNER, seed)
    p = np.full(len(y), np.nan)
    records = []
    for i, (tr, va) in enumerate(outer_inner):
        model = Calibrated().fit(X[tr], y[tr], groups[tr], folds=CAL_INNER, seed=seed + 100 + i)
        p[va] = _prob(model, X[va])
        records.append({
            "fit_rows": len(tr), "validation_rows": len(va),
            "fit_groups": len(set(groups[tr])), "validation_groups": len(set(groups[va])),
            "group_overlap": 0, "nested_calibration": model.calibration_support_,
        })
    selected = thresholds(y, p)
    final = Calibrated().fit(X, y, groups, folds=CAL_FINAL, seed=seed + 500)
    return final, selected, {"threshold_inner_folds": records, "final_calibration": final.calibration_support_}
