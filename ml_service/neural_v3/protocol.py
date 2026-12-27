"""Строгое чтение только прежней train-части; исходники и holdout не изменяются."""
from __future__ import annotations

import csv
import hashlib
import json
import math
from pathlib import Path
import re

import numpy as np

from ..build_dataset import CSV_FIELDS, FEATURE_NAMES
from ..advanced_models.protocol import grouped_folds

ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ROOT = ROOT / "artifacts"
CSV_PATH = ROOT / "local_data" / "real_snapshot_20261227" / "solution_outcomes.csv"
SPLIT_PATH = ARTIFACT_ROOT / "real_snapshot_20261227_v1" / "split_manifest.json"
CSV_SHA = "8cf2c5bb3e166d093bbf1747446195611f5893e6b4f8a456048fb5da87be154f"
SPLIT_SHA = "72e9171a24a6c0b829ddbe592559239b70b3bfa8a7987c6b0b70f14a886e2df9"
PROTOCOL_SHA = "25b2f97a10f0ed8e8df9c76dbca1c9a9995275ddad4a9ebd7e8efa85089c5b6b"

SEED = 20261227
OUTER = 4
INNER = 3
CAL_INNER = 2
CAL_FINAL = 3
BOOTSTRAP = 400


def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify_protocol():
    if sha(Path(__file__).with_name("PROTOCOL.md")) != PROTOCOL_SHA:
        raise ValueError("Исследовательский протокол изменён.")


def _indices(name, index, n):
    if not isinstance(index, list) or not index or any(type(i) is not int or not 0 <= i < n for i in index):
        raise ValueError("Некорректные индексы: " + name)
    if len(set(index)) != len(index):
        raise ValueError("Повтор индекса: " + name)
    return index


def _parse_train_line(line):
    row = next(csv.reader([line.decode("utf-8")], strict=True))
    if len(row) != len(CSV_FIELDS):
        raise ValueError("Некорректное число столбцов train.")
    group, day, *rest = row
    if not re.fullmatch(r"[a-f0-9]{64}", group) or not re.fullmatch(r"\d{1,5}", day) or rest[-1] not in ("0", "1"):
        raise ValueError("Некорректный train формат.")
    features = list(map(float, rest[:-1]))
    if any(not math.isfinite(v) or not -1 <= v <= 1e8 for v in features):
        raise ValueError("Некорректные численные train признаки.")
    return group, features, int(rest[-1])


def select_training_rows(csv_path, train, total_rows):
    """Исключённые строки пропускаются как bytes до декодирования и CSV parsing.

    Этот экспорт имеет одну запись в физической строке: числовые признаки и
    HMAC, не произвольный CSV с multiline fields. Callable ниже отдельно
    тестируется ядовитой исключённой строкой.
    """
    ids = set(_indices("train", train, total_rows))
    data = {}
    seen_rows = 0
    with Path(csv_path).open("rb") as stream:
        header = next(csv.reader([stream.readline().decode("utf-8-sig")], strict=True))
        if tuple(header) != CSV_FIELDS:
            raise ValueError("Схема CSV изменилась.")
        for row_idx, line in enumerate(stream):
            seen_rows += 1
            if row_idx in ids:
                data[row_idx] = _parse_train_line(line)
    if seen_rows != total_rows or set(data) != ids:
        raise ValueError("Покрытие исходной выборки изменилось.")
    ordered = [data[i] for i in train]
    X = np.asarray([row[1] for row in ordered], dtype=float)
    y = np.asarray([row[2] for row in ordered], dtype=int)
    g = np.asarray([row[0] for row in ordered], dtype=str)
    for arr in (X, y, g):
        arr.flags.writeable = False
    return X, y, g


def load_real_train():
    csv_path = CSV_PATH.resolve(strict=True)
    split_path = SPLIT_PATH.resolve(strict=True)
    if not csv_path.is_relative_to(ROOT / "local_data") or not split_path.is_relative_to(ARTIFACT_ROOT):
        raise ValueError("Данные вне разрешённого локального каталога.")
    if sha(csv_path) != CSV_SHA or sha(split_path) != SPLIT_SHA:
        raise ValueError("Нарушена целостность исходного snapshot или split.")
    split = json.loads(split_path.read_text(encoding="utf-8-sig"))
    if split.get("dataset_sha256") != CSV_SHA or type(split.get("row_index_base")) is not int or split["row_index_base"] != 0:
        raise ValueError("Manifest не соответствует замороженным данным.")
    train = _indices("train", split.get("outer_train"), 1896)
    excluded = _indices("previous test", split.get("outer_test"), 1896)
    if len(train) != 1519 or len(excluded) != 377 or set(train) & set(excluded) or set(train) | set(excluded) != set(range(1896)):
        raise ValueError("Прежний outer раздел поврежден.")
    X, y, groups = select_training_rows(csv_path, train, 1896)
    if len(set(groups)) != 108 or set(y) != {0, 1} or sha(csv_path) != CSV_SHA or sha(split_path) != SPLIT_SHA:
        raise ValueError("Снимок изменился или не соответствует train группам.")
    return X, y, groups


def output_dir(run_id):
    if not isinstance(run_id, str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}", run_id):
        raise ValueError("Некорректный run-id.")
    root = ARTIFACT_ROOT.resolve()
    target = (root / ("neural_v3_" + run_id)).resolve()
    if not root.is_relative_to(ROOT) or not target.is_relative_to(root) or target.exists():
        raise ValueError("Папка нового эксперимента уже существует или недопустима.")
    return target
