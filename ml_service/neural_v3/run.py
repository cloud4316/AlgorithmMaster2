"""Единственный ограниченный V3 real запуск; synthetic отдельный режим."""
from __future__ import annotations

import argparse
from importlib.metadata import version
import json
from pathlib import Path
import time
import warnings

import joblib
import numpy as np
from sklearn.exceptions import ConvergenceWarning
from threadpoolctl import threadpool_limits

from ..advanced_models.metrics import evaluate, group_bootstrap
from ..diagnostics.demo import fixture
from . import protocol as cfg
from .model import ARCHITECTURES, fit_on_train

RESULT_REAL = "real_20261227_v1"


def _write(path, data):
    with path.open("x", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2, allow_nan=False)
        file.write("\n")


def _versions():
    return {name: version(name) for name in ("numpy", "scikit-learn", "scipy", "joblib", "threadpoolctl", "matplotlib")}


def _evaluate_fold(y, raw, calibrated, balanced, acc):
    return {
        "raw": evaluate(y, raw, raw >= 0.5),
        "fixed": evaluate(y, calibrated, calibrated >= 0.5),
        "balanced": evaluate(y, calibrated, calibrated >= balanced),
        "accuracy": evaluate(y, calibrated, calibrated >= acc),
    }


def _plot(path, result):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    metrics = result["pooled_oof"]
    baseline = result["baseline"]
    keys = ["raw", "fixed", "balanced", "accuracy"]
    labels = ["Базовый", "V3 raw", "V3 0,5", "V3 balanced", "V3 accuracy"]
    accuracy = [baseline["accuracy"]] + [metrics[key]["accuracy"] for key in keys]
    auc = [baseline["roc_auc"]] + [metrics[key]["roc_auc"] for key in keys]
    brier = [baseline["brier"]] + [metrics[key]["brier"] for key in keys]
    x = np.arange(len(labels))
    colors = ["white", "0.85", "0.70", "0.30", "0.55"]
    fig, axes = plt.subplots(1, 2, figsize=(13.2, 6.2))
    fig.subplots_adjust(left=.08, right=.97, top=.78, bottom=.22, wspace=.26)
    for i, (name, value, color) in enumerate(zip(labels, accuracy, colors)):
        axes[0].bar(i, value, color=color, edgecolor="black")
        axes[0].text(i, value + .015, f"{100 * value:.1f}%", ha="center", fontsize=9)
    axes[0].axhline(.7, color=".3", linestyle="--", linewidth=1, label="Ориентир 70%")
    axes[0].set_ylabel("Accuracy")
    axes[0].legend(loc="lower center", fontsize=9, frameon=False)
    axes[1].bar(x - .17, auc, .32, color="white", edgecolor="black", label="ROC-AUC")
    axes[1].bar(x + .17, brier, .32, color=".65", edgecolor="black", label="Brier")
    for i, (a, b) in enumerate(zip(auc, brier)):
        axes[1].text(i - .17, a + .015, f"{a:.2f}", ha="center", fontsize=8)
        axes[1].text(i + .17, b + .015, f"{b:.2f}", ha="center", fontsize=8)
    axes[1].legend(loc="upper center", ncol=2, fontsize=9, frameon=False)
    axes[1].set_ylabel("ROC-AUC / Brier (ниже лучше для Brier)")
    for ax in axes:
        ax.set_ylim(0, 1)
        ax.set_xticks(x, labels, rotation=20, ha="right")
        ax.grid(axis="y", alpha=.2)
        ax.set_axisbelow(True)
    fig.suptitle("V3: фиксированный нейросетевой ансамбль", fontsize=17, fontweight="bold", y=.96)
    source = "СИНТЕТИЧЕСКАЯ ПРОВЕРКА" if result["synthetic"] else "Только прежняя обучающая часть; исходный holdout исключён"
    fig.text(.5,.865,source,ha="center",fontsize=12)
    fig.text(.5,.065,"Group-disjoint nested OOF. Не новая независимая оценка. Стратегии выбора порогов зафиксированы заранее.",
             ha="center", fontsize=10)
    fig.savefig(path, dpi=150, facecolor="white")
    plt.close(fig)


def run_experiment(run_id, *, synthetic=False):
    cfg.verify_protocol()
    output = cfg.output_dir(run_id)
    if synthetic:
        d = fixture(2026, n_students=40, attempts=8)
        X, y, groups = d.x, d.labels, d.groups
    else:
        if run_id != RESULT_REAL:
            raise ValueError("Разрешён только один заранее зафиксированный реальный V3 run.")
        X, y, groups = cfg.load_real_train()
    outer = cfg.grouped_folds(y, groups, cfg.OUTER, cfg.SEED)
    raw = np.full(len(y), np.nan)
    p = np.full(len(y), np.nan)
    baseline = np.full(len(y), np.nan)
    decisions = {key: np.full(len(y), -1, dtype=int) for key in ("balanced", "accuracy")}
    output.mkdir(parents=True, exist_ok=False)
    start = time.monotonic()
    report = {
        "format": 1, "synthetic": synthetic, "protocol_sha256": cfg.PROTOCOL_SHA, "versions": _versions(),
        "scope": "synthetic test" if synthetic else "prior-train-only exploratory; no independent new holdout",
        "data": {"rows": len(y), "groups": len(set(groups)), "positive_rate": float(y.mean()),
                 "previous_holdout_excluded": 0 if synthetic else 377,
                 "source_sha256": None if synthetic else cfg.CSV_SHA,
                 "prior_split_sha256": None if synthetic else cfg.SPLIT_SHA},
        "architectures": ARCHITECTURES,
        "outer_folds": [], "primary": "balanced", "secondary": ["fixed", "accuracy"],
        "limitations": [
            "Existing V1 holdout was not parsed or scored; digest verification reads file bytes only.",
            "No new independent cohort: internal exploratory OOF, not proof of target performance.",
            "Crossfit calibration estimates may shift on refit to more training examples.",
            "Grouped bootstrap intervals conditional on fixed predictions.",
            "Model outputs are not grades or automated high-stakes recommendations.",
        ],
    }
    with threadpool_limits(limits=1), warnings.catch_warnings(record=True) as captured:
        warnings.simplefilter("always", category=ConvergenceWarning)
        for i, (tr, va) in enumerate(outer):
            model, threshold, provenance = fit_on_train(X[tr], y[tr], groups[tr], cfg.SEED + 1000 * (i + 1))
            r, c = model.probabilities(X[va])
            raw[va], p[va] = r, c
            baseline[va] = float(y[tr].mean())
            balanced = threshold["balanced"]["threshold"]
            acc = threshold["accuracy"]["threshold"]
            decisions["balanced"][va] = c >= balanced
            decisions["accuracy"][va] = c >= acc
            report["outer_folds"].append({
                "fold": i + 1, "train_rows": len(tr), "validation_rows": len(va),
                "train_groups": len(set(groups[tr])), "validation_groups": len(set(groups[va])),
                "group_overlap": len(set(groups[tr]) & set(groups[va])),
                "thresholds": threshold, "fit_provenance": provenance,
                "metrics": _evaluate_fold(y[va], r, c, balanced, acc),
            })
            print("fold", i + 1, "complete", flush=True)  # Не подбирать по промежуточному результату.
        if not (np.isfinite(raw).all() and np.isfinite(p).all() and np.isfinite(baseline).all()) or any(np.any(a < 0) for a in decisions.values()):
            raise RuntimeError("Неполное покрытие внешних OOF.")
        variants = {"raw": (raw, raw >= .5), "fixed": (p, p >= .5),
                    "balanced": (p, decisions["balanced"]), "accuracy": (p, decisions["accuracy"])}
        report["baseline"] = evaluate(y, baseline, baseline >= .5)
        report["pooled_oof"] = {name: evaluate(y, prob, dec) for name, (prob, dec) in variants.items()}
        report["group_bootstrap"] = {
            name: group_bootstrap(y, prob, dec, groups, cfg.BOOTSTRAP, cfg.SEED + 199)
            for name, (prob, dec) in variants.items() if name != "raw"
        }
        final_model, final_thresholds, final_provenance = fit_on_train(X, y, groups, cfg.SEED + 9000)
        model_path = output / "ensemble.joblib"
        joblib.dump({"estimator": final_model, "thresholds": final_thresholds,
                     "features": cfg.FEATURE_NAMES, "protocol_sha256": cfg.PROTOCOL_SHA}, model_path, compress=3)
        loaded = joblib.load(model_path)
        before = final_model.predict_proba(X[:20])
        after = loaded["estimator"].predict_proba(X[:20])
        if not np.array_equal(before, after):
            raise RuntimeError("Roundtrip mismatch.")
        report["final_fit"] = {"thresholds": final_thresholds, "provenance": final_provenance, "roundtrip_equal": True}
        report["convergence_warnings"] = sum(issubclass(w.category, ConvergenceWarning) for w in captured)
    if not synthetic and (cfg.sha(cfg.CSV_PATH) != cfg.CSV_SHA or cfg.sha(cfg.SPLIT_PATH) != cfg.SPLIT_SHA):
        raise RuntimeError("Исходники изменились.")
    report["elapsed_seconds"] = time.monotonic() - start
    _write(output / "report.json", report)
    _plot(output / "comparison.png", report)
    manifest = {
        "format": 1, "synthetic": synthetic, "protocol_sha256": cfg.PROTOCOL_SHA,
        "source_sha256": report["data"]["source_sha256"], "prior_split_sha256": report["data"]["prior_split_sha256"],
        "versions": report["versions"], "source_files": {
            name: cfg.sha(Path(__file__).with_name(name))
            for name in ("protocol.py", "model.py", "run.py", "PROTOCOL.md")
        },
        "dependency_files": {
            name: cfg.sha(cfg.ROOT / "advanced_models" / name) for name in ("protocol.py", "metrics.py")
        },
        "files": {name: {"sha256": cfg.sha(output / name), "size": (output / name).stat().st_size}
                  for name in ("ensemble.joblib", "report.json", "comparison.png")},
        "privacy": "local trusted model and aggregate report; no individual predictions or raw rows",
    }
    _write(output / "manifest.json", manifest)
    for name in variants:
        result = report["pooled_oof"][name]
        print(f"{name}: accuracy={result['accuracy']:.5f}; balanced={result['balanced_accuracy']:.5f}; auc={result['roc_auc']:.5f}; brier={result['brier']:.5f}")
    print("Elapsed seconds:", report["elapsed_seconds"], "warnings:", report["convergence_warnings"])
    return report


def main():
    parser = argparse.ArgumentParser(description="V3 фиксированный MLP-ансамбль")
    parser.add_argument("--synthetic", action="store_true")
    parser.add_argument("--run-id", default=RESULT_REAL)
    args = parser.parse_args()
    if args.synthetic and args.run_id == RESULT_REAL:
        raise ValueError("Синтетический run должен иметь отдельный ID.")
    run_experiment(args.run_id, synthetic=args.synthetic)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
