"""Настройки локальной демонстрации ВКР: никакого импорта production settings."""
from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parent.parent
VKR_DEMO = True
VKR_DEMO_ROOT = BASE_DIR / "_vkr_demo"
VKR_ML_ROOT = BASE_DIR / "ml_service" / "local_data" / "vkr_demo"
VKR_ARTIFACT_ROOT = BASE_DIR / "ml_service" / "artifacts" / "vkr_demo"
SECRET_KEY = os.environ.get("VKR_DEMO_SECRET_KEY", "")
if len(SECRET_KEY) < 48:
    raise RuntimeError("Запускайте из main.py: требуется отдельный ключ демонстрации.")
DEBUG = False
ALLOWED_HOSTS = ["127.0.0.1", "localhost", "testserver"]
ROOT_URLCONF = "algorithm_site.vkr_demo_urls"
INSTALLED_APPS = [
    "django.contrib.auth", "django.contrib.contenttypes",
    "django.contrib.sessions", "django.contrib.messages", "django.contrib.staticfiles",
]
# Намеренно не включены works.apps.WorksConfig, фоновые авто-бэкапы,
# реальные модели учащихся, Ollama и старые внешние обработчики.
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "works.ml_views.DemoUploadLimitMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
WHITENOISE_USE_FINDERS = True
STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "works" / "static"]
STATIC_ROOT = VKR_DEMO_ROOT / "static"
MEDIA_ROOT = VKR_DEMO_ROOT / "media"
DATABASES = {"default": {
    "ENGINE": "django.db.backends.sqlite3",
    "NAME": VKR_DEMO_ROOT / "demo.sqlite3",
    "TEST": {"NAME": ":memory:"},
}}
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [BASE_DIR / "works" / "templates"], "APP_DIRS": True,
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.request",
        "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
    ]},
}]
AUTHENTICATION_BACKENDS = ["django.contrib.auth.backends.ModelBackend"]
LANGUAGE_CODE = "ru-ru"
TIME_ZONE = "Europe/Moscow"
USE_I18N = True
USE_TZ = True
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
LOGIN_URL = "vkr_demo_login"
LOGIN_REDIRECT_URL = "vkr_demo_home"
LOGOUT_REDIRECT_URL = "vkr_demo_login"
SESSION_COOKIE_NAME = "algorithm_vkr_demo_session"
CSRF_COOKIE_NAME = "algorithm_vkr_demo_csrf"
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Strict"
CSRF_COOKIE_SAMESITE = "Strict"
CSRF_FAILURE_VIEW = "algorithm_site.vkr_demo_urls.csrf_failure"
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
# Same-origin referrer keeps Chromium POST Origin valid; cross-origin referrers remain blocked.
SECURE_REFERRER_POLICY = "same-origin"
DATA_UPLOAD_MAX_MEMORY_SIZE = 64 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 6 * 1024 * 1024
FILE_UPLOAD_TEMP_DIR = VKR_DEMO_ROOT / "upload_tmp"
DATA_UPLOAD_MAX_NUMBER_FIELDS = 100
EMAIL_BACKEND = "django.core.mail.backends.dummy.EmailBackend"
