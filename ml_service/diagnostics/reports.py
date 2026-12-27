"""Экспорт только агрегированных отчётов. HTML автономный, без JS, сети и raw CSV."""
from __future__ import annotations

import csv
import html
import json
from pathlib import Path
import re

from .schema import ARTIFACT_ROOT, restricted_path


def _safe_cell(value):
    if value is None:
        return ""
    if isinstance(value, float):
        return f"{value:.6g}"
    if isinstance(value, bool):
        return "Да" if value else "Нет"
    if isinstance(value, (list, dict)):
        return json.dumps(value, ensure_ascii=False, allow_nan=False)
    value = str(value)
    # Excel formula injection; все поля формирует наш код, защита на случай расширения.
    if value.lstrip().startswith(("=", "+", "-", "@", "\t", "\r", "\n")):
        return "'" + value
    return value


def _escape(value):
    return html.escape(_safe_cell(value), quote=True)


def _table(items, cols):
    if not items:
        return "<p>Нет доступных показателей.</p>"
    header = "".join("<th>" + _escape(key) + "</th>" for key in cols)
    body = "".join("<tr>" + "".join("<td>" + _escape(row.get(key)) + "</td>" for key in cols) + "</tr>"
                   for row in items)
    return "<table><thead><tr>" + header + "</tr></thead><tbody>" + body + "</tbody></table>"


def _summary(mapping, keys=None):
    if keys is None:
        keys = mapping.keys()
    return _table([{"Показатель": k, "Значение": mapping.get(k)} for k in keys],
                  ("Показатель", "Значение"))


def _section(name, content):
    return "<section><h2>" + html.escape(name) + "</h2>" + content + "</section>"


def _notes(items):
    return "<ul>" + "".join("<li>" + html.escape(str(x)) + "</li>" for x in items) + "</ul>"


def html_report(report):
    quality = report["quality"]
    parts = [
        '<!doctype html><html lang="ru"><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        '<title>AlgorithmMaster: диагностика</title>',
        '<style>body{font-family:Arial,sans-serif;line-height:1.55;background:#eef2f4;color:#172524;margin:0}',
        'main{max-width:1120px;padding:24px;margin:auto}h1{font-size:28px}h2{font-size:20px}',
        'section{background:white;border:1px solid #d5dddd;border-radius:8px;padding:16px;margin:14px 0;overflow:auto}',
        'table{border-collapse:collapse;width:100%;font-size:13px;font-variant-numeric:tabular-nums}',
        'td,th{border-bottom:1px solid #dce5e3;padding:6px 8px;text-align:left;overflow-wrap:anywhere}',
        'th{background:#e5efeb;color:#172524} .notice{background:#fef3ce;border-left:5px solid #9a7415;padding:12px}',
        'footer{font-size:13px;color:#40514f}</style></head><body><main>',
        '<h1>AlgorithmMaster: локальная диагностика моделей</h1>',
        '<p class="notice">' + _escape(report["notice"]) + '</p>',
    ]
    content = _summary(quality, ("rows", "students", "distinct_days", "source_kind", "class_balance",
                                 "range_error_cells", "candidate_duplicate_rows", "identical_feature_rows",
                                 "group_coverage", "provenance"))
    content += _table(quality["feature_counts"], ("name", "coverage", "available", "missing_history",
                                                   "invalid_range", "non_finite", "median", "q1", "q3", "constant"))
    warnings = quality["semantic_warnings"]
    if warnings:
        content += "<h3>Семантические предупреждения</h3>" + _summary(warnings)
    content += _notes([quality["method_limit"]])
    parts.append(_section("Качество данных", content))
    if report.get("blocked"):
        parts.append(_section("Анализ остановлен", "<p>" + _escape(report["blocked"]) + "</p>"))
    if report.get("candidate_quality"):
        cq = report["candidate_quality"]
        parts.append(_section("Проверка кандидата", _summary(cq, ("rows", "students", "range_error_cells", "semantic_warnings"))))
    if report.get("split"):
        split = report["split"]
        content = _summary(split, ("passed", "method", "digest_match", "prospective_arises"))
        content += _summary(split["outer"])
        if split.get("inner_folds"):
            content += _table(split["inner_folds"], ("fold", "train_rows", "test_rows", "group_overlap",
                                                    "index_overlap", "train_has_both_classes", "test_has_both_classes"))
        if split.get("prospective"):
            content += "<h3>Временная проверка</h3>" + _summary(split["prospective"])
        if split.get("violations"):
            content += _notes(split["violations"])
        if split.get("limit"):
            content += _notes([split["limit"]])
        parts.append(_section("Контроль разбиения", content))
    if report.get("drift"):
        drift = report["drift"]
        content = _summary(drift, ("reference_rows", "candidate_rows", "reference_students",
                                   "candidate_students", "evaluated_features", "review_signals",
                                   "monitor_signals", "same_dataset"))
        content += _table(drift["features"], ("name", "suppressed", "psi", "js_divergence",
                                             "ks_distance", "missing_rate_delta", "signal", "reason"))
        content += _notes(drift["limitations"])
        parts.append(_section("Сдвиг распределений", content))
    if report.get("performance"):
        performance = report["performance"]
        if performance["suppressed"]:
            content = "<p>" + _escape(performance["reason"]) + "</p>"
        else:
            content = _summary(performance["overall"])
            cohorts = performance["cohorts"]
            if cohorts["suppressed"]:
                content += "<p>" + _escape(cohorts["reason"]) + "</p>"
            else:
                content += _table(cohorts["items"], ("cohort", "rows", "students", "accuracy",
                                                      "group_equal_weight_accuracy", "roc_auc", "brier"))
            content += _notes(performance["limitations"])
        content += "<p>" + _escape(performance["task_metrics"]) + "</p>"
        parts.append(_section("Контроль качества прогноза", content))
    if report.get("importance"):
        importance = report["importance"]
        if importance["suppressed"]:
            content = "<p>" + _escape(importance["reason"]) + "</p>"
        else:
            content = _summary(importance, ("synthetic_only", "baseline_roc_auc", "repeats", "permutable_fraction"))
            content += _table(importance["importance"], ("feature", "mean_auc_drop", "std_auc_drop"))
            content += _notes(importance["limitations"])
        parts.append(_section("Синтетическая интерпретация", content))
    parts.append(_section("Карточка модели", _summary(report["model_card"])))
    parts.append("<footer>Локальный агрегированный отчёт. Не является ведомостью или основанием для оценки.</footer></main></body></html>")
    return "".join(parts)


def csv_metrics(report):
    """Длинная таблица только числовых агрегатов и фиксированных текстовых категорий."""
    result = []
    def append(section, item, name, value):
        if isinstance(value, (float, int, bool)) or value is None:
            result.append((section, item, name, value))
    quality = report["quality"]
    for key in ("rows", "students", "range_error_cells", "candidate_duplicate_rows"):
        append("quality", "overall", key, quality[key])
    for feature in quality["feature_counts"]:
        for name, value in feature.items():
            append("quality_feature", feature["name"], name, value)
    for name, value in quality["semantic_warnings"].items():
        append("semantic_warning", "overall", name, value)
    if report.get("drift"):
        for feature in report["drift"]["features"]:
            if not feature["suppressed"]:
                for key in ("psi", "js_divergence", "ks_distance", "missing_rate_delta"):
                    append("drift", feature["name"], key, feature[key])
    if report.get("performance") and not report["performance"]["suppressed"]:
        for name, value in report["performance"]["overall"].items():
            append("performance", "overall", name, value)
        cohorts = report["performance"]["cohorts"]
        for cohort in cohorts.get("items", []):
            for name, value in cohort.items():
                append("cohort", cohort["cohort"], name, value)
    if report.get("importance") and not report["importance"]["suppressed"]:
        for feature in report["importance"]["importance"]:
            for name in ("mean_auc_drop", "std_auc_drop"):
                append("importance", feature["feature"], name, feature[name])
    return result


def write_reports(report, run_id, *, destination_root=None):
    if not isinstance(run_id, str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}", run_id):
        raise ValueError("Некорректный run-id; 1–64 символа [a-zA-Z0-9_-].")
    root = ARTIFACT_ROOT if destination_root is None else restricted_path(destination_root, ARTIFACT_ROOT)
    out = restricted_path(root / ("diagnostic_" + run_id), root, must_exist=False)
    # Подготовка всех форматов до записи. Существующий run не перезаписывается.
    doc = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    page = html_report(report)
    metrics = csv_metrics(report)
    out.mkdir(parents=True, exist_ok=False)
    (out / "report.json").write_text(doc, encoding="utf-8")
    (out / "report.html").write_text(page, encoding="utf-8")
    with (out / "metrics.csv").open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["section", "item", "metric", "value"])
        writer.writerows([_safe_cell(value) for value in row] for row in metrics)
    return out
