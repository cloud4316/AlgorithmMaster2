"""Точка входа локальной демонстрации интеллектуального сервиса.
Автор: Иванников Алексей Антонович.
Тема ВКР: «Разработка интеллектуальной веб-платформы для обучения
с автоматической проверкой заданий на основе методов искусственного
интеллекта и анализа данных успеваемости».
"""
import argparse
import json
import os
import secrets
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
DEMO = BASE / "_vkr_demo"
MARKER = "AlgorithmMaster isolated demo v1\n"
ACCOUNTS = [
    ("demo_admin", "Администратор", True, True),
    ("demo_teacher", "Преподаватель", True, False),
    ("demo_student", "Студент", False, False),
]


def safe_path(path):
    if path.absolute() != path.resolve() or path.is_symlink() or getattr(path, "is_junction", lambda: False)():
        raise RuntimeError("Путь демонстрации не должен быть ссылкой или перенаправлением.")
    return path


def prepare():
    safe_path(DEMO)
    # Git does not track empty runtime directories; create them locally.
    ml_root = safe_path(BASE / "ml_service")
    for directory in ("local_data", "artifacts"):
        path = safe_path(ml_root / directory)
        path.mkdir(exist_ok=True)
    marker = safe_path(DEMO / "DEMO_ONLY.txt")
    if DEMO.exists() and not marker.exists() and any(DEMO.iterdir()):
        raise RuntimeError("Папка демонстрации существует, но не отмечена как изолированная.")
    DEMO.mkdir(exist_ok=True)
    if not marker.exists():
        marker.write_text(MARKER, encoding="utf-8")
    elif marker.read_text(encoding="utf-8") != MARKER:
        raise RuntimeError("Неизвестная версия демонстрационной папки.")
    for name in ("demo.sqlite3", "demo_secret.txt", "demo_accounts.json", "experiments", "static", "upload_tmp"):
        safe_path(DEMO / name)
    (DEMO / "static").mkdir(exist_ok=True)
    (DEMO / "upload_tmp").mkdir(exist_ok=True)
    keyfile = DEMO / "demo_secret.txt"
    if not keyfile.exists():
        with keyfile.open("x", encoding="utf-8") as file:
            file.write(secrets.token_urlsafe(64))
    os.environ["VKR_DEMO_SECRET_KEY"] = keyfile.read_text(encoding="utf-8").strip()
    os.environ["DJANGO_SETTINGS_MODULE"] = "algorithm_site.vkr_demo_settings"
    os.environ["DISABLE_AUTO_POOL"] = "1"
    os.environ.pop("RUN_MAIN", None)
    sys.dont_write_bytecode = True


def init_demo():
    from django.core.management import call_command
    from django.contrib.auth import get_user_model
    from django.db import transaction
    from django.conf import settings
    if not getattr(settings, "VKR_DEMO", False) or Path(settings.DATABASES["default"]["NAME"]).resolve() != (DEMO / "demo.sqlite3").resolve():
        raise RuntimeError("Отказ: БД не является демонстрационной.")
    call_command("migrate", interactive=False, verbosity=0)
    User = get_user_model()
    expected = {name for name, *_ in ACCOUNTS}
    if User.objects.exclude(username__in=expected).exists():
        raise RuntimeError("Неизвестные пользователи в демонстрационной БД. Изменения не внесены.")
    cred = DEMO / "demo_accounts.json"
    if cred.exists():
        data = json.loads(cred.read_text(encoding="utf-8"))
        if set(data) != expected or set(User.objects.values_list("username", flat=True)) != expected:
            raise RuntimeError("Набор демонстрационных учётных записей не совпадает. Проверьте копию.")
        print("Демонстрационные учётные записи уже созданы:", cred)
        return
    data = {}
    with transaction.atomic():
        for username, role, staff, superuser in ACCOUNTS:
            password = secrets.token_urlsafe(18)
            user, _ = User.objects.get_or_create(username=username)
            user.first_name = role
            user.last_name = "Демо"
            user.is_staff = staff
            user.is_superuser = superuser
            user.is_active = True
            user.set_password(password)
            user.save()
            data[username] = {"role": role, "password": password}
    # Только вымышленные локальные данные. Никогда не добавлять файл
    # с демонстрационными паролями в публичный репозиторий.
    with cred.open("x", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
    print("Три демонстрационные учётные записи сохранены локально:", cred)


def main():
    parser = argparse.ArgumentParser(description="Изолированная демонстрация AlgorithmMaster")
    parser.add_argument("command", nargs="?", choices=["init-demo", "runserver", "check", "test"], default="runserver")
    parser.add_argument("--port", type=int, default=8766)
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        parser.error("Допустимый порт: 1024—65535")
    prepare()
    import django
    django.setup()
    from django.core.management import call_command
    if args.command == "test":
        call_command("test", "works.tests_ml_ui", "works.tests_diagnostics_ui", verbosity=2, interactive=False)
    elif args.command == "check":
        call_command("check")
    else:
        init_demo()
        if args.command == "runserver":
            print(f"Демонстрация: http://127.0.0.1:{args.port}/ (только этот компьютер)")
            call_command("runserver", f"127.0.0.1:{args.port}", use_reloader=False)


if __name__ == "__main__":
    main()
