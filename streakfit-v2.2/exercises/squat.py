import math
import time
from exercises.base_exercise import BaseExercise
from exercises.squat_technique import SquatTechnique
from core_ai.geometry import (
    BIOMECHANICS_CONFIG,
    apply_slew_rate_guard,
    calculate_angle_2d,
    calculate_angle_3d,
    calculate_distance_2d,
    calculate_vertical_angle,
    extract_landmark_coords,
    fuse_bilateral_angle,
)


DEPTH_MESSAGES = {
    "pose": "Mất dấu người tập gần đáy.",
    "joints": "Hông hoặc gối chưa đủ rõ ở đáy.",
    "ankles": "Thiếu mốc cổ chân để đo độ sâu.",
    "disagree": "Hai chân cho kết quả độ sâu 3D trái nhau.",
    "projection": "Độ sâu 2D và 3D trái nhau ở góc chéo.",
    "world": "Thiếu dữ liệu 3D ở đáy.",
    "timing": "Khoảng cách giữa các mẫu ở đáy quá dài.",
    "single": "Chưa đủ mẫu liên tiếp của cùng một chân."
}


class SquatEvaluator(BaseExercise):
    """
    Bộ đánh giá kỹ thuật squat từ điểm khớp ước lượng:
    - Không gian tọa độ đẳng hướng sub-pixel (triệt tiêu sai số tỷ lệ khung hình 16:9 / 9:16).
    - Chuẩn hóa nhân trắc học bất biến tỷ lệ (Scale-Invariant Anthropometrics): chặn triệt để gian lận ngồi ghế.
    - Hợp nhất song phương mượt Softmax (Smooth Bilateral Fusion) + Chặn xung vận tốc góc phi vật lý (Slew-Rate Guard).
    - Phát hiện lỗi chụm gối khi góc chéo đủ quan sát.
    - Máy trạng thái trễ 5 pha (5-State Hysteresis FSM).
    """
    def __init__(self, *, fusion_mode="guarded", depth_mode="image_2d", counter_mode="fsm"):
        super().__init__(name="Squat", exercise_id="squat", counter_mode=counter_mode)
        self.cfg = BIOMECHANICS_CONFIG["squat"]
        if fusion_mode not in {"legacy", "softmax", "guarded"}:
            raise ValueError(f"Unknown fusion mode: {fusion_mode}")
        self.fusion_mode = fusion_mode
        if depth_mode not in {"image_2d", "world_3d", "auto"}:
            raise ValueError(f"Unknown depth mode: {depth_mode}")
        self.depth_mode = depth_mode
        self.meta.update({
            "name": "Squat Kỹ Thuật",
            "validDepthMin": self.cfg["valid_depth_min"],
            "validDepthMax": self.cfg["valid_depth_max"],
            "lockoutAngle": self.cfg["lockout_angle"],
            "caloriesPerRep": self.cfg["calories_per_rep"],
        })
        self.fsm_timeout_sec = self.cfg["fsm_timeout_sec"]
        self.lost_person_timeout_sec = self.cfg["lost_person_timeout_sec"]
        self.reset()

    def reset(self):
        super().reset()
        self.min_knee_angle = 180.0
        self.current_knee_angle = 180.0
        self.current_torso_angle = 0.0
        self.max_torso_angle = 0.0
        self.down_frames = 0
        self.posture_error_frames = 0
        self.valgus_observed = False
        self.valgus_frames = 0
        self.rep_start_time = 0.0
        self.last_standing_time = 0.0
        self.last_valid_pose_time = 0.0
        self.prev_filtered_knee = None
        self.has_standing_baseline = False
        self.depth_view_limited = False
        self.depth_source = "image_2d"
        self.rep_depth_source = "image_2d"
        self.rep_depth_uncertain = False
        self.detected_view = "side"
        self.view_ready, self.pending_view, self.view_count = False, None, 0
        self.technique = SquatTechnique(self.cfg)

    def _estimate_view(self, landmarks, pairs, torso_len):
        widths, turns = [], []
        for i, (a,b) in zip((11,23),pairs):
            if not all(p and p[4] >= .45 and 0 <= p[2] <= 1 and 0 <= p[3] <= 1 for p in (a,b)):
                continue
            widths.append(abs(a[0]-b[0])/torso_len)
            points = (landmarks[i], landmarks[i+1])
            if not all(p.get("world") is not None and len(p["world"]) == 3 and all(map(math.isfinite,p["world"]))
                       and min(p["vis"],p.get("world_vis",p["vis"])) >= .65 for p in points):
                continue
            x,y = (p["world"] for p in points)
            span = math.hypot(x[0]-y[0],x[2]-y[2])
            if span > .08:
                turns.append(abs(x[2]-y[2])/span)
        if not widths:
            return self.detected_view
        if max(widths)<(.27 if self.view_ready and self.detected_view != "side" else .35) or (len(turns)==2 and min(turns)>.86):
            return "side"
        # A wide projection alone cannot establish a frontal stance if yaw is unreliable.
        if not turns and any(landmarks.get(i,{}).get("world") is not None for i in (11,12,23,24)):
            return "diagonal"
        if len(widths)==2 and max(widths)>=.55 and min(widths)>=.28 and (not turns or max(turns)<.38):
            return "front"
        return "diagonal"

    def _update_view(self, candidate):
        self.view_count = self.view_count+1 if candidate == self.pending_view else 1
        self.pending_view = candidate
        if not self.view_ready or self.view_count >= 3:
            if candidate != self.detected_view:
                self.technique = SquatTechnique(self.cfg)
                self.has_standing_baseline = False
                self.prev_filtered_knee = None
            self.detected_view = candidate
            self.view_ready = True

    def _diagonal_valgus(self, landmarks):
        # Project onto the pelvis axis rather than comparing screen X in an oblique view.
        points = [landmarks.get(i) for i in range(23,29)]
        if not all(p and p.get("world") is not None and len(p["world"]) == 3
                   and all(map(math.isfinite,p["world"]))
                   and min(p["vis"],p.get("world_vis",0)) >= self.cfg["technique_visibility_min"]
                   and 0 <= p.get("norm_x",.5) <= 1 and 0 <= p.get("norm_y",.5) <= 1 for p in points):
            return None
        hip, other, left, right, ankle, far = (p["world"] for p in points)
        dx,dz = other[0]-hip[0], other[2]-hip[2]
        width = math.hypot(dx,dz)
        if width < .08:
            return None
        def span(a,b):
            return ((b[0]-a[0])*dx + (b[2]-a[2])*dz)/width
        stance = span(ankle,far)
        return (stance >= .8*width and 0 < span(left,right) < self.cfg["valgus_knee_to_ankle_ratio"]*stance
                and span(ankle,left) > .08*stance and span(right,far) > .08*stance)

    def set_depth_mode(self, mode):
        if mode not in {"image_2d", "world_3d", "auto"}:
            raise ValueError(f"Unknown depth mode: {mode}")
        self.depth_mode = mode

    def _world_knee_angle(self, landmarks, ids):
        joints = [landmarks.get(index) for index in ids]
        if not all(
            joint is not None and joint.get("world") is not None and len(joint["world"]) == 3
            and all(map(math.isfinite, joint["world"])) and 0 <= joint.get("norm_x", .5) <= 1 and 0 <= joint.get("norm_y", .5) <= 1
            and min(joint.get("vis", 0.0), joint.get("world_vis", 0.0)) >= self.cfg["vis_bilateral_thresh"]
            for joint in joints
        ):
            return None
        return calculate_angle_3d(*(joint["world"] for joint in joints))

    def to_telemetry_dict(self, has_person=True):
        packet = super().to_telemetry_dict(has_person)
        packet["detected_view"] = self.detected_view
        packet["depth_source"] = self.depth_source
        packet["depth_mode"] = self.depth_mode
        packet["active_valid_depth_max"] = None
        packet["depth_criterion"] = "hip_at_or_below_knee"
        packet["depth_view_limited"] = bool(has_person and self.depth_view_limited)
        packet["is_valid_depth"] = bool(
            has_person
            and not packet["depth_view_limited"]
            and self.state == "BOTTOM" and self.technique.depth_confirmed and not self.rep_depth_uncertain
        )
        if packet["depth_view_limited"] and self.has_standing_baseline and packet["feedback_code"] == "READY":
            packet["feedback"] = "Chưa đủ dữ liệu 3D. Giữ cả hai chân trong khung hoặc quay ngang."
            packet["feedback_code"] = "SQUAT_VIEW_LIMITED"
        return packet

    def interrupt_tracking(self):
        self._abort_active_rep()
        self.view_ready, self.pending_view, self.view_count = False, None, 0
        self.technique = SquatTechnique(self.cfg)
        self.prev_filtered_knee = None
        self.last_valid_pose_time = 0.0
        self.last_standing_time = 0.0
        self.has_standing_baseline = False

    def _abort_active_rep(self, msg="Stand tall to start.", hud_msg="Rep timed out - Reset to READY"):
        if self.state in ("DOWN", "BOTTOM", "UP"):
            self.technique.clear_rep()
            self.state = "READY"
            self.min_knee_angle = 180.0
            self.max_torso_angle = 0.0
            self.down_frames = 0
            self.posture_error_frames = 0
            self.valgus_frames = 0
            self.rep_start_time = 0.0
            self.current_errors.clear()
            self.is_form_correct = True
            self.feedback_message = msg
            self.hud_message = hud_msg
            self.feedback_code = "READY"

    def evaluate(self, landmarks, img_shape, current_time=0.0):
        self.rep_just_completed = False
        self.last_rep_detail = None
        self.depth_view_limited = False
        self.depth_source = "image_2d"
        now = current_time if current_time > 0 else time.time()
        cfg = self.cfg

        if not landmarks:
            self.technique.break_foot_track()
            self.technique.previous_depth = None
            if self.state in ("DOWN","BOTTOM","UP"):
                self.technique.gap(now)
            self.prev_filtered_knee = None
            if (
                self.state in ("DOWN", "BOTTOM", "UP")
                and self.last_valid_pose_time > 0.0
                and (now - self.last_valid_pose_time) >= self.lost_person_timeout_sec
            ):
                self._abort_active_rep("No person detected", "No person detected - Reset")
            else:
                self.feedback_message = "No person detected"
                self.hud_message = "No person detected"
                self.feedback_code = "NO_PERSON"
            return False

        def _get_lm(idx):
            pt = landmarks.get(idx) if isinstance(landmarks, dict) else None
            if pt is None:
                return None
            coords = extract_landmark_coords(pt, img_shape)
            return (*coords, pt.get("raw_y_px", coords[1]))

        l_sh = _get_lm(11)
        r_sh = _get_lm(12)
        l_hip = _get_lm(23)
        r_hip = _get_lm(24)
        l_kn = _get_lm(25)
        r_kn = _get_lm(26)
        l_an = _get_lm(27)
        r_an = _get_lm(28)

        left_vis = (l_hip[4] + l_kn[4] + l_an[4]) / 3.0 if (l_hip and l_kn and l_an) else 0.0
        right_vis = (r_hip[4] + r_kn[4] + r_an[4]) / 3.0 if (r_hip and r_kn and r_an) else 0.0

        if left_vis < cfg["vis_min"] and right_vis < cfg["vis_min"]:
            self.technique.break_foot_track()
            self.technique.previous_depth = None
            if self.state in ("DOWN","BOTTOM","UP"):
                self.technique.gap(now,"joints")
            self.prev_filtered_knee = None
            if (
                self.state in ("DOWN", "BOTTOM", "UP")
                and self.last_valid_pose_time > 0.0
                and (now - self.last_valid_pose_time) >= self.lost_person_timeout_sec
            ):
                self._abort_active_rep(
                    "Vui lòng lùi lại để camera thấy rõ khớp chân và hông.",
                    "Step back for full body view",
                )
            else:
                self.feedback_message = "Vui lòng lùi lại để camera thấy rõ khớp chân và hông."
                self.hud_message = "Step back for full body view"
                self.feedback_code = "VISIBILITY_WARN"
            self.current_primary_angle = 0.0
            return True

        dt_sec = (now - self.last_valid_pose_time) if self.last_valid_pose_time > 0.0 else None
        if dt_sec is not None and dt_sec >= cfg["lost_person_timeout_sec"]:
            self.interrupt_tracking()
            dt_sec = None
        self.last_valid_pose_time = now

        # Chuẩn hóa tỷ lệ nhân trắc học đẳng hướng (bất biến theo khoảng cách & tỷ lệ khung hình)
        h_px = float(img_shape[0]) if img_shape is not None and len(img_shape) >= 2 and img_shape[0] > 0 else 720.0
        if l_sh and r_sh:
            mid_sh = ((l_sh[0] + r_sh[0]) / 2.0, (l_sh[1] + r_sh[1]) / 2.0)
        elif l_sh:
            mid_sh = (l_sh[0], l_sh[1])
        elif r_sh:
            mid_sh = (r_sh[0], r_sh[1])
        else:
            mid_sh = None

        if l_hip and r_hip:
            mid_hip = ((l_hip[0] + r_hip[0]) / 2.0, (l_hip[1] + r_hip[1]) / 2.0)
        elif l_hip:
            mid_hip = (l_hip[0], l_hip[1])
        elif r_hip:
            mid_hip = (r_hip[0], r_hip[1])
        else:
            mid_hip = None

        torso_len = max(0.08 * h_px, calculate_distance_2d(mid_sh, mid_hip)) if (mid_sh and mid_hip) else (0.25 * h_px)
        if self.state in ("IDLE", "READY") and (not self.has_standing_baseline
                or (self.prev_filtered_knee or 180) >= cfg["baseline_knee_min"]):
            self._update_view(self._estimate_view(landmarks, ((l_sh,r_sh),(l_hip,r_hip)), torso_len))

        l_ka = calculate_angle_2d((l_hip[0], l_hip[1]), (l_kn[0], l_kn[1]), (l_an[0], l_an[1])) if (l_hip and l_kn and l_an) else 180.0
        r_ka = calculate_angle_2d((r_hip[0], r_hip[1]), (r_kn[0], r_kn[1]), (r_an[0], r_an[1])) if (r_hip and r_kn and r_an) else 180.0
        angle_left_vis, angle_right_vis = left_vis, right_vis
        self.depth_source = "image_2d"
        want_world_3d = (
            self.depth_mode == "world_3d"
            or (self.depth_mode == "auto" and self.detected_view in ("front", "diagonal"))
        )
        if self.state in ("DOWN","BOTTOM","UP"):
            want_world_3d = self.rep_depth_source == "world_3d"
        if want_world_3d:
            left_world = self._world_knee_angle(landmarks, (23, 25, 27))
            right_world = self._world_knee_angle(landmarks, (24, 26, 28))
            if left_world is not None or right_world is not None:
                self.depth_source = "world_3d"
                l_ka, r_ka = left_world or 0.0, right_world or 0.0
                angle_left_vis = left_vis if left_world is not None else 0.0
                angle_right_vis = right_vis if right_world is not None else 0.0

        if self.state in ("DOWN", "BOTTOM", "UP") and self.rep_depth_source == "world_3d" and self.depth_source != "world_3d":
            self.depth_source = self.rep_depth_source
            if now - self.last_world_time >= cfg["lost_person_timeout_sec"]:
                self.interrupt_tracking()
                self.depth_view_limited = True
                self.feedback_message = "Mất đo 3D. Đứng thẳng để bắt đầu lại."
                self.feedback_code = "VISIBILITY_WARN"
                return True
            else:
                self.depth_view_limited = True
                self.technique.previous_depth = None
                if self.state != "UP" or (self.prev_filtered_knee or 0) < cfg["min_attempt_angle"]:
                    self.technique.gap(now,"world")
                self.technique.break_foot_track()
                self.feedback_message = "Đang chờ dữ liệu 3D."
                self.feedback_code = "VISIBILITY_WARN"
                return True
        if self.depth_source == "world_3d":
            self.last_world_time = now
        l_ta = calculate_vertical_angle((l_sh[0], l_sh[1]), (l_hip[0], l_hip[1])) if (l_sh and l_hip) else 0.0
        r_ta = calculate_vertical_angle((r_sh[0], r_sh[1]), (r_hip[0], r_hip[1])) if (r_sh and r_hip) else 0.0

        # Hợp nhất song phương mượt theo phân phối Softmax + chặn xung đột biến vận tốc góc
        raw_knee, self.symmetry_score = fuse_bilateral_angle(
            l_ka, r_ka, angle_left_vis, angle_right_vis,
            vis_thresh=cfg["vis_bilateral_thresh"],
            min_valid_angle=cfg["min_valid_angle"],
            single_side_symmetry=cfg["single_side_symmetry"],
            prev_angle=self.prev_filtered_knee,
            mode=self.fusion_mode,
        )
        knee_angle = (
            apply_slew_rate_guard(raw_knee, self.prev_filtered_knee, dt_sec)
            if self.fusion_mode == "guarded"
            else raw_knee
        )
        self.prev_filtered_knee = knee_angle

        if left_vis >= cfg["vis_bilateral_thresh"] and right_vis >= cfg["vis_bilateral_thresh"] and l_sh and l_hip and r_sh and r_hip:
            if abs(left_vis - right_vis) > 0.15:
                torso_angle = l_ta if left_vis >= right_vis else r_ta
            else:
                torso_angle = (l_ta + r_ta) / 2.0
        elif left_vis >= right_vis and l_sh and l_hip:
            torso_angle = l_ta
        elif r_sh and r_hip:
            torso_angle = r_ta
        else:
            torso_angle = 0.0

        self.current_knee_angle = knee_angle
        self.current_primary_angle = knee_angle
        self.current_torso_angle = torso_angle

        if left_vis > cfg["vis_min"] and right_vis > cfg["vis_min"]:
            avg_hip_py = (l_hip[1] + r_hip[1]) / 2.0
            avg_knee_py = (l_kn[1] + r_kn[1]) / 2.0
            avg_ankle_py = (l_an[1] + r_an[1]) / 2.0
        elif left_vis >= right_vis and l_hip and l_kn and l_an:
            avg_hip_py, avg_knee_py, avg_ankle_py = l_hip[1], l_kn[1], l_an[1]
        else:
            avg_hip_py, avg_knee_py, avg_ankle_py = r_hip[1], r_kn[1], r_an[1]

        thigh_to_torso_ratio = (avg_knee_py - avg_hip_py) / torso_len
        ankle_below_knee = avg_ankle_py > (avg_knee_py + cfg["ankle_below_knee_torso_factor"] * torso_len)

        # Only a sufficiently visible oblique view supports this criterion.
        valgus = None
        if (self.detected_view == "diagonal" and self.depth_source == "world_3d"
                and knee_angle < cfg["valgus_knee_max_angle"]):
            valgus = self._diagonal_valgus(landmarks)
        has_knee_valgus = bool(valgus)
        if self.state in ("IDLE","READY"):
            self.valgus_observed = False
        self.valgus_observed |= valgus is not None

        # Chặn tư thế nằm sấp / chống đẩy (Prone Floor-Transition Anti-Cheat)
        if torso_angle > cfg["prone_abort_torso_angle"] or (not ankle_below_knee and thigh_to_torso_ratio < 0.25):
            self._abort_active_rep(
                "Vui lòng đứng thẳng người trước camera để tập Squat.",
                "Stand upright for Squat (prone pose ignored)",
            )
            self.has_standing_baseline = False
            self.feedback_message = "Vui lòng đứng thẳng người trước camera để tập Squat."
            self.hud_message = "Stand upright for Squat"
            self.feedback_code = "READY"
            self.is_form_correct = True
            return True

        # Chặn ngồi ghế / khuất thân dưới trước khi khóa tư thế đứng thẳng (chỉ áp dụng cho FSM)
        if self.counter_mode == "fsm" and self.state in ("IDLE", "READY") and not self.has_standing_baseline:
            if (thigh_to_torso_ratio < cfg["chair_thigh_ratio_max"] and knee_angle < cfg["down_enter_angle"]) or not ankle_below_knee:
                self.feedback_message = "Vui lòng đứng thẳng người trước camera để bắt đầu Squat."
                self.hud_message = "Stand tall before camera to begin"
                self.feedback_code = "READY"
                self.is_form_correct = True
                return True

        # Bộ đếm timeout FSM: tránh treo trạng thái khi bỏ ngang giữa rep
        if (
            self.state in ("DOWN", "BOTTOM", "UP")
            and self.rep_start_time > 0.0
            and (now - self.rep_start_time) >= self.fsm_timeout_sec
        ):
            self._abort_active_rep("Stand tall to start.", "Rep timed out - Reset to READY")
            return True

        # ================= 5-STATE HYSTERESIS FSM =================
        front = self.detected_view == "front"
        body, feet = self.technique.sample((
            (l_sh, l_hip, l_kn, l_an, _get_lm(29), _get_lm(31)),
            (r_sh, r_hip, r_kn, r_an, _get_lm(30), _get_lm(32)),
        ), front)
        issue = "world" if front else "joints"
        diagonal_3d = self.detected_view == "diagonal" and self.depth_source == "world_3d"
        if (front or diagonal_3d) and self.depth_source == "world_3d":
            projected = body
            visible = {i: landmarks[i] for i,p in zip((23,24,25,26,27,28), (l_hip,r_hip,l_kn,r_kn,l_an,r_an))
                       if p and 0 <= p[2] <= 1 and 0 <= p[3] <= 1}
            body = self.technique.frontal_body(visible)
            issue = self.technique.sample_issue
            if (diagonal_3d and projected and body and projected[1]*body[1] < 0
                    and min(abs(projected[1]),abs(body[1])) > cfg["depth_consistency_ratio"]):
                body = None
                issue = "projection"
        if body is not None:
            # Extrapolated joints outside the picture cannot support a depth verdict.
            chains = ((l_hip, l_kn, l_an), (r_hip, r_kn, r_an))
            used = () if front or diagonal_3d else (chains[body[3]],)
            if any(p is None or not (0 <= p[2] <= 1 and 0 <= p[3] <= 1)
                   for chain in used for p in chain):
                body = None
        self.depth_view_limited = (front or diagonal_3d) and body is None
        if self.counter_mode == "simple_threshold":
            completed, min_ang = self._step_simple_threshold(knee_angle, cfg["down_enter_angle"])
            if completed:
                self.last_rep_time = now
                rep_num = len(self.rep_details) + 1
                is_pass = cfg["min_valid_angle"] <= min_ang <= cfg["valid_depth_max"]
                if is_pass:
                    self.reps_count += 1
                    self.feedback_message = f"Lần {self.reps_count} đạt (Simple Threshold)."
                    self.feedback_code = "REP_VALID"
                    self.is_form_correct = True
                    detail = {"rep_num": rep_num, "result": "PASS", "verdict": "VALID", "error_code": "NONE"}
                else:
                    self.invalid_reps += 1
                    self.feedback_message = "Chưa đủ độ sâu (Simple Threshold)."
                    self.feedback_code = "FORM_WARN"
                    self.is_form_correct = False
                    detail = {"rep_num": rep_num, "result": "FAIL", "verdict": "FAULT", "error_code": "SHALLOW_DEPTH"}
                detail.update({"min_knee_angle": round(min_ang, 1), "time_stamp": round(now, 2), "feedback": self.feedback_message})
                self.rep_details.append(detail)
                self.last_rep_detail = detail
                self.rep_just_completed = True
                self._update_overall_form_score()
            return self.is_form_correct
        if self.state in ("DOWN", "BOTTOM", "UP"):
            self.technique.observe(now, knee_angle, body, feet, issue)
        if self.state in ("IDLE", "READY"):
            if (
                knee_angle >= cfg["baseline_knee_min"]
                and thigh_to_torso_ratio >= cfg["baseline_thigh_ratio_min"]
                and torso_angle <= cfg["baseline_torso_max"]
                and ankle_below_knee
            ):
                self.has_standing_baseline = True
                self.technique.calibrate(knee_angle, body, feet)
                self.last_standing_time = now
                self.state = "READY"
                self.feedback_message = "Đã nhận diện chính diện. Đang đo độ sâu 3D." if front and body else "Tư thế sẵn sàng."
                self.hud_message = "Ready. Stand tall."
                self.feedback_code = "READY"
                self.is_form_correct = True
            elif knee_angle < cfg["down_enter_angle"]:
                if not self.has_standing_baseline:
                    self.feedback_message = "Vui lòng đứng thẳng người trước camera để bắt đầu."
                    self.hud_message = "Stand tall before camera to begin"
                    self.feedback_code = "READY"
                    self.is_form_correct = True
                elif (now - self.last_rep_time) >= cfg["rep_cooldown_sec"]:
                    self.state = "DOWN"
                    self.rep_depth_source = self.depth_source
                    self.rep_depth_uncertain = False
                    self.technique.clear_rep()
                    self.technique.observe(now, knee_angle, body, feet, issue)
                    self.rep_start_time = (self.last_standing_time if self.last_standing_time > self.last_rep_time
                                           and now - self.last_standing_time <= .25 else now)
                    self.min_knee_angle = knee_angle
                    self.bottom_symmetry = self.symmetry_score
                    self.max_torso_angle = torso_angle
                    self.down_frames = 1
                    self.posture_error_frames = 1 if torso_angle > cfg["torso_lean_max"] else 0
                    self.valgus_frames = 1 if has_knee_valgus else 0
                    self.up_frames = self.up_valgus = self.up_lean = 0
                    self.current_errors.clear()
                    self.is_form_correct = (torso_angle <= cfg["torso_lean_max"] and not has_knee_valgus)
                    self.feedback_message = "Squatting down..."
                    self.hud_message = "Squatting down..."
                    self.feedback_code = "DESCENDING"

        elif self.state == "DOWN":
            self.rep_depth_uncertain |= self.depth_source != self.rep_depth_source
            self.down_frames += 1
            if knee_angle < self.min_knee_angle:
                self.min_knee_angle = knee_angle
                self.bottom_symmetry = self.symmetry_score
            if torso_angle > self.max_torso_angle:
                self.max_torso_angle = torso_angle

            if torso_angle > cfg["torso_lean_max"]:
                self.posture_error_frames += 1
                err = "Keep chest up, back straight!"
                if err not in self.current_errors:
                    self.current_errors.append(err)
                self.is_form_correct = False
                self.feedback_message = err
                self.hud_message = err
                self.feedback_code = "FORM_WARN"
            if has_knee_valgus:
                self.valgus_frames += 1
                err = "Push knees outward!"
                if err not in self.current_errors:
                    self.current_errors.append(err)
                self.is_form_correct = False
                if torso_angle <= cfg["torso_lean_max"]:
                    self.feedback_message = err
                    self.hud_message = err
                    self.feedback_code = "FORM_WARN"

            if self.technique.depth_confirmed and not self.rep_depth_uncertain and self.min_knee_angle >= cfg["min_valid_angle"]:
                self.state = "BOTTOM"
                if torso_angle <= cfg["torso_lean_max"] and not has_knee_valgus:
                    self.feedback_message = "Đủ độ sâu."
                    self.hud_message = "Đủ độ sâu."
                    self.feedback_code = "GOOD_DEPTH"
                    self.is_form_correct = True
            elif knee_angle > self.min_knee_angle + cfg["down_to_up_delta"] and knee_angle > cfg["down_to_up_min_angle"]:
                self.state = "UP"
                self.feedback_message = "Pushing back up..."
                self.hud_message = "Pushing back up..."
                self.feedback_code = "ASCENDING"

        elif self.state == "BOTTOM":
            self.rep_depth_uncertain |= self.depth_source != self.rep_depth_source
            self.down_frames += 1
            if knee_angle < self.min_knee_angle:
                self.min_knee_angle = knee_angle
                self.bottom_symmetry = self.symmetry_score
            if torso_angle > self.max_torso_angle:
                self.max_torso_angle = torso_angle
            if torso_angle > cfg["torso_lean_max"]:
                self.posture_error_frames += 1
            if has_knee_valgus:
                self.valgus_frames += 1

            if knee_angle > max(cfg["bottom_to_up_min_angle"], self.min_knee_angle + cfg["bottom_to_up_delta"]):
                self.state = "UP"
                self.feedback_message = "Pushing back up..."
                self.hud_message = "Pushing back up..."
                self.feedback_code = "ASCENDING"

        elif self.state == "UP":
            self.rep_depth_uncertain |= self.depth_source != self.rep_depth_source
            if knee_angle < self.min_knee_angle:
                self.min_knee_angle = knee_angle
                self.bottom_symmetry = self.symmetry_score

            self.up_frames += 1
            self.up_valgus += int(has_knee_valgus)
            self.up_lean += int(torso_angle > cfg["torso_lean_max"])
            self.max_torso_angle = max(self.max_torso_angle, torso_angle)
            base = self.technique.standing
            knee_min = base[0]-cfg["standing_knee_tolerance_deg"] if base else cfg["baseline_knee_min"]
            if (knee_angle >= max(cfg["lockout_angle"], knee_min)
                    and (not base or not body or body[2] is None or body[2] >= base[1]-cfg["standing_hip_tolerance_deg"])):
                rep_duration = now - self.rep_start_time
                if rep_duration >= cfg["min_rep_duration_sec"] and self.min_knee_angle < cfg["min_attempt_angle"]:
                    self.last_rep_time = now
                    posture_failed = (self.down_frames > 0 and (self.posture_error_frames / self.down_frames) > cfg["torso_fail_ratio"])
                    valgus_failed = (self.down_frames > 0 and (self.valgus_frames / self.down_frames) > cfg["valgus_fail_ratio"])
                    posture_failed |= self.up_lean/self.up_frames > cfg["torso_fail_ratio"]
                    valgus_failed |= self.up_valgus/self.up_frames > cfg["valgus_fail_ratio"]
                    unnatural_depth = self.min_knee_angle < cfg["min_valid_angle"]
                    rep_num = len(self.rep_details) + 1
                    technique = self.technique.detail(self.rep_start_time, now, knee_angle, body)
                    technique["depth_method"] = "front_3d" if front else "diagonal_3d" if diagonal_3d else "image_2d"

                    depth_failed = technique["depth_check"] == "above"
                    depth_score = 0.0 if depth_failed else 100.0
                    spine_score = max(25.0, 100.0 - max(0.0, self.max_torso_angle - 28.0) * 2.0)
                    rep_quality = round(0.50 * depth_score + 0.35 * spine_score + 0.15 * self.bottom_symmetry, 1)

                    if unnatural_depth or self.rep_depth_uncertain or (technique["depth_check"] == "unassessed" and not valgus_failed and not posture_failed and technique["heel_check"] != "heel_rise"):
                        self.unassessed_reps += 1
                        if unnatural_depth:
                            self.feedback_message = "Góc gối bất thường. Kiểm tra xem chân có bị che không."
                        elif self.rep_depth_uncertain:
                            self.feedback_message = "Nguồn đo góc gối đã đổi giữa 2D và 3D trong lần này."
                        elif technique["depth_gap_reason"]:
                            self.feedback_message = DEPTH_MESSAGES[technique["depth_gap_reason"]]
                        elif not technique["depth_samples"]:
                            self.feedback_message = ("Thiếu dữ liệu 3D nhất quán giữa hai chân. Thử quay ngang." if front
                                                     else "Không có khung hình đủ rõ hông, gối và cổ chân.")
                        else:
                            self.feedback_message = "Chưa đủ mẫu ổn định ở đáy."
                        self.hud_message = f"Rep {rep_num}: Depth observation incomplete"
                        self.feedback_code = "REP_UNASSESSED"
                        self.is_form_correct = False
                        detail = {
                            "rep_num": rep_num, "result": "UNASSESSED",
                            "error_code": "OCCLUSION" if unnatural_depth else "DEPTH_UNCERTAIN",
                            "depth_issue": ("occlusion" if unnatural_depth else "source" if self.rep_depth_uncertain
                                            else technique["depth_gap_reason"] or
                                            (("front" if front else "legs") if not technique["depth_samples"] else "brief")),
                            "reason": self.feedback_message,
                            "min_knee_angle": round(self.min_knee_angle, 1),
                            "duration_sec": round(rep_duration, 2),
                            "time_stamp": round(now, 2),
                        }
                    elif depth_failed:
                        self.invalid_reps += 1
                        self.all_errors_history.append("Insufficient depth")
                        self.feedback_message = "Chưa đủ độ sâu. Hông vẫn cao hơn gối."
                        self.hud_message = f"Rep {rep_num} FAIL: Hip above knee"
                        self.feedback_code = "FORM_WARN"
                        self.is_form_correct = False
                        detail = {
                            "rep_num": rep_num,
                            "result": "FAIL",
                            "error_code": "SHALLOW_DEPTH",
                            "reason": self.feedback_message,
                            "min_knee_angle": round(self.min_knee_angle, 1),
                            "max_torso_angle": round(self.max_torso_angle, 1),
                            "quality": rep_quality,
                            "duration_sec": round(rep_duration, 2),
                            "time_stamp": round(now, 2),
                        }
                    elif posture_failed:
                        self.invalid_reps += 1
                        self.all_errors_history.append("Excessive torso lean")
                        self.feedback_message = f"Rep {rep_num} FAILED: Lung gap qua muc ({self.max_torso_angle:.1f} deg). Giu nguc thang."
                        self.hud_message = f"Rep {rep_num} FAIL: Torso lean ({self.max_torso_angle:.1f} deg)"
                        self.feedback_code = "FORM_WARN"
                        self.is_form_correct = False
                        detail = {
                            "rep_num": rep_num,
                            "result": "FAIL",
                            "error_code": "TORSO_LEAN",
                            "reason": f"Excessive torso lean ({self.max_torso_angle:.1f}° > {cfg['torso_lean_max']}°)",
                            "min_knee_angle": round(self.min_knee_angle, 1),
                            "max_torso_angle": round(self.max_torso_angle, 1),
                            "quality": rep_quality,
                            "duration_sec": round(rep_duration, 2),
                            "time_stamp": round(now, 2),
                        }
                    elif valgus_failed:
                        self.invalid_reps += 1
                        self.all_errors_history.append("Knee valgus")
                        self.feedback_message = f"Rep {rep_num} FAILED: Dau goi chum vao trong (Knee Valgus)."
                        self.hud_message = f"Rep {rep_num} FAIL: Knee valgus"
                        self.feedback_code = "FORM_WARN"
                        self.is_form_correct = False
                        detail = {
                            "rep_num": rep_num,
                            "result": "FAIL",
                            "error_code": "KNEE_VALGUS",
                            "reason": "Knee valgus",
                            "min_knee_angle": round(self.min_knee_angle, 1),
                            "max_torso_angle": round(self.max_torso_angle, 1),
                            "quality": rep_quality,
                            "duration_sec": round(rep_duration, 2),
                            "time_stamp": round(now, 2),
                        }
                    elif technique["heel_check"] == "heel_rise":
                        self.invalid_reps += 1
                        self.all_errors_history.append("Heel rise")
                        change = technique["heel_max_change_deg"]
                        self.feedback_message = f"Gót chân nhấc (bàn chân nghiêng thêm {change:.1f}°). Giữ gót ổn định trên sàn."
                        self.hud_message = f"Rep {rep_num} FAIL: Heel rise"
                        self.feedback_code = "FORM_WARN"
                        self.is_form_correct = False
                        detail = {
                            "rep_num": rep_num, "result": "FAIL", "error_code": "HEEL_RISE",
                            "reason": f"Sustained heel rise ({change:.1f}° above standing reference)",
                            "min_knee_angle": round(self.min_knee_angle, 1),
                            "max_torso_angle": round(self.max_torso_angle, 1),
                            "quality": rep_quality, "duration_sec": round(rep_duration, 2),
                            "time_stamp": round(now, 2),
                        }
                    else:
                        self.reps_count += 1
                        self.calories_burned += cfg["calories_per_rep"]
                        self.rep_quality_scores.append(rep_quality)
                        self.feedback_message = f"Lần {self.reps_count} đạt. Đủ độ sâu."
                        self.hud_message = f"Rep {self.reps_count} VALID! Hip at or below knee"
                        self.feedback_code = "REP_VALID"
                        self.is_form_correct = True
                        detail = {
                            "rep_num": rep_num,
                            "result": "PASS",
                            "error_code": "NONE",
                            "reason": self.feedback_message,
                            "min_knee_angle": round(self.min_knee_angle, 1),
                            "max_torso_angle": round(self.max_torso_angle, 1),
                            "quality": rep_quality,
                            "duration_sec": round(rep_duration, 2),
                            "time_stamp": round(now, 2),
                        }

                    if detail["result"] != "PASS":
                        detail.pop("quality", None)
                    detail["verdict"] = "VALID" if detail["result"] == "PASS" else ("UNASSESSABLE" if detail["result"] == "UNASSESSED" else "FAULT")
                    detail["technique"] = technique
                    detail["max_torso_angle"] = round(self.max_torso_angle, 1)
                    detail["error_codes"] = [code for code, failed in (
                        ("SHALLOW_DEPTH", depth_failed and not self.rep_depth_uncertain),
                        ("TORSO_LEAN", posture_failed), ("KNEE_VALGUS", valgus_failed),
                        ("HEEL_RISE", technique["heel_check"] == "heel_rise")) if failed]
                    detail["unobserved"] = [code for code, missing in (
                        ("SHALLOW_DEPTH", technique["depth_check"] == "unassessed" or self.rep_depth_uncertain),
                        ("KNEE_VALGUS", not self.valgus_observed),
                        ("HEEL_RISE", technique["heel_check"] == "unassessed")) if missing]
                    detail["feedback"] = self.feedback_message
                    self.rep_details.append(detail)
                    self.last_rep_detail = detail
                    self.rep_just_completed = True
                    self._update_overall_form_score()

                self.state = "READY"
                self.min_knee_angle = 180.0
                self.max_torso_angle = 0.0
                self.down_frames = 0
                self.posture_error_frames = 0
                self.valgus_frames = 0
                self.current_errors.clear()

        return self.is_form_correct
