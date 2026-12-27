"""Разрешены только вход, локальный интерфейс ML и выход."""
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import render, redirect
from django.http import HttpResponse
from django.templatetags.static import static
import logging
from django.urls import path
from django.views.decorators.cache import never_cache
from works import ml_views, diagnostics_views


@login_required
@never_cache
def home(request):
    return render(request, "works/ml_demo_home.html")


def _error(request, status, message):
    return render(request, "works/ml_demo_error.html", {"status": status, "message": message}, status=status)

def not_found(request, exception):
    return _error(request, 404, "Страница недоступна в изолированной демонстрации.")

def forbidden(request, exception):
    return _error(request, 403, "Недостаточно прав для этой операции.")

def server_error(request):
    return _error(request, 500, "Ошибка выполнения. Повторите операцию позже.")

def csrf_failure(request, reason=""):
    # Не записываем значения токенов, cookie, заголовки и содержимое формы.
    code = "cookie_missing" if "cookie not set" in reason.lower() else "origin" if "origin" in reason.lower() else "referer" if "referer" in reason.lower() else "token"
    logging.getLogger("django.security.csrf").warning("Demo login/action rejected: %s", code)
    return _error(request, 403, "Запрос отклонён проверкой CSRF. Откройте страницу заново и проверьте, что браузер принимает локальные cookie.")

handler404 = not_found
handler403 = forbidden
handler500 = server_error

urlpatterns = [
    path("favicon.ico", lambda request: redirect(static("works/favicon.png"))),
    path("", home, name="vkr_demo_home"),
    path("login/", LoginView.as_view(template_name="works/ml_demo_login.html"), name="vkr_demo_login"),
    path("logout/", LogoutView.as_view(), name="vkr_demo_logout"),
    path("teacher/ml/", ml_views.dashboard, name="ml_dashboard"),
    path("teacher/ml/dataset/", ml_views.download_dataset, name="ml_download_dataset"),
    path("teacher/ml/diagnostics/", diagnostics_views.dashboard, name="ml_diagnostics"),
    path("teacher/ml/diagnostics/<str:run_id>/", diagnostics_views.detail, name="ml_diagnostics_run"),
    path("teacher/ml/diagnostics/<str:run_id>/export/<str:kind>/", diagnostics_views.export, name="ml_diagnostics_export"),
]
