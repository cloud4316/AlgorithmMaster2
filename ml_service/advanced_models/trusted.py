"""Доступ к локальным сохранённым моделям: недоверенный pickle запрещён."""
from __future__ import annotations

import json
from importlib.metadata import version
from pathlib import Path
import joblib
import numpy as np

from .protocol import MODEL_NAMES, OUT_ROOT, FEATURE_NAMES, PROTOCOL_SHA, sha

def load_research_artifact(run_dir, model_name):
    if model_name not in MODEL_NAMES:
        raise ValueError("Неизвестный ключ модели.")
    run = Path(run_dir).resolve(strict=True)
    if not run.is_relative_to(OUT_ROOT.resolve()) or run == OUT_ROOT.resolve():
        raise ValueError("Модель должна находиться в защищённом локальном каталоге.")
    manifest_path = run / "manifest.json"
    if not manifest_path.is_file() or manifest_path.stat().st_size > 200_000:
        raise ValueError("Нет завершённого манифеста эксперимента.")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("schema_version") != 1 or manifest.get("protocol_sha256") != PROTOCOL_SHA:
        raise ValueError("Не совпадает версия доверенного протокола.")
    expected_packages = ("numpy", "scikit-learn", "joblib", "threadpoolctl", "matplotlib")
    supplied = manifest.get("versions", {})
    if set(supplied) != set(expected_packages) or any(supplied[k] != version(k) for k in expected_packages):
        raise ValueError("Версии зависимостей эксперимента не совпадают.")
    expected_sources = ("run.py", "protocol.py", "metrics.py", "calibration.py", "trusted.py")
    source_hashes = manifest.get("source_files", {})
    if set(source_hashes) != set(expected_sources) or any(
        sha(Path(__file__).with_name(n)) != source_hashes[n] for n in expected_sources
    ):
        raise ValueError("Локальная версия исследовательского кода не совпадает.")
    record = (manifest.get("models") or {}).get(model_name)
    expected_name = f"{model_name}.joblib"
    if not isinstance(record, dict) or record.get("file") != expected_name:
        raise ValueError("Манифест не содержит модель.")
    path = (run / expected_name).resolve(strict=True)
    if path.parent != run or not path.is_file() or path.stat().st_size != record.get("size"):
        raise ValueError("Недопустимый артефакт.")
    if sha(path) != record.get("sha256"):
        raise ValueError("SHA-256 артефакта не совпадает.")
    # SHA не является подписью. Каталог остаётся доверенным локальным; никакой загрузки
    # сторонних файлов, даже если они снабжены совпадающим с ними манифестом.
    obj = joblib.load(path)
    if not isinstance(obj, dict) or tuple(obj.get("feature_names", ())) != tuple(FEATURE_NAMES):
        raise ValueError("Нарушена схема сохранённой модели.")
    threshold = obj.get("threshold")
    if not isinstance(threshold, (float, int)) or not 0.1 <= threshold <= 0.9:
        raise ValueError("Нарушен исследовательский порог.")
    return obj

def predict_research(run_dir, model_name, feature_values):
    if set(feature_values) != set(FEATURE_NAMES):
        raise ValueError("Необходимо передать точный набор признаков.")
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) for v in feature_values.values()):
        raise ValueError("Признаки должны быть числовыми.")
    X = np.asarray([[feature_values[k] for k in FEATURE_NAMES]], dtype=float)
    if np.any(~np.isfinite(X)) or np.any(X < -1) or np.any(X > 1e8):
        raise ValueError("Некорректное значение признака.")
    bundle = load_research_artifact(run_dir, model_name)
    p = float(bundle["estimator"].predict_proba(X)[0, 1])
    return {"research_probability": p, "threshold": bundle["threshold"],
            "research_decision": int(p >= bundle["threshold"]),
            "note": "research estimate, not a grade; not production-approved"}

