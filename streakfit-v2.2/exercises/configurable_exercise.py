import time
from exercises.base_exercise import BaseExercise
from core_ai.geometry import (
    BIOMECHANICS_CONFIG,
    apply_slew_rate_guard,
    calculate_angle_2d,
    calculate_distance_2d,
    extract_landmark_coords,
    fuse_bilateral_angle,
)

# Metadata mapping for Tier-2 sagittal-plane exercises
_EXERCISE_RULES = {
    "situp": {
        "depth_error_code": "INCOMPLETE_ROM",
        "depth_error_msg": "Gập thân chưa đạt biên độ đỉnh.",
        "posture_error_code": "FOOT_LIFT",
        "posture_error_msg": "Nhấc bàn chân rời sàn lấy đà! Giữ gót chân chạm sàn.",
        "ready_msg": "Tư thế nằm gập gối sẵn sàng.",
    },
    "pike_pushup": {
        "depth_error_code": "SHALLOW_PIKE_PUSHUP",
        "depth_error_msg": "Hạ khuỷu chưa đủ sâu cho Pike Push-up.",
        "posture_error_code": "COLLAPSED_HIP_ANGLE",
        "posture_error_msg": "Sụp góc hông chữ V! Giữ hông gập cao hướng lên.",
        "ready_msg": "Tư thế chữ V ngược sẵn sàng.",
    },
    "good_morning": {
        "depth_error_code": "INCOMPLETE_HIP_HINGE",
        "depth_error_msg": "Gập bản lề hông chưa đạt biên độ mục tiêu.",
        "posture_error_code": "EXCESSIVE_KNEE_FLEXION",
        "posture_error_msg": "Khuỵu gối quá sâu! Giữ gối gần thẳng cho Good Morning.",
        "ready_msg": "Tư thế đứng thẳng sẵn sàng.",
    },
}


class ConfigurableExerciseEvaluator(BaseExercise):
    """
    Bộ đánh giá tham số hóa chung cho các bài tập Nhóm Tầng 2 trên mặt phẳng đứng dọc
    (Sit-up, Pike Push-up, Bodyweight Good Morning), đọc toàn bộ ngưỡng từ
    core_ai/biomechanics_config.json và dùng chung FSM 5 pha có trễ / Simple Threshold.
    """

    def __init__(self, exercise_id: str, counter_mode: str = "fsm"):
        ex_id = str(exercise_id).strip().lower()
        if ex_id not in _EXERCISE_RULES:
            raise ValueError(f"Unsupported configurable exercise: {exercise_id}")
        self.cfg = BIOMECHANICS_CONFIG[ex_id]
        self.rules = _EXERCISE_RULES[ex_id]
        super().__init__(
            name=self.cfg.get("display_name", ex_id),
            exercise_id=ex_id,
            counter_mode=counter_mode,
        )
        self.meta.update({
            "name": self.cfg.get("display_name", ex_id),
            "validDepthMin": self.cfg["valid_depth_min"],
            "validDepthMax": self.cfg["valid_depth_max"],
            "lockoutAngle": self.cfg["lockout_angle"],
            "caloriesPerRep": self.cfg.get("calories_per_rep", 0.30),
        })
        self.fsm_timeout_sec = float(self.cfg["fsm_timeout_sec"])
        self.lost_person_timeout_sec = float(self.cfg["lost_person_timeout_sec"])
        self.reset()

    def reset(self):
        super().reset()
        self.min_primary_angle = 180.0
        self.prev_filtered_angle = None
        self.rep_start_time = 0.0
        self.last_valid_pose_time = 0.0
        self.down_frames = 0
        self.posture_error_frames = 0
        self.ankle_baseline_ny = None
        self.ready_pose = False
        self.secondary_extreme = None

    def interrupt_tracking(self):
        if self.state in ("DOWN", "BOTTOM", "UP"):
            self.state = "READY"
        self.min_primary_angle = 180.0
        self.prev_filtered_angle = None
        self.rep_start_time = 0.0
        self.down_frames = 0
        self.posture_error_frames = 0
        self.current_errors.clear()
        self.ankle_baseline_ny = self.secondary_extreme = None
        self.ready_pose = False

    def _compute_bilateral_triplet(self, landmarks, img_shape, triplets):
        cfg = self.cfg
        l_trip, r_trip = triplets[0], triplets[1]
        l_pts = [extract_landmark_coords(landmarks.get(i), img_shape) for i in l_trip]
        r_pts = [extract_landmark_coords(landmarks.get(i), img_shape) for i in r_trip]

        l_vis = min((p[4] for p in l_pts if p), default=0.0) if all(l_pts) else 0.0
        r_vis = min((p[4] for p in r_pts if p), default=0.0) if all(r_pts) else 0.0
        l_ang = calculate_angle_2d(l_pts[0][:2], l_pts[1][:2], l_pts[2][:2]) if all(l_pts) else 180.0
        r_ang = calculate_angle_2d(r_pts[0][:2], r_pts[1][:2], r_pts[2][:2]) if all(r_pts) else 180.0
        return l_ang, r_ang, l_vis, r_vis

    def _check_secondary_posture(self, landmarks, img_shape):
        """Kiểm tra lỗi tư thế phụ đặc thù theo từng bài tập (trả về (has_fault, secondary_angle))."""
        cfg = self.cfg
        if self.exercise_id == "situp":
            l_an = extract_landmark_coords(landmarks.get(27), img_shape)
            r_an = extract_landmark_coords(landmarks.get(28), img_shape)
            l_sh = extract_landmark_coords(landmarks.get(11), img_shape)
            l_hip = extract_landmark_coords(landmarks.get(23), img_shape)
            r_sh = extract_landmark_coords(landmarks.get(12), img_shape)
            r_hip = extract_landmark_coords(landmarks.get(24), img_shape)

            ankles = [p for p in (l_an, r_an) if p and p[4] >= cfg["vis_min"]]
            if not ankles or self.ankle_baseline_ny is None:
                return False, 0.0
            curr_ny = sum(p[3] for p in ankles) / len(ankles)
            torso_len = 0.25
            for sh, hip in ((l_sh, l_hip), (r_sh, r_hip)):
                if sh and hip and min(sh[4], hip[4]) >= cfg["vis_min"]:
                    torso_len = max(0.08, calculate_distance_2d(sh[:2], hip[:2]) / img_shape[0])
                    break
            lift_ratio = (self.ankle_baseline_ny - curr_ny) / torso_len
            return lift_ratio > cfg["foot_lift_torso_ratio"], round(lift_ratio, 3)

        sec_triplets = cfg.get("secondary_triplets")
        if not sec_triplets:
            return False, 0.0
        l_ang, r_ang, l_vis, r_vis = self._compute_bilateral_triplet(landmarks, img_shape, sec_triplets)
        if max(l_vis, r_vis) < cfg["vis_min"]:
            return False, 0.0
        sec_ang, _ = fuse_bilateral_angle(
            l_ang, r_ang, l_vis, r_vis,
            vis_thresh=cfg["vis_bilateral_thresh"],
            min_valid_angle=10.0,
            single_side_symmetry=cfg["single_side_symmetry"],
        )
        if self.exercise_id == "pike_pushup":
            return sec_ang > cfg["hip_angle_max"], sec_ang
        if self.exercise_id == "good_morning":
            return sec_ang < cfg["knee_min_angle"], sec_ang
        return False, sec_ang

    def _record_rep(self, min_ang: float, duration: float, now: float, posture_failed: bool):
        cfg = self.cfg
        rep_num = len(self.rep_details) + 1
        unnatural = min_ang < cfg["min_valid_angle"]
        depth_failed = min_ang > cfg["valid_depth_max"]

        if unnatural:
            self.unassessed_reps += 1
            self.feedback_message = "Góc khớp bất thường. Giữ toàn bộ khớp trong khung hình."
            self.feedback_code = "REP_UNASSESSED"
            self.is_form_correct = False
            detail = {
                "rep_num": rep_num,
                "result": "UNASSESSED",
                "verdict": "UNASSESSABLE",
                "error_code": "OCCLUSION",
                "reason": self.feedback_message,
            }
        elif depth_failed or posture_failed:
            self.invalid_reps += 1
            if posture_failed:
                err_code = self.rules["posture_error_code"]
                err_msg = self.rules["posture_error_msg"]
            else:
                err_code = self.rules["depth_error_code"]
                err_msg = self.rules["depth_error_msg"]
            self.all_errors_history.append(err_code)
            self.feedback_message = err_msg
            self.feedback_code = "FORM_WARN"
            self.is_form_correct = False
            detail = {
                "rep_num": rep_num,
                "result": "FAIL",
                "verdict": "FAULT",
                "error_code": err_code,
                "reason": err_msg,
            }
        else:
            self.reps_count += 1
            self.calories_burned += cfg.get("calories_per_rep", 0.30)
            self.rep_quality_scores.append(100.0)
            self.feedback_message = f"Lần {self.reps_count} đạt chuẩn kỹ thuật."
            self.feedback_code = "REP_VALID"
            self.is_form_correct = True
            detail = {
                "rep_num": rep_num,
                "result": "PASS",
                "verdict": "VALID",
                "error_code": "NONE",
                "reason": self.feedback_message,
                "quality": 100.0,
            }

        detail.update({
            "secondary_extreme": self.secondary_extreme,
            "error_codes": [] if unnatural else [self.rules[k+"_error_code"] for k,failed in
                            (("depth", depth_failed), ("posture", posture_failed)) if failed],
            "min_primary_angle": round(min_ang, 1),
            "duration_sec": round(duration, 2),
            "time_stamp": round(now, 2),
            "feedback": self.feedback_message,
        })
        self.rep_details.append(detail)
        self.last_rep_detail = detail
        self.rep_just_completed = True
        self._update_overall_form_score()

    def evaluate(self, landmarks, img_shape, current_time=0.0):
        self.rep_just_completed = False
        self.last_rep_detail = None
        now = current_time if current_time > 0 else time.time()
        cfg = self.cfg

        if not landmarks:
            if self.last_valid_pose_time > 0 and (now - self.last_valid_pose_time) >= self.lost_person_timeout_sec:
                self.interrupt_tracking()
            self.feedback_message = "Vui lòng đứng/nằm vào khung hình."
            self.feedback_code = "NO_PERSON"
            self.is_form_correct = True
            return True

        l_ang, r_ang, l_vis, r_vis = self._compute_bilateral_triplet(
            landmarks, img_shape, cfg["primary_triplets"]
        )
        if max(l_vis, r_vis) < cfg["vis_min"]:
            self.feedback_message = "Khớp chính bị khuất. Điều chỉnh góc quay."
            self.feedback_code = "VISIBILITY_WARN"
            return False

        dt_sec = (now - self.last_valid_pose_time) if self.last_valid_pose_time > 0 else 0.033
        self.last_valid_pose_time = now

        raw_angle, self.symmetry_score = fuse_bilateral_angle(
            l_ang, r_ang, l_vis, r_vis,
            vis_thresh=cfg["vis_bilateral_thresh"],
            min_valid_angle=cfg["min_valid_angle"],
            single_side_symmetry=cfg["single_side_symmetry"],
            prev_angle=self.prev_filtered_angle,
        )
        primary_angle = apply_slew_rate_guard(raw_angle, self.prev_filtered_angle, dt_sec)
        self.prev_filtered_angle = primary_angle
        self.current_primary_angle = primary_angle

        has_posture_fault, sec_val = self._check_secondary_posture(landmarks, img_shape)
        self.current_torso_angle = sec_val
        # Require a plausible starting pose and track the direction of the motion.
        # A hip hinge keeps the pelvis above the knees, even with flexed knees.
        side = 0 if l_vis >= r_vis else 1
        sh, hip, knee, ankle = [extract_landmark_coords(landmarks.get(i+side), img_shape)
                                for i in (11,23,25,27)]
        starting = self.state in ("IDLE", "READY") and primary_angle >= cfg["lockout_angle"]
        compatible = bool(sh and hip and ankle)
        if compatible:
            if self.exercise_id == "situp":
                compatible = bool(knee and knee[1] < hip[1] and
                                  (not starting or abs(sh[1]-hip[1]) < abs(sh[0]-hip[0])))
            elif self.exercise_id == "good_morning":
                compatible = bool(knee and ankle[1] > knee[1] > hip[1] and
                                  (not starting or sh[1] < hip[1]))
                wrists = [extract_landmark_coords(landmarks.get(i), img_shape) for i in (15,16)]
                reaching_floor = any(p and p[4]>=cfg["vis_min"] and p[1]>knee[1] for p in wrists) if knee else False
                if reaching_floor and not starting:
                    compatible = False
                if starting:
                    self.hip_start = hip[1]
                    self.leg_span = ankle[1] - hip[1]
                elif self.ready_pose and hip[1] - self.hip_start > self.leg_span * .35:
                    compatible = False
            elif starting:
                # A lowered pelvis is a measurable technique fault, provided arms support the body.
                wrist = extract_landmark_coords(landmarks.get(15+side), img_shape)
                compatible = bool(wrist and hip[1] < sh[1] < wrist[1])
        if starting and compatible:
            self.ready_pose = True
        if not compatible or not self.ready_pose:
            self.interrupt_tracking()
            self.feedback_message = "Kiểm tra bài đã chọn và trở về tư thế bắt đầu."
            self.feedback_code = "CHECK_EXERCISE"
            self.is_form_correct = False
            return False
        if self.state in ("IDLE","READY"):
            self.secondary_extreme = sec_val
        elif self.secondary_extreme is not None:
            extreme = min if self.exercise_id == "good_morning" else max
            self.secondary_extreme = round(extreme(self.secondary_extreme, sec_val), 3)
        self.current_errors.clear()

        if self.counter_mode == "simple_threshold":
            completed, min_ang = self._step_simple_threshold(primary_angle, cfg["down_enter_angle"])
            if completed:
                self.last_rep_time = now
                self._record_rep(min_ang, 0.5, now, posture_failed=False)
            return self.is_form_correct

        # Timeout guard for 5-phase FSM
        if self.state in ("DOWN", "BOTTOM", "UP") and self.rep_start_time > 0 and (now - self.rep_start_time) >= self.fsm_timeout_sec:
            self.interrupt_tracking()
            self.feedback_message = self.rules["ready_msg"]
            self.feedback_code = "READY"
            self.is_form_correct = True
            return True

        if self.state in ("IDLE", "READY"):
            if primary_angle >= cfg["lockout_angle"]:
                self.state = "READY"
                if self.exercise_id == "situp":
                    ankles = [extract_landmark_coords(landmarks.get(i), img_shape) for i in (27, 28)]
                    vis_ankles = [p[3] for p in ankles if p and p[4] >= cfg["vis_min"]]
                    if vis_ankles:
                        self.ankle_baseline_ny = sum(vis_ankles) / len(vis_ankles)
                self.feedback_message = self.rules["ready_msg"]
                self.feedback_code = "READY"
                self.is_form_correct = True
            elif primary_angle < cfg["down_enter_angle"] and (now - self.last_rep_time) >= cfg["rep_cooldown_sec"]:
                self.state = "DOWN"
                self.rep_start_time = now
                self.min_primary_angle = primary_angle
                self.down_frames = 1
                self.posture_error_frames = 1 if has_posture_fault else 0
                self.is_form_correct = not has_posture_fault
                self.feedback_message = self.rules["posture_error_msg"] if has_posture_fault else "Đang thực hiện..."
                self.feedback_code = "FORM_WARN" if has_posture_fault else "DESCENDING"

        elif self.state == "DOWN":
            self.down_frames += 1
            if primary_angle < self.min_primary_angle:
                self.min_primary_angle = primary_angle
            if has_posture_fault:
                self.posture_error_frames += 1
                self.current_errors.append(self.rules["posture_error_msg"])
                self.is_form_correct = False
                self.feedback_message = self.rules["posture_error_msg"]
                self.feedback_code = "FORM_WARN"

            if cfg["valid_depth_min"] <= self.min_primary_angle <= cfg["valid_depth_max"]:
                self.state = "BOTTOM"
                if not has_posture_fault:
                    self.feedback_message = "Đạt biên độ chuẩn!"
                    self.feedback_code = "GOOD_DEPTH"
                    self.is_form_correct = True
            elif primary_angle > self.min_primary_angle + cfg["down_to_up_delta"] and primary_angle > cfg["down_to_up_min_angle"]:
                self.state = "UP"
                self.feedback_message = "Đang trở về vị trí ban đầu..."
                self.feedback_code = "ASCENDING"

        elif self.state == "BOTTOM":
            self.down_frames += 1
            if primary_angle < self.min_primary_angle:
                self.min_primary_angle = primary_angle
            if has_posture_fault:
                self.posture_error_frames += 1
            if primary_angle > max(cfg["bottom_to_up_min_angle"], self.min_primary_angle + cfg["bottom_to_up_delta"]):
                self.state = "UP"
                self.feedback_message = "Đang trở về vị trí ban đầu..."
                self.feedback_code = "ASCENDING"

        elif self.state == "UP":
            self.down_frames += 1
            if primary_angle < self.min_primary_angle:
                self.min_primary_angle = primary_angle
            if has_posture_fault:
                self.posture_error_frames += 1

            if primary_angle >= cfg["lockout_angle"]:
                rep_duration = now - self.rep_start_time if self.rep_start_time > 0 else 0.5
                if (
                    rep_duration >= cfg["min_rep_duration_sec"]
                    and (now - self.last_rep_time) >= cfg["rep_cooldown_sec"]
                    and self.min_primary_angle < cfg["min_attempt_angle"]
                ):
                    self.last_rep_time = now
                    fail_ratio_thresh = cfg.get("foot_lift_fail_ratio", cfg.get("posture_fail_ratio", 0.30))
                    posture_failed = self.down_frames > 0 and (self.posture_error_frames / self.down_frames) > fail_ratio_thresh
                    self._record_rep(self.min_primary_angle, rep_duration, now, posture_failed)
                self.state = "READY"
                self.ready_pose = False
                self.min_primary_angle = 180.0
                self.down_frames = 0
                self.posture_error_frames = 0
                self.current_errors.clear()

        return self.is_form_correct
