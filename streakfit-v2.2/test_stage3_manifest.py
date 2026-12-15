import copy
import json
import os
import unittest

from datasets_benchmark.build_ground_truth_manifest import validate_manifest

BENCHMARK_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "datasets_benchmark")


class TestStage3DatasetManifest(unittest.TestCase):
    def test_ground_truth_manifest_counts_and_subject_isolation(self):
        path = os.path.join(BENCHMARK_DIR, "evaluation_manifest.json")
        with open(path, "r", encoding="utf-8") as f:
            manifest = json.load(f)

        ok, errs = validate_manifest(manifest)
        self.assertTrue(ok, f"Validation errors: {errs}")
        videos = manifest["videos"]
        self.assertEqual(len(videos), 105)
        self.assertEqual(manifest["design"]["test"], 98)

        cal_videos = [v for v in videos if v["split"] == "calibration"]
        test_videos = [v for v in videos if v["split"] == "test"]
        self.assertEqual(len(cal_videos), 20)
        self.assertEqual(len(test_videos), 68)
        self.assertEqual(sum(v["expected_reps"] for v in test_videos), 432)
        self.assertEqual(sum(v["expected_reps"] for v in cal_videos), 176)

        cal_subjects = {v["subject_id"] for v in cal_videos}
        test_subjects = {v["subject_id"] for v in test_videos}
        self.assertEqual(cal_subjects, {"S01", "S02"})
        self.assertEqual(cal_subjects & test_subjects, set())

    def test_source_times_and_missing_labels(self):
        with open(os.path.join(BENCHMARK_DIR,"evaluation_manifest.json"), encoding="utf8") as f:
            videos = {v["video_id"]:v for v in json.load(f)["videos"]}
        r = videos["squat_diag_m1_6_7"]["reps"][0]
        self.assertEqual((r["t_start"],r["t_peak"],r["t_end"]), (.3, None, 2.))
        self.assertEqual(videos["qevd_0009_pushup"]["reps"][0]["gt_status"], None)
        self.assertEqual(videos["qevd_0019_pushup"]["label_kind"], "unlabeled")
        self.assertEqual(videos["qevd_0019_pushup"]["view_angle"], "frontal_0")
        self.assertEqual(sum(len(v["reps"]) for v in videos.values() if v["source"]=="CFRep"),184)

    def test_public_30_sha256_manifest(self):
        path = os.path.join(BENCHMARK_DIR, "public_30_sha256.json")
        with open(path, "r", encoding="utf-8") as f:
            pub = json.load(f)

        self.assertEqual(pub["count"], 30)
        clips = pub["clips"]
        self.assertEqual(sum(1 for c in clips if c["exercise"] == "squat"), 15)
        self.assertEqual(sum(1 for c in clips if c["exercise"] == "pushup"), 15)
        for c in clips:
            self.assertRegex(c["sha256"], r"^[0-9a-f]{64}$")

    def test_validate_manifest_rejects_subject_leakage(self):
        path = os.path.join(BENCHMARK_DIR, "evaluation_manifest.json")
        with open(path, "r", encoding="utf-8") as f:
            manifest = json.load(f)

        leaky = copy.deepcopy(manifest)
        leaky["videos"][0]["split"] = "test"  # S01 leaked into test
        ok, errs = validate_manifest(leaky)
        self.assertFalse(ok)
        self.assertTrue(any("leakage" in e.lower() for e in errs))


if __name__ == "__main__":
    unittest.main(verbosity=2)
