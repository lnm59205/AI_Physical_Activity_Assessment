import unittest
from fastapi.testclient import TestClient

from core_ai.engine import BiomechanicsEngine
from core_ai.one_euro_filter import FixedEMAFilter, OneEuroFilter
from server.app import app


def _make_squat_landmarks(knee_y=550, hip_y=400, knee_x=600, ankle_x=600, vis=0.95):
    return {
        11: {"x": 600, "y": 200, "vis": vis},
        12: {"x": 600, "y": 200, "vis": vis},
        23: {"x": 600, "y": hip_y, "vis": vis},
        24: {"x": 600, "y": hip_y, "vis": vis},
        25: {"x": knee_x, "y": knee_y, "vis": vis},
        26: {"x": knee_x, "y": knee_y, "vis": vis},
        27: {"x": ankle_x, "y": 700, "vis": vis},
        28: {"x": ankle_x, "y": 700, "vis": vis},
        29: {"x": ankle_x - 10, "y": 705, "vis": vis},
        30: {"x": ankle_x - 10, "y": 705, "vis": vis},
        31: {"x": ankle_x + 30, "y": 705, "vis": vis},
        32: {"x": ankle_x + 30, "y": 705, "vis": vis},
    }


class TestStage1Pipeline(unittest.TestCase):
    def test_occlusion_gate_triggers_unassessable_after_threshold(self):
        engine = BiomechanicsEngine(exercise_type="squat", enable_pose_detector=False)
        img_shape = (720, 1280, 3)

        # Standing frame -> assessable
        ok_lm = _make_squat_landmarks(knee_y=450, hip_y=280, vis=0.95)
        t0 = engine.evaluate_landmarks(ok_lm, img_shape, timestamp=1.0)
        self.assertEqual(t0["assessment_status"], "ASSESSED")

        # Occlude both ankles at t=1.10 (transient <= 0.25s -> still tolerated)
        occ_lm = _make_squat_landmarks(knee_y=450, hip_y=280, vis=0.95)
        occ_lm[27]["vis"] = 0.05
        occ_lm[28]["vis"] = 0.05
        t1 = engine.evaluate_landmarks(occ_lm, img_shape, timestamp=1.10)
        self.assertNotEqual(t1["assessment_status"], "UNASSESSABLE")

        # Occlusion persists > 0.25s at t=1.40 -> UNASSESSABLE with reason
        t2 = engine.evaluate_landmarks(occ_lm, img_shape, timestamp=1.40)
        self.assertEqual(t2["assessment_status"], "UNASSESSABLE")
        self.assertEqual(t2["state"], "UNASSESSABLE")
        self.assertEqual(t2["feedback_code"], "UNASSESSABLE")
        self.assertIn("Không thể đánh giá", t2["feedback"])

    def test_out_of_bounds_joint_triggers_unassessable(self):
        engine = BiomechanicsEngine(exercise_type="squat", enable_pose_detector=False)
        img_shape = (720, 1280, 3)

        oob_lm = _make_squat_landmarks(ankle_x=5, vis=0.95)  # norm_x = 5/1280 < 0.02
        engine.evaluate_landmarks(oob_lm, img_shape, timestamp=2.0)
        res = engine.evaluate_landmarks(oob_lm, img_shape, timestamp=2.35)
        self.assertEqual(res["assessment_status"], "UNASSESSABLE")
        self.assertIn("biên ảnh", res["feedback"])

    def test_filter_modes_and_ema_baseline(self):
        ema = FixedEMAFilter(alpha=0.35)
        v1 = ema.filter(100.0, 0.0)
        v2 = ema.filter(120.0, 0.033)
        self.assertAlmostEqual(v1, 100.0)
        self.assertAlmostEqual(v2, 0.35 * 120.0 + 0.65 * 100.0)
        # Gap > max_gap_sec resets filter
        v3 = ema.filter(150.0, 1.0)
        self.assertAlmostEqual(v3, 150.0)

        oe = OneEuroFilter(t0=0.0, x0=100.0)
        self.assertAlmostEqual(oe.filter(100.0, 0.0), 100.0)

    def test_ablation_counter_modes_on_engine(self):
        engine = BiomechanicsEngine(
            exercise_type="squat",
            filter_mode="none",
            counter_mode="simple_threshold",
            enable_pose_detector=False,
        )
        self.assertEqual(engine.filter_mode, "none")
        self.assertEqual(engine.counter_mode, "simple_threshold")

        img_shape = (720, 1280, 3)
        # Standing -> Deep squat -> Standing
        seq = [
            (1.0, 400, 550, 600),
            (1.2, 565, 550, 720),  # deep knee flexion (< 138 and <= 98.5)
            (1.4, 400, 550, 600),  # back up
        ]
        last_tel = None
        for ts, hip_y, knee_y, knee_x in seq:
            last_tel = engine.evaluate_landmarks(
                _make_squat_landmarks(knee_y=knee_y, hip_y=hip_y, knee_x=knee_x, vis=0.95),
                img_shape,
                timestamp=ts,
            )
        self.assertEqual(last_tel["reps_count"], 1)
        self.assertEqual(last_tel["last_rep_detail"]["verdict"], "VALID")

        # Switch dynamically to FSM
        engine.set_ablation_modes(filter_mode="ema", counter_mode="fsm")
        self.assertEqual(engine.filter_mode, "ema")
        self.assertEqual(engine.counter_mode, "fsm")
        self.assertEqual(engine.get_summary()["valid_reps"], 0)

    def test_ws_live_ablation_and_exercise_switch(self):
        client = TestClient(app)
        with client.websocket_connect("/ws/live?exercise=squat&filter_mode=one_euro&counter_mode=fsm") as ws:
            ws.send_json({"action": "set_ablation", "filter_mode": "ema", "counter_mode": "simple_threshold"})
            resp = ws.receive_json()
            self.assertEqual(resp["type"], "ablation_changed")
            self.assertEqual(resp["filter_mode"], "ema")
            self.assertEqual(resp["counter_mode"], "simple_threshold")

            ws.send_json({"action": "change_exercise", "exercise": "pushup"})
            resp2 = ws.receive_json()
            self.assertEqual(resp2["type"], "exercise_changed")
            self.assertEqual(resp2["exercise"], "pushup")


if __name__ == "__main__":
    unittest.main(verbosity=2)
