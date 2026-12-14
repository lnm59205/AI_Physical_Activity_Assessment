import time
from exercises.base_exercise import BaseExercise
from core_ai.geometry import (
    calculate_angle_2d,
    calculate_distance_2d,
    calculate_vertical_angle,
    extract_landmark_coords,
    fuse_bilateral_angle,
)


class SquatEvaluator(BaseExercise):
    """
    Bộ đánh giá bài tập Squat chuẩn lâm sàng NSCA / IPF (UI-Agnostic v2.0):
    - Không gian tọa độ đẳng hướng sub-pixel (triệt tiêu sai số tỷ lệ khung hình 16:9 / 9:16).
    - Chuẩn hóa nhân trắc học bất biến tỷ lệ (Scale-Invariant Anthropometrics): so sánh độ dài đùi dọc với chiều dài thân người (L_torso), chặn triệt để gian lận ngồi ghế.
    - Hợp nhất song phương (Bilateral Landmark Fusion) + chấm điểm đối xứng hai chân (Symmetry Score).
    - Phát hiện lỗi chụm gối (Frontal Knee Valgus) khi quay góc trực diện.
    - Máy trạng thái trễ 5 pha (5-State Hysteresis FSM) kèm chấm điểm chất lượng từng Rep (0 - 100).
    """
    def __init__(self):
        super().__init__(name="Squat", exercise_id="squat")
        self.meta.update({
            "name": "Squat Kỹ Thuật",
            "validDepthMin": 15.0,
            "validDepthMax": 98.5,
            "lockoutAngle": 145.0,
            "caloriesPerRep": 0.35,
        })
        self.min_knee_angle = 180.0
        self.current_knee_angle = 180.0
        self.current_torso_angle = 0.0
        self.max_torso_angle = 0.0
        self.down_frames = 0
        self.posture_error_frames = 0
        self.valgus_frames = 0
        self.rep_start_time = 0.0
        self.last_valid_pose_time = 0.0
        self.fsm_timeout_sec = 5.0
        self.lost_person_timeout_sec = 1.0
        self.has_standing_baseline = False

    def reset(self):
        super().reset()
        self.min_knee_angle = 180.0
        self.current_knee_angle = 180.0
        self.current_torso_angle = 0.0
        self.max_torso_angle = 0.0
        self.down_frames = 0
        self.posture_error_frames = 0
        self.valgus_frames = 0
        self.rep_start_time = 0.0
        self.last_valid_pose_time = 0.0
        self.has_standing_baseline = False

    def _abort_active_rep(self, msg="Stand tall to start.", hud_msg="Rep timed out - Reset to READY"):
        if self.state in ("DOWN", "BOTTOM", "UP"):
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
        now = current_time if current_time > 0 else time.time()

        if not landmarks:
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

        l_sh_px, l_sh_py, _, _, l_sh_vis = extract_landmark_coords(landmarks[11], img_shape)
        r_sh_px, r_sh_py, _, _, r_sh_vis = extract_landmark_coords(landmarks[12], img_shape)
        l_hip_px, l_hip_py, _, _, l_hip_vis = extract_landmark_coords(landmarks[23], img_shape)
        r_hip_px, r_hip_py, _, _, r_hip_vis = extract_landmark_coords(landmarks[24], img_shape)
        l_kn_px, l_kn_py, _, _, l_kn_vis = extract_landmark_coords(landmarks[25], img_shape)
        r_kn_px, r_kn_py, _, _, r_kn_vis = extract_landmark_coords(landmarks[26], img_shape)
        l_an_px, l_an_py, _, _, l_an_vis = extract_landmark_coords(landmarks[27], img_shape)
        r_an_px, r_an_py, _, _, r_an_vis = extract_landmark_coords(landmarks[28], img_shape)

        left_vis = (l_hip_vis + l_kn_vis + l_an_vis) / 3.0
        right_vis = (r_hip_vis + r_kn_vis + r_an_vis) / 3.0

        l_ka = calculate_angle_2d((l_hip_px, l_hip_py), (l_kn_px, l_kn_py), (l_an_px, l_an_py))
        r_ka = calculate_angle_2d((r_hip_px, r_hip_py), (r_kn_px, r_kn_py), (r_an_px, r_an_py))

        l_ta = calculate_vertical_angle((l_sh_px, l_sh_py), (l_hip_px, l_hip_py))
        r_ta = calculate_vertical_angle((r_sh_px, r_sh_py), (r_hip_px, r_hip_py))

        if left_vis < 0.35 and right_vis < 0.35:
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

        self.last_valid_pose_time = now

        # Hợp nhất song phương tin cậy theo visibility (chống nhiễu chi xa ở góc 45 độ)
        knee_angle, self.symmetry_score = fuse_bilateral_angle(
            l_ka, r_ka, left_vis, right_vis,
            vis_thresh=0.50, min_valid_angle=12.0, single_side_symmetry=96.0
        )
        if left_vis >= 0.50 and right_vis >= 0.50:
            if abs(left_vis - right_vis) > 0.15:
                torso_angle = l_ta if left_vis >= right_vis else r_ta
            else:
                torso_angle = (l_ta + r_ta) / 2.0
        elif left_vis >= right_vis:
            torso_angle = l_ta
        else:
            torso_angle = r_ta

        self.current_knee_angle = knee_angle
        self.current_primary_angle = knee_angle
        self.current_torso_angle = torso_angle

        # Chuẩn hóa tỷ lệ nhân trắc học (bất biến theo khoảng cách đứng xa/gần camera)
        mid_sh = ((l_sh_px + r_sh_px) / 2.0, (l_sh_py + r_sh_py) / 2.0)
        mid_hip = ((l_hip_px + r_hip_px) / 2.0, (l_hip_py + r_hip_py) / 2.0)
        torso_len = max(20.0, calculate_distance_2d(mid_sh, mid_hip))

        if left_vis > 0.35 and right_vis > 0.35:
            avg_hip_py = (l_hip_py + r_hip_py) / 2.0
            avg_knee_py = (l_kn_py + r_kn_py) / 2.0
            avg_ankle_py = (l_an_py + r_an_py) / 2.0
        elif left_vis >= right_vis:
            avg_hip_py, avg_knee_py, avg_ankle_py = l_hip_py, l_kn_py, l_an_py
        else:
            avg_hip_py, avg_knee_py, avg_ankle_py = r_hip_py, r_kn_py, r_an_py

        thigh_to_torso_ratio = (avg_knee_py - avg_hip_py) / torso_len
        ankle_below_knee = avg_ankle_py > (avg_knee_py + 0.12 * torso_len)

        # Kiểm tra chụm gối (Frontal Knee Valgus) khi quay góc chính diện
        sh_span = abs(l_sh_px - r_sh_px)
        ankle_span = abs(l_an_px - r_an_px)
        knee_span = abs(l_kn_px - r_kn_px)
        is_frontal_stance = (
            left_vis > 0.60 and right_vis > 0.60
            and sh_span > 0.50 * torso_len
            and ankle_span > 0.35 * torso_len
        )
        has_knee_valgus = is_frontal_stance and knee_angle < 120.0 and (knee_span < ankle_span * 0.72)

        # Chặn ngồi ghế / khuất thân dưới trước khi khóa tư thế đứng thẳng
        if self.state in ["IDLE", "READY"] and not self.has_standing_baseline:
            if (thigh_to_torso_ratio < 0.42 and knee_angle < 138.0) or not ankle_below_knee:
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
        if self.state in ["IDLE", "READY"]:
            if knee_angle >= 152.0 and thigh_to_torso_ratio >= 0.45 and torso_angle <= 35.0 and ankle_below_knee:
                self.has_standing_baseline = True
                self.state = "READY"
                self.feedback_message = "Ready. Stand tall."
                self.hud_message = "Ready. Stand tall."
                self.feedback_code = "READY"
                self.is_form_correct = True
            elif knee_angle < 138.0:
                if not self.has_standing_baseline:
                    self.feedback_message = "Vui lòng đứng thẳng người trước camera để bắt đầu."
                    self.hud_message = "Stand tall before camera to begin"
                    self.feedback_code = "READY"
                    self.is_form_correct = True
                elif (now - self.last_rep_time) >= 0.35:
                    self.state = "DOWN"
                    self.rep_start_time = now
                    self.min_knee_angle = knee_angle
                    self.max_torso_angle = torso_angle
                    self.down_frames = 1
                    self.posture_error_frames = 1 if torso_angle > 45.0 else 0
                    self.valgus_frames = 1 if has_knee_valgus else 0
                    self.current_errors.clear()
                    self.is_form_correct = (torso_angle <= 45.0 and not has_knee_valgus)
                    self.feedback_message = "Squatting down..."
                    self.hud_message = "Squatting down..."
                    self.feedback_code = "DESCENDING"

        elif self.state == "DOWN":
            self.down_frames += 1
            if knee_angle < self.min_knee_angle:
                self.min_knee_angle = knee_angle
            if torso_angle > self.max_torso_angle:
                self.max_torso_angle = torso_angle

            if torso_angle > 45.0:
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
                if torso_angle <= 45.0:
                    self.feedback_message = err
                    self.hud_message = err
                    self.feedback_code = "FORM_WARN"

            if 15.0 <= self.min_knee_angle <= 98.5:
                self.state = "BOTTOM"
                if torso_angle <= 45.0 and not has_knee_valgus:
                    self.feedback_message = "Good depth! Drive upward."
                    self.hud_message = "Good depth! Drive upward."
                    self.feedback_code = "GOOD_DEPTH"
                    self.is_form_correct = True
            elif knee_angle > self.min_knee_angle + 12.0 and knee_angle > 105.0:
                self.state = "UP"
                self.feedback_message = "Pushing back up..."
                self.hud_message = "Pushing back up..."
                self.feedback_code = "ASCENDING"

        elif self.state == "BOTTOM":
            self.down_frames += 1
            if knee_angle < self.min_knee_angle:
                self.min_knee_angle = knee_angle
            if torso_angle > self.max_torso_angle:
                self.max_torso_angle = torso_angle
            if torso_angle > 45.0:
                self.posture_error_frames += 1
            if has_knee_valgus:
                self.valgus_frames += 1

            if knee_angle > max(102.0, self.min_knee_angle + 10.0):
                self.state = "UP"
                self.feedback_message = "Pushing back up..."
                self.hud_message = "Pushing back up..."
                self.feedback_code = "ASCENDING"

        elif self.state == "UP":
            if knee_angle < self.min_knee_angle:
                self.min_knee_angle = knee_angle

            if knee_angle >= 145.0:
                rep_duration = now - self.rep_start_time
                if rep_duration >= 0.35 and self.min_knee_angle < 128.0:
                    self.last_rep_time = now
                    posture_failed = (self.down_frames > 0 and (self.posture_error_frames / self.down_frames) > 0.40)
                    valgus_failed = (self.down_frames > 0 and (self.valgus_frames / self.down_frames) > 0.45)
                    unnatural_depth = self.min_knee_angle < 12.0
                    depth_failed = self.min_knee_angle > 98.5
                    rep_num = self.reps_count + self.invalid_reps + 1

                    depth_score = (
                        max(30.0, 100.0 - (self.min_knee_angle - 95.0) * 2.2)
                        if depth_failed
                        else min(100.0, 92.0 + max(0.0, (95.0 - self.min_knee_angle) * 0.4))
                    )
                    spine_score = max(25.0, 100.0 - max(0.0, self.max_torso_angle - 28.0) * 2.0)
                    rep_quality = round(0.50 * depth_score + 0.35 * spine_score + 0.15 * self.symmetry_score, 1)

                    if unnatural_depth:
                        self.invalid_reps += 1
                        self.all_errors_history.append("Leg occlusion")
                        self.feedback_message = f"Rep {rep_num} FAILED: Khop chan bi khuat (<12 deg)."
                        self.hud_message = f"Rep {rep_num} FAIL: Leg occlusion (<12 deg)"
                        self.feedback_code = "FORM_WARN"
                        self.is_form_correct = False
                        detail = {
                            "rep_num": rep_num,
                            "result": "FAIL",
                            "reason": f"Leg occlusion ({self.min_knee_angle:.1f}° < 12°)",
                            "min_knee_angle": round(self.min_knee_angle, 1),
                            "max_torso_angle": round(self.max_torso_angle, 1),
                            "quality": 40.0,
                            "duration_sec": round(rep_duration, 2),
                            "time_stamp": round(now, 2),
                        }
                    elif depth_failed:
                        self.invalid_reps += 1
                        self.all_errors_history.append("Insufficient depth")
                        self.feedback_message = f"Rep {rep_num} FAILED: Chua du do sau ({self.min_knee_angle:.1f} deg). Can ha dui song song."
                        self.hud_message = f"Rep {rep_num} FAIL: Shallow depth ({self.min_knee_angle:.1f} deg)"
                        self.feedback_code = "FORM_WARN"
                        self.is_form_correct = False
                        detail = {
                            "rep_num": rep_num,
                            "result": "FAIL",
                            "reason": f"Insufficient depth ({self.min_knee_angle:.1f}° > 98.5°)",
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
                            "reason": f"Excessive torso lean ({self.max_torso_angle:.1f}° > 45°)",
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
                            "reason": "Knee valgus",
                            "min_knee_angle": round(self.min_knee_angle, 1),
                            "max_torso_angle": round(self.max_torso_angle, 1),
                            "quality": rep_quality,
                            "duration_sec": round(rep_duration, 2),
                            "time_stamp": round(now, 2),
                        }
                    else:
                        self.reps_count += 1
                        self.calories_burned += 0.35
                        self.rep_quality_scores.append(rep_quality)
                        self.feedback_message = f"Rep {self.reps_count} CHUAN! (Do sau: {self.min_knee_angle:.1f} deg)"
                        self.hud_message = f"Rep {self.reps_count} VALID! (Depth: {self.min_knee_angle:.1f} deg)"
                        self.feedback_code = "REP_VALID"
                        self.is_form_correct = True
                        detail = {
                            "rep_num": rep_num,
                            "result": "PASS",
                            "reason": f"Chuan biomechanics (Do sau: {self.min_knee_angle:.1f}°)",
                            "min_knee_angle": round(self.min_knee_angle, 1),
                            "max_torso_angle": round(self.max_torso_angle, 1),
                            "quality": rep_quality,
                            "duration_sec": round(rep_duration, 2),
                            "time_stamp": round(now, 2),
                        }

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
