import math
import time
from exercises.base_exercise import BaseExercise
from core_ai.geometry import (
    BIOMECHANICS_CONFIG,
    apply_slew_rate_guard,
    calculate_angle_2d,
    calculate_distance_2d,
    calculate_vertical_angle,
    extract_landmark_coords,
    fuse_bilateral_angle,
)


class PushupEvaluator(BaseExercise):
    """
    Bộ đánh giá bài tập Push-up chuẩn ACSM (UI-Agnostic v2.1):
    - Tọa độ thực đẳng hướng sub-pixel (không biến dạng góc khuỷu ở góc quay chéo 45° hoặc dọc 9:16).
    - Hợp nhất song phương mượt Softmax (Smooth Bilateral Arm Fusion) + Chặn xung vận tốc góc phi vật lý.
    - Chống gian lận đa tầng (Anti-Cheat Posture & Wrist Floor-Anchor).
    - Đồng bộ 100% tham số & máy trạng thái 5 pha với lõi WebGL JS.
    """
    def __init__(self, *, posture_mode="elapsed"):
        super().__init__(name="Push-up", exercise_id="pushup")
        self.cfg = BIOMECHANICS_CONFIG["pushup"]
        if posture_mode not in {"frames", "elapsed"}:
            raise ValueError(f"Unknown posture mode: {posture_mode}")
        self.posture_mode = posture_mode
        self.meta.update({
            "name": "Hít Đất Chuẩn",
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
        self.min_elbow_angle = 180.0
        self.current_elbow_angle = 180.0
        self.current_torso_angle = 175.0
        self.min_body_angle = 180.0
        self._reset_posture_window()
        self.rep_start_time = 0.0
        self.last_valid_pose_time = 0.0
        self.prev_filtered_elbow = None
        self.is_front_view = False
        self.has_plank_baseline = False
        self.wrist_anchor_left = None
        self.wrist_anchor_right = None

    def _abort_active_rep(self):
        if self.state in ("DOWN", "BOTTOM", "UP"):
            self.state = "READY"
            self.min_elbow_angle = 180.0
            self.min_body_angle = 180.0
            self._reset_posture_window()
            self.rep_start_time = 0.0
            self.current_errors.clear()

    def _reset_posture_window(self):
        self.down_frames = 0
        self.posture_error_frames = 0
        self.posture_observed_sec = 0.0
        self.posture_error_sec = 0.0
        self._posture_sample = None

    def _observe_posture(self, timestamp, angle):
        self.down_frames += 1
        if angle is None:
            self._posture_sample = None
            return
        offset = angle - self.cfg["plank_body_min_angle"]
        self.posture_error_frames += int(offset < 0)
        previous = self._posture_sample
        self._posture_sample = (timestamp, offset)
        if previous is None:
            return
        dt = timestamp - previous[0]
        if not 0 < dt <= self.cfg["posture_max_sample_gap_sec"]:
            return
        self.posture_observed_sec += dt
        prev_offset = previous[1]
        if prev_offset < 0 and offset < 0:
            self.posture_error_sec += dt
        elif (prev_offset < 0) != (offset < 0):
            self.posture_error_sec += dt * max(-prev_offset, -offset) / abs(prev_offset - offset)

    def _posture_ratio(self):
        if self.posture_mode == "frames":
            return self.posture_error_frames / self.down_frames if self.down_frames else 0.0
        return self.posture_error_sec / self.posture_observed_sec if self.posture_observed_sec else 0.0

    def _capture_wrist_anchors(self, l_wr_n, r_wr_n, l_vis, r_vis):
        vis_min = self.cfg["wrist_anchor_vis_min"]
        if l_wr_n is not None and l_vis >= vis_min:
            self.wrist_anchor_left = l_wr_n
        if r_wr_n is not None and r_vis >= vis_min:
            self.wrist_anchor_right = r_wr_n

    def evaluate(self, landmarks, img_shape, current_time=0.0):
        self.rep_just_completed = False
        self.last_rep_detail = None
        now = current_time if current_time > 0 else time.time()
        cfg = self.cfg

        if not landmarks:
            self._posture_sample = None
            self.prev_filtered_elbow = None
            if (
                self.state in ("DOWN", "BOTTOM", "UP")
                and self.last_valid_pose_time > 0.0
                and (now - self.last_valid_pose_time) >= self.lost_person_timeout_sec
            ):
                self._abort_active_rep()
                self.is_form_correct = True
                self.hud_message = "No person detected - Reset"
            else:
                self.hud_message = "No person detected"
            self.feedback_message = "No person detected"
            self.feedback_code = "NO_PERSON"
            return False

        def _get_lm(idx):
            pt = landmarks.get(idx) if isinstance(landmarks, dict) else None
            if pt is None:
                return None
            return extract_landmark_coords(pt, img_shape)

        l_sh = _get_lm(11)
        l_el = _get_lm(13)
        l_wr = _get_lm(15)
        l_hip = _get_lm(23)
        l_kn = _get_lm(25)
        l_an = _get_lm(27)

        r_sh = _get_lm(12)
        r_el = _get_lm(14)
        r_wr = _get_lm(16)
        r_hip = _get_lm(24)
        r_kn = _get_lm(26)
        r_an = _get_lm(28)

        nose = _get_lm(0)

        left_vis = (l_sh[4] + l_el[4] + l_wr[4]) / 3.0 if (l_sh and l_el and l_wr) else 0.0
        right_vis = (r_sh[4] + r_el[4] + r_wr[4]) / 3.0 if (r_sh and r_el and r_wr) else 0.0

        # 1. Ngắt Rep ngay lập tức nếu cả 2 cánh tay khuất khỏi khung hình
        if left_vis < cfg["vis_min"] and right_vis < cfg["vis_min"]:
            self.prev_filtered_elbow = None
            self._abort_active_rep()
            self.current_primary_angle = 0.0
            self.feedback_message = "Vui lòng đặt tay vào tầm nhìn camera."
            self.hud_message = "Keep both hands visible in camera"
            self.feedback_code = "VISIBILITY_WARN"
            return True

        dt_sec = (now - self.last_valid_pose_time) if self.last_valid_pose_time > 0.0 else None
        self.last_valid_pose_time = now

        # 2. Hợp nhất góc khuỷu song phương mượt Softmax + chặn xung vận tốc góc
        l_ang = calculate_angle_2d((l_sh[0], l_sh[1]), (l_el[0], l_el[1]), (l_wr[0], l_wr[1])) if (l_sh and l_el and l_wr) else 180.0
        r_ang = calculate_angle_2d((r_sh[0], r_sh[1]), (r_el[0], r_el[1]), (r_wr[0], r_wr[1])) if (r_sh and r_el and r_wr) else 180.0

        raw_elbow, self.symmetry_score = fuse_bilateral_angle(
            l_ang, r_ang, left_vis, right_vis,
            vis_thresh=cfg["vis_bilateral_thresh"],
            min_valid_angle=cfg["min_valid_angle"],
            single_side_symmetry=cfg["single_side_symmetry"],
            prev_angle=self.prev_filtered_elbow,
        )
        elbow_angle = apply_slew_rate_guard(raw_elbow, self.prev_filtered_elbow, dt_sec)
        self.prev_filtered_elbow = elbow_angle

        # Tính góc trục thẳng cơ thể (Shoulder - Hip - Ankle, fallback Knee nếu cổ chân khuất)
        p_vis = cfg["plank_chain_vis_min"]
        l_lower = l_an if (l_an and l_an[4] >= p_vis) else (l_kn if (l_kn and l_kn[4] >= p_vis) else None)
        r_lower = r_an if (r_an and r_an[4] >= p_vis) else (r_kn if (r_kn and r_kn[4] >= p_vis) else None)
        l_plank_ok = bool(l_sh and l_hip and l_lower and l_hip[4] >= p_vis)
        r_plank_ok = bool(r_sh and r_hip and r_lower and r_hip[4] >= p_vis)

        has_full_plank_chain = False
        if left_vis >= right_vis and l_plank_ok:
            body_angle = calculate_angle_2d((l_sh[0], l_sh[1]), (l_hip[0], l_hip[1]), (l_lower[0], l_lower[1]))
            has_full_plank_chain = True
        elif r_plank_ok:
            body_angle = calculate_angle_2d((r_sh[0], r_sh[1]), (r_hip[0], r_hip[1]), (r_lower[0], r_lower[1]))
            has_full_plank_chain = True
        elif l_plank_ok:
            body_angle = calculate_angle_2d((l_sh[0], l_sh[1]), (l_hip[0], l_hip[1]), (l_lower[0], l_lower[1]))
            has_full_plank_chain = True
        else:
            body_angle = 175.0

        self.current_elbow_angle = elbow_angle
        self.current_primary_angle = elbow_angle
        self.current_torso_angle = body_angle

        # 3. Nhận diện góc quay & Chặn gian lận ngồi ghế / đứng vẫy tay (Scale-Invariant)
        h_px = float(img_shape[0]) if img_shape is not None and len(img_shape) >= 2 and img_shape[0] > 0 else 720.0

        if l_sh and r_sh:
            mid_sh_p = ((l_sh[0] + r_sh[0]) / 2.0, (l_sh[1] + r_sh[1]) / 2.0)
            mid_sh_ny = (l_sh[3] + r_sh[3]) / 2.0
            sh_span = calculate_distance_2d((l_sh[0], l_sh[1]), (r_sh[0], r_sh[1]))
        elif l_sh:
            mid_sh_p = (l_sh[0], l_sh[1])
            mid_sh_ny = l_sh[3]
            sh_span = 0.2 * h_px
        else:
            mid_sh_p = (r_sh[0], r_sh[1])
            mid_sh_ny = r_sh[3]
            sh_span = 0.2 * h_px

        has_hips = bool((l_hip and l_hip[4] >= 0.25) or (r_hip and r_hip[4] >= 0.25))
        if l_hip and r_hip:
            mid_hip_p = ((l_hip[0] + r_hip[0]) / 2.0, (l_hip[1] + r_hip[1]) / 2.0)
            mid_hip_ny = (l_hip[3] + r_hip[3]) / 2.0
        elif l_hip:
            mid_hip_p = (l_hip[0], l_hip[1])
            mid_hip_ny = l_hip[3]
        elif r_hip:
            mid_hip_p = (r_hip[0], r_hip[1])
            mid_hip_ny = r_hip[3]
        else:
            mid_hip_p = None
            mid_hip_ny = 1.0

        torso_len = max(0.08 * h_px, calculate_distance_2d(mid_sh_p, mid_hip_p)) if (has_hips and mid_hip_p) else (0.30 * h_px)
        self.is_front_view = (sh_span > torso_len * cfg["front_view_sh_factor"]) and (left_vis >= cfg["vis_min"] and right_vis >= cfg["vis_min"])

        is_sitting_or_upright = False
        if has_hips and mid_hip_p:
            torso_inclination = calculate_vertical_angle(mid_sh_p, mid_hip_p)
            if not self.is_front_view and torso_inclination < cfg["upright_torso_min_deg"]:
                is_sitting_or_upright = True
            elif self.is_front_view:
                l_wr_raised = bool(l_wr and l_wr[4] > 0.20 and l_wr[3] < mid_sh_ny - 0.03)
                r_wr_raised = bool(r_wr and r_wr[4] > 0.20 and r_wr[3] < mid_sh_ny - 0.03)
                wrists_above_hips = bool((l_wr and l_wr[3] < mid_hip_ny - 0.02) or (r_wr and r_wr[3] < mid_hip_ny - 0.02))
                upright_tall_torso = (
                    (mid_hip_ny - mid_sh_ny) > 0.24
                    and torso_inclination < 28.0
                    and wrists_above_hips
                )
                if l_wr_raised or r_wr_raised or upright_tall_torso:
                    is_sitting_or_upright = True
        else:
            if left_vis < cfg["front_view_arm_vis_min"] or right_vis < cfg["front_view_arm_vis_min"]:
                is_sitting_or_upright = True
            if not self.has_plank_baseline:
                if (l_wr and l_wr[3] < mid_sh_ny + 0.06) or (r_wr and r_wr[3] < mid_sh_ny + 0.06):
                    is_sitting_or_upright = True
                if nose and nose[4] > 0.25 and (mid_sh_ny - nose[3]) > 0.09:
                    is_sitting_or_upright = True
            else:
                if (l_wr and l_wr[3] < mid_sh_ny - 0.04) or (r_wr and r_wr[3] < mid_sh_ny - 0.04):
                    is_sitting_or_upright = True

        if is_sitting_or_upright:
            self._abort_active_rep()
            self.has_plank_baseline = False
            self.feedback_message = "Vào tư thế chống đẩy (nằm sấp song song sàn) để bắt đầu."
            self.hud_message = "Assume plank position to begin"
            self.feedback_code = "READY"
            self.is_form_correct = True
            return True

        # Ở góc quay chính diện, bắt buộc thấy rõ cả 2 cánh tay để chống lắc 1 tay ra ngoài màn hình
        if self.is_front_view and (left_vis < cfg["front_view_arm_vis_min"] or right_vis < cfg["front_view_arm_vis_min"]):
            self._abort_active_rep()
            self.feedback_message = "Vui lòng giữ cả hai tay trong tầm nhìn camera."
            self.hud_message = "Keep both arms visible in camera"
            self.feedback_code = "VISIBILITY_WARN"
            return True

        l_wr_n = (l_wr[2], l_wr[3]) if l_wr else None
        r_wr_n = (r_wr[2], r_wr[3]) if r_wr else None

        # 4. Kiểm tra neo bàn tay trên mặt sàn (Wrist Floor-Anchor Anti-Cheat)
        if self.state in ("DOWN", "BOTTOM", "UP"):
            wrist_drifted = False
            if self.wrist_anchor_left is not None and l_wr_n is not None and left_vis >= cfg["wrist_anchor_vis_min"]:
                drift_l = math.hypot(l_wr_n[0] - self.wrist_anchor_left[0], l_wr_n[1] - self.wrist_anchor_left[1])
                if drift_l > cfg["wrist_drift_max"]:
                    wrist_drifted = True
            if self.wrist_anchor_right is not None and r_wr_n is not None and right_vis >= cfg["wrist_anchor_vis_min"]:
                drift_r = math.hypot(r_wr_n[0] - self.wrist_anchor_right[0], r_wr_n[1] - self.wrist_anchor_right[1])
                if drift_r > cfg["wrist_drift_max"]:
                    wrist_drifted = True
            if wrist_drifted:
                self._abort_active_rep()
                self.has_plank_baseline = False
                self.feedback_message = "Hai bàn tay cần cố định trên mặt sàn khi thực hiện Hít đất."
                self.hud_message = "Keep hands anchored on floor"
                self.feedback_code = "FORM_WARN"
                return True

        # 5. Khóa chuẩn tư thế Plank duỗi thẳng tay trước khi bắt đầu
        if not self.has_plank_baseline:
            if elbow_angle >= cfg["baseline_elbow_min"]:
                self.has_plank_baseline = True
                self._capture_wrist_anchors(l_wr_n, r_wr_n, left_vis, right_vis)
                self.state = "READY"
                self.feedback_message = "Tư thế plank sẵn sàng! Bắt đầu hít đất."
                self.hud_message = "Plank ready! Begin push-up"
                self.feedback_code = "READY"
            else:
                self.state = "READY"
                self.feedback_message = "Vào tư thế plank (duỗi thẳng tay) để bắt đầu."
                self.hud_message = "Extend arms in plank to begin"
                self.feedback_code = "READY"
                return True

        # Bộ đếm timeout FSM: tránh kẹt ở DOWN/BOTTOM/UP quá 5s
        if (
            self.state in ("DOWN", "BOTTOM", "UP")
            and self.rep_start_time > 0.0
            and (now - self.rep_start_time) >= self.fsm_timeout_sec
        ):
            self._abort_active_rep()
            self.is_form_correct = True
            self.feedback_message = "Tư thế plank sẵn sàng."
            self.hud_message = "Rep timed out - Reset to READY"
            self.feedback_code = "READY"
            return True

        # 6. Máy trạng thái hữu hạn 5 pha (5-State Hysteresis FSM)
        if self.state in ("IDLE", "READY"):
            if elbow_angle >= cfg["lockout_angle"]:
                self.state = "READY"
                self._capture_wrist_anchors(l_wr_n, r_wr_n, left_vis, right_vis)
                self.feedback_message = "Tư thế plank sẵn sàng."
                self.hud_message = "Plank position ready"
                self.feedback_code = "READY"
                self.is_form_correct = True
            elif elbow_angle < cfg["down_enter_angle"] and (now - self.last_rep_time) >= cfg["rep_cooldown_sec"]:
                self.state = "DOWN"
                self.rep_start_time = now
                self.min_elbow_angle = elbow_angle
                self.min_body_angle = body_angle
                self._reset_posture_window()
                observed_angle = body_angle if not self.is_front_view and has_full_plank_chain else None
                self._observe_posture(now, observed_angle)
                has_sag = observed_angle is not None and observed_angle < cfg["plank_body_min_angle"]
                self._capture_wrist_anchors(l_wr_n, r_wr_n, left_vis, right_vis)
                self.current_errors.clear()
                self.feedback_message = "Đang hạ người..."
                self.hud_message = "Lowering chest..."
                self.feedback_code = "DESCENDING"
                self.is_form_correct = not has_sag

        elif self.state == "DOWN":
            self._observe_posture(now, body_angle if not self.is_front_view and has_full_plank_chain else None)
            if elbow_angle < self.min_elbow_angle:
                self.min_elbow_angle = elbow_angle
            if has_full_plank_chain and body_angle < self.min_body_angle:
                self.min_body_angle = body_angle

            has_sagging = (not self.is_front_view) and has_full_plank_chain and body_angle < cfg["plank_body_min_angle"]
            if has_sagging:
                err = "Engage core, avoid sagging hips!"
                if err not in self.current_errors:
                    self.current_errors.append(err)
                self.is_form_correct = False
                self.feedback_message = err
                self.hud_message = err
                self.feedback_code = "FORM_WARN"

            if cfg["valid_depth_min"] <= self.min_elbow_angle <= cfg["valid_depth_max"]:
                self.state = "BOTTOM"
                if not has_sagging and self.is_form_correct:
                    self.feedback_message = "Độ sâu hít đất chuẩn! Đẩy lên."
                    self.hud_message = "Good depth! Push up."
                    self.feedback_code = "GOOD_DEPTH"
                    self.is_form_correct = True
            elif elbow_angle > self.min_elbow_angle + cfg["down_to_up_delta"] and elbow_angle > cfg["down_to_up_min_angle"]:
                self.state = "UP"
                self.feedback_message = "Đang đẩy người lên..."
                self.hud_message = "Pushing up..."
                self.feedback_code = "ASCENDING"

        elif self.state == "BOTTOM":
            self._observe_posture(now, body_angle if not self.is_front_view and has_full_plank_chain else None)
            if elbow_angle < self.min_elbow_angle:
                self.min_elbow_angle = elbow_angle
            if has_full_plank_chain and body_angle < self.min_body_angle:
                self.min_body_angle = body_angle

            if elbow_angle > max(cfg["bottom_to_up_min_angle"], self.min_elbow_angle + cfg["bottom_to_up_delta"]):
                self.state = "UP"
                self.feedback_message = "Đang đẩy người lên..."
                self.hud_message = "Pushing up..."
                self.feedback_code = "ASCENDING"

        elif self.state == "UP":
            if elbow_angle < self.min_elbow_angle:
                self.min_elbow_angle = elbow_angle

            if elbow_angle >= cfg["lockout_angle"]:
                rep_duration = now - self.rep_start_time if self.rep_start_time > 0 else 0.5
                if (
                    self.min_elbow_angle < cfg["min_attempt_angle"]
                    and (now - self.last_rep_time) >= cfg["rep_cooldown_sec"]
                    and rep_duration >= cfg["min_rep_duration_sec"]
                ):
                    self.last_rep_time = now
                    posture_failed = (
                        not self.is_front_view
                        and has_full_plank_chain
                        and self._posture_ratio() > cfg["plank_fail_ratio"]
                    )
                    unnatural_angle = self.min_elbow_angle < cfg["valid_depth_min"]
                    shallow_depth = self.min_elbow_angle > cfg["valid_depth_max"]
                    rep_num = self.reps_count + self.invalid_reps + 1

                    depth_score = (
                        max(30.0, 100.0 - (self.min_elbow_angle - cfg["target_depth_angle"]) * 2.4)
                        if shallow_depth
                        else min(100.0, 92.0 + max(0.0, (cfg["target_depth_angle"] - self.min_elbow_angle) * 0.4))
                    )
                    plank_score = (
                        max(30.0, min(100.0, 100.0 - max(0.0, 165.0 - self.min_body_angle) * 1.8))
                        if has_full_plank_chain
                        else 92.0
                    )
                    rep_quality = round(0.55 * depth_score + 0.30 * plank_score + 0.15 * self.symmetry_score, 1)

                    if unnatural_angle:
                        self.invalid_reps += 1
                        self.all_errors_history.append("Unnatural arm flexion")
                        self.feedback_message = "Góc tay không tự nhiên (<38°), hãy giữ cẳng tay vuông góc sàn."
                        self.hud_message = f"Rep {rep_num} FAIL: Unnatural angle (<38 deg)"
                        self.feedback_code = "FORM_WARN"
                        self.is_form_correct = False
                        detail = {
                            "rep_num": rep_num,
                            "result": "FAIL",
                            "error_code": "UNNATURAL_ANGLE",
                            "reason": f"Unnatural arm flexion ({self.min_elbow_angle:.1f}° < {cfg['valid_depth_min']}°)",
                            "min_elbow_angle": round(self.min_elbow_angle, 1),
                            "min_body_angle": round(self.min_body_angle, 1),
                            "quality": 40.0,
                            "duration_sec": round(rep_duration, 2),
                            "time_stamp": round(now, 2),
                        }
                    elif shallow_depth:
                        self.invalid_reps += 1
                        self.all_errors_history.append("Insufficient depth")
                        self.feedback_message = f"Chưa đủ độ sâu ({self.min_elbow_angle:.1f}°). Cần hạ thấp hơn."
                        self.hud_message = f"Rep {rep_num} FAIL: Shallow depth ({self.min_elbow_angle:.1f} deg)"
                        self.feedback_code = "FORM_WARN"
                        self.is_form_correct = False
                        detail = {
                            "rep_num": rep_num,
                            "result": "FAIL",
                            "error_code": "SHALLOW_DEPTH",
                            "reason": f"Insufficient depth ({self.min_elbow_angle:.1f}° > {cfg['valid_depth_max']}°)",
                            "min_elbow_angle": round(self.min_elbow_angle, 1),
                            "min_body_angle": round(self.min_body_angle, 1),
                            "quality": rep_quality,
                            "duration_sec": round(rep_duration, 2),
                            "time_stamp": round(now, 2),
                        }
                    elif posture_failed:
                        self.invalid_reps += 1
                        self.all_errors_history.append("Sagging hips / Arched back")
                        self.feedback_message = "Lưng võng! Giữ thẳng người."
                        self.hud_message = f"Rep {rep_num} FAIL: Sagging hips"
                        self.feedback_code = "FORM_WARN"
                        self.is_form_correct = False
                        detail = {
                            "rep_num": rep_num,
                            "result": "FAIL",
                            "error_code": "HIP_SAG",
                            "reason": "Sagging hips / Arched back",
                            "min_elbow_angle": round(self.min_elbow_angle, 1),
                            "min_body_angle": round(self.min_body_angle, 1),
                            "quality": rep_quality,
                            "duration_sec": round(rep_duration, 2),
                            "time_stamp": round(now, 2),
                        }
                    else:
                        self.reps_count += 1
                        self.calories_burned += cfg["calories_per_rep"]
                        self.rep_quality_scores.append(rep_quality)
                        self.feedback_message = f"Rep {self.reps_count} chuẩn biomechanics!"
                        self.hud_message = f"Rep {self.reps_count} VALID! (Depth: {self.min_elbow_angle:.1f} deg)"
                        self.feedback_code = "REP_VALID"
                        self.is_form_correct = True
                        self.current_errors.clear()
                        detail = {
                            "rep_num": rep_num,
                            "result": "PASS",
                            "error_code": "NONE",
                            "reason": f"Chuan biomechanics (Goc khuyu: {self.min_elbow_angle:.1f}°)",
                            "min_elbow_angle": round(self.min_elbow_angle, 1),
                            "min_body_angle": round(self.min_body_angle, 1),
                            "quality": rep_quality,
                            "duration_sec": round(rep_duration, 2),
                            "time_stamp": round(now, 2),
                        }

                    detail["posture_error_ratio"] = round(self._posture_ratio(), 4)
                    detail["posture_observed_sec"] = round(self.posture_observed_sec, 3)
                    self.rep_details.append(detail)
                    self.last_rep_detail = detail
                    self.rep_just_completed = True
                    self._update_overall_form_score()

                self.state = "READY"
                self.min_elbow_angle = 180.0
                self.min_body_angle = 180.0
                self._reset_posture_window()
                self.current_errors.clear()
                self._capture_wrist_anchors(l_wr_n, r_wr_n, left_vis, right_vis)

        return self.is_form_correct
