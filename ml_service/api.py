"""Доверенный локальный программный интерфейс ML для веб-клиента."""
from __future__ import annotations
import csv
import hashlib
from importlib.metadata import version
import json
import math
from pathlib import Path
import random

from .build_dataset import CSV_FIELDS, FEATURE_NAMES, PROJECT_ROOT, features_for_student, sha256_file
from .train_model import ARTIFACT_ROOT, train_dataset, validate_dataset

MODEL_FILES = {"model.joblib": "mlp", "model1.joblib": "dummy", "model2.joblib": "logistic",
               "model3.joblib": "random_forest", "model4.joblib": "gradient_boosting"}

def load_local_model(model_path):
    """Только серверные результаты, созданные train_dataset.

    Joblib/Pickle не являются безопасным форматом произвольной загрузки.
    Хеш подтверждает целостность файла, а не доверие к внешнему автору.
    Никогда не загружать .joblib из браузера, архива или произвольного пути.
    """
    import joblib
    path = Path(model_path).resolve(strict=True)
    root = ARTIFACT_ROOT.resolve(strict=True)
    if not path.is_relative_to(root) or path.name not in MODEL_FILES:
        raise ValueError("Разрешены только локальные модели из фиксированного списка.")
    mpath = path.parent / "manifest.json"
    if not mpath.exists() or mpath.stat().st_size > 100_000:
        raise ValueError("Нет доверенного манифеста эксперимента.")
    manifest = json.loads(mpath.read_text(encoding="utf-8"))
    entry = manifest.get("files", {}).get(path.name, {})
    digest = entry.get("sha256")
    if (manifest.get("generator") != "algorithm-master-ml-v1" or manifest.get("format") != 1
        or manifest.get("features") != list(FEATURE_NAMES) or not digest
        or digest != sha256_file(path) or manifest.get("selected_model") != "mlp"
        or entry.get("model_name") != MODEL_FILES[path.name]):
        raise ValueError("Модель имеет несовместимый формат или нарушена целостность.")
    for p in ("scikit-learn", "numpy", "scipy", "joblib"):
        if manifest.get("versions", {}).get(p) != version(p):
            raise ValueError("Версии среды не совпадают с сохраненной моделью: " + p)
    model = joblib.load(path)
    if (MODEL_FILES[path.name] != "dummy" and getattr(model, "n_features_in_", -1) != len(FEATURE_NAMES)) or list(model.classes_) != [0, 1]:
        raise ValueError("Модель несовместима с признаками.")
    return model

def predict(model, features):
    if not isinstance(features, dict) or set(features) != set(FEATURE_NAMES):
        raise ValueError("Передайте ровно указанные признаки.")
    values = []
    for key in FEATURE_NAMES:
        if isinstance(features[key], bool):
            raise ValueError("Некорректный числовой признак: " + key)
        try:
            v = float(features[key])
        except (TypeError, ValueError):
            raise ValueError("Некорректный числовой признак: " + key) from None
        if not math.isfinite(v) or not -1 <= v <= 1e8:
            raise ValueError("Недопустимый признак: " + key)
        values.append(v)
    probability = float(model.predict_proba([values])[0][1])
    if not 0 <= probability <= 1:
        raise ValueError("Модель вернула некорректную вероятность.")
    return {"probability": probability, "prediction": int(probability >= 0.5)}

def make_demo_dataset(path):
    """СИНТЕТИЧЕСКИЕ данные только для проверки пользовательского интерфейса.

    Не используются в научных результатах и не выдаются за журнал колледжа.
    """
    path = Path(path).resolve()
    local = PROJECT_ROOT / "ml_service" / "local_data"
    if not path.is_relative_to(local) or path.suffix.lower() != ".csv":
        raise ValueError("Демо-CSV должен находиться в ml_service/local_data.")
    if path.exists():
        raise FileExistsError("Демо-CSV уже существует.")
    rng = random.Random(2026)
    path.parent.mkdir(parents=True, exist_ok=True)
    positive = 0
    with path.open("x", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDS, lineterminator="\n")
        writer.writeheader()
        for student in range(40):
            # Это вымышленные номера, не ID пользователей платформы.
            group = hashlib.sha256(("SYNTHETIC-DEMO-NOT-REAL:" + str(student)).encode()).hexdigest()
            ability = rng.uniform(0.15, 0.85)
            for i in range(10):
                checks = max(0, i - 1)
                score = min(100, max(0, 100 * ability + rng.gauss(0, 7))) if checks else -1
                quiz_n = i // 2
                target = int(rng.random() < ability)
                positive += target
                row = dict(zip(FEATURE_NAMES, (
                    i, i // 3, min(i, 3), int(i > 1), min(i, 3), i,
                    24 if i else -1, checks, score, score,
                    checks // 3, score if checks // 3 else -1,
                    quiz_n, score if quiz_n else -1, ability if quiz_n else -1,
                    min(quiz_n, 2), 3 * i, 12 * i, 40 * i, i, 2 * i,
                ), strict=True))
                writer.writerow({"student_key": group, "event_day": i * 2, **row, "target": target})
    meta = {"source_kind": "synthetic_demo", "source_kind_basis": "generated_synthetic_fixture", "dataset_sha256": sha256_file(path),
            "rows": 400, "students": 40, "positive_rate": positive / 400}
    path.with_name(path.stem + "_metadata.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return validate_dataset(path)

__all__ = ["FEATURE_NAMES", "features_for_student", "validate_dataset", "train_dataset",
           "load_local_model", "predict", "make_demo_dataset"]
