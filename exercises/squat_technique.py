"""Measurements for an air-squat rep on the image plane."""

import math

from core_ai.geometry import calculate_angle_2d


class SquatTechnique:
    def __init__(self, cfg):
        self.cfg = cfg
        self.standing = None
        self.foot_side = None
        self.foot_reference = None
        self.clear_rep()

    def clear_rep(self):
        self.bottom = None
        self.break_foot_track()
        self.heel_duration = 0.0
        self.heel_observed = 0.0
        self.heel_max = None

    def break_foot_track(self):
        self.heel_run = self.heel_last = None

    def _visible(self, points):
        return all(p is not None and p[4] >= self.cfg["technique_visibility_min"] for p in points)

    def sample(self, sides, frontal):
        if frontal:
            return None, (None, None)
        bodies, feet = [], []
        for shoulder, hip, knee, ankle, heel, toe in sides:
            if self._visible((hip, knee, ankle)):
                leg = math.dist(hip[:2], knee[:2]) + math.dist(knee[:2], ankle[:2])
                if leg > 0.0:
                    hip_angle = (
                        calculate_angle_2d(shoulder[:2], hip[:2], knee[:2])
                        if self._visible((shoulder,)) else None
                    )
                    bodies.append((min(hip[4], knee[4], ankle[4]), (hip[1] - knee[1]) / leg, hip_angle))
                if leg > 0.0 and self._visible((heel, toe)) and abs(toe[0] - heel[0]) >= 0.08 * leg:
                    tilt = math.degrees(math.atan2(toe[1] - heel[1], abs(toe[0] - heel[0])))
                    feet.append((tilt, min(heel[4], toe[4])))
                    continue
            feet.append(None)
        body = max(bodies, key=lambda item: item[0], default=None)
        return body, feet

    def calibrate(self, knee_angle, body, feet):
        if body is not None and body[2] is not None:
            self.standing = (knee_angle, body[2])
        if self.foot_reference is None:
            available = [(index, foot) for index, foot in enumerate(feet) if foot is not None]
            if available:
                self.foot_side, foot = max(available, key=lambda item: item[1][1])
                self.foot_reference = foot[0]

    def observe(self, now, knee_angle, body, feet):
        if self.bottom is None or knee_angle < self.bottom[1]:
            self.bottom = (now, knee_angle, body)
        foot = None if self.foot_side is None else feet[self.foot_side]
        if foot is None:
            self.break_foot_track()
            return
        rise = foot[0] - self.foot_reference
        gap = now - self.heel_last if self.heel_last is not None else math.inf
        continuous = 0 < gap <= self.cfg["technique_sample_gap_sec"]
        if continuous:
            self.heel_observed += gap
        self.heel_last = now
        self.heel_max = max(self.heel_max or 0.0, rise)
        if rise < self.cfg["heel_rise_min_deg"]:
            self.heel_run = None
            return
        if self.heel_run is None or not continuous:
            self.heel_run = now
        self.heel_duration = max(self.heel_duration, now - self.heel_run)

    def detail(self, start, now, knee_angle, body):
        bottom_time, _, bottom_body = self.bottom
        hip = body[2] if body else None
        baseline = self.standing
        return_check = "unassessed"
        if hip is not None and baseline is not None:
            return_check = (
                "near_standing" if knee_angle >= baseline[0] - self.cfg["standing_knee_tolerance_deg"]
                and hip >= baseline[1] - self.cfg["standing_hip_tolerance_deg"] else "not_confirmed_at_count"
            )
        heel_check = "unassessed"
        if self.heel_duration >= self.cfg["heel_rise_hold_sec"]:
            heel_check = "heel_rise"
        elif self.heel_observed >= 0.60 * (now - start):
            heel_check = "no_sustained_rise"
        return {
            "start_sec": round(start, 3),
            "bottom_sec": round(bottom_time, 3),
            "counted_sec": round(now, 3),
            "descent_sec": round(bottom_time - start, 3),
            "ascent_to_count_sec": round(now - bottom_time, 3),
            "hip_below_knee_leg_ratio": round(bottom_body[1], 3) if bottom_body else None,
            "hip_bottom_deg": round(bottom_body[2], 1) if bottom_body and bottom_body[2] is not None else None,
            "knee_at_count_deg": round(knee_angle, 1),
            "hip_at_count_deg": round(hip, 1) if hip is not None else None,
            "standing_knee_deg": round(baseline[0], 1) if baseline else None,
            "standing_hip_deg": round(baseline[1], 1) if baseline else None,
            "standing_check": return_check,
            "heel_check": heel_check,
            "heel_side": ("left", "right")[self.foot_side] if self.foot_side is not None else None,
            "heel_max_change_deg": round(self.heel_max, 1) if self.heel_max is not None else None,
            "heel_rise_sec": round(self.heel_duration, 3),
            "heel_observed_sec": round(self.heel_observed, 3),
        }
