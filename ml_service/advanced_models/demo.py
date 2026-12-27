"""Локальный проверяемый демонстрационный запуск без данных учащихся."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import numpy as np

from ..api import make_demo_dataset
from ..train_model import read_dataset
from . import protocol as cfg
from .run import run_experiment

def prepare_demo(slug):
    """Фикстура с синтетическими группами и отделённой частью."""
    if not isinstance(slug, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,40}", slug):
        raise ValueError("Имя запуска: a-z, 0-9, дефис, подчёркивание (41 знак).")
    root = (cfg.ROOT / "local_data").resolve()
    folder = (root / f"advanced_demo_{slug}").resolve()
    output = (cfg.OUT_ROOT / f"advanced_demo_{slug}").resolve()
    if folder.parent != root or output.parent != cfg.OUT_ROOT.resolve():
        raise ValueError("Недопустимый локальный путь.")
    if folder.exists() or output.exists():
        raise FileExistsError("Запуск уже существует.")
    folder.mkdir(parents=True, exist_ok=False)
    dataset = folder / "demo.csv"
    make_demo_dataset(dataset)
    rows, summary = read_dataset(dataset)
    if summary["source_kind"] != "synthetic_demo":
        raise RuntimeError("Источник демо должен быть синтетическим.")
    y = np.asarray([r[3] for r in rows], dtype=int)
    groups = np.asarray([r[0] for r in rows])
    tr, va = cfg.grouped_folds(y, groups, 4, cfg.SEED)[0]
    split = folder / "prior_split.json"
    split.write_text(json.dumps({
        "dataset_sha256": summary["sha256"],
        "row_index_base": 0,
        "outer_train": tr.tolist(),
        "outer_test": va.tolist(),
        "seed": cfg.SEED,
        "source_kind": "synthetic_demo",
    }, indent=2) + "\n", encoding="utf-8")
    return dataset, split, output

def main(argv=None):
    parser = argparse.ArgumentParser(description="Синтетическое демо второй ML-итерации")
    parser.add_argument("--slug", required=True, help="Уникальное имя запуска")
    args = parser.parse_args(argv)
    dataset, split, output = prepare_demo(args.slug)
    report = run_experiment(dataset, split, output, synthetic=True)
    print(f"Готово: {report['data']['rows']} синтетических строк train-only.")
    print("Результаты этой демонстрации нельзя выдавать за показатели ВКР.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())

