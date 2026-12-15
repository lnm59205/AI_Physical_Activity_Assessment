import math
import unittest
from fastapi.testclient import TestClient

from core_ai.engine import BiomechanicsEngine
from server.app import app


def _lm(pts, vis=0.95):
    return {idx: {"x": float(x), "y": float(y), "vis": vis} for idx, (x, y) in pts.items()}


def _point_at_angle(origin, length, deg):
    rad = math.radians(deg)
    return (origin[0] + length * math.cos(rad), origin[1] + length * math.sin(rad))


class TestStage2Exercises(unittest.TestCase):
    def test_api_exercises_lists_all_five(self):
        client = TestClient(app)
        res = client.get("/api/exercises")
        self.assertEqual(res.status_code, 200)
        ids = {ex["id"] for ex in res.json()["exercises"]}
        self.assertEqual(ids, {"squat", "pushup", "situp", "pike_pushup", "good_morning"})

    def test_situp_valid_incomplete_rom_and_foot_lift(self):
        engine = BiomechanicsEngine(exercise_type="situp", enable_pose_detector=False)
        img_shape = (720, 1280, 3)

        def make_situp(torso_angle_from_horiz, ankle_y=550):
            hip = (600, 550)
            knee = (740, 460)
            sh = _point_at_angle(hip, 200, 180 + torso_angle_from_horiz)
            ankle = (840, ankle_y)
            return _lm({11: sh, 12: sh, 23: hip, 24: hip, 25: knee, 26: knee, 27: ankle, 28: ankle})

        # 1) Valid rep: lying (angle ~145) -> peak curl (angle ~50) -> lying
        for ts, ang in [(1.0, 10), (1.3, 55), (1.6, 100), (1.9, 55), (2.2, 10)]:
            tel = engine.evaluate_landmarks(make_situp(ang), img_shape, timestamp=ts)
        self.assertEqual(tel["reps_count"], 1)
        self.assertEqual(tel["last_rep_detail"]["verdict"], "VALID")

        # 2) Incomplete ROM: only reaches ~80 deg (> 68)
        for ts, ang in [(2.6, 10), (2.9, 55), (3.2, 65), (3.5, 55), (3.8, 10)]:
            tel = engine.evaluate_landmarks(make_situp(ang), img_shape, timestamp=ts)
        self.assertEqual(tel["invalid_reps"], 1)
        self.assertEqual(tel["last_rep_detail"]["error_code"], "INCOMPLETE_ROM")

        # 3) Foot lift: ankles rise sharply during situp
        for ts, ang, ay in [(4.2, 10, 550), (4.5, 55, 440), (4.8, 100, 430), (5.1, 55, 440), (5.4, 10, 550)]:
            tel = engine.evaluate_landmarks(make_situp(ang, ankle_y=ay), img_shape, timestamp=ts)
        self.assertEqual(tel["invalid_reps"], 2)
        self.assertEqual(tel["last_rep_detail"]["error_code"], "FOOT_LIFT")

    def test_pike_pushup_valid_shallow_and_collapsed_hip(self):
        engine = BiomechanicsEngine(exercise_type="pike_pushup", enable_pose_detector=False)
        img_shape = (720, 1280, 3)

        def make_pike(elbow_deg, hip_deg=90.0):
            wrist = (500, 620)
            elbow = (500, 500)
            # Shoulder relative to elbow to produce desired Vai-Khuyu-Cotay angle (wrist is at +90 deg)
            sh = _point_at_angle(elbow, 120, -90 + (180 - elbow_deg))
            # Place hip and ankle to form Vai-Hong-CoChan = hip_deg
            hip = (sh[0] + 160, sh[1] - 120)
            v_sh = (sh[0] - hip[0], sh[1] - hip[1])
            base_rad = math.atan2(v_sh[1], v_sh[0])
            ankle = (
                hip[0] + 200 * math.cos(base_rad - math.radians(hip_deg)),
                hip[1] + 200 * math.sin(base_rad - math.radians(hip_deg)),
            )
            return _lm({11: sh, 12: sh, 13: elbow, 14: elbow, 15: wrist, 16: wrist, 23: hip, 24: hip, 27: ankle, 28: ankle})

        # 1) Valid pike pushup
        for ts, elb in [(1.0, 165), (1.3, 120), (1.6, 85), (1.9, 120), (2.2, 165)]:
            tel = engine.evaluate_landmarks(make_pike(elb, hip_deg=90.0), img_shape, timestamp=ts)
        self.assertEqual(tel["reps_count"], 1)
        self.assertEqual(tel["last_rep_detail"]["verdict"], "VALID")

        # 2) Shallow pike pushup (min_elbow=112 > 100)
        for ts, elb in [(2.6, 165), (2.9, 125), (3.2, 112), (3.5, 125), (3.8, 165)]:
            tel = engine.evaluate_landmarks(make_pike(elb, hip_deg=90.0), img_shape, timestamp=ts)
        self.assertEqual(tel["invalid_reps"], 1)
        self.assertEqual(tel["last_rep_detail"]["error_code"], "SHALLOW_PIKE_PUSHUP")

        # 3) Collapsed hip angle (hip_deg=155 > 125)
        for ts, elb in [(4.2, 165), (4.5, 120), (4.8, 85), (5.1, 120), (5.4, 165)]:
            tel = engine.evaluate_landmarks(make_pike(elb, hip_deg=155.0), img_shape, timestamp=ts)
        self.assertEqual(tel["invalid_reps"], 2)
        self.assertEqual(tel["last_rep_detail"]["error_code"], "COLLAPSED_HIP_ANGLE")

    def test_good_morning_valid_incomplete_and_knee_flexion(self):
        engine = BiomechanicsEngine(exercise_type="good_morning", enable_pose_detector=False)
        img_shape = (720, 1280, 3)

        def make_gm(hip_deg, knee_deg=170.0):
            ankle = (600, 680)
            knee = (600, 500)
            # Place hip so Hong-Goi-CoChan = knee_deg
            hip = _point_at_angle(knee, 180, -90 - (180 - knee_deg))
            v_knee = (knee[0] - hip[0], knee[1] - hip[1])
            base_rad = math.atan2(v_knee[1], v_knee[0])
            sh = (
                hip[0] + 200 * math.cos(base_rad - math.radians(hip_deg)),
                hip[1] + 200 * math.sin(base_rad - math.radians(hip_deg)),
            )
            return _lm({11: sh, 12: sh, 23: hip, 24: hip, 25: knee, 26: knee, 27: ankle, 28: ankle})

        # 1) Valid good morning
        for ts, h_ang in [(1.0, 172), (1.3, 130), (1.6, 90), (1.9, 130), (2.2, 172)]:
            tel = engine.evaluate_landmarks(make_gm(h_ang, knee_deg=170.0), img_shape, timestamp=ts)
        self.assertEqual(tel["reps_count"], 1)
        self.assertEqual(tel["last_rep_detail"]["verdict"], "VALID")

        # 2) Incomplete hip hinge (min_hip=118 > 105)
        for ts, h_ang in [(2.6, 172), (2.9, 135), (3.2, 118), (3.5, 135), (3.8, 172)]:
            tel = engine.evaluate_landmarks(make_gm(h_ang, knee_deg=170.0), img_shape, timestamp=ts)
        self.assertEqual(tel["invalid_reps"], 1)
        self.assertEqual(tel["last_rep_detail"]["error_code"], "INCOMPLETE_HIP_HINGE")

        # 3) Excessive knee flexion (knee_deg=110 < 135)
        for ts, h_ang in [(4.2, 172), (4.5, 130), (4.8, 90), (5.1, 130), (5.4, 172)]:
            tel = engine.evaluate_landmarks(make_gm(h_ang, knee_deg=110.0), img_shape, timestamp=ts)
        self.assertEqual(tel["invalid_reps"], 2)
        self.assertEqual(tel["last_rep_detail"]["error_code"], "EXCESSIVE_KNEE_FLEXION")

    def test_tier2_occlusion_gate(self):
        engine = BiomechanicsEngine(exercise_type="good_morning", enable_pose_detector=False)
        img_shape = (720, 1280, 3)
        lm = _lm({11: (600, 180), 12: (600, 180), 23: (600, 360), 24: (600, 360), 25: (600, 520), 26: (600, 520), 27: (600, 680), 28: (600, 680)})
        lm[27]["vis"] = 0.05
        lm[28]["vis"] = 0.05
        engine.evaluate_landmarks(lm, img_shape, timestamp=1.0)
        tel = engine.evaluate_landmarks(lm, img_shape, timestamp=1.35)
        self.assertEqual(tel["assessment_status"], "UNASSESSABLE")
        self.assertIn("Không thể đánh giá", tel["feedback"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
