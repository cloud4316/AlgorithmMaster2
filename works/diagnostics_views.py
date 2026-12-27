"""Демонстрационная web-диагностика, исключительно synthetic in-memory отчёты."""
from __future__ import annotations

import hashlib
import json
import re
import uuid

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import Http404, HttpResponse
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods

from .ml_views import _artifacts, _guarded, _lock, _workspace, _put_json

RUN_ID = re.compile(r"[a-f0-9]{32}")
REPORT_LIMIT = 1024 * 1024
MAX_RUNS = 3


def _owner_roots(request):
    if not getattr(settings, "VKR_DEMO", False):
        raise Http404
    # Existing role/active checks, owner-specific local artifact root.
    return _workspace(request), _artifacts(request)


def _own_run(root, run_id):
    if not isinstance(run_id, str) or not RUN_ID.fullmatch(run_id):
        raise Http404
    stage = _guarded(root / ("diagnostic_" + run_id))
    if not stage.is_dir():
        raise Http404
    return stage


def _bounded(path):
    path = _guarded(path)
    if not path.is_file() or path.stat().st_size > REPORT_LIMIT:
        raise Http404
    content = path.read_bytes()
    if len(content) > REPORT_LIMIT:
        raise Http404
    return content


def _digest(content):
    return hashlib.sha256(content).hexdigest()


def _load(stage, run_id):
    try:
        # Owner-scoped path only; files created from an in-memory synthetic fixture.
        # Manifest checks accidental corruption, not arbitrary local adversary.
        manifest = json.loads(_bounded(stage / "diagnostics_manifest.json"))
        raw = _bounded(stage / "report.json")
        if (manifest.get("run_id") != run_id or manifest.get("synthetic_only") is not True
            or manifest.get("report_sha256") != _digest(raw)):
            raise Http404
        report = json.loads(raw)
        if report.get("format") != 1 or report.get("mode") != "synthetic_demo":
            raise Http404
        return report
    except (OSError, ValueError, TypeError, AttributeError):
        raise Http404 from None


def _runs(root):
    results = []
    for path in root.iterdir():
        name = path.name
        if not name.startswith("diagnostic_"):
            continue
        run_id = name.removeprefix("diagnostic_")
        if not RUN_ID.fullmatch(run_id) or not path.is_dir() or path.is_symlink():
            continue
        try:
            stage = _own_run(root, run_id)
            _load(stage, run_id)
            results.append(run_id)
        except (Http404, PermissionDenied):
            # Incomplete or corrupted local run is not exposed.
            continue
    return sorted(results)


@login_required
@never_cache
@require_http_methods(["GET", "POST"])
def dashboard(request):
    local, root = _owner_roots(request)
    if request.method == "POST":
        if request.POST.get("action") != "synthetic":
            return HttpResponse("Неизвестная операция.", status=400)
        try:
            with _lock(local):
                if len([p for p in root.iterdir() if p.name.startswith("diagnostic_")]) >= MAX_RUNS:
                    raise ValueError("limit")
                from ml_service.diagnostics.demo import demo_report
                from ml_service.diagnostics.reports import write_reports
                run_id = uuid.uuid4().hex
                report = demo_report()
                stage = write_reports(report, run_id, destination_root=root)
                raw = _bounded(stage / "report.json")
                _put_json(stage / "diagnostics_manifest.json", {
                    "run_id": run_id, "synthetic_only": True, "report_sha256": _digest(raw),
                })
            messages.success(request, "Синтетическая диагностика выполнена.")
            return redirect("ml_diagnostics_run", run_id=run_id)
        except (OSError, ValueError, ImportError, RuntimeError):
            messages.error(request, "Диагностика не выполнена: проверьте локальные зависимости, лимит или текущую операцию.")
    return render(request, "works/ml_diagnostics.html", {"runs": _runs(root), "max_runs": MAX_RUNS})


@login_required
@never_cache
@require_GET
def detail(request, run_id):
    _, root = _owner_roots(request)
    report = _load(_own_run(root, run_id), run_id)
    return render(request, "works/ml_diagnostics.html", {
        "runs": _runs(root), "max_runs": MAX_RUNS, "run_id": run_id, "report": report,
        "review_signals": [x for x in report["drift"]["features"] if x.get("signal") == "consider_review"],
    })


@login_required
@never_cache
@require_GET
def export(request, run_id, kind):
    _, root = _owner_roots(request)
    report = _load(_own_run(root, run_id), run_id)
    if kind == "json":
        response = HttpResponse(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False),
                                content_type="application/json; charset=utf-8")
    elif kind == "html":
        from ml_service.diagnostics.reports import html_report
        response = HttpResponse(html_report(report), content_type="text/html; charset=utf-8")
    else:
        raise Http404
    response["Content-Disposition"] = f'attachment; filename="algorithm_diagnostics_synthetic.{kind}"'
    response["Content-Security-Policy"] = "default-src 'none'; style-src 'unsafe-inline'; sandbox"
    return response
