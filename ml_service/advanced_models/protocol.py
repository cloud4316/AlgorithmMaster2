"""Разбиение по группам и проверка воспроизводимого снимка (без тестовых метрик)."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import numpy as np
from sklearn.model_selection import StratifiedGroupKFold

from ..build_dataset import FEATURE_NAMES
from ..train_model import read_dataset

SEED = 20261227
REAL_CSV_SHA = "8cf2c5bb3e166d093bbf1747446195611f5893e6b4f8a456048fb5da87be154f"
REAL_SPLIT_SHA = "72e9171a24a6c0b829ddbe592559239b70b3bfa8a7987c6b0b70f14a886e2df9"
PROTOCOL_SHA = "34bdc9512461e0b18e846033671ba591ed1419651a7fe7a9bc9b6637e22e9906"
ROOT = Path(__file__).resolve().parents[1]
OUT_ROOT = ROOT / "artifacts"
MODEL_NAMES = ("dummy", "logistic", "mlp", "random_forest")
OUTER_FOLDS = 4
INNER_FOLDS = 3
BOOTSTRAP_REPEATS = 400

def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

def _indices(values, n, name):
    if not isinstance(values, list) or not values:
        raise ValueError(f"{name}: отсутствует список индексов")
    if any(type(x) is not int or x < 0 or x >= n for x in values):
        raise ValueError(f"{name}: некорректный индекс строки")
    a = np.asarray(values, dtype=int)
    if len(set(values)) != len(a):
        raise ValueError(f"{name}: повтор индекса")
    return a

def assert_group_disjoint(groups, tr, va):
    if set(groups[tr]).intersection(groups[va]):
        raise ValueError("Нарушена изоляция студентов между частями разбиения.")

def grouped_folds(y, groups, count, seed):
    """Каждая строка ровно один раз находится во внешней validation."""
    if len(set(groups)) < count or len(y) != len(groups):
        raise ValueError("Недостаточно групп для честной кросс-валидации.")
    splitter = StratifiedGroupKFold(n_splits=count, shuffle=True, random_state=seed)
    folds = list(splitter.split(np.zeros((len(y), 1)), y, groups))
    seen = np.zeros(len(y), dtype=int)
    for tr, va in folds:
        assert_group_disjoint(groups, tr, va)
        if set(y[tr]) != {0, 1} or set(y[va]) != {0, 1}:
            raise ValueError("В части group CV недостаточно обоих классов.")
        seen[va] += 1
    if not np.all(seen == 1):
        raise AssertionError("Групповые folds не покрывают выборку ровно один раз.")
    return folds

def load_research_data(csv_path, manifest_path, *, synthetic=False):
    """Из ранее замороженного outer split извлекаются только обучающие строки."""
    csv_path = Path(csv_path).resolve(strict=True)
    manifest_path = Path(manifest_path).resolve(strict=True)
    if not synthetic:
        # Реальный режим ограничен точной ранее проверенной копией.
        if csv_path != (ROOT / "local_data" / "real_snapshot_20261227" / "solution_outcomes.csv").resolve():
            raise ValueError("Реальный режим принимает только исследовательскую локальную копию.")
        if manifest_path != (OUT_ROOT / "real_snapshot_20261227_v1" / "split_manifest.json").resolve():
            raise ValueError("Нужен прежний замороженный протокол разбиения.")
        if sha(csv_path) != REAL_CSV_SHA or sha(manifest_path) != REAL_SPLIT_SHA:
            raise ValueError("Исходные SHA-256 не совпадают.")
    rows, summary = read_dataset(csv_path)
    if synthetic and summary["source_kind"] != "synthetic_demo":
        raise ValueError("Synthetic режим требует явную synthetic_demo metadata.")
    if not synthetic and summary["source_kind"] != "local_snapshot_real":
        raise ValueError("Источник не отмечен как проверенная локальная копия.")
    split = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    if split.get("dataset_sha256") != summary["sha256"]:
        raise ValueError("Манифест не соответствует CSV.")
    if split.get("row_index_base") != 0:
        raise ValueError("Нужны нумерованные с нуля индексы.")
    train = _indices(split.get("outer_train"), len(rows), "outer_train")
    excluded = _indices(split.get("outer_test"), len(rows), "outer_test")
    if set(train) & set(excluded) or len(train) + len(excluded) != len(rows):
        raise ValueError("Исходный split пересекается или неполон.")
    groups = np.asarray([r[0] for r in rows])
    assert_group_disjoint(groups, train, excluded)
    # Из исключённой части не считываются признаки/метки для обучения или оценки.
    X = np.asarray([rows[i][2] for i in train], dtype=float)
    y = np.asarray([rows[i][3] for i in train], dtype=int)
    g = groups[train]
    if len(set(g)) < 20 or set(y) != {0, 1} or min(np.bincount(y)) < 20:
        raise ValueError("Недостаточно наблюдений для исследовательского режима.")
    return X, y, g, {
        "dataset_sha256": summary["sha256"],
        "prior_split_sha256": sha(manifest_path),
        "source_kind": summary["source_kind"],
        "scope": "synthetic" if synthetic else "prior-train-only exploratory",
        "rows": len(train),
        "groups": len(set(g)),
        "previous_holdout_excluded_rows": len(excluded),
        "feature_names": list(FEATURE_NAMES),
        "positive_rate": float(y.mean()),
    }

def verify_protocol():
    protocol = Path(__file__).with_name("PROTOCOL.md")
    if sha(protocol) != PROTOCOL_SHA:
        raise ValueError("Изменён зафиксированный протокол исследования.")
    return PROTOCOL_SHA

def checked_output(path):
    target = Path(path).resolve()
    trusted = OUT_ROOT.resolve()
    if not target.is_relative_to(trusted) or target == trusted:
        raise ValueError("Новый эксперимент хранится только в ml_service/artifacts.")
    if target.exists():
        raise FileExistsError("Папка эксперимента уже существует.")
    return target

