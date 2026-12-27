"""Исследовательская вторая итерация: прежний holdout строго исключён."""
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

from . import protocol as cfg
from .calibration import fit_on_training
from .metrics import evaluate, group_bootstrap

SCHEMA_VERSION = 1

def _versions():
    return {k: version(k) for k in ("numpy", "scikit-learn", "joblib", "threadpoolctl", "matplotlib")}

def _write_json(path, obj):
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")

def _draw_report(path, report):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    names = list(report["models"])
    display = ["Базовая", "Логистическая", "MLP", "Случайный лес"]
    x = np.arange(len(names))
    scores = [report["models"][k]["pooled_oof"]["optimized_threshold"]["accuracy"] for k in names]
    intervals = [report["models"][k]["group_bootstrap"]["intervals"]["accuracy"] for k in names]
    lo = [max(0, score - ci["low"]) for score, ci in zip(scores, intervals)]
    hi = [max(0, ci["high"] - score) for score, ci in zip(scores, intervals)]
    raw = [report["models"][k]["pooled_oof"]["raw"]["brier"] for k in names]
    cal = [report["models"][k]["pooled_oof"]["optimized_threshold"]["brier"] for k in names]
    fig, axes = plt.subplots(1, 2, figsize=(11.8, 5.2))
    axes[0].bar(x, scores, color="white", edgecolor="black", hatch="///")
    axes[0].errorbar(x, scores, yerr=np.asarray([lo, hi]), fmt="none", ecolor="black", capsize=4)
    for i, score in enumerate(scores):
        axes[0].text(i, score + hi[i] + 0.015, f"{100 * score:.1f}%", ha="center", fontsize=9)
    axes[0].axhline(0.7, color="0.35", linestyle="--", linewidth=1)
    axes[0].set_ylabel("Accuracy (train-only nested OOF)")
    axes[0].set_ylim(0, 1)
    axes[1].bar(x - 0.17, raw, 0.32, color="white", edgecolor="black", label="До калибровки")
    axes[1].bar(x + 0.17, cal, 0.32, color="0.65", edgecolor="black", hatch="..", label="После")
    axes[1].set_ylabel("Brier score (меньше — лучше)")
    axes[1].legend(loc="upper center", bbox_to_anchor=(0.5, 1.16), frameon=False, ncol=2, fontsize=9)
    for ax in axes:
        ax.set_xticks(x, display, rotation=22, ha="right")
        ax.grid(axis="y", alpha=0.25)
        ax.set_axisbelow(True)
    fig.suptitle("Исследовательская оценка — прежний holdout исключён", fontsize=13)
    fig.text(0.5, 0.017, "Групповая кросс-валидация на прежней train-части; не независимая новая проверка.",
             ha="center", fontsize=9)
    fig.tight_layout(rect=(0.02, 0.06, 0.98, 0.94))
    fig.savefig(path, dpi=160)
    plt.close(fig)

def _fold_metrics(model, threshold, X, y):
    raw, calibrated = model.probabilities(X)
    return raw, calibrated, {
        "raw": evaluate(y, raw, raw >= 0.5),
        "calibrated_fixed_threshold": evaluate(y, calibrated, calibrated >= 0.5),
        "calibrated_optimized_threshold": evaluate(y, calibrated, calibrated >= threshold),
    }

def _model_run(name, X, y, groups, outer, output, bootstrap_repeats, seed):
    raw = np.full(len(y), np.nan)
    p = np.full(len(y), np.nan)
    decisions = np.full(len(y), -1, dtype=int)
    fold_reports = []
    started = time.monotonic()
    with warnings.catch_warnings(record=True) as captured:
        warnings.simplefilter("always", category=ConvergenceWarning)
        for i, (tr, va) in enumerate(outer):
            model, threshold, details = fit_on_training(name, X[tr], y[tr], groups[tr], seed + i * 1000)
            r, c, fold_metrics = _fold_metrics(model, threshold, X[va], y[va])
            raw[va], p[va] = r, c
            decisions[va] = c >= threshold
            fold_reports.append({"fold": i + 1,
                                 "train_rows": len(tr), "validation_rows": len(va),
                                 "train_groups": len(set(groups[tr])), "validation_groups": len(set(groups[va])),
                                 "selection": details, "metrics": fold_metrics})
        if np.any(~np.isfinite(p)) or np.any(~np.isfinite(raw)) or np.any(decisions < 0):
            raise AssertionError("Пропуск в внешних OOF прогнозах.")
        # Модель для будущего исследования: fit только на прежней train-части.
        final_model, threshold, final_selection = fit_on_training(name, X, y, groups, seed + 9000)
        filename = f"{name}.joblib"
        model_path = output / filename
        joblib.dump({"estimator": final_model, "threshold": threshold, "feature_names": cfg.FEATURE_NAMES},
                    model_path, compress=3)
        # Проверка собственного локального артефакта сразу после записи.
        loaded = joblib.load(model_path)
        before = final_model.predict_proba(X[: min(20, len(X))])
        after = loaded["estimator"].predict_proba(X[: min(20, len(X))])
        if not np.array_equal(before, after):
            raise RuntimeError("Roundtrip вероятностей модели не совпал.")
        convergence = sum(issubclass(w.category, ConvergenceWarning) for w in captured)
    model_report = {
        "folds": fold_reports,
        "pooled_oof": {
            "raw": evaluate(y, raw, raw >= 0.5),
            "fixed_threshold": evaluate(y, p, p >= 0.5),
            "optimized_threshold": evaluate(y, p, decisions),
        },
        "group_bootstrap": group_bootstrap(y, p, decisions, groups, bootstrap_repeats, seed + 20000),
        "final_fit": final_selection,
        "convergence_warnings": convergence,
        "elapsed_seconds": time.monotonic() - started,
        "roundtrip_equal": True,
    }
    return model_report, {"file": filename, "sha256": cfg.sha(model_path), "size": model_path.stat().st_size}

def run_experiment(csv, previous_split, output_dir, *, synthetic=False):
    """Пишет только aggregate отчёт и доверенные локальные модели."""
    protocol_sha = cfg.verify_protocol()
    X, y, groups, data = cfg.load_research_data(csv, previous_split, synthetic=synthetic)
    outer = cfg.grouped_folds(y, groups, cfg.OUTER_FOLDS, cfg.SEED)
    output = cfg.checked_output(output_dir)
    output.mkdir(parents=True, exist_ok=False)
    report = {
        "schema_version": SCHEMA_VERSION,
        "protocol_sha256": protocol_sha,
        "data": data,
        "seed": cfg.SEED,
        "outer_folds": cfg.OUTER_FOLDS,
        "inner_folds": cfg.INNER_FOLDS,
        "versions": _versions(),
        "threshold_objective": "train-OOF balanced accuracy",
        "scope": "synthetic demonstration" if synthetic else "exploratory internal validation; prior holdout excluded",
        "limitations": [
            "The original holdout was not used for this experiment.",
            "No new independent student cohort is available.",
            "OOF bootstrap quantifies variability conditional on fixed predictions.",
            "Do not interpret probabilities as grades or high-stakes recommendations.",
        ],
        "models": {},
    }
    models = {}
    started = time.monotonic()
    with threadpool_limits(limits=1):
        for name in cfg.MODEL_NAMES:
            result, artifact = _model_run(name, X, y, groups, outer, output,
                                          cfg.BOOTSTRAP_REPEATS, cfg.SEED + 100)
            report["models"][name] = result
            models[name] = artifact
            row = result["pooled_oof"]["optimized_threshold"]
            print(f"{name}: accuracy={row['accuracy']:.4f}, auc={row['roc_auc']:.4f}, brier={row['brier']:.4f}",
                  flush=True)
    report["elapsed_seconds"] = time.monotonic() - started
    _write_json(output / "report.json", report)
    _draw_report(output / "comparison.png", report)
    manifest = {
        "schema_version": SCHEMA_VERSION,
        "protocol_sha256": protocol_sha,
        "versions": report["versions"],
        "models": models,
        "report_sha256": cfg.sha(output / "report.json"),
        "image_sha256": cfg.sha(output / "comparison.png"),
        "source_sha256": data["dataset_sha256"],
        "prior_split_sha256": data["prior_split_sha256"],
        "source_files": {name: cfg.sha(Path(__file__).with_name(name))
                         for name in ("run.py", "protocol.py", "metrics.py", "calibration.py", "trusted.py")},
        "privacy": "local trusted artifact; never load externally supplied joblib",
    }
    _write_json(output / "manifest.json", manifest)
    return report

def main(argv=None):
    parser = argparse.ArgumentParser(description="Групповая калибровка моделей AlgorithmMaster (исследование)")
    parser.add_argument("--csv", required=True, type=Path)
    parser.add_argument("--previous-split", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--synthetic", action="store_true", help="Явно синтетическая выборка")
    args = parser.parse_args(argv)
    run_experiment(args.csv, args.previous_split, args.output, synthetic=args.synthetic)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())

