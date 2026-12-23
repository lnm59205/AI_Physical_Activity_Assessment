import csv
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import cv2
import numpy as np

import evaluate_pose_33_vs_75 as bench


class PoseComparisonTest(unittest.TestCase):
    def test_slots_and_missing_hand(self):
        def group(n, x):
            p = SimpleNamespace(x=x, y=.4, z=0, visibility=.8)
            return SimpleNamespace(landmark=[p] * n)
        result = SimpleNamespace(pose_landmarks=group(33, .2),
                                 left_hand_landmarks=None, right_hand_landmarks=group(21, .7))
        pose = bench.landmarks(result, 33)
        full = bench.landmarks(result, 75)
        self.assertEqual(pose.shape, (33, 4))
        self.assertEqual(full.shape, (75, 4))
        np.testing.assert_array_equal(pose, full[:33])
        self.assertFalse(full[33:54].any())
        self.assertTrue((full[54:, 0] == .7).all())

    def test_stability_and_drift(self):
        points = np.full((4, 75, 4), .5)
        points[1:, 15, 0] += .1
        points[3, 15, 3] = 0
        wrists, stable, drift = bench.measure(points, 300, 400)
        self.assertEqual(wrists.sum(), 3)
        self.assertEqual(stable.tolist(), [False, False, True, False])
        self.assertEqual(len(drift), 5)
        self.assertAlmostEqual(drift.sum(), .06)
        points[:, 33:, 3] = 0
        self.assertFalse(bench.measure(points, 300, 400)[1].any())
        self.assertTrue(bench.measure(points[:, :33], 300, 400)[1].any())

    def test_pooled_metrics(self):
        row = dict(clip="x", exercise="pushup", points=33, source_fps=30,
                   ms=[10], wrist=[True], stable=[False], drift=[], counted=2, scored=1)
        total = bench.summarize([row, dict(row, ms=[20, 30], wrist=[False, False],
                                           stable=[False, False])])
        self.assertEqual(total["fps"], 50)
        self.assertEqual(total["median_ms"], 20)
        self.assertEqual(total["p95_ms"], 29)
        self.assertEqual(total["wrists_pct"], 33.33)
        self.assertIsNone(total["wrist_drift"])
        self.assertEqual((total["counted"], total["scored"]), (4, 2))

    def test_smoke(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "tiny.avi"
            out = path.with_suffix("")
            video = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"MJPG"), 25, (160, 120))
            try:
                for _ in range(4):
                    video.write(np.zeros((120, 160, 3), np.uint8))
            finally:
                video.release()
            with patch.object(sys, "argv", ["benchmark", folder, "--output", str(out)]):
                bench.main()
            with out.with_suffix(".csv").open(encoding="utf-8-sig") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual([r["points"] for r in rows], ["33", "75"] * 2)
            self.assertTrue(all(r["frames"] == "2" and r["counted"] == "0" for r in rows))
            self.assertIn(path.name, out.with_suffix(".md").read_text(encoding="utf8"))
