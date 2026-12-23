import csv
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import evaluate_three_branches as m


def data():
    rows = []
    for ex in ("squat", "pushup"):
        fault = "shallow_" + ex
        for split, n in (("train", 20), ("val", 6), ("temporal_test", 8), ("test", 10)):
            for i in range(n):
                rows.append(dict(exercise=ex, split=split, view="90_side",
                                 subject=str(i % 2) if split == "test" else "A",
                                 labels=[fault] if i%2 else [], rule=[fault] if i%2 or i==0 else [],
                                 x=np.array([i%2, i/n]), unobserved=[]))
    return rows


class ThreeBranches(unittest.TestCase):
    def test_comparison_and_reports(self):
        report = m.evaluate(data())
        rows = report["results"]
        self.assertEqual(len(rows), 42)
        for r in rows:
            if not r["fault"].startswith("shallow"):
                continue
            a = r["split"].startswith("A")
            n = 8 if a else 10
            self.assertEqual((r["n"], r["subjects"], r["coverage"]), (n, 1 if a else 2, 1))
            self.assertEqual(sum(r[k] for k in ("tp","fp","tn","fn")), n)
            if r["branch"] == "Rule":
                self.assertEqual((r["tp"], r["fp"], r["tn"], r["fn"]), (n//2,1,n//2-1,0))
                self.assertAlmostEqual(r["f1"], n/(n+1))
            else:
                self.assertEqual(r["macro_f1_ml_only"], 1)
                self.assertEqual((r["ml_trained_faults"], r["rule_fallback_faults"]), (2, 5))
                self.assertEqual(r["status"], "trained")
                self.assertEqual((r["precision"], r["recall"], r["f1"]), (1,1,1))
            self.assertAlmostEqual(r["macro_f1"], 2*r["f1"]/6)
        with tempfile.TemporaryDirectory() as tmp:
            m.write_report(report, tmp)
            path = Path(tmp)/"three_branches"
            self.assertEqual(json.loads(path.with_suffix(".json").read_text(encoding="utf8")), report)
            with path.with_suffix(".csv").open(encoding="utf-8-sig") as f:
                records = list(csv.DictReader(f))
                self.assertEqual(len(records), 42)
                for row in records:
                    rule = row["branch"] == "Rule"
                    self.assertEqual(row["macro_f1_ml_only"], "N/A" if rule else "1.0")
                    self.assertEqual(row["ml_trained_faults"], "0" if rule else "2")
                    self.assertEqual(row["rule_fallback_faults"], "0" if rule else "5")
            md = path.with_suffix(".md").read_text(encoding="utf8")
            for term in ("macro_f1_ml_only", "ml_trained_faults", "rule_fallback_faults", *m.TESTS.values(), "Macro-F1", "TP/FP/TN/FN", "LightGBM"):
                self.assertIn(term, md)

    def test_train_and_validation_only(self):
        rows = data()
        for r in rows:
            if r["split"] in m.TESTS:
                r.update(x=np.array([999,999]), labels=[])
        with patch.object(m, "fit", wraps=m.fit) as fit, patch.object(m, "threshold", wraps=m.threshold) as choose:
            result = m.evaluate(rows)
        self.assertEqual((fit.call_count, choose.call_count), (4,4))
        for call in fit.call_args_list:
            self.assertEqual(call.args[1].shape, (20,2))
            self.assertLessEqual(call.args[1].max(), 1)
        for call in choose.call_args_list:
            np.testing.assert_array_equal(call.args[0], [0,1]*3)
        self.assertEqual([r["threshold"] for r in result["results"]],
                         [r["threshold"] for r in m.evaluate(data())["results"]])

    def test_insufficient_and_coverage(self):
        rows = data()
        for r in rows:
            if r["split"] == "val":
                r["labels"] = []
        rows[-1]["x"] = None
        rows[-2]["unobserved"] = ["shallow_pushup"]
        with patch.object(m, "fit") as fit:
            results = m.evaluate(rows)["results"]
            fit.assert_not_called()
        group = [r for r in results if r["fault"] == "shallow_pushup" and r["split"].startswith("B")]
        self.assertEqual(len(group), 3)
        for r in group:
            self.assertEqual((r["backend"],r["coverage"],r["f1"]), ("FSM",.8,group[0]["f1"]))
            self.assertIsNone(r["macro_f1_ml_only"])
            self.assertEqual(r["ml_trained_faults"], 0)
            if r["branch"] != "Rule":
                self.assertEqual(r["rule_fallback_faults"], 7)
                self.assertEqual(r["status"], "insufficient_samples_rule")

    def test_subject_overlap(self):
        rows = data()
        rows[-1]["subject"] = "A"
        with self.assertRaises(ValueError):
            m.evaluate(rows)

    def test_features_and_single_pass(self):
        t = np.linspace(0, 1, 11)
        points = np.zeros((11,33,4))
        points[:, [11,13,15,23,25,27], :2] = [
            [.4,.2],[.5,.3],[.6,.4],[.4,.5],[.4,.7],[.4,.9]]
        points[:,:,3] = 1
        points[:,15,0] += .15*t
        points[:,25,0] += .2*np.sin(np.pi*t)
        for ex in ("squat", "pushup"):
            x = m.rep_features(ex, points, t, 500, 500)
            self.assertEqual(len(x), len(m.FEATURES))
            features = dict(zip(m.FEATURES, x))
            self.assertAlmostEqual(features["wrist_drift"], .5)
            self.assertAlmostEqual(sum(v for k,v in features.items() if k.endswith("_sec")), 1)
            self.assertGreater(features["knee_range"], 30)
        video = dict(video_id="one", exercise="squat", subject_id="A", split="train",
                     view_angle="90_side", label_kind="faults",
                     reps=[dict(gt_status="valid",gt_faults=[],t_end=i) for i in (1,2)])
        cache = dict(norm_landmarks=points, timestamps=t, width=500, height=500)
        pred = dict(time_sec=1,duration_sec=.9,verdict="VALID",faults=[])
        with patch.object(m, "load_cached_video", return_value=cache), patch.object(
                m, "run_cached_sequence", return_value={"pred_reps":[pred]}) as run:
            rows, _ = m.collect([video], ".")
            run.assert_called_once()
        self.assertIsNotNone(rows[0]["x"])
        self.assertIsNone(rows[1]["x"])

    def test_scaler_fit_boundary(self):
        # Exercise the sklearn call contract even on an offline SciPy-only host.
        with patch.object(m, "StandardScaler") as scaler, patch.object(
                m, "LogisticRegression", create=True) as logistic:
            fitted = scaler.return_value.fit.return_value
            fitted.transform.side_effect = lambda x: x
            model = logistic.return_value.fit.return_value
            model.predict_proba.side_effect = lambda x: np.column_stack([1-x[:,0], x[:,0]])
            m.evaluate(data())
            self.assertEqual(scaler.return_value.fit.call_count, 2)
            expected = np.stack([r["x"] for r in data() if r["exercise"]=="pushup" and r["split"]=="train"])
            for call in scaler.return_value.fit.call_args_list:
                np.testing.assert_array_equal(call.args[0], expected)
            self.assertEqual([len(c.args[0]) for c in fitted.transform.call_args_list], [20,6,8,10]*2)

    def test_temporal_overlap(self):
        videos = [dict(video_id=s, subject_id="A", exercise="squat", split=s, session=2)
                  for s in ("train", "val")]
        with self.assertRaisesRegex(ValueError, "Temporal"):
            m.collect(videos, ".")

    def test_threshold_optimizes_validation_f1(self):
        self.assertAlmostEqual(m.threshold(np.array([0,1,1]), np.array([.1,.2,.4])), .2)
