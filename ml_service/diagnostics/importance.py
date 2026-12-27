"""Перестановочная значимость по группам, только на синтетической проверке."""
from __future__ import annotations

from collections import defaultdict
import numpy as np
from sklearn.metrics import roc_auc_score

from ..build_dataset import FEATURE_NAMES
from .performance import _probabilities, _rows, _supported
from .schema import valid_for_analysis


def _blocks(groups, days):
    result = {}
    for i, group in enumerate(groups):
        result.setdefault(group, []).append(i)
    by_length = defaultdict(list)
    for rows in result.values():
        idx = np.asarray(rows, dtype=int)
        # Порядок сопоставляет положение события внутри группы, а не идентификаторы.
        idx = idx[np.argsort(days[idx], kind="stable")]
        by_length[len(idx)].append(idx)
    return by_length


def _permute_column(x, col, by_length, rng):
    altered = x.copy()
    for blocks in by_length.values():
        if len(blocks) < 2:
            continue
        order = rng.permutation(len(blocks))
        for i, block in enumerate(blocks):
            altered[block, col] = x[blocks[order[i]], col]
    return altered


def permutation_report(dataset, indices, model, *, repeats=7, seed=2026):
    # Произвольный CSV sidecar не может разрешить обработку/публикацию данных.
    # Вызывающая команда должна сама генерировать синтетический fixture и
    # не должна принимать реальные файлы как источник этой процедуры.
    if dataset.source_kind != "synthetic_demo":
        raise ValueError("Перестановочная значимость доступна только в синтетическом стенде.")
    if type(repeats) is not int or not 3 <= repeats <= 30:
        raise ValueError("Количество повторов от 3 до 30.")
    if not valid_for_analysis(dataset):
        raise ValueError("Некорректные синтетические признаки.")
    idx = _rows(dataset, indices)
    x, y = dataset.x[idx], dataset.labels[idx]
    groups, days = dataset.groups[idx], dataset.days[idx]
    if not _supported(y, groups):
        return {"suppressed": True, "reason": "Недостаточная поддержка классов."}
    blocks = _blocks(groups, days)
    permutable = sum(len(group) for same_length in blocks.values() if len(same_length) >= 2
                    for group in same_length)
    if permutable < 0.8 * len(idx):
        return {"suppressed": True, "reason": "Меньше 80% строк имеют сопоставимые блоки."}
    baseline = float(roc_auc_score(y, _probabilities(model, x)))
    rng = np.random.default_rng(seed)
    importance = []
    for col, name in enumerate(FEATURE_NAMES):
        effects = []
        for _ in range(repeats):
            altered = _permute_column(x, col, blocks, rng)
            score = float(roc_auc_score(y, _probabilities(model, altered)))
            effects.append(baseline - score)
        importance.append({
            "feature": name, "mean_auc_drop": float(np.mean(effects)),
            "std_auc_drop": float(np.std(effects, ddof=1)),
        })
    importance.sort(key=lambda item: (-item["mean_auc_drop"], item["feature"]))
    return {
        "suppressed": False, "synthetic_only": True, "baseline_roc_auc": baseline,
        "repeats": repeats, "seed": seed, "permutable_fraction": permutable / len(idx),
        "importance": importance,
        "limitations": [
            "Группы переставляются целыми блоками одинаковой длины; порядок событий сохраняется.",
            "Коррелированные признаки могут обмениваться значимостью; это не каузальный анализ.",
            "Синтетический fixture не является результатом исследования на обучающихся.",
            "Разброс повторов не является доверительным интервалом популяции.",
        ],
    }
