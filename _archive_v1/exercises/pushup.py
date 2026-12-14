import math
import time
from exercises.base_exercise import BaseExercise
from core_ai.geometry import (
    calculate_angle_2d,
    calculate_distance_2d,
    calculate_vertical_angle,
    extract_landmark_coords,
    fuse_bilateral_angle,
)


class PushupEvaluator(BaseExercise):
    """
    Bộ đánh giá bài tập Push-up chuẩn ACSM (UI-Agnostic v2.0):
    - Tọa độ thực đẳng hướng sub-pixel (không biến dạng góc khuỷu ở góc quay chéo 45° hoặc dọc 9:16).
    - Hợp nhất song phương hai tay (Bilateral Arm Fusion): lấy độ gập khuỷu thực tế sâu hơn khi cả hai tay rõ nét.
    - Chống gian lận đa tầng (Anti-Cheat Posture & Wrist Floor-Anchor):
      1. Bác bỏ tư thế ngồi ghế / đứng thẳng thông qua góc nghiêng trục lưng (vertical inclination < 36°).
      2. Neo vị trí cổ tay trên sàn (Wrist Floor-Anchor): nếu vẫy tay trong không trung làm cổ tay dịch chuyển > 18% khung hình khi đang hạ/đẩy, hủy Rep ngay lập tức.
    - Biên độ hợp lệ: 38.0° <= min_elbow_angle <= 99.0° (chuẩn ngực sát sàn ACSM ở cả góc ngang, chính diện và góc chéo 45°).
    """
    def __init__(self):
        super().__init__(name="Push-up", exercise_id="pushup")
        self.meta.update({
            "name": "Hít Đất Chuẩn",
            "validDepthMin": 38.0,
            "validDepthMax": 98.5,
            "lockoutAngle": 142.0,
            "caloriesPerRep": 0.42,
        })
        self.min_elbow_angle = 180.0
        self.current_elbow_angle = 180.0
        self.current_torso_angle = 175.0
        self.min_body_angle = 180.0
        self.down_frames = 0
        self.posture_error_frames = 0
        self.rep_start_time = 0.0
        self.last_valid_pose_time = 0.0
        self.fsm_timeout_sec = 5.0
        self.lost_person_timeout_sec = 1.0
        self.is_front_view = False
        self.has_plank_baseline = False
        self.wrist_anchor_left = None
        self.wrist_anchor_right = None

    def reset(self):
        super().reset()
        self.min_elbow_angle = 180.0
        self.current_elbow_angle = 180.0
        self.current_torso_angle = 175.0
        self.min_body_angle = 180.0
        self.down_frames = 0
        self.posture_error_frames = 0
        self.rep_start_time = 0.0
        self.last_valid_pose_time = 0.0
        self.is_front_view = False
        self.has_plank_baseline = False
        self.wrist_anchor_left = None
        self.wrist_anchor_right = None

    def _abort_active_rep(self):
        if self.state in ["DOWN", "BOTTOM", "UP"]:
            self.state = "READY"
            self.min_elbow_angle = 180.0
            self.min_body_angle = 180.0
            self.down_frames = 0
            self.posture_error_frames = 0
            self.rep_start_time = 0.0
            self.current_errors.clear()

    def _capture_wrist_anchors(self, l_wr_n, r_wr_n, l_vis, r_vis):
        if l_vis >= 0.30:
            self.wrist_anchor_left = l_wr_n
        if r_vis >= 0.30:
            self.wrist_anchor_right = r_wr_n

    def evaluate(self, landmarks, img_shape, current_time=0.0):
        self.rep_just_completed = False
        self.last_rep_detail = None
        now = current_time if current_time > 0 else time.time()

        if not landmarks:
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

        l_sh_px, l_sh_py, l_sh_nx, l_sh_ny, l_sh_vis = extract_landmark_coords(landmarks[11], img_shape)
        l_el_px, l_el_py, _, _, l_el_vis = extract_landmark_coords(landmarks[13], img_shape)
        l_wr_px, l_wr_py, l_wr_nx, l_wr_ny, l_wr_vis = extract_landmark_coords(landmarks[15], img_shape)
        l_hip_px, l_hip_py, l_hip_nx, l_hip_ny, l_hip_vis = extract_landmark_coords(landmarks[23], img_shape)
        l_an_px, l_an_py, _, _, l_an_vis = extract_landmark_coords(landmarks[27], img_shape)

        r_sh_px, r_sh_py, r_sh_nx, r_sh_ny, r_sh_vis = extract_landmark_coords(landmarks[12], img_shape)
        r_el_px, r_el_py, _, _, r_el_vis = extract_landmark_coords(landmarks[14], img_shape)
        r_wr_px, r_wr_py, r_wr_nx, r_wr_ny, r_wr_vis = extract_landmark_coords(landmarks[16], img_shape)
        r_hip_px, r_hip_py, r_hip_nx, r_hip_ny, r_hip_vis = extract_landmark_coords(landmarks[24], img_shape)
        r_an_px, r_an_py, _, _, r_an_vis = extract_landmark_coords(landmarks[28], img_shape)

        nose = landmarks.get(0)

        left_vis = (l_sh_vis + l_el_vis + l_wr_vis) / 3.0
        right_vis = (r_sh_vis + r_el_vis + r_wr_vis) / 3.0

        # 1. Ngắt Rep ngay lập tức nếu cả 2 cánh tay khuất khỏi khung hình
        if left_vis < 0.22 and right_vis < 0.22:
            self._abort_active_rep()
            self.current_primary_angle = 0.0
            self.feedback_message = "Vui lòng đặt tay vào tầm nhìn camera."
            self.hud_message = "Keep both hands visible in camera"
            self.feedback_code = "VISIBILITY_WARN"
            return True

        self.last_valid_pose_time = now

        # 2. Hợp nhất góc khuỷu song phương (Bilateral Elbow Fusion)
        l_ang = calculate_angle_2d((l_sh_px, l_sh_py), (l_el_px, l_el_py), (l_wr_px, l_wr_py))
        r_ang = calculate_angle_2d((r_sh_px, r_sh_py), (r_el_px, r_el_py), (r_wr_px, r_wr_py))

        elbow_angle, self.symmetry_score = fuse_bilateral_angle(
            l_ang, r_ang, left_vis, right_vis,
            vis_thresh=0.35, min_valid_angle=38.0, single_side_symmetry=95.0
        )

        # Tính góc trục thẳng cơ thể (Shoulder - Hip - Ankle)
        has_full_plank_chain = False
        if left_vis >= right_vis and l_hip_vis > 0.35 and l_an_vis > 0.35:
            body_angle = calculate_angle_2d((l_sh_px, l_sh_py), (l_hip_px, l_hip_py), (l_an_px, l_an_py))
            has_full_plank_chain = True
        elif r_hip_vis > 0.35 and r_an_vis > 0.35:
            body_angle = calculate_angle_2d((r_sh_px, r_sh_py), (r_hip_px, r_hip_py), (r_an_px, r_an_py))
            has_full_plank_chain = True
        elif l_hip_vis > 0.35 and l_an_vis > 0.35:
            body_angle = calculate_angle_2d((l_sh_px, l_sh_py), (l_hip_px, l_hip_py), (l_an_px, l_an_py))
            has_full_plank_chain = True
        else:
            body_angle = 175.0

        self.current_elbow_angle = elbow_angle
        self.current_primary_angle = elbow_angle
        self.current_torso_angle = body_angle

        # 3. Nhận diện góc quay & Chặn gian lận ngồi ghế / đứng vẫy tay (Scale-Invariant)
        mid_sh_p = ((l_sh_px + r_sh_px) / 2.0, (l_sh_py + r_sh_py) / 2.0)
        mid_hip_p = ((l_hip_px + r_hip_px) / 2.0, (l_hip_py + r_hip_py) / 2.0)
        mid_sh_ny = (l_sh_ny + r_sh_ny) / 2.0
        mid_hip_ny = (l_hip_ny + r_hip_ny) / 2.0

        has_hips = (l_hip_vis > 0.25 or r_hip_vis > 0.25)
        sh_span = calculate_distance_2d((l_sh_px, l_sh_py), (r_sh_px, r_sh_py))
        torso_len = max(20.0, calculate_distance_2d(mid_sh_p, mid_hip_p)) if has_hips else 180.0
        self.is_front_view = (sh_span > torso_len * 0.52) and (left_vis > 0.22 and right_vis > 0.22)

        is_sitting_or_upright = False
        if has_hips:
            torso_inclination = calculate_vertical_angle(mid_sh_p, mid_hip_p)
            if not self.is_front_view and torso_inclination < 36.0:
                is_sitting_or_upright = True
            elif self.is_front_view:
                l_wr_raised = (l_wr_vis > 0.20 and l_wr_ny < mid_sh_ny - 0.03)
                r_wr_raised = (r_wr_vis > 0.20 and r_wr_ny < mid_sh_ny - 0.03)
                wrists_above_hips = (l_wr_ny < mid_hip_ny - 0.02) or (r_wr_ny < mid_hip_ny - 0.02)
                upright_tall_torso = (
                    (mid_hip_ny - mid_sh_ny) > 0.24
                    and torso_inclination < 28.0
                    and wrists_above_hips
                )
                if l_wr_raised or r_wr_raised or upright_tall_torso:
                    is_sitting_or_upright = True
        else:
            # Cận cảnh bàn làm việc (hông nằm ngoài khung hình)
            if left_vis < 0.28 or right_vis < 0.28:
                is_sitting_or_upright = True
            if not self.has_plank_baseline:
                if l_wr_ny < mid_sh_ny + 0.06 or r_wr_ny < mid_sh_ny + 0.06:
                    is_sitting_or_upright = True
                if nose and nose.get('vis', 0) > 0.25:
                    _, _, _, nose_ny, _ = extract_landmark_coords(nose, img_shape)
                    if (mid_sh_ny - nose_ny) > 0.09:
                        is_sitting_or_upright = True
            else:
                if l_wr_ny < mid_sh_ny - 0.04 or r_wr_ny < mid_sh_ny - 0.04:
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
        if self.is_front_view and (left_vis < 0.28 or right_vis < 0.28):
            self._abort_active_rep()
            self.feedback_message = "Vui lòng giữ cả hai tay trong tầm nhìn camera."
            self.hud_message = "Keep both arms visible in camera"
            self.feedback_code = "VISIBILITY_WARN"
            return True

        # 4. Kiểm tra neo bàn tay trên mặt sàn (Wrist Floor-Anchor Anti-Cheat)
        if self.state in ["DOWN", "BOTTOM", "UP"]:
            wrist_drifted = False
            if self.wrist_anchor_left is not None and left_vis >= 0.30:
                drift_l = math.hypot(l_wr_nx - self.wrist_anchor_left[0], l_wr_ny - self.wrist_anchor_left[1])
                if drift_l > 0.18:
                    wrist_drifted = True
            if self.wrist_anchor_right is not None and right_vis >= 0.30:
                drift_r = math.hypot(r_wr_nx - self.wrist_anchor_right[0], r_wr_ny - self.wrist_anchor_right[1])
                if drift_r > 0.18:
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
            if elbow_angle >= 140.0:
                self.has_plank_baseline = True
                self._capture_wrist_anchors((l_wr_nx, l_wr_ny), (r_wr_nx, r_wr_ny), left_vis, right_vis)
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
        if self.state in ["IDLE", "READY"]:
            if elbow_angle >= 142.0:
                self.state = "READY"
                self._capture_wrist_anchors((l_wr_nx, l_wr_ny), (r_wr_nx, r_wr_ny), left_vis, right_vis)
                self.feedback_message = "Tư thế plank sẵn sàng."
                self.hud_message = "Plank position ready"
                self.feedback_code = "READY"
                self.is_form_correct = True
            elif elbow_angle < 126.0 and (now - self.last_rep_time) > 0.30:
                self.state = "DOWN"
                self.rep_start_time = now
                self.min_elbow_angle = elbow_angle
                self.min_body_angle = body_angle
                self.down_frames = 1
                self.posture_error_frames = 0
                self._capture_wrist_anchors((l_wr_nx, l_wr_ny), (r_wr_nx, r_wr_ny), left_vis, right_vis)
                self.current_errors.clear()
                self.feedback_message = "Đang hạ người..."
                self.hud_message = "Lowering chest..."
                self.feedback_code = "DESCENDING"
                self.is_form_correct = True

        elif self.state == "DOWN":
            self.down_frames += 1
            if elbow_angle < self.min_elbow_angle:
                self.min_elbow_angle = elbow_angle
            if has_full_plank_chain and body_angle < self.min_body_angle:
                self.min_body_angle = body_angle

            has_sagging = (not self.is_front_view) and has_full_plank_chain and body_angle < 145.0
            if has_sagging:
                self.posture_error_frames += 1
                err = "Engage core, avoid sagging hips!"
                if err not in self.current_errors:
                    self.current_errors.append(err)
                self.is_form_correct = False
                self.feedback_message = err
                self.hud_message = err
                self.feedback_code = "FORM_WARN"

            if 38.0 <= self.min_elbow_angle <= 98.5 and not has_sagging:
                self.feedback_message = "Độ sâu hít đất chuẩn! Đẩy lên."
                self.hud_message = "Good depth! Push up."
                self.feedback_code = "GOOD_DEPTH"
                self.is_form_correct = True

            if elbow_angle > self.min_elbow_angle + 12.0 and elbow_angle > 95.0:
                self.state = "UP"
                self.feedback_message = "Đang đẩy người lên..."
                self.hud_message = "Pushing up..."
                self.feedback_code = "ASCENDING"
            elif 38.0 <= self.min_elbow_angle <= 98.5:
                self.state = "BOTTOM"

        elif self.state == "BOTTOM":
            self.down_frames += 1
            if elbow_angle < self.min_elbow_angle:
                self.min_elbow_angle = elbow_angle
            if has_full_plank_chain and body_angle < self.min_body_angle:
                self.min_body_angle = body_angle
            if (not self.is_front_view) and has_full_plank_chain and body_angle < 145.0:
                self.posture_error_frames += 1

            if elbow_angle > self.min_elbow_angle + 12.0 or elbow_angle > 100.0:
                self.state = "UP"
                self.feedback_message = "Đang đẩy người lên..."
                self.hud_message = "Pushing up..."
                self.feedback_code = "ASCENDING"

        elif self.state == "UP":
            if elbow_angle < self.min_elbow_angle:
                self.min_elbow_angle = elbow_angle

            if elbow_angle >= 142.0:
                rep_duration = now - self.rep_start_time if self.rep_start_time > 0 else 0.5
                if self.min_elbow_angle < 116.0 and (now - self.last_rep_time) > 0.30 and rep_duration >= 0.48:
                    self.last_rep_time = now
                    posture_failed = (
                        not self.is_front_view
                        and has_full_plank_chain
                        and self.down_frames > 0
                        and (self.posture_error_frames / self.down_frames) > 0.35
                    )
                    unnatural_angle = self.min_elbow_angle < 38.0
                    shallow_depth = self.min_elbow_angle > 98.5
                    rep_num = self.reps_count + self.invalid_reps + 1

                    depth_score = (
                        max(30.0, 100.0 - (self.min_elbow_angle - 95.0) * 2.4)
                        if shallow_depth
                        else min(100.0, 92.0 + max(0.0, (95.0 - self.min_elbow_angle) * 0.4))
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
                            "reason": f"Unnatural arm flexion ({self.min_elbow_angle:.1f}° < 38°)",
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
                            "reason": f"Insufficient depth ({self.min_elbow_angle:.1f}° > 98.5°)",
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
                            "reason": "Sagging hips / Arched back",
                            "min_elbow_angle": round(self.min_elbow_angle, 1),
                            "min_body_angle": round(self.min_body_angle, 1),
                            "quality": rep_quality,
                            "duration_sec": round(rep_duration, 2),
                            "time_stamp": round(now, 2),
                        }
                    else:
                        self.reps_count += 1
                        self.calories_burned += 0.42
                        self.rep_quality_scores.append(rep_quality)
                        self.feedback_message = f"Rep {self.reps_count} chuẩn biomechanics!"
                        self.hud_message = f"Rep {self.reps_count} VALID! (Depth: {self.min_elbow_angle:.1f} deg)"
                        self.feedback_code = "REP_VALID"
                        self.is_form_correct = True
                        self.current_errors.clear()
                        detail = {
                            "rep_num": rep_num,
                            "result": "PASS",
                            "reason": f"Chuan biomechanics (Goc khuyu: {self.min_elbow_angle:.1f}°)",
                            "min_elbow_angle": round(self.min_elbow_angle, 1),
                            "min_body_angle": round(self.min_body_angle, 1),
                            "quality": rep_quality,
                            "duration_sec": round(rep_duration, 2),
                            "time_stamp": round(now, 2),
                        }

                    self.rep_details.append(detail)
                    self.last_rep_detail = detail
                    self.rep_just_completed = True
                    self._update_overall_form_score()

                self.state = "READY"
                self.min_elbow_angle = 180.0
                self.min_body_angle = 180.0
                self.down_frames = 0
                self.posture_error_frames = 0
                self.current_errors.clear()

        return self.is_form_correct
