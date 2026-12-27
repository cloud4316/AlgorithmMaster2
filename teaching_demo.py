"""Isolated synthetic teaching demonstration. No production settings or DB."""
import argparse, json, os, secrets, sys
from pathlib import Path
BASE = Path(__file__).resolve().parent
DEMO = BASE / "_teaching_demo"
MARKER = "AlgorithmMaster synthetic teaching demo v1\n"
ACCOUNTS = (("demo_admin", "Администратор", True, True),
            ("demo_teacher", "Преподаватель", True, False),
            ("demo_student", "Студент", False, False))

def safe(path):
    if path.absolute() != path.resolve() or path.is_symlink() or getattr(path, "is_junction", lambda: False)():
        raise RuntimeError("Demo path must not use a link or junction")
    return path

def prepare():
    safe(DEMO)
    marker = safe(DEMO / "DEMO_ONLY.txt")
    if DEMO.exists() and not marker.exists() and any(DEMO.iterdir()):
        raise RuntimeError("Refusing non-demo directory")
    DEMO.mkdir(exist_ok=True)
    if not marker.exists():
        marker.write_text(MARKER, encoding="utf-8")
    elif marker.read_text(encoding="utf-8") != MARKER:
        raise RuntimeError("Unrecognized demo marker")
    for name in ("demo.sqlite3", "demo.sqlite3-wal", "demo.sqlite3-shm", "demo.sqlite3-journal", "demo_secret.txt", "demo_accounts.json"):
        safe(DEMO / name)
    key = DEMO / "demo_secret.txt"
    if not key.exists():
        with key.open("x", encoding="utf-8") as f:
            f.write(secrets.token_urlsafe(64))
    os.environ["TEACHING_DEMO_SECRET_KEY"] = key.read_text(encoding="utf-8").strip()
    os.environ["DJANGO_SETTINGS_MODULE"] = "education_demo.settings"
    os.environ.pop("RUN_MAIN", None)
    sys.dont_write_bytecode = True

def init_demo():
    from django.conf import settings
    from django.contrib.auth import get_user_model
    from django.core.management import call_command
    from django.db import transaction
    if not settings.TEACHING_DEMO or Path(settings.DATABASES["default"]["NAME"]).resolve() != (DEMO / "demo.sqlite3").resolve():
        raise RuntimeError("Refusing non-demo database")
    call_command("migrate", interactive=False, verbosity=0)
    user_model = get_user_model()
    expected = {a[0] for a in ACCOUNTS}
    if user_model.objects.exclude(username__in=expected).exists():
        raise RuntimeError("Unexpected users in demo database")
    cred_file = DEMO / "demo_accounts.json"
    if cred_file.exists():
        creds = json.loads(cred_file.read_text(encoding="utf-8"))
        flags = {u.username: (u.first_name, u.last_name, u.is_staff, u.is_superuser, u.is_active) for u in user_model.objects.all()}
        allowed = {username: (role, "Демо", staff, admin, True) for username, role, staff, admin in ACCOUNTS}
        if set(creds) != expected or flags != allowed:
            raise RuntimeError("Unexpected demo account set or role flags")
        return
    if user_model.objects.exists():
        raise RuntimeError("Account file missing; refusing password reset")
    creds = {}
    with transaction.atomic():
        for username, role, staff, admin in ACCOUNTS:
            password = secrets.token_urlsafe(18)
            user_model.objects.create_user(username=username, first_name=role, last_name="Демо",
                                           password=password, is_staff=staff, is_superuser=admin)
            creds[username] = {"role": role, "password": password}
    with cred_file.open("x", encoding="utf-8") as f:
        json.dump(creds, f, ensure_ascii=False, indent=2)
    print("Three fictional credentials generated locally. See _teaching_demo/demo_accounts.json; do not publish.")

def main():
    parser = argparse.ArgumentParser(description="AlgorithmMaster synthetic teaching demo")
    parser.add_argument("command", nargs="?", choices=("init-demo", "check", "test", "runserver"), default="runserver")
    parser.add_argument("--port", type=int, default=8767)
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        parser.error("port must be 1024–65535")
    prepare()
    import django
    django.setup()
    from django.core.management import call_command
    if args.command == "test":
        call_command("test", "education_demo", interactive=False, verbosity=2)
    elif args.command == "check":
        call_command("check")
    else:
        init_demo()
        if args.command == "runserver":
            print(f"Teaching demo: http://127.0.0.1:{args.port}/ (loopback only)")
            call_command("runserver", f"127.0.0.1:{args.port}", use_reloader=False)

if __name__ == "__main__":
    main()
