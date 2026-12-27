"""Синтетические проверки, не затрагивающие сохранённую реальную выборку."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
from sklearn.linear_model import LogisticRegression

from ..api import make_demo_dataset
from ..train_model import read_dataset
from . import protocol as cfg
from .calibration import GroupedSigmoidEnsemble, choose_threshold, crossfit_threshold
from .metrics import evaluate, group_bootstrap, reliability
from .trusted import load_research_artifact, predict_research

class AdvancedTests(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(42)
        self.groups = np.repeat(np.arange(32), 8)
        self.y = np.tile([0, 1, 0, 1, 1, 0, 0, 1], 32)
        self.X = rng.normal(size=(len(self.y), len(cfg.FEATURE_NAMES)))
        self.X[:, 0] += 1.8 * self.y
        self.p = np.where(self.y, 0.75, 0.25)

    def test_group_disjoint_and_complete(self):
        folds = cfg.grouped_folds(self.y, self.groups, 4, 17)
        validations = np.concatenate([va for _, va in folds])
        self.assertEqual(sorted(validations.tolist()), list(range(len(self.y))))
        for tr, va in folds:
            self.assertFalse(set(self.groups[tr]) & set(self.groups[va]))

    def test_explicit_overlap_rejected(self):
        with self.assertRaises(ValueError):
            cfg.assert_group_disjoint(self.groups, np.asarray([0]), np.asarray([1]))

    def test_grouped_fit_and_crossfit_threshold(self):
        base = LogisticRegression(max_iter=300)
        model = GroupedSigmoidEnsemble(base, 42).fit(self.X, self.y, self.groups)
        prob = model.predict_proba(self.X)
        np.testing.assert_allclose(prob.sum(axis=1), 1.0, atol=1e-12)
        self.assertEqual(len(model.members_), 3)
        threshold, objective = crossfit_threshold(base, self.X, self.y, self.groups, 7)
        self.assertTrue(0.1 <= threshold <= 0.9 and 0 <= objective <= 1)

    def test_threshold_tie_deterministic(self):
        t, score = choose_threshold(self.y, self.p)
        self.assertAlmostEqual(t, 0.5)
        self.assertAlmostEqual(score, 1.0)

    def test_ece_endpoints(self):
        r = reliability(np.asarray([0, 1, 0, 1]), np.asarray([0, 1, 0.2, 0.8]), min_support=1)
        self.assertAlmostEqual(r["ece"], 0.1)
        self.assertEqual(sum(b["support"] for b in r["bins"]), 4)

    def test_reject_bad_probabilities(self):
        for bad in (np.nan, np.inf, -0.5, 1.5):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                reliability(np.array([0, 1]), np.array([0.3, bad]))

    def test_metrics_and_bootstrap_determinism(self):
        decisions = self.p >= 0.5
        a = evaluate(self.y, self.p, decisions)
        self.assertAlmostEqual(a["accuracy"], 1.0)
        self.assertAlmostEqual(a["brier"], 0.0625)
        b1 = group_bootstrap(self.y, self.p, decisions, self.groups, 40, 4)
        b2 = group_bootstrap(self.y, self.p, decisions, self.groups, 40, 4)
        self.assertEqual(b1, b2)
        self.assertEqual(b1["intervals"]["accuracy"], {"low": 1.0, "high": 1.0})

    def test_fixed_split_validation_and_exclusion(self):
        local = cfg.ROOT / "local_data"
        with tempfile.TemporaryDirectory(dir=local, prefix="advanced_test_") as folder:
            folder = Path(folder)
            csv = folder / "demo.csv"
            make_demo_dataset(csv)
            rows, summary = read_dataset(csv)
            groups = np.array([r[0] for r in rows])
            y = np.array([r[3] for r in rows])
            tr, va = cfg.grouped_folds(y, groups, 4, 65)[0]
            m = folder / "split.json"
            record = {"dataset_sha256": summary["sha256"], "row_index_base": 0,
                      "outer_train": tr.tolist(), "outer_test": va.tolist()}
            m.write_text(json.dumps(record), encoding="utf-8")
            X, y_actual, g, info = cfg.load_research_data(csv, m, synthetic=True)
            self.assertEqual(info["rows"], len(tr))
            self.assertEqual(info["previous_holdout_excluded_rows"], len(va))
            np.testing.assert_array_equal(y_actual, y[tr])
            self.assertFalse(set(g) & set(groups[va]))
            record["dataset_sha256"] = "0" * 64
            m.write_text(json.dumps(record), encoding="utf-8")
            with self.assertRaises(ValueError):
                cfg.load_research_data(csv, m, synthetic=True)
            with self.assertRaises(ValueError):
                cfg.load_research_data(csv, m)

    def test_invalid_load_before_pickle(self):
        with patch("ml_service.advanced_models.trusted.joblib.load") as load:
            with self.assertRaises(ValueError):
                load_research_artifact(cfg.ROOT, "mlp")
            with self.assertRaises(ValueError):
                load_research_artifact(cfg.OUT_ROOT, "unknown")
            with self.assertRaises(ValueError):
                predict_research(cfg.OUT_ROOT, "mlp", {"missing": 0})
            load.assert_not_called()

    def test_protocol_hash_frozen(self):
        self.assertEqual(cfg.verify_protocol(), cfg.PROTOCOL_SHA)

if __name__ == "__main__":
    unittest.main()

