"""Measurements for an air-squat rep on the image plane."""

import math
from statistics import median

from core_ai.geometry import calculate_angle_2d


class SquatTechnique:
    def __init__(self, cfg):
        self.cfg = cfg
        self.standing = None
        self.references = [None, None]
        self.history = [[], []]
        self.clear_rep()

    def clear_rep(self):
        self.bottom = None
        self.previous_depth = None
        self.depth_confirmed = False
        self.depth_gap = False
        self.depth_peak = None
        self.depth_window = []
        self.depth_samples = 0
        self.turn = []
        self.fast_bottom = False
        self.depth_supported = None
        self.heels = [dict(last=None, run=None, duration=0., observed=0., peak=None) for _ in range(2)]
        self.gaps = []
        self.single_samples = [0, 0]
        self.single_supported = False
        self.bridged = False

    def break_foot_track(self):
        for h in self.heels:
            h["last"] = h["run"] = None

    def gap(self, now, reason="pose"):
        self.gaps.append((now, reason))
        self.previous_depth = None
        self.break_foot_track()

    def _visible(self, points):
        return all(p is not None and 0 <= p[2] <= 1 and 0 <= p[3] <= 1 and p[4] >= self.cfg["technique_visibility_min"] for p in points)

    def frontal_body(self, landmarks):
        """Use a complete high-confidence leg only if the opposite hip/knee is missing."""
        heights, lengths = [], []
        confidence = 1.
        self.sample_issue = "joints"

        def quality(p):
            if (not p or p.get("world") is None or len(p["world"]) != 3
                    or not all(map(math.isfinite,p["world"]))):
                return 0.
            return min(p.get("vis",0),p.get("world_vis",0))

        for side, ids in enumerate(((23,25,27),(24,26,28))):
            hip,knee,ankle = (landmarks.get(i) for i in ids)
            q = min(quality(hip),quality(knee))
            if q < self.cfg["technique_visibility_min"]:
                continue
            confidence = min(confidence,q)
            h,k = hip["world"],knee["world"]
            heights.append(h[1]-k[1])
            if quality(ankle) < self.cfg["technique_visibility_min"]:
                continue
            thigh, shin = math.dist(h,k), math.dist(k,ankle["world"])
            if min(thigh,shin) > 1e-6:
                lengths.append((thigh+shin,side,min(q,quality(ankle))))
        if not lengths:
            if heights:
                self.sample_issue = "ankles"
            return None
        scale = max(item[0] for item in lengths)
        if len(heights)==1:
            length,side,q = lengths[0]
            if q < self.cfg["single_leg_visibility_min"]:
                return None
            return (q,heights[0]/length,None,("left","right")[side])
        if heights[0]*heights[1] < 0 and max(map(abs,heights)) > self.cfg["depth_consistency_ratio"]*scale:
            self.sample_issue = "disagree"
            return None
        # Opposite signs within measurement noise: use the midpoint, not the nearer leg.
        height = sum(heights)/2 if heights[0]*heights[1] < 0 else min(heights,key=abs)
        return (confidence,height/scale,None,"front")

    def sample(self, sides, frontal):
        bodies, feet = [], []
        for side, (shoulder, hip, knee, ankle, heel, toe) in enumerate(sides):
            if self._visible((hip, knee, ankle)):
                leg = math.dist(hip[:2], knee[:2]) + math.dist(knee[:2], ankle[:2])
                if leg > 0.0:
                    hip_angle = (
                        calculate_angle_2d(shoulder[:2], hip[:2], knee[:2])
                        if self._visible((shoulder,)) else None
                    )
                    # Avoid smoothing lag at the reversal. Keep the filtered leg length as scale.
                    hip_y = hip[5] if len(hip) > 5 else hip[1]
                    knee_y = knee[5] if len(knee) > 5 else knee[1]
                    bodies.append((min(hip[4], knee[4], ankle[4]), (hip_y - knee_y) / leg, hip_angle, side))
                if leg > 0.0 and self._visible((heel, toe)) and abs(toe[0] - heel[0]) >= (.22 if frontal else .14) * leg:
                    tilt = math.degrees(math.atan2(toe[1] - heel[1], abs(toe[0] - heel[0])))
                    feet.append((tilt, min(heel[4], toe[4]), math.dist(heel[:2], toe[:2]),
                                 heel[1], toe[1], ankle[1], toe[0]))
                    continue
            feet.append(None)
        body = max(bodies, key=lambda item: item[0], default=None)
        return (None if frontal else body), feet

    def calibrate(self, knee_angle, body, feet):
        if body is not None and body[2] is not None:
            self.standing = (knee_angle, body[2])
        for i, foot in enumerate(feet):
            samples = self.history[i]
            if not foot:
                samples.clear()
                self.references[i] = None
                continue
            ref = self.references[i] or (samples[0] if samples else None)
            if ref and len(foot) > 6 and len(ref) > 6 and math.hypot(foot[6]-ref[6],foot[4]-ref[4]) > .30*ref[2]:
                samples.clear()
                self.references[i] = None
            samples.append(foot)
            del samples[:-7]
            if len(samples) >= 3:
                ref = tuple(map(median, zip(*samples)))
                if sum(abs(f[0]-ref[0]) <= 4 for f in samples) >= 3:
                    self.references[i] = ref

    def _support(self, offset):
        if self.depth_supported is None or offset > self.depth_supported:
            self.depth_supported = offset
        self.depth_confirmed = self.depth_supported >= 0

    def observe(self, now, knee_angle, body, feet, issue="joints"):
        # Image y grows downwards. Confirm on two consecutive same-side frames.
        previous = self.previous_depth
        if previous and not 0 < now - previous[0] <= self.cfg["technique_sample_gap_sec"]:
            self.gaps.extend(((previous[0],"timing"), (now,"timing")))
            previous = None
        self.previous_depth = (now, body) if body else None
        if body is None:
            self.gaps.append((now,issue))
            if issue in ("disagree","projection"):
                self.depth_window.clear()
            self.turn.clear()
        else:
            self.depth_samples += 1
            single = len(body)>3 and body[3] in ("left","right")
            if single:
                self.single_samples[int(body[3]=="right")] += 1
            if not previous or previous[1][3:] != body[3:]:
                self.turn.clear()
            self.turn = self.turn[-2:] + [(now, body[1], knee_angle, body[0])]
            if not single and len(self.turn) == 3:
                a, b, c = self.turn
                margin = self.cfg["depth_consistency_ratio"]
                # At low FPS a short reversal can straddle the sampling grid.
                if b[1] > max(a[1], c[1]) and c[0]-a[0] >= .12:
                    if (b[1] >= 0 and max(a[1], c[1]) >= -margin
                            and min(a[3], b[3], c[3]) >= .85 and b[2] <= 100
                            and b[2] <= min(a[2], c[2]) + 12 and max(a[2], c[2]) - b[2] >= 8
                            and max((b[1]-a[1])/(b[0]-a[0]), (b[1]-c[1])/(c[0]-b[0])) <= 3):
                        self.fast_bottom = True
                        self._support(b[1])
            self.depth_window = [(t, b) for t, b in self.depth_window if 0 < now-t <= .30 and b[3:] == body[3:]]
            self.depth_window.append((now, body))
            margin = self.cfg["depth_consistency_ratio"]
            window = self.depth_window[-3:]
            if len(window)==3:
                if single:
                    self.single_supported = True
                offsets = [b[1] for _,b in window]
                self._support(median(offsets) if max(offsets)-min(offsets) <= margin else min(offsets))
            # A short dropout can be bridged by two real, agreeing observations.
            if not single and not previous and len(window)>=2:
                t,prior = window[-2]
                if (now-t <= .15 and min(prior[0],body[0]) >= .85 and
                        min(prior[1],body[1]) >= 0 and abs(prior[1]-body[1]) <= margin
                        and knee_angle <= 100 and self.bottom and self.bottom[1] < knee_angle
                        and t < self.bottom[0] < now):
                    self.bridged = True
                    self._support(min(prior[1],body[1]))
            if self.depth_peak is None or body[1] > self.depth_peak:
                self.depth_peak = body[1]
            if not single and previous and previous[1][3:] == body[3:]:
                a,b = previous[1][1],body[1]
                self._support((a+b)/2 if abs(a-b) <= margin else min(a,b))
        if self.bottom is None or knee_angle < self.bottom[1]:
            self.bottom = (now, knee_angle, body)
        for h, foot, ref in zip(self.heels, feet, self.references):
            if (not foot or not ref or not .75 <= foot[2]/ref[2] <= 1.25
                    or (len(foot) > 6 and len(ref) > 6 and abs(foot[6]-ref[6]) > .30*ref[2])):
                h["run"] = h["last"] = None
                continue
            rise = foot[0]-ref[0]
            dt = now-h["last"] if h["last"] is not None else math.inf
            continuous = 0 < dt <= self.cfg["technique_sample_gap_sec"]
            h["last"] = now
            if continuous:
                h["observed"] += dt
            h["peak"] = max(h["peak"] or 0., rise)
            # A toe moving down alone cannot establish heel lift.
            lifted = (ref[3]-foot[3] >= .12*ref[2] and
                      abs(ref[4]-foot[4]) <= .15*ref[2] and ref[5]-foot[5] >= .05*ref[2])
            if not lifted or rise < self.cfg["heel_rise_min_deg"]:
                h["run"] = None
                continue
            if h["run"] is None or not continuous:
                h["run"] = now
            h["duration"] = max(h["duration"], now-h["run"])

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
        nearby = [(abs(t-bottom_time),reason) for t,reason in self.gaps
                  if abs(t-bottom_time) <= self.cfg["technique_sample_gap_sec"]]
        self.depth_gap = bool(nearby)
        issue = min(nearby,key=lambda item:item[0])[1] if nearby else None
        if self.depth_samples and sum(self.single_samples)==self.depth_samples and not self.single_supported:
            self.depth_gap, issue = True, "single"
        depth_check = "unassessed"
        if self.depth_confirmed:
            depth_check = "below"
        elif not self.depth_gap and self.depth_supported is not None and self.depth_peak <= self.cfg["depth_consistency_ratio"]:
            depth_check = "above"
        for h in self.heels:
            h["check"] = ("heel_rise" if h["duration"] >= self.cfg["heel_rise_hold_sec"] else
                          "no_sustained_rise" if h["observed"] >= .6*(now-start) else "unassessed")
        idx = max(range(2), key=lambda i: (self.heels[i]["check"] == "heel_rise", self.heels[i]["observed"]))
        heel = self.heels[idx]
        return {
            "depth_check": depth_check,
            "depth_supported_ratio": round(self.depth_supported, 5) if self.depth_supported is not None else None,
            "depth_samples": self.depth_samples,
            "depth_gap_reason": issue,
            "depth_gap_count": len(nearby),
            "depth_bridged": self.bridged,
            "single_leg_samples": dict(zip(("left","right"),self.single_samples)),
            "fast_bottom": self.fast_bottom,
            "depth_peak_ratio": round(self.depth_peak, 4) if self.depth_peak is not None else None,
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
            "heel_checks": dict(zip(("left","right"), [h["check"] for h in self.heels])),
            "heel_check": heel["check"],
            "heel_side": ("left", "right")[idx] if heel["peak"] is not None else None,
            "heel_max_change_deg": round(heel["peak"],1) if heel["peak"] is not None else None,
            "heel_rise_sec": round(heel["duration"],3),
            "heel_observed_sec": round(heel["observed"],3),
        }
