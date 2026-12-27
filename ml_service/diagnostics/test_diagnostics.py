"""Синтетические регрессии. Все временные файлы только под рабочей копией."""
from __future__ import annotations

import csv
from dataclasses import replace
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupShuffleSplit, StratifiedGroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from ..build_dataset import CSV_FIELDS, FEATURE_NAMES, sha256_file
from .__main__ import local_audit
from .demo import demo_report, fixture
from .drift import drift_report
from .importance import permutation_report
from .performance import performance_report
from .reports import html_report, csv_metrics, write_reports, _safe_cell
from .schema import ARTIFACT_ROOT, LOCAL_ROOT, COL, load_csv, quality_report, restricted_path
from .splits import audit_split


def _csv(path, data):
    with path.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(CSV_FIELDS)
        writer.writerows([group, int(day), *row, int(label)]
                         for group, day, row, label in zip(data.groups, data.days, data.x, data.labels))
    meta = {"source_kind": "synthetic_demo", "dataset_sha256": sha256_file(path)}
    path.with_name(path.stem + "_metadata.json").write_text(json.dumps(meta), encoding="utf-8")


def _split(data):
    outer = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=11)
    train, test = next(outer.split(data.x, data.labels, data.groups))
    inner = StratifiedGroupKFold(n_splits=4, shuffle=True, random_state=12)
    folds = []
    for tr, va in inner.split(data.x[train], data.labels[train], data.groups[train]):
        folds.append({"train": train[tr].tolist(), "validation": train[va].tolist()})
    return {
        "dataset_sha256": data.digest, "row_index_base": 0,
        "outer_train": train.tolist(), "outer_test": test.tolist(), "inner_folds": folds,
        "prospective_cutoff_day": 6,
        "prospective_train": train[data.days[train] < 6].tolist(),
        "prospective_test": test[data.days[test] >= 6].tolist(),
    }


class DiagnosticsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        LOCAL_ROOT.mkdir(parents=True, exist_ok=True)
        ARTIFACT_ROOT.mkdir(parents=True, exist_ok=True)
        cls.data = fixture(2026, n_students=80)
        cls.report = demo_report()

    def test_quality_valid_fixture(self):
        report = quality_report(self.data)
        self.assertEqual(report["range_error_cells"], 0)
        self.assertEqual(report["semantic_warnings"], {})
        self.assertEqual(report["students"], 80)
        self.assertEqual(report["candidate_duplicate_rows"], 0)
        self.assertEqual(len(report["feature_counts"]), len(FEATURE_NAMES))

    def test_semantic_inconsistency_and_range(self):
        x = self.data.x.copy()
        x[0, COL["submissions_1d"]] = 3
        x[0, COL["prior_auto_mean_score"]] = 55
        x[1, COL["prior_quiz_pass_rate"]] = 3
        result = quality_report(replace(self.data, x=x))
        self.assertGreater(result["range_error_cells"], 0)
        self.assertTrue(result["semantic_warnings"]["submissions_1d_exceeds_submissions_7d"])
        self.assertTrue(result["semantic_warnings"]["prior_auto_mean_score_history_mismatch"])

    def test_csv_strict_and_provenance(self):
        with tempfile.TemporaryDirectory(dir=LOCAL_ROOT) as folder:
            path = Path(folder) / "fixture.csv"
            _csv(path, self.data)
            data = load_csv(path)
            self.assertEqual(data.source_kind, "synthetic_demo")
            self.assertEqual(data.rows, self.data.rows)
            meta = path.with_name(path.stem + "_metadata.json")
            meta.write_text('{"source_kind":"synthetic_demo","dataset_sha256":"bad"}', encoding="utf-8")
            self.assertEqual(load_csv(path).source_kind, "local_csv_unverified")
            meta.write_text('[]', encoding="utf-8")
            self.assertEqual(load_csv(path).source_kind, "local_csv_unverified")
            meta.write_text('{"source_kind":"synthetic_demo","source_kind":"local_snapshot_real"}', encoding="utf-8")
            self.assertEqual(load_csv(path).source_kind, "local_csv_unverified")
            path.write_text("student_key,invalid,target\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                load_csv(path)

    def test_path_guard(self):
        with self.assertRaises(ValueError):
            restricted_path(LOCAL_ROOT.parent / "NOT_ALLOWED.csv", LOCAL_ROOT, must_exist=False)

    def test_split_binding_and_overlap(self):
        with tempfile.TemporaryDirectory(dir=ARTIFACT_ROOT) as folder:
            path = Path(folder) / "split.json"
            record = _split(self.data)
            path.write_text(json.dumps(record), encoding="utf-8")
            self.assertTrue(audit_split(self.data, path)["passed"])
            record["dataset_sha256"] = "bad"
            path.write_text(json.dumps(record), encoding="utf-8")
            with self.assertRaises(ValueError):
                audit_split(self.data, path)
            record = _split(self.data)
            record["outer_train"].append(record["outer_test"][0])
            path.write_text(json.dumps(record), encoding="utf-8")
            self.assertFalse(audit_split(self.data, path)["passed"])

    def test_split_detects_temporal_omission(self):
        with tempfile.TemporaryDirectory(dir=ARTIFACT_ROOT) as folder:
            path = Path(folder) / "split.json"
            record = _split(self.data)
            record["prospective_test"].pop()
            path.write_text(json.dumps(record), encoding="utf-8")
            self.assertFalse(audit_split(self.data, path)["passed"])

    def test_split_duplicate_json_key(self):
        with tempfile.TemporaryDirectory(dir=ARTIFACT_ROOT) as folder:
            path = Path(folder) / "split.json"
            path.write_text('{"dataset_sha256":"a","dataset_sha256":"b"}', encoding="utf-8")
            with self.assertRaises(ValueError):
                audit_split(self.data, path)

    def test_drift_same_dataset_zero(self):
        report = drift_report(self.data, self.data)
        self.assertTrue(report["same_dataset"])
        for feature in report["features"]:
            if not feature["suppressed"]:
                self.assertAlmostEqual(feature["psi"], 0.0, places=12)
                self.assertAlmostEqual(feature["js_divergence"], 0.0, places=12)
                self.assertAlmostEqual(feature["ks_distance"], 0.0, places=12)

    def test_drift_shift_and_missing(self):
        report = drift_report(self.data, fixture(2027, shifted=True, n_students=80))
        values = {row["name"]: row for row in report["features"]}
        self.assertGreater(values["hours_since_last_submission"]["psi"], 0.25)
        self.assertGreater(values["pageviews_30d"]["ks_distance"], 0.1)
        self.assertGreater(report["review_signals"], 0)

    def test_drift_low_support(self):
        report = drift_report(self.data, fixture(2027, n_students=3))
        self.assertTrue(all(row["suppressed"] for row in report["features"]))

    def test_performance_suppression_and_no_raw(self):
        report = self.report["performance"]
        self.assertFalse(report["suppressed"])
        self.assertEqual(report["overall"]["students"], 30)
        idx = np.arange(8)
        class Unused:
            def predict_proba(self, x):
                raise AssertionError("Low support must suppress before inference.")
        result = performance_report(self.data, idx, Unused())
        self.assertTrue(result["suppressed"])
        self.assertNotIn("overall", result)
        self.assertIn("идентификатор задания", report["task_metrics"])

    def test_permutation_synthetic_only(self):
        split = GroupShuffleSplit(n_splits=1, test_size=0.3, random_state=42)
        train, test = next(split.split(self.data.x, self.data.labels, self.data.groups))
        model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=300)).fit(self.data.x[train], self.data.labels[train])
        result = permutation_report(self.data, test, model, repeats=3)
        self.assertFalse(result["suppressed"])
        self.assertEqual(len(result["importance"]), len(FEATURE_NAMES))
        with self.assertRaises(ValueError):
            permutation_report(replace(self.data, source_kind="local_snapshot_real"), test, model)

    def test_report_no_identifiers_and_injection_escape(self):
        report = self.report
        data = fixture(seed=2026)
        payload = json.dumps(report, ensure_ascii=False)
        page = html_report(report)
        for group in data.groups:
            self.assertNotIn(group, payload)
            self.assertNotIn(group, page)
        self.assertNotIn('https://', page)
        self.assertNotIn('<script', page)
        modified = dict(report, notice='<script>alert(1)</script>')
        self.assertIn('&lt;script&gt;', html_report(modified))
        self.assertTrue(_safe_cell("=SUM(1,2)").startswith("'"))
        self.assertGreater(len(csv_metrics(report)), 10)

    def test_report_no_overwrite(self):
        with self.assertRaises(ValueError):
            write_reports(self.report, "../../not_allowed")

    def test_model_requires_explicit_trust(self):
        with tempfile.TemporaryDirectory(dir=LOCAL_ROOT) as folder:
            path = Path(folder) / "fixture.csv"
            _csv(path, self.data)
            with self.assertRaisesRegex(ValueError, "Joblib"):
                local_audit(path, model_path="not-loaded.joblib")

    def test_existing_run_exclusive_and_all_formats(self):
        with tempfile.TemporaryDirectory(dir=ARTIFACT_ROOT) as folder:
            outroot = Path(folder)
            with patch("ml_service.diagnostics.reports.ARTIFACT_ROOT", outroot):
                result = write_reports(self.report, "one_run")
                self.assertEqual({p.name for p in result.iterdir()}, {"report.json", "report.html", "metrics.csv"})
                before = sha256_file(result / "report.json")
                with self.assertRaises(FileExistsError):
                    write_reports(self.report, "one_run")
                self.assertEqual(before, sha256_file(result / "report.json"))

    def test_false_row_index_base_rejected(self):
        with tempfile.TemporaryDirectory(dir=ARTIFACT_ROOT) as folder:
            path = Path(folder) / "split.json"
            record = _split(self.data)
            record["row_index_base"] = False
            path.write_text(json.dumps(record), encoding="utf-8")
            with self.assertRaises(ValueError):
                audit_split(self.data, path)

    def test_invalid_semantics_blocks_drift_and_model(self):
        x = self.data.x.copy()
        x[0, COL["submissions_1d"]] = 3
        invalid = replace(self.data, x=x)
        with self.assertRaises(ValueError):
            drift_report(self.data, invalid)
        with self.assertRaises(ValueError):
            performance_report(invalid, np.arange(10), object())
        with tempfile.TemporaryDirectory(dir=LOCAL_ROOT) as folder:
            reference = Path(folder) / "reference.csv"
            candidate = Path(folder) / "candidate.csv"
            _csv(reference, self.data)
            _csv(candidate, invalid)
            result = local_audit(reference, candidate_path=candidate)
            self.assertIn("blocked", result)
            self.assertNotIn("drift", result)
            result = local_audit(candidate, model_path="not-loaded.joblib", trust_model=True)
            self.assertIn("blocked", result)
            self.assertNotIn("performance", result)

    def test_candidate_csv_mismatch_fails_before_report(self):
        with tempfile.TemporaryDirectory(dir=LOCAL_ROOT) as folder:
            path = Path(folder) / "first.csv"
            _csv(path, self.data)
            bad = Path(folder) / "bad.csv"
            bad.write_text("wrong_header\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                local_audit(path, candidate_path=bad)


if __name__ == "__main__":
    unittest.main()
