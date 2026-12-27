"""Синтетический воспроизводимый стенд диагностики; ни одной строки рабочей БД."""
from __future__ import annotations

import hashlib
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from ..build_dataset import FEATURE_NAMES
from .schema import Dataset
from .drift import drift_report
from .importance import permutation_report
from .performance import performance_report
from .schema import quality_report


def fixture(seed=2026, *, shifted=False, n_students=120, attempts=8):
    if type(n_students) is not int or not 1 <= n_students <= 500:
        raise ValueError("Размер synthetic fixture от 1 до 500 студентов.")
    if type(attempts) is not int or not 2 <= attempts <= 20:
        raise ValueError("От 2 до 20 попыток.")
    rng = np.random.default_rng(seed)
    rows, labels, days, groups = [], [], [], []
    for group in range(n_students):
        key = hashlib.sha256(f"DIAGNOSTICS-SYNTHETIC:{seed}:{group}".encode()).hexdigest()
        skill = rng.uniform(0.2, 0.8)
        previous_score = -1
        scores = []
        quiz_results = []
        for i in range(attempts):
            prior_quiz = len(quiz_results)
            quiz_mean = float(np.mean(quiz_results)) if prior_quiz else -1
            quiz_pass = float(np.mean([v >= 60 for v in quiz_results])) if prior_quiz else -1
            pageviews = int(i * (5 if shifted else 2) + rng.integers(0, 3))
            recent = min(i, 3)
            same_work = i // 4
            same_checks = min(same_work, len(scores))
            hours = (24 if shifted else 48) if i else -1
            values = (
                i, same_work, i - same_work,
                0, recent, i, hours, len(scores),
                float(np.mean(scores)) if scores else -1, previous_score,
                same_checks, float(np.mean(scores[-same_checks:])) if same_checks else -1,
                prior_quiz, quiz_mean, quiz_pass, min(2, prior_quiz),
                pageviews // 4, pageviews // 2, pageviews, min(2, i), i,
            )
            assert len(values) == len(FEATURE_NAMES)
            rows.append(values)
            # Label drawn independently from generation of history for current row.
            # Synthetic latent effect represents teaching example, not real behaviour.
            probability = np.clip(0.10 + 0.65 * skill + 0.02 * i, 0.02, 0.98)
            labels.append(int(rng.random() < probability))
            days.append(i * (1 if shifted else 2))
            groups.append(key)
            previous_score = float(np.clip(100 * skill + rng.normal(0, 10), 0, 100))
            scores.append(previous_score)
            if i % 2 == 0:
                quiz_results.append(float(np.clip(100 * skill + rng.normal(0, 8), 0, 100)))
    x = np.asarray(rows, dtype=float)
    y = np.asarray(labels, dtype=int)
    day = np.asarray(days, dtype=int)
    g = np.asarray(groups, dtype=str)
    digest = hashlib.sha256(x.tobytes() + y.tobytes() + day.tobytes() + g.tobytes()).hexdigest()
    for data in (x, y, day, g):
        data.flags.writeable = False
    return Dataset(x, y, day, g, digest, "synthetic_demo")


def demo_report():
    reference = fixture(seed=2026)
    candidate = fixture(seed=2027, shifted=True)
    split = GroupShuffleSplit(n_splits=1, test_size=0.25, random_state=2026)
    train, test = next(split.split(reference.x, reference.labels, reference.groups))
    if set(reference.groups[train]) & set(reference.groups[test]):
        raise RuntimeError("Нарушена независимость synthetic split.")
    model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=500, random_state=2026))
    model.fit(reference.x[train], reference.labels[train])
    return {
        "format": 1, "mode": "synthetic_demo", "notice": "СИНТЕТИЧЕСКИЕ ДАННЫЕ. НЕ РЕЗУЛЬТАТЫ ВКР.",
        "quality": quality_report(reference),
        "drift": drift_report(reference, candidate),
        "split": {
            "method": "GroupShuffleSplit: synthetic, 25% holdout",
            "outer": {"train_rows": len(train), "test_rows": len(test),
                      "train_students": len(set(reference.groups[train])),
                      "test_students": len(set(reference.groups[test])),
                      "group_overlap": 0},
            "passed": True,
        },
        "performance": performance_report(reference, test, model),
        "importance": permutation_report(reference, test, model),
        "model_card": {
            "model": "LogisticRegression (synthetic demo)",
            "intended_use": "Учебная демонстрация методики контроля качества, не прогноз студентов.",
            "training": "Сгенерированные данные; модель существует только в памяти.",
            "not_intended_for": "Оценки, рейтинг студентов, автоматические решения.",
        },
    }
