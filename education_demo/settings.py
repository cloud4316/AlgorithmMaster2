"""Independent settings; production configuration and works app never imported."""
import os
from pathlib import Path
BASE_DIR = Path(__file__).resolve().parent.parent
DEMO_ROOT = BASE_DIR / "_teaching_demo"
TEACHING_DEMO = True
SECRET_KEY = os.environ.get("TEACHING_DEMO_SECRET_KEY", "")
if len(SECRET_KEY) < 48:
    raise RuntimeError("Use teaching_demo.py")
DEBUG = False
ALLOWED_HOSTS = ["127.0.0.1", "localhost", "testserver"]
ROOT_URLCONF = "education_demo.urls"
INSTALLED_APPS = ["django.contrib.auth","django.contrib.contenttypes","django.contrib.sessions",
    "django.contrib.messages","django.contrib.staticfiles","education_demo.apps.EducationDemoConfig"]
MIDDLEWARE = ["django.middleware.security.SecurityMiddleware","whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware","django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware","django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware","django.middleware.clickjacking.XFrameOptionsMiddleware",
    "education_demo.middleware.DemoHeaders"]
WHITENOISE_USE_FINDERS = True
STATIC_URL = "/static/"
STATICFILES_DIRS = []  # Only this app's vetted static directory.
DATABASES = {"default": {"ENGINE":"django.db.backends.sqlite3","NAME":DEMO_ROOT/"demo.sqlite3","TEST":{"NAME":":memory:"}}}
TEMPLATES = [{"BACKEND":"django.template.backends.django.DjangoTemplates","DIRS":[],"APP_DIRS":True,
    "OPTIONS":{"context_processors":["django.template.context_processors.request",
    "django.contrib.auth.context_processors.auth","django.contrib.messages.context_processors.messages"]}}]
AUTHENTICATION_BACKENDS = ["django.contrib.auth.backends.ModelBackend"]
LANGUAGE_CODE = "ru-ru"
TIME_ZONE = "Europe/Moscow"
USE_I18N = True
USE_TZ = True
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
LOGIN_URL = "edu_login"
LOGIN_REDIRECT_URL = "edu_home"
LOGOUT_REDIRECT_URL = "edu_login"
SESSION_COOKIE_NAME = "algorithm_teaching_demo_session"
CSRF_COOKIE_NAME = "algorithm_teaching_demo_csrf"
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Strict"
CSRF_COOKIE_SAMESITE = "Strict"
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
SECURE_REFERRER_POLICY = "same-origin"
DATA_UPLOAD_MAX_MEMORY_SIZE = 64 * 1024
DATA_UPLOAD_MAX_NUMBER_FIELDS = 20
EMAIL_BACKEND = "django.core.mail.backends.dummy.EmailBackend"
