"""Локальные тесты интерфейса (только синтетическая БД и CSV)."""
import csv
import json
import uuid
import secrets
from pathlib import Path
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from ml_service import api


class MLWebTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.test_password = secrets.token_urlsafe(24)
        cls.admin = User.objects.create_user(username="synthetic_admin", password=cls.test_password, is_staff=True, is_superuser=True)
        cls.teacher = User.objects.create_user(username="synthetic_teacher", password=cls.test_password, is_staff=True)
        cls.student = User.objects.create_user(username="synthetic_student", password=cls.test_password)
        cls.other = User.objects.create_user(username="synthetic_other_teacher", password=cls.test_password, is_staff=True)

    def setUp(self):
        # Каждый тест сохраняет артефакты только в отдельном проверяемом
        # подкаталоге рабочей копии. DB TestCase = SQLite :memory:.
        root = Path(settings.BASE_DIR) / "ml_service"
        ident = "ui_test_" + uuid.uuid4().hex
        self.local = root / "local_data" / ident
        self.artifacts = root / "artifacts" / ident
        self.config = override_settings(VKR_ML_ROOT=self.local, VKR_ARTIFACT_ROOT=self.artifacts)
        self.config.enable()
        self.addCleanup(self.config.disable)
        self.url = reverse("ml_dashboard")

    def teacher_login(self):
        self.client.force_login(self.teacher)

    def test_demo_settings_never_use_real_db(self):
        self.assertTrue(settings.VKR_DEMO)
        self.assertIn("memory", str(settings.DATABASES["default"]["NAME"]))
        self.assertNotIn("works", settings.INSTALLED_APPS)

    def test_anonymous_redirect(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login/", response.url)
        self.assertFalse(self.local.exists())

    def test_student_cannot_read_or_write(self):
        self.client.force_login(self.student)
        self.assertEqual(self.client.get(self.url).status_code, 403)
        self.assertEqual(self.client.post(self.url, {"action":"demo_dataset"}).status_code, 403)
        self.assertEqual(self.client.get(reverse("ml_download_dataset")).status_code, 403)
        self.assertFalse(self.local.exists())

    def test_admin_and_teacher_can_login_and_see_module(self):
        for u in (self.teacher, self.admin):
            response = self.client.post(reverse("vkr_demo_login"), {"username":u.username,"password":self.test_password})
            self.assertEqual(response.status_code, 302)
            response = self.client.get(self.url)
            self.assertContains(response, "Модель прогноза успешности")
            self.assertContains(response, "Проверить и сохранить")
            self.client.logout()

    def test_csrf_required_for_post(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.teacher)
        response = client.post(self.url, {"action":"demo_dataset"})
        self.assertEqual(response.status_code, 403)

    def test_bad_csv_does_not_replace_valid(self):
        self.teacher_login()
        self.client.post(self.url, {"action":"demo_dataset"})
        path = self.local / str(self.teacher.pk) / "dataset.csv"
        before = path.read_bytes()
        reply = self.client.post(self.url, {"action":"upload","dataset":SimpleUploadedFile("invalid.csv", b"name,target\nJane,1\n")}, follow=True)
        self.assertContains(reply, "Операция не выполнена")
        self.assertEqual(path.read_bytes(), before)

    def test_upload_and_download_pseudonymized_csv(self):
        self.teacher_login()
        sample = self.local / "sample.csv"
        api.make_demo_dataset(sample)
        valid = sample.read_bytes()
        reply = self.client.post(self.url, {"action":"upload","dataset":SimpleUploadedFile("sample.csv",valid)}, follow=True)
        self.assertContains(reply, "Данные проверены и сохранены")
        saved = self.local / str(self.teacher.pk) / "dataset.csv"
        self.assertEqual(saved.read_bytes(), valid)
        self.assertEqual(api.validate_dataset(saved)["source_kind"],"local_csv_unverified")
        response = self.client.get(reverse("ml_download_dataset"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(b"".join(response.streaming_content),valid)
        response.close()
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(reverse("ml_download_dataset")).status_code,403)

    def test_invalid_load_and_predict_no_active_model(self):
        self.teacher_login()
        response = self.client.post(self.url,{"action":"load","run_id":"../model.joblib"},follow=True)
        self.assertContains(response,"Выбранный эксперимент недоступен")
        response = self.client.post(self.url,{"action":"predict"},follow=True)
        self.assertContains(response,"Сначала загрузите сохранённую модель")

    def test_demo_seed_provenance(self):
        self.teacher_login()
        reply = self.client.post(self.url,{"action":"demo_dataset"},follow=True)
        self.assertContains(reply,"Синтетический набор загружен")
        p = self.local / str(self.teacher.pk) / "dataset.csv"
        self.assertEqual(api.validate_dataset(p)["source_kind"],"synthetic_demo")
        self.assertEqual(api.validate_dataset(p)["rows"],400)

    def test_experiment_lock_prevents_concurrent_update(self):
        self.teacher_login()
        self.client.get(self.url)
        lock = self.local / str(self.teacher.pk) / "experiment.lock"
        lock.write_text("test",encoding="utf-8")
        reply = self.client.post(self.url,{"action":"demo_dataset"},follow=True)
        self.assertContains(reply,"Эксперимент уже выполняется")
        self.assertTrue(lock.exists())

    def test_real_model_end_to_end_and_owner_isolation(self):
        self.teacher_login()
        self.client.post(self.url,{"action":"demo_dataset"},follow=True)
        response = self.client.post(self.url,{"action":"train"},follow=True)
        self.assertContains(response,"Обучение завершено")
        self.assertContains(response,"Результаты последнего эксперимента")
        artifacts = self.artifacts / str(self.teacher.pk)
        runs = [p for p in artifacts.iterdir() if (p/"ui_report.json").is_file()]
        self.assertEqual(len(runs),1)
        run=runs[0]
        self.assertTrue((run/"model.joblib").is_file())
        report=json.loads((run/"ui_report.json").read_text(encoding="utf-8"))
        self.assertEqual(report["origin"],"синтетический демонстрационный набор")
        self.assertIn("mlp",report["metrics"]["models"])
        reply = self.client.post(self.url,{"action":"load","run_id":run.name},follow=True)
        self.assertContains(reply,"Сохранённая локальная модель проверена")
        reply = self.client.post(self.url,{"action":"sample_features"})
        self.assertContains(reply,"Заполнены только входные признаки")
        self.assertNotContains(reply,"student_key")
        data = {"action":"predict"}
        with (self.local/str(self.teacher.pk)/"dataset.csv").open(newline="",encoding="utf-8-sig") as file:
            row=next(csv.DictReader(file))
        data.update({"feature_"+name:row[name] for name in api.FEATURE_NAMES})
        reply=self.client.post(self.url,data)
        self.assertContains(reply,"Ориентировочная вероятность верного решения.")
        for model_key, label in (("random_forest","Random Forest"), ("dummy","Dummy"), ("logistic","Логистическая регрессия"), ("gradient_boosting","Градиентный бустинг")):
            reply=self.client.post(self.url,{"action":"load","run_id":run.name,"model_key":model_key},follow=True)
            self.assertContains(reply,"Сохранённая локальная модель проверена")
            self.assertContains(reply,label)
            reply=self.client.post(self.url,data)
            self.assertContains(reply,"Ориентировочная вероятность верного решения.")
            self.assertContains(reply,label)
        reply=self.client.post(self.url,{"action":"load","run_id":run.name,"model_key":"../../model.joblib"},follow=True)
        self.assertContains(reply,"Выбранный эксперимент недоступен")
        self.client.force_login(self.other)
        reply=self.client.post(self.url,{"action":"load","run_id":run.name},follow=True)
        self.assertContains(reply,"Выбранный эксперимент недоступен")
