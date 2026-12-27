"""Регрессионные проверки; только искусственные записи, без базы колледжа."""
import csv
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
import tempfile
import unittest

from ml_service.api import load_local_model, make_demo_dataset, predict, validate_dataset
from ml_service.build_dataset import CSV_FIELDS, FEATURE_NAMES, PROJECT_ROOT, _features, build_dataset

LOCAL = PROJECT_ROOT / "ml_service" / "local_data"

class TemporalTests(unittest.TestCase):
    def test_strict_before_excludes_equal_and_future(self):
        h = ([], {1: [(10, 7), (20, 7), (30, 7)]},
             {1: [(15, 7, 80), (20, 7, 99), (40, 7, 100)]},
             {1: [(12, 60, True), (20, 100, True)]},
             {1: [1, 19, 20, 21]}, {1: [1, 20, 30]})
        f = _features(h, 1, 7, 20)
        self.assertEqual(list(f), list(FEATURE_NAMES))
        self.assertEqual(f["prior_submissions"], 1)
        self.assertEqual(f["prior_same_work_submissions"], 1)
        self.assertEqual(f["prior_auto_checks"], 1)
        self.assertEqual(f["prior_auto_mean_score"], 80)
        self.assertEqual(f["prior_quiz_attempts"], 1)
        self.assertEqual(f["prior_quiz_mean_score"], 60)
        self.assertEqual(f["pageviews_1d"], 2)
        self.assertEqual(f["session_starts_7d"], 1)

    def test_cold_start(self):
        f = _features(([], {}, {}, {}, {}, {}), 1, 7, 20)
        self.assertEqual(f["prior_submissions"], 0)
        self.assertEqual(f["hours_since_last_submission"], -1)
        self.assertEqual(f["prior_auto_mean_score"], -1)
        self.assertEqual(f["prior_quiz_mean_score"], -1)
        self.assertEqual(f["prior_quiz_pass_rate"], -1)

class DataTests(unittest.TestCase):
    def test_demo_schema_and_provenance(self):
        with tempfile.TemporaryDirectory(dir=LOCAL) as d:
            p = Path(d) / "demo.csv"
            s = make_demo_dataset(p)
            self.assertEqual(s["source_kind"], "synthetic_demo")
            self.assertEqual(s["rows"], 400)
            self.assertEqual(s["students"], 40)
            self.assertEqual(s["features"], list(FEATURE_NAMES))
            self.assertEqual(validate_dataset(p), s)
            with p.open(encoding="utf-8", newline="") as stream:
                self.assertEqual(tuple(csv.DictReader(stream).fieldnames), CSV_FIELDS)

    def test_reject_extra_columns(self):
        with tempfile.TemporaryDirectory(dir=LOCAL) as d:
            p = Path(d) / "bad.csv"
            p.write_text(",".join(CSV_FIELDS) + ",name\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                validate_dataset(p)

    def test_reject_inf_and_unhashed_identifiers(self):
        with tempfile.TemporaryDirectory(dir=LOCAL) as d:
            p = Path(d) / "bad.csv"
            base = ["a"*64, "1"] + ["1"]*len(FEATURE_NAMES) + ["0"]
            for idx, value in [(0, "123"), (2, "inf"), (2, "nan"), (len(base)-1, "2"), (1, "-2")]:
                row = base.copy()
                row[idx] = value
                p.write_text(",".join(CSV_FIELDS)+"\n"+",".join(row)+"\n", encoding="utf-8")
                with self.subTest(value=value), self.assertRaises(ValueError):
                    validate_dataset(p)

    def test_snapshot_provenance_default_and_explicit_synthetic(self):
        with tempfile.TemporaryDirectory(dir=LOCAL) as d:
            base = Path(d)
            db = base / "fake.sqlite3"
            c = sqlite3.connect(db)
            try:
                c.executescript('''
                    CREATE TABLE works_solution(id INTEGER, student_id INTEGER, work_id INTEGER, submitted_at TEXT, status TEXT);
                    CREATE TABLE works_codecheck(id INTEGER, solution_id INTEGER, completed_at TEXT, score INTEGER, status TEXT, check_type TEXT);
                    CREATE TABLE works_quizattempt(id INTEGER, user_id INTEGER, created_at TEXT, score INTEGER, passed INTEGER);
                    CREATE TABLE works_pageview(id INTEGER, user_id INTEGER, view_time TEXT);
                    CREATE TABLE works_usersession(id INTEGER, user_id INTEGER, start_time TEXT);
                    INSERT INTO works_solution VALUES(1,111,1,'2026-01-01 12:00:00','correct');
                    INSERT INTO works_solution VALUES(2,222,2,'2026-01-02 12:00:00','incorrect');
                ''')
                c.commit()
            finally:
                c.close()
            unverified = base / "unverified.csv"
            synthetic = base / "synthetic.csv"
            build_dataset(db, unverified)
            self.assertEqual(validate_dataset(unverified)["source_kind"], "local_snapshot_unverified")
            build_dataset(db, synthetic, data_kind="synthetic_demo")
            self.assertEqual(validate_dataset(synthetic)["source_kind"], "synthetic_demo")
            with self.assertRaises(ValueError):
                build_dataset(db, base / "invalid.csv", data_kind="local_snapshot_real", verified_snapshot_sha256="0"*64)
            self.assertFalse((base / "invalid.csv").exists())

    def test_unattested_real_sidecar_is_not_accepted(self):
        with tempfile.TemporaryDirectory(dir=LOCAL) as d:
            p = Path(d) / "demo.csv"
            make_demo_dataset(p)
            sidecar = p.with_name(p.stem + "_metadata.json")
            meta = json.loads(sidecar.read_text(encoding="utf-8"))
            meta.update(source_kind="local_snapshot_real", source_sha256="0"*64)
            sidecar.write_text(json.dumps(meta),encoding="utf-8")
            self.assertEqual(validate_dataset(p)["source_kind"], "local_snapshot_unverified")

    def test_reject_arbitrary_pickle(self):
        with tempfile.TemporaryDirectory(dir=LOCAL) as d:
            p = Path(d) / "model.joblib"
            p.write_bytes(b"not a trusted model")
            with self.assertRaises(ValueError):
                load_local_model(p)

    def test_reject_unexpected_prediction_fields(self):
        with self.assertRaises(ValueError):
            predict(None, {"raw_student_id": 1})
        values = {k: 0.0 for k in FEATURE_NAMES}
        values[FEATURE_NAMES[0]] = float("nan")
        with self.assertRaises(ValueError):
            predict(None, values)

if __name__ == "__main__":
    unittest.main()
