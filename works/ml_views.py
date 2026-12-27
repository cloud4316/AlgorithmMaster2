"""Локальный интерфейс воспроизводимого ML-эксперимента.
Автор ВКР: Иванников Алексей Антонович.
Тема: интеллектуальная веб-платформа для обучения с автоматической
проверкой заданий на основе методов ИИ и анализа данных успеваемости.
"""
import contextlib
import csv
import json
import logging
import math
import os
import re
import uuid
from pathlib import Path

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import FileResponse, HttpResponse
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_GET

logger = logging.getLogger(__name__)
MAX_CSV_BYTES = 5 * 1024 * 1024
MAX_RUNS = 12
RUN_ID = re.compile(r"[a-f0-9]{32}")
MODEL_FILES = {
    "mlp": ("model.joblib", "MLP — основная нейронная сеть"),
    "random_forest": ("model3.joblib", "Random Forest — ансамбль деревьев"),
    "dummy": ("model1.joblib", "Dummy — базовый алгоритм"),
    "logistic": ("model2.joblib", "Логистическая регрессия"),
    "gradient_boosting": ("model4.joblib", "Градиентный бустинг"),
}
FEATURE_LABELS = {
    "prior_submissions": "Предыдущие отправки, шт.",
    "prior_same_work_submissions": "Предыдущие отправки этой работы, шт.",
    "prior_distinct_works": "Различные работы ранее, шт.",
    "submissions_1d": "Отправки за 1 день, шт.",
    "submissions_7d": "Отправки за 7 дней, шт.",
    "submissions_30d": "Отправки за 30 дней, шт.",
    "hours_since_last_submission": "Часов с последней отправки",
    "prior_auto_checks": "Предыдущие автопроверки, шт.",
    "prior_auto_mean_score": "Средний балл автопроверок (0–100)",
    "prior_auto_last_score": "Последний балл автопроверки (0–100)",
    "prior_same_work_checks": "Автопроверки этой работы, шт.",
    "prior_same_work_mean_score": "Средний балл этой работы (0–100)",
    "prior_quiz_attempts": "Предыдущие попытки тестов, шт.",
    "prior_quiz_mean_score": "Средний балл тестов",
    "prior_quiz_pass_rate": "Доля пройденных тестов (0–1)",
    "quiz_attempts_7d": "Попытки тестов за 7 дней, шт.",
    "pageviews_1d": "Просмотры за 1 день, шт.",
    "pageviews_7d": "Просмотры за 7 дней, шт.",
    "pageviews_30d": "Просмотры за 30 дней, шт.",
    "session_starts_7d": "Сессии за 7 дней, шт.",
    "session_starts_30d": "Сессии за 30 дней, шт.",
}


class DemoUploadLimitMiddleware:
    """До CSRF и разбора multipart ограничивает локальные запросы демо."""
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.method == "POST" and request.path.startswith("/teacher/ml/"):
            try:
                size = int(request.META.get("CONTENT_LENGTH") or "0")
            except ValueError:
                return HttpResponse("Некорректный размер запроса.", status=400)
            if size < 0 or size > MAX_CSV_BYTES + 512 * 1024:
                return HttpResponse("Размер запроса превышает допустимый.", status=413)
        return self.get_response(request)


def _guarded(path):
    path = Path(path).absolute()
    if path.resolve() != path or path.is_symlink() or getattr(path, "is_junction", lambda: False)():
        raise PermissionDenied("Недопустимый каталог экспериментов.")
    return path


def _workspace(request):
    if not request.user.is_authenticated or not request.user.is_active or not request.user.is_staff:
        raise PermissionDenied("Доступ к экспериментам есть только у преподавателя и администратора.")
    root = _guarded(getattr(settings, "VKR_ML_ROOT", Path(settings.BASE_DIR) / "ml_service" / "local_data" / "vkr_app"))
    root.mkdir(exist_ok=True, parents=True)
    workspace = _guarded(root / str(int(request.user.pk)))
    workspace.mkdir(exist_ok=True)
    return workspace


def _artifacts(request):
    root = _guarded(getattr(settings, "VKR_ARTIFACT_ROOT", Path(settings.BASE_DIR) / "ml_service" / "artifacts" / "vkr_app"))
    root.mkdir(exist_ok=True, parents=True)
    workspace = _guarded(root / str(int(request.user.pk)))
    workspace.mkdir(exist_ok=True)
    return workspace


def _api():
    # Отложенный импорт: основная образовательная платформа не зависит
    # от наличия научных библиотек до открытия ML-модуля.
    from ml_service import api
    return api


def _put_json(path, value):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
    tmp.replace(path)


def _get_json(path):
    try:
        if path.is_file() and path.stat().st_size <= 1024 * 1024 and _guarded(path):
            return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        pass
    return {}


@contextlib.contextmanager
def _lock(workspace):
    # Один изменяющий эксперимент на аккаунт. O_EXCL защищает и от
    # одновременных запросов разных процессов. Не удаляем чужой lock.
    lock = _guarded(workspace / "experiment.lock")
    fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    try:
        os.close(fd)
        yield
    finally:
        lock.unlink(missing_ok=True)


def _runs(workspace):
    result = []
    for path in workspace.iterdir():
        if not RUN_ID.fullmatch(path.name) or not path.is_dir() or path.is_symlink():
            continue
        if path.resolve() != path.absolute():
            continue
        report = _get_json(path / "ui_report.json")
        if isinstance(report, dict) and report.get("run_id") == path.name and (path / "model.joblib").is_file():
            result.append(report)
    return sorted(result, key=lambda x: x.get("created", ""), reverse=True)


def _metric_rows(report):
    metrics = report.get("metrics", {})
    if not isinstance(metrics, dict):
        return []
    candidate = metrics.get("models", metrics.get("results", metrics))
    if isinstance(candidate, list):
        candidate = {str(item.get("model", item.get("name", i))): item
                     for i, item in enumerate(candidate) if isinstance(item, dict)}
    if not isinstance(candidate, dict):
        return []
    rows = []
    for name, result in candidate.items():
        if not isinstance(result, dict):
            continue
        # Backend may keep measured evaluation metrics as a nested object.
        values = result.get("metrics", result)
        if not isinstance(values, dict):
            continue
        row = {"name": MODEL_FILES.get(name, ("", name))[1]}
        for key in ["accuracy", "balanced_accuracy", "f1", "roc_auc", "fit_seconds_including_cv"]:
            val = values.get(key)
            if isinstance(val, (float, int)) and math.isfinite(val):
                row[key] = round(val, 4)
        if len(row) > 1:
            rows.append(row)
    return rows


def _context(request, workspace, artifacts, api=None, prediction=None, values=None):
    info = {}
    ready = False
    if api is not None:
        try:
            if (workspace / "dataset.csv").is_file():
                info = api.validate_dataset(_guarded(workspace / "dataset.csv"))
            ready = True
        except (ValueError, OSError):
            pass
    runs = _runs(artifacts)
    active_state = _get_json(workspace / "active.json")
    current = active_state.get("run_id")
    active = next((r for r in runs if r["run_id"] == current), {})
    active_key = active_state.get("model_key", "mlp")
    if active_key not in MODEL_FILES:
        active = {}
        active_key = "mlp"
    features = list(getattr(api, "FEATURE_NAMES", [])) if api is not None else []
    values = values or {}
    return {
        "ml_layout": "works/ml_demo_base.html" if getattr(settings, "VKR_DEMO", False) else "works/base.html",
        "vkr_demo": getattr(settings, "VKR_DEMO", False), "demo_dataset_available": bool(api and hasattr(api, "make_demo_dataset")),
        "ready": ready, "dataset": info, "dataset_origin": _get_json(workspace / "dataset_info.json").get("origin", ""),
        "runs": runs, "active": active, "active_model": active_key,
        "model_options": [{"key": k, "label": v[1]} for k,v in MODEL_FILES.items()],
        "active_model_label": MODEL_FILES[active_key][1], "metric_rows": _metric_rows(runs[0]) if runs else [],
        "latest_metrics_json": json.dumps(runs[0].get("metrics", {}), indent=2, ensure_ascii=False) if runs else "",
        "features": [{"name": n, "label": FEATURE_LABELS.get(n, n), "value": values.get(n, "")} for n in features],
        "prediction": prediction, "max_csv_mib": MAX_CSV_BYTES // (1024*1024),
        "has_csv": bool(info), "max_runs": MAX_RUNS,
    }


@login_required
@never_cache
@require_http_methods(["GET", "POST"])
def dashboard(request):
    workspace = _workspace(request)
    artifacts = _artifacts(request)
    try:
        api = _api()
    except ImportError:
        messages.warning(request, "ML-модуль или его библиотеки не установлены. Проверьте requirements.txt.")
        return render(request, "works/ml_dashboard.html", _context(request, workspace, artifacts))
    if request.method == "GET":
        return render(request, "works/ml_dashboard.html", _context(request, workspace, artifacts, api))

    action = request.POST.get("action", "")
    values = {}
    try:
        with _lock(workspace):
            if action == "upload":
                uploaded = request.FILES.get("dataset")
                if not uploaded or not uploaded.name.lower().endswith(".csv"):
                    raise ValueError("csv_type")
                if uploaded.size > MAX_CSV_BYTES or uploaded.size == 0:
                    raise ValueError("csv_size")
                tmp = _guarded(workspace / ("upload-" + uuid.uuid4().hex + ".csv"))
                try:
                    written = 0
                    with tmp.open("xb") as out:
                        for chunk in uploaded.chunks():
                            written += len(chunk)
                            if written > MAX_CSV_BYTES:
                                raise ValueError("csv_size")
                            out.write(chunk)
                    info = api.validate_dataset(tmp)
                    tmp.replace(_guarded(workspace / "dataset.csv"))
                    _guarded(workspace / "dataset_metadata.json").unlink(missing_ok=True)
                    _put_json(workspace / "dataset_info.json", {"origin": "локальный CSV (происхождение требует подтверждения)", "sha256": info.get("sha256")})
                    messages.success(request, "Данные проверены и сохранены. Можно начать обучение.")
                finally:
                    tmp.unlink(missing_ok=True)
            elif action == "demo_dataset" and getattr(settings, "VKR_DEMO", False):
                if not hasattr(api, "make_demo_dataset"):
                    raise ValueError("demo_unavailable")
                tmp = _guarded(workspace / ("synthetic-" + uuid.uuid4().hex + ".csv"))
                try:
                    api.make_demo_dataset(tmp)
                    info = api.validate_dataset(tmp)
                    tmp.replace(_guarded(workspace / "dataset.csv"))
                    meta = _guarded(tmp.with_name(tmp.stem + "_metadata.json"))
                    meta.replace(_guarded(workspace / "dataset_metadata.json"))
                    _put_json(workspace / "dataset_info.json", {"origin": "синтетический демонстрационный набор", "sha256": info.get("sha256")})
                    messages.success(request, "Синтетический набор загружен. Не используйте его метрики в ВКР как результаты на реальных данных.")
                finally:
                    tmp.unlink(missing_ok=True)
                    _guarded(tmp.with_name(tmp.stem + "_metadata.json")).unlink(missing_ok=True)
            elif action == "train":
                dataset = _guarded(workspace / "dataset.csv")
                if not dataset.is_file():
                    raise ValueError("missing_csv")
                if len([p for p in artifacts.iterdir() if RUN_ID.fullmatch(p.name)]) >= MAX_RUNS:
                    raise ValueError("run_limit")
                info = api.validate_dataset(dataset)
                run_id = uuid.uuid4().hex
                stage = _guarded(artifacts / run_id)
                result = api.train_dataset(dataset, stage)
                model = _guarded(stage / "model.joblib")
                if Path(result["model_path"]).resolve() != model.resolve():
                    raise ValueError("model_path")
                api.load_local_model(model) # проверяем целостность до публикации локального результата
                from django.utils import timezone
                _put_json(stage / "ui_report.json", {
                    "run_id": run_id, "created": timezone.now().isoformat(),
                    "rows": info["rows"], "dataset_sha256": info.get("sha256", ""),
                    "origin": _get_json(workspace / "dataset_info.json").get("origin", ""),
                    "metrics": result["metrics"], "model_sha256": result.get("model_sha256", ""),
                })
                messages.success(request, "Обучение завершено. Метрики и локальная модель сохранены. Выберите модель и загрузите её для прогноза.")
            elif action == "load":
                run_id = request.POST.get("run_id", "")
                if not RUN_ID.fullmatch(run_id) or not any(r["run_id"] == run_id for r in _runs(artifacts)):
                    raise ValueError("unknown_run")
                model_key = request.POST.get("model_key", "mlp")
                if model_key not in MODEL_FILES:
                    raise ValueError("unknown_run")
                api.load_local_model(_guarded(artifacts / run_id / MODEL_FILES[model_key][0]))
                _put_json(workspace / "active.json", {"run_id": run_id, "model_key": model_key})
                messages.success(request, "Сохранённая локальная модель проверена и загружена для прогнозирования.")
            elif action == "sample_features":
                dataset = _guarded(workspace / "dataset.csv")
                api.validate_dataset(dataset)
                with dataset.open(encoding="utf-8-sig", newline="") as file:
                    row = next(csv.DictReader(file))
                values = {name: float(row[name]) for name in api.FEATURE_NAMES}
                messages.info(request, "Заполнены только входные признаки первой строки CSV. Это пример использования, не независимая оценка качества.")
                return render(request, "works/ml_dashboard.html", _context(request, workspace, artifacts, api, values=values))
            elif action == "predict":
                active_state = _get_json(workspace / "active.json")
                run_id = active_state.get("run_id", "")
                model_key = active_state.get("model_key", "mlp")
                if model_key not in MODEL_FILES:
                    raise ValueError("missing_model")
                if not isinstance(run_id, str) or not RUN_ID.fullmatch(run_id) or not any(r["run_id"] == run_id for r in _runs(artifacts)):
                    raise ValueError("missing_model")
                for name in api.FEATURE_NAMES:
                    raw = request.POST.get("feature_" + name, "")
                    val = float(raw.replace(",", "."))
                    if not math.isfinite(val):
                        raise ValueError("invalid_feature")
                    values[name] = val
                model = api.load_local_model(_guarded(artifacts / run_id / MODEL_FILES[model_key][0]))
                prediction = api.predict(model, values)
                probability = float(prediction["probability"])
                if not math.isfinite(probability) or not 0 <= probability <= 1:
                    raise ValueError("invalid_probability")
                prediction = {"model_label": MODEL_FILES[model_key][1], "probability_pct": round(probability * 100, 2), "label": "Вероятно успешное решение" if int(prediction["prediction"]) == 1 else "Есть риск неуспешного решения"}
                return render(request, "works/ml_dashboard.html", _context(request, workspace, artifacts, api, prediction, values))
            else:
                raise ValueError("unknown_action")
    except FileExistsError:
        messages.error(request, "Эксперимент уже выполняется или осталась блокировка. Повторите после завершения.")
    except (ValueError, OSError, KeyError, TypeError, RuntimeError) as err:
        # Не отражаем содержимое загруженного файла, пути, идентификаторы
        # учащихся или секреты в браузере либо в логах.
        key = str(err) if isinstance(err, ValueError) and str(err) in {
            "csv_type","csv_size","missing_csv","run_limit","unknown_run","missing_model","demo_unavailable"
        } else ""
        hints = {
            "csv_type": "Выберите CSV-файл.",
            "csv_size": "Размер CSV должен быть от 1 байта до 5 МиБ.",
            "missing_csv": "Сначала загрузите проверенный датасет.",
            "run_limit": "Достигнут лимит локальных экспериментов для этой учётной записи.",
            "unknown_run": "Выбранный эксперимент недоступен.",
            "missing_model": "Сначала загрузите сохранённую модель.",
            "demo_unavailable": "Синтетический набор ещё не доступен.",
        }
        messages.error(request, hints.get(key, "Операция не выполнена. Проверьте формат CSV, полноту признаков, допустимые числовые значения и наличие целостной модели."))
        logger.warning("ML experiment action failed: %s (%s)", action if action in ("upload","train","load","predict","demo_dataset","sample_features") else "unknown", type(err).__name__)
    return redirect("ml_dashboard")


@login_required
@never_cache
@require_GET
def download_dataset(request):
    workspace = _workspace(request)
    path = _guarded(workspace / "dataset.csv")
    if not path.is_file():
        raise PermissionDenied("Сохранённый датасет отсутствует.")
    return FileResponse(path.open("rb"), as_attachment=True, filename="solution_outcomes.csv", content_type="text/csv")
