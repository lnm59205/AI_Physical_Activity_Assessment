import json
import unittest
from pathlib import Path

from core_ai.occlusion_gate import OcclusionViewpointGate
import run_chapter4_experiments as chapter


class PushupCountingTest(unittest.TestCase):
    def test_ankles_optional_but_arm_and_hip_required(self):
        for missing in (None, 11, 13, 15, 23):
            with self.subTest(missing=missing):
                gate = OcclusionViewpointGate()
                pose = {i: dict(norm_x=.5, norm_y=.5, vis=.99)
                        for i in (11, 13, 15, 23) if i != missing}
                gate.check("pushup", pose, (640, 360), 1.)
                result = gate.check("pushup", pose, (640, 360), 2.)
                self.assertEqual(result.assessable, missing is None)

    def test_qevd_events(self):
        path = Path(chapter.DEFAULT_CACHE_DIR) / "qevd_0009_pushup.npz"
        if not path.exists():
            self.skipTest("QEVD cache unavailable")
        manifest = json.loads(Path(chapter.DEFAULT_MANIFEST).read_text(encoding="utf8"))
        video = next(v for v in manifest["videos"] if v["video_id"] == path.stem)
        cached = chapter.load_cached_video(str(path))
        for filt, counter, label in chapter.ABLATION_CONFIGS:
            with self.subTest(config=label):
                run = chapter.run_cached_sequence(cached, "pushup", filt, counter)
                reps = run["pred_reps"]
                self.assertEqual(len(reps), 8)
                self.assertEqual(sum(p is not None for _, p in chapter.matched(video, reps)), 8)
                if counter == "fsm":
                    self.assertTrue(all(p["verdict"] == "UNASSESSABLE" for p in reps))
