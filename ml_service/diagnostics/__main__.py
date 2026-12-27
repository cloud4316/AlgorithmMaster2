"""CLI диагностики. Никаких внешних вызовов или изменения учебных записей."""
from __future__ import annotations

import argparse
from pathlib import Path

from ..api import load_local_model
from ..build_dataset import sha256_file
from .demo import demo_report
from .drift import drift_report
from .performance import performance_report
from .reports import write_reports
from .schema import ARTIFACT_ROOT, load_csv, quality_report, read_json, restricted_path
from .splits import audit_split


def local_audit(dataset_path, *, split_path=None, candidate_path=None, model_path=None, trust_model=False):
    data = load_csv(dataset_path)
    report = {
        "format": 1, "mode": "local_audit",
        "notice": "ЛОКАЛЬНЫЕ АГРЕГАТЫ. Не публиковать без согласования прав на данные.",
        "quality": quality_report(data),
        "model_card": {
            "model": "Модель не загружена.",
            "intended_use": "Проверка качества входных данных и воспроизводимости.",
            "not_intended_for": "Оценки, рейтинг студентов, автоматические решения.",
        },
    }
    if split_path:
        split_path = restricted_path(split_path, ARTIFACT_ROOT)
        report["split"] = audit_split(data, split_path)
        report["split"]["method"] = "Зафиксированное разбиение v1, ретроспективный аудит."
    invalid = bool(report["quality"]["range_error_cells"] or report["quality"]["semantic_warnings"])
    if candidate_path:
        candidate = load_csv(candidate_path)
        candidate_quality = quality_report(candidate)
        candidate_invalid = bool(candidate_quality["range_error_cells"] or candidate_quality["semantic_warnings"])
        if invalid or candidate_invalid:
            report["candidate_quality"] = candidate_quality
            report["blocked"] = "Диагностика drift блокируется: некорректные признаки."
        else:
            report["drift"] = drift_report(data, candidate)
    if model_path:
        if invalid:
            report["blocked"] = "Инференс блокируется: некорректные признаки."
            return report
        if not trust_model:
            raise ValueError("Joblib допускается только при доверии к локальному артефакту: --trust-local-model.")
        if not split_path or not report["split"]["passed"]:
            raise ValueError("Модель проверяется только на подтверждённом фиксированном разбиении.")
        model_path = restricted_path(model_path, ARTIFACT_ROOT)
        if model_path.parent != split_path.parent:
            raise ValueError("Модель и manifest разбиения должны относиться к одному run.")
        manifest = read_json(model_path.parent / "manifest.json", ARTIFACT_ROOT)
        if manifest.get("dataset_sha256") != data.digest or manifest.get("split_sha256") != sha256_file(split_path):
            raise ValueError("Модель не привязана к этому CSV и разбиению.")
        split = read_json(split_path, ARTIFACT_ROOT)
        model = load_local_model(model_path)
        report["performance"] = performance_report(data, split["outer_test"], model)
        report["model_card"] = {
            "model": manifest["files"][model_path.name]["model_name"],
            "intended_use": "Ретроспективная проверка фиксированного holdout; не новая независимая оценка.",
            "training": "Доверенный локальный артефакт v1, подтверждены dataset и split hash.",
            "not_intended_for": "Оценки, рейтинг студентов, автоматические решения.",
        }
    elif trust_model:
        raise ValueError("Флаг доверия имеет смысл только с --model.")
    return report


def main():
    parser = argparse.ArgumentParser(description="Агрегированная локальная диагностика AlgorithmMaster")
    commands = parser.add_subparsers(dest="command", required=True)
    demo = commands.add_parser("demo", help="Синтетический fixture; результаты не относятся к ВКР.")
    demo.add_argument("--run-id", required=True)
    audit = commands.add_parser("audit", help="Проверка локального CSV, без доступа к БД.")
    audit.add_argument("--dataset", required=True, type=Path)
    audit.add_argument("--candidate", type=Path)
    audit.add_argument("--split", type=Path)
    audit.add_argument("--model", type=Path)
    audit.add_argument("--trust-local-model", action="store_true")
    audit.add_argument("--run-id", required=True)
    args = parser.parse_args()
    if args.command == "demo":
        report = demo_report()
    else:
        report = local_audit(args.dataset, split_path=args.split, candidate_path=args.candidate,
                             model_path=args.model, trust_model=args.trust_local_model)
    path = write_reports(report, args.run_id)
    print("OK:", path.name, "report.json, report.html, metrics.csv")
    if report.get("blocked"):
        return 2
    if report.get("split") and not report["split"]["passed"]:
        return 2
    if report["quality"]["range_error_cells"] or report["quality"]["semantic_warnings"]:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
