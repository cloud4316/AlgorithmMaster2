"""Проверки протокола V3 на фиктивных данных, не real holdout."""
from __future__ import annotations
import csv
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from threadpoolctl import threadpool_limits

from ..build_dataset import CSV_FIELDS, FEATURE_NAMES
from ..diagnostics.demo import fixture
from . import protocol
from .model import HistoryTransform, Ensemble, Calibrated, thresholds, fit_on_train


class NeuralTests(unittest.TestCase):
    def test_protocol_hash(self):
        protocol.verify_protocol()

    def test_ignored_rows_not_decoded(self):
        root = protocol.ROOT / "local_data"
        root.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=root) as folder:
            p = Path(folder) / "fixture.csv"
            with p.open("wb") as stream:
                stream.write((",".join(CSV_FIELDS) + "\n").encode())
                stream.write(("a"*64 + ",1," + ",".join(["0"]*len(FEATURE_NAMES)) + ",1\n").encode())
                stream.write(b"\xff\xfe invalid EXCLUDED holdout row\n")
                stream.write(("b"*64 + ",2," + ",".join(["1"]*len(FEATURE_NAMES)) + ",0\n").encode())
            X, y, g = protocol.select_training_rows(p,[2,0],3)
            self.assertEqual(y.tolist(), [0,1])
            self.assertEqual(g.tolist(),["b"*64,"a"*64])

    def test_group_disjoint_same_v2_folds(self):
        d = fixture(n_students=32)
        folds = protocol.grouped_folds(d.labels,d.groups,4,protocol.SEED)
        self.assertTrue(all(not set(d.groups[t]) & set(d.groups[v]) for t,v in folds))
        self.assertEqual(sorted(np.concatenate([v for _,v in folds]).tolist()), list(range(d.rows)))

    def test_transform_finite(self):
        d = fixture(n_students=4)
        t = HistoryTransform().fit(d.x)
        values = t.transform(d.x)
        self.assertGreater(values.shape[1], d.x.shape[1])
        self.assertTrue(np.isfinite(values).all())
        self.assertTrue(np.array_equal(values, t.transform(d.x)))

    def test_missing_not_encoded_as_actual_score(self):
        d = fixture(n_students=4)
        a = d.x.copy()
        col = FEATURE_NAMES.index("prior_auto_mean_score")
        a[0,col] = -1
        b = a.copy()
        b[0,col] = 0
        t = HistoryTransform().fit(a)
        self.assertFalse(np.array_equal(t.transform(a)[0],t.transform(b)[0]))

    def test_threshold_objectives_match_predefined_scope(self):
        y = np.array([0,0,1,1,1,1])
        p = np.array([.3,.4,.5,.5,.7,.8])
        out = thresholds(y,p)
        self.assertEqual(set(out),{"balanced","accuracy"})
        self.assertEqual(out["balanced"]["threshold"],.5)
        self.assertEqual(out["accuracy"]["threshold"],.5)

    def test_ensemble_actual_fit_on_synthetic(self):
        d = fixture(n_students=18)
        with threadpool_limits(limits=1):
            model = Ensemble().fit(d.x,d.labels)
            p = model.predict_proba(d.x[:8])
        self.assertEqual(p.shape,(8,2))
        self.assertTrue(np.allclose(p.sum(axis=1),1))
        self.assertEqual(len(model.members_),2)
        self.assertEqual(model.members_[0].named_steps["mlp"].hidden_layer_sizes,(32,16))
        self.assertEqual(model.members_[1].named_steps["mlp"].hidden_layer_sizes,(24,12))

    def test_calibration_nested_groups(self):
        d = fixture(n_students=36)
        outer = protocol.grouped_folds(d.labels,d.groups,4,protocol.SEED)
        tr,va=outer[0]
        with threadpool_limits(limits=1):
            model, selected, report = fit_on_train(d.x[tr],d.labels[tr],d.groups[tr],protocol.SEED)
            p=model.predict_proba(d.x[va])
        self.assertTrue(np.isfinite(p).all())
        self.assertEqual(set(selected),{"balanced","accuracy"})
        self.assertEqual(len(report["threshold_inner_folds"]),3)
        for fold in report["threshold_inner_folds"]:
            self.assertEqual(fold["group_overlap"],0)
            self.assertEqual(len(fold["nested_calibration"]),2)
            self.assertTrue(all(not f["group_overlap"] for f in fold["nested_calibration"]))
        self.assertTrue(all(not f["group_overlap"] for f in report["final_calibration"]))

    def test_no_arbitrary_real_runs(self):
        from .run import run_experiment
        with self.assertRaises(ValueError):
            run_experiment("unapproved_real_name")
