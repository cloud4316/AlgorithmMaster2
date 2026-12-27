"""Обучение дискретных и вероятностных моделей без пересечения групп."""
from __future__ import annotations

import numpy as np
from sklearn.base import clone
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GridSearchCV
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler
from sklearn.metrics import balanced_accuracy_score

from .protocol import INNER_FOLDS, grouped_folds

def model_grid(name, seed):
    """Фиксированные комбинации; не меняются после внешней оценки."""
    if name == "dummy":
        return DummyClassifier(strategy="prior"), {}
    if name == "logistic":
        return Pipeline([
            ("transform", "passthrough"),
            ("scale", StandardScaler()),
            ("model", LogisticRegression(max_iter=600, random_state=seed)),
        ]), {"model__C": [0.1, 1.0, 10.0]}
    if name == "mlp":
        return Pipeline([
            ("transform", "passthrough"),
            ("scale", StandardScaler()),
            ("model", MLPClassifier(max_iter=320, random_state=seed, batch_size=64,
                                    early_stopping=False, n_iter_no_change=25)),
        ]), [
            {"transform": ["passthrough"], "model__hidden_layer_sizes": [(32, 16), (64, 32)],
             "model__alpha": [0.01]},
            {"transform": [FunctionTransformer(np.arcsinh)], "model__hidden_layer_sizes": [(32, 16), (64, 32)],
             "model__alpha": [0.01, 0.1]},
        ]
    if name == "random_forest":
        return RandomForestClassifier(n_estimators=120, random_state=seed, n_jobs=1), {
            "max_depth": [5, 10, None],
            "min_samples_leaf": [3, 10],
        }
    raise ValueError("Неизвестное семейство модели.")

def _prob(estimator, X):
    classes = list(estimator.classes_)
    if classes != [0, 1]:
        raise ValueError("Модель должна распознавать оба класса.")
    p = np.asarray(estimator.predict_proba(X)[:, 1], dtype=float)
    if np.any(~np.isfinite(p)) or np.any(p < 0) or np.any(p > 1):
        raise ValueError("Некорректные вероятности.")
    return p

def _logit(raw):
    p = np.clip(np.asarray(raw, dtype=float), 1e-6, 1 - 1e-6)
    return (np.log(p) - np.log1p(-p)).reshape(-1, 1)

def _serial_param(value):
    if isinstance(value, FunctionTransformer):
        return "arcsinh" if value.func is np.arcsinh else "transformer"
    if isinstance(value, (tuple, list)):
        return list(value)
    if isinstance(value, np.generic):
        return value.item()
    return value

def select_model(name, X, y, groups, seed):
    estimator, grid = model_grid(name, seed)
    if not grid:
        return estimator, {"params": {}, "cv_auc": None}
    folds = grouped_folds(y, groups, INNER_FOLDS, seed)
    search = GridSearchCV(estimator, grid, scoring="roc_auc", cv=folds, n_jobs=1,
                          refit=False, error_score="raise")
    search.fit(X, y)
    selected = clone(estimator).set_params(**search.best_params_)
    return selected, {
        "params": {k: _serial_param(v) for k, v in search.best_params_.items()},
        "cv_auc": float(search.best_score_),
    }

class GroupedSigmoidEnsemble:
    """Каждая базовая модель и соответствующая sigmoid обучены на разных студентах.

    Все участники представляют один и тот же алгоритм, а не смесь семейств.
    """
    def __init__(self, base, seed, folds=INNER_FOLDS):
        self.base = base
        self.seed = seed
        self.folds = folds

    def fit(self, X, y, groups):
        X, y, groups = np.asarray(X), np.asarray(y), np.asarray(groups)
        folds = grouped_folds(y, groups, self.folds, self.seed)
        self.members_ = []
        self.calibration_support_ = []
        for train, cal in folds:
            base = clone(self.base).fit(X[train], y[train])
            raw = _prob(base, X[cal])
            sigmoid = LogisticRegression(C=1.0, max_iter=500, random_state=self.seed)
            sigmoid.fit(_logit(raw), y[cal])
            self.members_.append((base, sigmoid))
            self.calibration_support_.append({
                "training_rows": len(train),
                "calibration_rows": len(cal),
                "training_groups": len(set(groups[train])),
                "calibration_groups": len(set(groups[cal])),
            })
        self.classes_ = np.asarray([0, 1])
        self.n_features_in_ = X.shape[1]
        return self

    def probabilities(self, X):
        if not hasattr(self, "members_"):
            raise ValueError("Калибровочный ансамбль не обучен.")
        X = np.asarray(X, dtype=float)
        if X.ndim != 2 or X.shape[1] != self.n_features_in_ or np.any(~np.isfinite(X)):
            raise ValueError("Не соответствует входной схеме модели.")
        raw_members = []
        cal_members = []
        for base, sigmoid in self.members_:
            raw = _prob(base, X)
            raw_members.append(raw)
            cal_members.append(_prob(sigmoid, _logit(raw)))
        calibrated = np.mean(cal_members, axis=0)
        raw = np.mean(raw_members, axis=0)
        return raw, calibrated

    def predict_proba(self, X):
        p = self.probabilities(X)[1]
        return np.column_stack((1 - p, p))

def choose_threshold(y, calibrated):
    """Детерминированная оптимизация balanced accuracy на train-OOF."""
    if len(y) != len(calibrated) or set(y) != {0, 1}:
        raise ValueError("Недостаточно двух классов для порога.")
    # Порог ограничен разумным диапазоном для малой выборки.
    candidates = np.linspace(0.1, 0.9, num=81)
    objective = [balanced_accuracy_score(y, calibrated >= t) for t in candidates]
    best = max(objective)
    tied = [t for t, score in zip(candidates, objective) if abs(score - best) < 1e-12]
    threshold = float(min(tied, key=lambda t: (abs(t - 0.5), t)))
    return threshold, float(best)

def crossfit_threshold(base, X, y, groups, seed):
    """Калибровка обучается повторно внутри каждого complement train-OOF."""
    folds = grouped_folds(y, groups, INNER_FOLDS, seed)
    p = np.full(len(y), np.nan)
    for i, (train, validation) in enumerate(folds):
        member = GroupedSigmoidEnsemble(base, seed + 100 + i)
        member.fit(X[train], y[train], groups[train])
        p[validation] = member.predict_proba(X[validation])[:, 1]
    if np.any(~np.isfinite(p)):
        raise AssertionError("Не все train-OOF вероятности рассчитаны.")
    return choose_threshold(y, p)

def fit_on_training(name, X, y, groups, seed):
    """Подбор параметров и порога, калибровка только внутри переданного train."""
    base, selection = select_model(name, X, y, groups, seed)
    threshold, objective = crossfit_threshold(base, X, y, groups, seed + 1)
    model = GroupedSigmoidEnsemble(base, seed + 2).fit(X, y, groups)
    return model, threshold, dict(selection, train_oof_balanced_accuracy=objective,
                                  threshold=threshold, calibration_folds=model.calibration_support_)

