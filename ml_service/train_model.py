"""Обучение нейросети и альтернативных табличных классификаторов.

Автор: Алексей Антонович Иванников.
Тема ВКР: Разработка интеллектуальной веб-платформы для обучения с автоматической
проверкой заданий на основе методов искусственного интеллекта и анализа данных успеваемости.
"""
from __future__ import annotations

import argparse
import csv
from importlib.metadata import version
import json
import math
from pathlib import Path
import re
import time
import warnings

from .build_dataset import CSV_FIELDS, FEATURE_NAMES, PROJECT_ROOT, sha256_file

ROOT = PROJECT_ROOT / "ml_service"
ARTIFACT_ROOT = ROOT / "artifacts"
MAX_ROWS = 50_000
MAX_BYTES = 20 * 1024 * 1024
SEED = 42

def read_dataset(path):
    """Строгая схема: метки, признаки и цель, без произвольных полей."""
    path = Path(path).resolve(strict=True)
    if path.suffix.lower() != ".csv" or not path.is_file() or path.stat().st_size > MAX_BYTES:
        raise ValueError("Разрешён CSV до 20 МБ.")
    rows = []
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, strict=True)
        if tuple(reader.fieldnames or ()) != CSV_FIELDS:
            raise ValueError("Столбцы CSV не совпадают с опубликованной схемой.")
        for row in reader:
            if len(rows) >= MAX_ROWS:
                raise ValueError("Размер выборки превышает 50000 строк.")
            if None in row or not re.fullmatch(r"[a-f0-9]{64}", row["student_key"] or ""):
                raise ValueError("Некорректная HMAC-метка/структура строки.")
            if row["target"] not in ("0", "1") or not re.fullmatch(r"\d{1,5}", row["event_day"] or ""):
                raise ValueError("Некорректная бинарная цель или день наблюдения.")
            vals = []
            for name in FEATURE_NAMES:
                try:
                    value = float(row[name])
                except (ValueError, TypeError):
                    raise ValueError("Некорректный числовой признак: " + name) from None
                if not math.isfinite(value) or not -1 <= value <= 1e8:
                    raise ValueError("Некорректное значение признака: " + name)
                vals.append(value)
            rows.append((row["student_key"], int(row["event_day"]), vals, int(row["target"])))
    if not rows:
        raise ValueError("В CSV нет наблюдений.")
    source_kind = "local_csv_unverified"
    meta = path.with_name(path.stem + "_metadata.json")
    if meta.is_file() and meta.stat().st_size < 100_000:
        try:
            provenance = json.loads(meta.read_text(encoding="utf-8"))
            if provenance.get("dataset_sha256") == sha256_file(path):
                message = provenance.get("source_kind")
                if message in ("local_snapshot_unverified", "synthetic_demo"):
                    source_kind = message
                elif message == "local_snapshot_real":
                    declared_hash = provenance.get("source_sha256")
                    if (isinstance(declared_hash, str) and re.fullmatch(r"[a-f0-9]{64}", declared_hash)
                        and provenance.get("operator_verified_snapshot_sha256") == declared_hash
                        and provenance.get("source_kind_basis") == "operator_selected_hash_verified"):
                        source_kind = message
                    else:
                        source_kind = "local_snapshot_unverified"
        except (ValueError, OSError):
            pass
    return rows, {
        "rows": len(rows),
        "students": len({r[0] for r in rows}),
        "features": list(FEATURE_NAMES),
        "positive_rate": sum(r[3] for r in rows) / len(rows),
        "sha256": sha256_file(path),
        "source_kind": source_kind,
        "provenance_note": "operator-declared local metadata, not independent attestation",
    }

def validate_dataset(path):
    return read_dataset(path)[1]

def _candidate_models(seed):
    from sklearn.dummy import DummyClassifier
    from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.neural_network import MLPClassifier
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import StandardScaler

    def scaled(estimator):
        return Pipeline([("scale", StandardScaler()), ("model", estimator)])
    # Параметры выбираются только по групповым folds в обучающей части.
    # MLP заранее объявлена основной моделью, тест не участвует в выборе.
    return {
        "dummy": (DummyClassifier(strategy="most_frequent"), {}),
        "logistic": (scaled(LogisticRegression(max_iter=500, random_state=seed)), {"model__C": [0.1, 1, 10]}),
        "mlp": (
            scaled(MLPClassifier(random_state=seed, max_iter=300, batch_size=64,
                                 early_stopping=False, solver="adam", n_iter_no_change=20)),
            {"model__hidden_layer_sizes": [(16,), (32, 16), (64, 32)], "model__alpha": [0.01, 0.1]},
        ),
        "random_forest": (RandomForestClassifier(n_estimators=120, random_state=seed, n_jobs=1),
                          {"max_depth": [5, 10, None], "min_samples_leaf": [3, 10]}),
        "gradient_boosting": (GradientBoostingClassifier(random_state=seed, n_estimators=100),
                              {"max_depth": [2, 3], "learning_rate": [0.05, 0.1]}),
    }

def _quality(model, X, y):
    import numpy as np
    from sklearn.metrics import (accuracy_score, precision_score, recall_score, f1_score,
                                 roc_auc_score, confusion_matrix, roc_curve, balanced_accuracy_score)
    classes = list(model.classes_)
    if classes != [0, 1]:
        raise RuntimeError("Обученная модель должна различать оба класса.")
    yhat = model.predict(X)
    proba = model.predict_proba(X)[:, 1]
    fpr, tpr, _ = roc_curve(y, proba)
    return {
        "accuracy": float(accuracy_score(y, yhat)),
        "precision": float(precision_score(y, yhat, zero_division=0)),
        "recall": float(recall_score(y, yhat, zero_division=0)),
        "f1": float(f1_score(y, yhat, zero_division=0)),
        "balanced_accuracy": float(balanced_accuracy_score(y, yhat)),
        "roc_auc": float(roc_auc_score(y, proba)),
        "confusion_matrix": confusion_matrix(y, yhat, labels=[0, 1]).tolist(),
        "roc_curve": {"fpr": fpr.tolist(), "tpr": tpr.tolist()},
        "support": len(y),
    }

def _to_jsonable(value):
    if isinstance(value, tuple):
        return list(value)
    return value

def _split_record(train, test, folds, event_days, dataset_hash):
    import numpy as np
    cutoff_day = int(np.quantile(event_days, 0.8, method="higher"))
    return {
        "dataset_sha256": dataset_hash,
        "row_index_base": 0,
        "seed": SEED,
        "outer_train": train.tolist(),
        "outer_test": test.tolist(),
        "inner_folds": [{"train": train[tr].tolist(), "validation": train[va].tolist()} for tr, va in folds],
        "prospective_cutoff_day": cutoff_day,
        "prospective_train": train[event_days[train] < cutoff_day].tolist(),
        "prospective_test": test[event_days[test] >= cutoff_day].tolist(),
        "privacy": "local only: row positions, no student keys or identifiers",
    }

def train_dataset(dataset_path, output_dir):
    """Сохранить реальный эксперимент, модели, метрики, SHA и версию среды."""
    import joblib
    import numpy as np
    from sklearn.model_selection import StratifiedGroupKFold, GridSearchCV
    from sklearn.exceptions import ConvergenceWarning
    from threadpoolctl import threadpool_limits

    rows, data_summary = read_dataset(dataset_path)
    out = Path(output_dir).resolve()
    trusted = ARTIFACT_ROOT.resolve()
    if not out.is_relative_to(trusted) or out == trusted:
        raise ValueError("Результат сохраняется только в отдельный каталог ml_service/artifacts.")
    if out.exists():
        raise FileExistsError("Эксперимент уже существует; создайте новый каталог.")
    groups = np.array([r[0] for r in rows])
    event_days = np.array([r[1] for r in rows], dtype=int)
    X = np.array([r[2] for r in rows], dtype=float)
    y = np.array([r[3] for r in rows], dtype=int)
    if len(set(groups)) < 12 or set(y) != {0, 1} or min(np.bincount(y)) < 20:
        raise ValueError("Нужно не менее 12 студентов и 20 примеров каждого класса.")
    # Первый заранее фиксированный fold; модель и гиперпараметры не выбираются по test.
    outer = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEED)
    train, test = next(outer.split(X, y, groups))
    gtrain, gtest = groups[train], groups[test]
    if set(gtrain) & set(gtest) or set(y[train]) != {0, 1} or set(y[test]) != {0, 1}:
        raise ValueError("Групповое разделение не дает два класса без пересечения студентов.")
    inner = StratifiedGroupKFold(n_splits=4, shuffle=True, random_state=SEED + 1)
    folds = list(inner.split(X[train], y[train], gtrain))
    for tr, va in folds:
        if set(gtrain[tr]) & set(gtrain[va]) or set(y[tr]) != {0, 1} or set(y[va]) != {0, 1}:
            raise ValueError("Недостаточно данных для валидной групповой кросс-валидации.")
    out.mkdir(parents=True, exist_ok=False)
    split_path = out / "split_manifest.json"
    split_path.write_text(json.dumps(_split_record(train, test, folds, event_days, data_summary["sha256"]), indent=2) + "\n", encoding="utf-8")
    metrics = {}
    files = {}
    primary = None
    filenames = {"mlp": "model.joblib", "dummy": "model1.joblib", "logistic": "model2.joblib",
                 "random_forest": "model3.joblib", "gradient_boosting": "model4.joblib"}
    start_all = time.perf_counter()
    with threadpool_limits(limits=1):
        for name, (estimator, params) in _candidate_models(SEED).items():
            start = time.perf_counter()
            with warnings.catch_warnings(record=True) as captured:
                warnings.simplefilter("always", category=ConvergenceWarning)
                gs = GridSearchCV(estimator, params or [{}], scoring="roc_auc", cv=folds,
                                  n_jobs=1, refit=True, error_score="raise")
                gs.fit(X[train], y[train])
                model = gs.best_estimator_
                fit_seconds = time.perf_counter() - start
            result = _quality(model, X[test], y[test])
            best = gs.best_index_
            result.update({
                "cv_roc_auc_mean": float(gs.cv_results_["mean_test_score"][best]),
                "cv_roc_auc_std": float(gs.cv_results_["std_test_score"][best]),
                "parameters": {k: _to_jsonable(v) for k, v in gs.best_params_.items()},
                "fit_seconds_including_cv": fit_seconds,
                "convergence_warnings_cv_and_refit": sum(issubclass(w.category, ConvergenceWarning) for w in captured),
            })
            if name == "mlp":
                network = model.named_steps["model"]
                result["epochs"] = int(network.n_iter_)
                result["loss_curve"] = list(map(float, network.loss_curve_))
                result["loss"] = float(network.loss_)
                primary = model
            metrics[name] = result
            model_path = out / filenames[name]
            joblib.dump(model, model_path, compress=3)
            files[model_path.name] = {"sha256": sha256_file(model_path), "model_name": name}
        # Отдельная, более строгая проверка на будущих событиях и новых студентах.
        # Гиперпараметры из общей оценки могут использовать будущие периоды train,
        # поэтому здесь фиксируем заранее объявленную архитектуру без подбора.
        cutoff_day = int(np.quantile(event_days, 0.8, method="higher"))
        future_train = train[event_days[train] < cutoff_day]
        future_test = test[event_days[test] >= cutoff_day]
        prospective = {"cutoff_day": cutoff_day, "train_rows": len(future_train), "test_rows": len(future_test),
                       "train_students": len(set(groups[future_train])), "test_students": len(set(groups[future_test]))}
        if len(future_train) >= 30 and len(future_test) >= 20 and set(y[future_train]) == {0, 1} and set(y[future_test]) == {0, 1}:
            fixed = _candidate_models(SEED)["mlp"][0]
            fixed.set_params(model__hidden_layer_sizes=(32, 16), model__alpha=0.1)
            t0 = time.perf_counter()
            with warnings.catch_warnings(record=True) as captured:
                warnings.simplefilter("always", category=ConvergenceWarning)
                fixed.fit(X[future_train], y[future_train])
            prospective["metrics"] = _quality(fixed, X[future_test], y[future_test])
            prospective["fit_seconds"] = time.perf_counter() - t0
            prospective["convergence_warnings"] = sum(issubclass(w.category, ConvergenceWarning) for w in captured)
        else:
            prospective["reason"] = "Недостаточно наблюдений либо один класс в хронологическом holdout."
    if primary is None:
        raise AssertionError("Основная MLP не обучена.")
    # Прямой round-trip одной и той же доверенной модели.
    reloaded = joblib.load(out / "model.joblib")
    round_trip = bool(np.array_equal(primary.predict(X[test]), reloaded.predict(X[test]))
                      and np.allclose(primary.predict_proba(X[test]), reloaded.predict_proba(X[test]), atol=0, rtol=0))
    if not round_trip:
        raise RuntimeError("Загруженная модель не воспроизводит предсказания.")
    report = {
        "dataset": data_summary,
        "seed": SEED,
        "selected_model": "mlp",
        "selection_policy": "MLP fixed a priori; parameters selected by grouped CV ROC-AUC only in outer train",
        "models": metrics,
        "split": {
            "method": "StratifiedGroupKFold 5 outer, fixed first fold; 4 inner grouped folds",
            "train_rows": len(train), "test_rows": len(test),
            "train_students": len(set(gtrain)), "test_students": len(set(gtest)), "group_overlap": 0,
            "train_positive_rate": float(np.mean(y[train])), "test_positive_rate": float(np.mean(y[test])),
            "train_day_min": int(min(event_days[train])), "train_day_max": int(max(event_days[train])),
            "test_day_min": int(min(event_days[test])), "test_day_max": int(max(event_days[test])),
        },
        "prospective_holdout": prospective,
        "roundtrip_exact": round_trip,
        "total_seconds": time.perf_counter() - start_all,
        "versions": {p: version(p) for p in ("scikit-learn", "numpy", "scipy", "joblib", "threadpoolctl", "pandas", "matplotlib")},
    }
    report_path = out / "metrics.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    manifest = {
        "format": 1, "generator": "algorithm-master-ml-v1",
        "files": files, "features": list(FEATURE_NAMES), "selected_model": "mlp",
        "dataset_sha256": data_summary["sha256"], "metrics_sha256": sha256_file(report_path),
        "split_sha256": sha256_file(split_path),
        "versions": report["versions"],
    }
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"metrics": report, "model_path": str(out / "model.joblib"),
            "model_sha256": files["model.joblib"]["sha256"], "metrics_path": str(report_path)}

def main():
    parser = argparse.ArgumentParser(description="Сравнить и обучить локальные модели.")
    parser.add_argument("--dataset", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    result = train_dataset(args.dataset, args.output)
    short = {"dataset": result["metrics"]["dataset"], "split": result["metrics"]["split"],
             "models": {k: {m: v[m] for m in ("accuracy", "f1", "roc_auc")} for k, v in result["metrics"]["models"].items()},
             "roundtrip_exact": result["metrics"]["roundtrip_exact"], "model_path": result["model_path"],
             "model_sha256": result["model_sha256"]}
    print(json.dumps(short, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
