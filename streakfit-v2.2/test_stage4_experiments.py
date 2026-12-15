import json
import os
import tempfile
import unittest
import numpy as np

from cache_landmarks import build_filter_bank, reconstruct_frame_landmarks
from render_chapter4_figures import render_all
from run_chapter4_experiments import run_experiments


def _write_synthetic_npz(path: str, n_frames: int = 60, fps: float = 30.0, occluded: bool = False):
    norm = np.zeros((n_frames, 33, 4), dtype=np.float32)
    world = np.zeros((n_frames, 33, 4), dtype=np.float32)
    ts = np.arange(n_frames, dtype=np.float64) / fps
    bp_ms = np.full(n_frames, 25.0, dtype=np.float32)

    for t in range(n_frames):
        # Simple standing -> squat -> standing wave
        phase = np.sin(np.pi * t / max(1, n_frames - 1))
        hip_y = 0.55 + 0.22 * phase
        knee_x = 0.47 + 0.09 * phase
        pts = {
            11: (0.47, 0.28), 12: (0.47, 0.28),
            13: (0.47, 0.42), 14: (0.47, 0.42),
            15: (0.47, 0.55), 16: (0.47, 0.55),
            23: (0.47, hip_y), 24: (0.47, hip_y),
            25: (knee_x, 0.76), 26: (knee_x, 0.76),
            27: (0.47, 0.95), 28: (0.47, 0.95),
        }
        for idx, (nx, ny) in pts.items():
            vis = 0.05 if (occluded and idx in (27, 28)) else 0.95
            norm[t, idx] = (nx, ny, 0.0, vis)

    np.savez_compressed(
        path,
        norm_landmarks=norm,
        world_landmarks=world,
        timestamps=ts,
        blazepose_ms=bp_ms,
        meta=np.asarray([fps, 1280.0, 720.0], dtype=np.float64),
    )


class TestStage4Experiments(unittest.TestCase):
    def test_reconstruct_frame_landmarks_filter_modes(self):
        norm = np.zeros((33, 4), dtype=np.float32)
        for idx in (11, 12, 23, 24, 25, 26, 27, 28):
            norm[idx] = (0.5, 0.2 if idx < 23 else 0.5, 0.0, 0.95)
        for fm in ("none", "ema", "one_euro"):
            fbank = build_filter_bank(fm)
            lms = reconstruct_frame_landmarks(norm, None, (720, 1280, 3), 1.0, fm, fbank)
            self.assertIsNotNone(lms)
            self.assertIn(25, lms)

    def test_run_experiments_and_render_figures(self):
        with tempfile.TemporaryDirectory() as tmp:
            cache_dir = os.path.join(tmp, "cache")
            out_dir = os.path.join(tmp, "docs")
            os.makedirs(cache_dir, exist_ok=True)

            _write_synthetic_npz(os.path.join(cache_dir, "S03_squat_90_side.npz"))
            _write_synthetic_npz(os.path.join(cache_dir, "EXC_01_squat_occluded.npz"), occluded=True)

            manifest = {
                "videos": [
                    {
                        "video_id": "S03_squat_90_side",
                        "subject_id": "S03",
                        "exercise": "squat",
                        "tier": "tier_1", "label_kind":"faults", "verified_by_human":True,
                        "source": "self_collected_dual_cam",
                        "view_angle": "90_side",
                        "split": "test",
                        "reps": [{"rep_id": 1, "t_start": 0.2, "t_peak": 1.0, "t_end": 1.8, "gt_status": "valid", "gt_faults": []}],
                    },
                    {
                        "video_id": "EXC_01_squat_occluded",
                        "subject_id": "EXC_01",
                        "exercise": "squat",
                        "tier": "exception", "interval":[0,1.9], "label_kind":"confirmed_empty", "verified_by_human":True,
                        "source": "self_collected_dual_cam",
                        "view_angle": "occluded",
                        "split": "test",
                        "reps": [],
                    },
                ]
            }
            manifest_path = os.path.join(tmp, "manifest.json")
            with open(manifest_path, "w", encoding="utf-8") as f:
                json.dump(manifest, f)

            results = run_experiments(manifest_path, cache_dir, out_dir)
            self.assertEqual(results["cached_test_videos"], 2)
            self.assertEqual(len(results["table_4_3"]), 3)
            self.assertEqual(len(results["table_4_4"]), 5)
            self.assertTrue(os.path.isfile(os.path.join(out_dir, "CHAPTER4_RESULTS.json")))
            self.assertTrue(os.path.isfile(os.path.join(out_dir, "CHAPTER4_TABLES.md")))
            self.assertTrue(os.path.isfile(os.path.join(out_dir, "chapter4_csv", "table_4_1.csv")))

            render_all(os.path.join(out_dir, "CHAPTER4_RESULTS.json"), out_dir)
            self.assertTrue(os.path.isfile(os.path.join(out_dir, "FIG_4_1_CONFUSION_MATRIX.png")))
            self.assertTrue(os.path.isfile(os.path.join(out_dir, "FIG_4_2_FILTER_FSM_TRACE.png")))


if __name__ == "__main__":
    unittest.main(verbosity=2)
