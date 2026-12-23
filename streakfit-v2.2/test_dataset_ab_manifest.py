from collections import Counter, defaultdict
from pathlib import Path
import unittest
import check_dataset
from unittest.mock import patch

from fastapi.testclient import TestClient
from server.app import app

from build_validation_manifest import build
from core_ai.event_scoring import match_events
from datasets_benchmark.build_ground_truth_manifest import validate_manifest
from train_squat_reps import TOLERANCE_SEC


def plan(sessions=12):
    return build(Path("."), preset="dataset_ab_30day", sessions=sessions)


class TestDatasetAB(unittest.TestCase):
    def test_session_splits_and_isolation(self):
        for n in (10, 11, 12):
            manifest = plan(n)
            videos = manifest["videos"]
            self.assertEqual(validate_manifest(manifest), (True, []))
            self.assertEqual(len(videos), 2*n + 32)
            self.assertEqual(Counter(v["split"] for v in videos),
                             dict(train=12, val=4, temporal_test=2*(n-8), test=32))
            a = [v for v in videos if v["dataset"] == "A"]
            b = [v for v in videos if v["dataset"] == "B"]
            self.assertEqual({v["subject_id"] for v in a}, {"S01"})
            self.assertEqual({v["subject_id"] for v in b}, {f"S{i:02d}" for i in range(2, 8)})
            self.assertTrue(all(v["split"] == "test" for v in b))
            for i in range(1, n+1):
                rows = [v for v in a if v["session"] == i]
                self.assertEqual({v["exercise"] for v in rows}, {"squat", "pushup"})
                self.assertEqual({v["split"] for v in rows},
                                 {"train" if i <= 6 else "val" if i <= 8 else "temporal_test"})
                self.assertEqual({v["view_angle"] for v in rows},
                                 {"90_side" if i % 2 else "45_oblique"})
        for n in (9, 13):
            with self.assertRaises(ValueError):
                plan(n)

    def test_handbook_exceptions(self):
        rows = {v["video_id"]: v for v in plan()["videos"] if v["tier"] == "exception"}
        expected = {
            "E01": ("S02", "squat", "occluded", "knee_occluded"),
            "E02": ("S03", "pushup", "occluded", "elbow_occluded"),
            "E03": ("S04", "squat", "occluded", "foot_out_of_frame"),
            "E04": ("S05", "pushup", "occluded", "wrist_out_of_frame"),
            "E05": ("S06", "squat", "frontal_0", "frontal_depth"),
            "E06": ("S07", "pushup", "frontal_0", "frontal_descent"),
            "E07": ("S03", "squat", "non_exercise", "walk_across"),
            "E08": ("S04", "pushup", "non_exercise", "wave_hand"),
        }
        self.assertEqual(len(rows), 8)
        for code, fields in expected.items():
            with self.subTest(code=code):
                row = rows["B_EXC_" + code[1:]]
                self.assertEqual(row["exception_code"], code)
                self.assertEqual(tuple(row[k] for k in
                                       ("subject_id", "exercise", "view_angle", "scenario")), fields)

    def test_pair_sync_threshold(self):
        manifest = plan()
        key = "B_S02_squat"
        a, b = [v for v in manifest["videos"] if v.get("pair_id") == key]
        a["sync_sec"] = 0
        with patch.object(check_dataset, "check_recording",
                          side_effect=lambda v: [] if v.get("pair_id") == key else ["missing"]):
            for delta, count in ((0.5, 2), (0.501, 0)):
                with self.subTest(delta=delta):
                    b["sync_sec"] = delta
                    report, _ = check_dataset.audit(manifest)
                    self.assertEqual(report["verified_by_split"]["test"], count)
                    self.assertEqual(key in report["issues"], count == 0)
                    if not count:
                        self.assertIn("synchronization", report["issues"][key][0])

    def test_locked_pairs(self):
        pairs = defaultdict(list)
        b = [v for v in plan()["videos"] if v["dataset"] == "B"]
        self.assertEqual(sum(v["tier"] == "exception" for v in b), 8)
        for v in b:
            if v["tier"] != "exception":
                pairs[v["pair_id"]].append(v)
        self.assertEqual(len(pairs), 12)
        for rows in pairs.values():
            self.assertEqual(len(rows), 2)
            self.assertEqual({v["view_angle"] for v in rows}, {"90_side", "45_oblique"})
            self.assertEqual({v["split"] for v in rows}, {"test"})
            self.assertEqual(len({(v["subject_id"], v["exercise"]) for v in rows}), 1)

    def test_reject_corrupted_plan(self):
        for index, key, value in [(0, "subject_id", "S02"), (-1, "subject_id", "S01"),
                                  (24, "split", "train"), (24, "pair_id", None),
                                  (24, "view_angle", "45_oblique"), (16, "split", "val")]:
            with self.subTest(index=index, key=key):
                manifest = plan()
                manifest["videos"][index][key] = value
                self.assertFalse(validate_manifest(manifest)[0])

    def test_annotation_lock(self):
        client = TestClient(app)
        with patch("server.annotation_api._load_manifest", return_value=plan()):
            rows = client.get("/api/annotate/videos").json()["videos"]
            self.assertEqual(len(rows), 56)
            for row in rows:
                if row["split"] in ("test", "temporal_test"):
                    response = client.post("/api/annotate/prelabel/" + row["video_id"])
                    self.assertEqual(response.status_code, 403)

    def test_ab_audit(self):
        manifest = plan()
        video = manifest["videos"][0]
        video.update(verified_by_human=True, reviewer="reviewer", sha256="abc")
        with patch.object(Path, "is_file", return_value=True), patch.object(
                check_dataset, "compute_sha256", return_value="abc"), patch.object(
                check_dataset.cv2, "VideoCapture") as capture:
            capture.return_value.get.side_effect = [1280, 720, 30, 300]
            capture.return_value.read.return_value = (True, None)
            self.assertEqual(check_dataset.check_recording(video), [])
        with patch.object(Path, "is_file", return_value=False):
            report, lock = check_dataset.audit(plan())
        self.assertEqual(len(report["issues"]), 56)
        self.assertEqual(report["recorded"], 0)
        self.assertEqual(set(report["verified_by_split"]), set(manifest["design"]))
        self.assertFalse(report["ready_to_lock"])
        self.assertIsNone(lock)

    def test_matching_boundary(self):
        self.assertEqual(TOLERANCE_SEC, 0.5)
        for delta in (-0.501, -0.5, 0.5, 0.501):
            pairs = match_events([{"time_sec": 1}], [{"time_sec": 1 + delta}])
            self.assertEqual(bool(pairs), abs(delta) <= 0.5)
