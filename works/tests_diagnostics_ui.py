"""Проверка синтетического интерфейса в существующей изолированной auth-БД."""
import json
from pathlib import Path
import secrets
import uuid

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import Client, TestCase, override_settings
from django.urls import reverse


class DiagnosticsWebTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.teacher = User.objects.create_user(username="diagnostic_teacher", password=secrets.token_urlsafe(24), is_staff=True)
        cls.other = User.objects.create_user(username="diagnostic_other", password=secrets.token_urlsafe(24), is_staff=True)
        cls.admin = User.objects.create_user(username="diagnostic_admin", password=secrets.token_urlsafe(24), is_staff=True, is_superuser=True)
        cls.student = User.objects.create_user(username="diagnostic_student", password=secrets.token_urlsafe(24))

    def setUp(self):
        root = Path(settings.BASE_DIR) / "ml_service"
        ident = "diagnostic_ui_test_" + uuid.uuid4().hex
        self.local = root / "local_data" / ident
        self.artifacts = root / "artifacts" / ident
        self.config = override_settings(VKR_ML_ROOT=self.local, VKR_ARTIFACT_ROOT=self.artifacts)
        self.config.enable()
        self.addCleanup(self.config.disable)
        self.url = reverse("ml_diagnostics")

    def _create(self):
        reply = self.client.post(self.url, {"action": "synthetic"})
        self.assertEqual(reply.status_code, 302)
        stage = reply.url.rstrip("/").split("/")[-1]
        return stage, reply.url

    def test_auth_roles_and_navigation(self):
        self.assertEqual(self.client.get(self.url).status_code, 302)
        self.client.force_login(self.student)
        self.assertEqual(self.client.get(self.url).status_code, 403)
        self.assertEqual(self.client.post(self.url, {"action": "synthetic"}).status_code, 403)
        self.assertFalse(self.local.exists())
        for user in (self.teacher, self.admin):
            self.client.force_login(user)
            self.assertContains(self.client.get(self.url), "Диагностика модели")
            self.assertContains(self.client.get(reverse("ml_dashboard")), self.url)

    def test_post_csrf_enforced(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.teacher)
        self.assertEqual(client.post(self.url, {"action": "synthetic"}).status_code, 403)
        self.assertFalse(self.artifacts.exists())

    def test_reject_unknown_action(self):
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.post(self.url, {"action": "upload", "data": "ignored"}).status_code, 400)

    def test_actual_generation_exports_and_isolation(self):
        self.client.force_login(self.teacher)
        run_id, url = self._create()
        detail = self.client.get(url)
        self.assertContains(detail, "Семантические проверки пройдены")
        self.assertContains(detail, "Сдвиг распределений")
        self.assertContains(detail, "Карточка модели")
        self.assertContains(detail, "СИНТЕТИЧЕСКИЕ ДАННЫЕ")
        self.assertNotContains(detail, "student_key")
        self.assertNotContains(detail, "dataset_sha256")
        json_url = reverse("ml_diagnostics_export", kwargs={"run_id": run_id, "kind": "json"})
        html_url = reverse("ml_diagnostics_export", kwargs={"run_id": run_id, "kind": "html"})
        response = self.client.get(json_url)
        self.assertEqual(response.status_code, 200)
        report = response.json()
        self.assertEqual(report["mode"], "synthetic_demo")
        self.assertEqual(report["quality"]["rows"], 960)
        self.assertEqual(report["split"]["outer"]["group_overlap"], 0)
        self.assertIn("attachment", response.headers["Content-Disposition"])
        html = self.client.get(html_url)
        self.assertEqual(html.status_code, 200)
        self.assertIn("default-src 'none'", html.headers["Content-Security-Policy"])
        self.assertNotContains(html, "student_key")
        self.assertFalse((self.local / str(self.teacher.pk) / "dataset.csv").exists())
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.get(json_url).status_code, 404)
        self.assertEqual(self.client.get(html_url).status_code, 404)
        self.assertNotContains(self.client.get(self.url), run_id)
        self.client.force_login(self.student)
        self.assertEqual(self.client.get(json_url).status_code, 403)

    def test_tampered_report_rejected(self):
        self.client.force_login(self.teacher)
        run_id, url = self._create()
        stage = self.artifacts / str(self.teacher.pk) / ("diagnostic_" + run_id)
        path = stage / "report.json"
        report = json.loads(path.read_text(encoding="utf-8"))
        report["quality"]["rows"] = 1
        path.write_text(json.dumps(report), encoding="utf-8")
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.get(reverse("ml_diagnostics_export", kwargs={"run_id": run_id, "kind": "json"})).status_code, 404)

    def test_lock_and_limit(self):
        self.client.force_login(self.teacher)
        self.client.get(self.url)
        root = self.local / str(self.teacher.pk)
        lock = root / "experiment.lock"
        lock.write_text("synthetic lock", encoding="utf-8")
        self.assertContains(self.client.post(self.url, {"action": "synthetic"}), "Диагностика не выполнена")
        self.assertTrue(lock.exists())
        lock.unlink()
        for _ in range(3):
            self._create()
        self.assertContains(self.client.post(self.url, {"action": "synthetic"}), "Диагностика не выполнена")

    def test_invalid_export_kind_and_id(self):
        self.client.force_login(self.teacher)
        run_id, _ = self._create()
        self.assertEqual(self.client.get(reverse("ml_diagnostics_export", kwargs={"run_id": run_id, "kind": "pickle"})).status_code, 404)
        self.assertEqual(self.client.get(reverse("ml_diagnostics_run", kwargs={"run_id": "not-a-run"})).status_code, 404)
