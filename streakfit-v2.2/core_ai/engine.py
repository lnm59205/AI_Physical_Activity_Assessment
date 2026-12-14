import time
from core_ai.pose_detector import PoseDetector
from exercises.squat import SquatEvaluator
from exercises.pushup import PushupEvaluator


class BiomechanicsEngine:
    """
    STREAK.FIT Core AI Framework (UI-Agnostic Python Facade v2.0)
    -------------------------------------------------------------
    Đóng gói toàn bộ pipeline Thị giác máy tính & Sinh cơ học thành một Bộ khung độc lập:
      1. Trích xuất 33 khớp MediaPipe Pose + Bộ lọc 1€ thích nghi vận tốc.
      2. Quản lý Registry các bài tập (Squat, Push-up, dễ dàng cắm thêm Lunge/Plank/...).
      3. Xuất gói dữ liệu chuẩn hóa TelemetryFrame v2.0 cho mọi tầng giao diện (WebSocket, REST Video, CLI, Mobile).
    """

    EXERCISE_ALIASES = {
        "squat": "squat",
        "squats": "squat",
        "pushup": "pushup",
        "push-up": "pushup",
        "push_up": "pushup",
        "pushups": "pushup",
    }

    ATHLETIC_LANDMARK_IDS = (0, 11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32)

    def __init__(self, exercise_type="squat", complexity=1, use_filter=True, enable_pose_detector=True, squat_depth_mode="auto", require_target_relock=False):
        self._registry = {}
        self.register_exercise("squat", SquatEvaluator(depth_mode=squat_depth_mode))
        self.register_exercise("pushup", PushupEvaluator)

        self.detector = (
            PoseDetector(complexity=complexity, smooth=True, use_filter=use_filter,
                         require_target_relock=require_target_relock)
            if enable_pose_detector
            else None
        )

        self.current_exercise = "squat"
        self.active_evaluator = self._registry["squat"]
        self.set_exercise(exercise_type)
        self._prev_ts = time.time()

    def register_exercise(self, key, evaluator_cls_or_instance):
        norm_key = str(key).strip().lower()
        instance = (
            evaluator_cls_or_instance()
            if callable(evaluator_cls_or_instance)
            else evaluator_cls_or_instance
        )
        self._registry[norm_key] = instance
        self.EXERCISE_ALIASES[norm_key] = norm_key

    def normalize_exercise_key(self, exercise_type):
        raw = str(exercise_type or "squat").strip().lower()
        return self.EXERCISE_ALIASES.get(raw, "squat" if "squat" in self._registry else next(iter(self._registry)))

    def set_exercise(self, exercise_type, reset_state=True):
        norm_key = self.normalize_exercise_key(exercise_type)
        self.current_exercise = norm_key
        self.active_evaluator = self._registry[norm_key]
        if reset_state:
            self.reset()
        return self.current_exercise

    def reset(self):
        self.active_evaluator.reset()
        if self.detector is not None:
            self.detector.reset_filters()

    def relock_target(self):
        self.active_evaluator.interrupt_tracking()
        if self.detector is not None:
            self.detector.reset_filters()

    def evaluate_landmarks(self, landmarks, img_shape=(720, 1280, 3), timestamp=None, fps=None):
        """
        Đánh giá trực tiếp từ dict 33 landmarks (tách rời hoàn toàn khỏi camera/UI).
        """
        now = timestamp if timestamp is not None else time.time()
        dt = now - self._prev_ts
        computed_fps = fps if fps is not None else (1.0 / dt if dt > 1e-4 else 60.0)
        self._prev_ts = now

        target_status = self.detector.target_status if self.detector is not None else "locked"
        if landmarks:
            self.active_evaluator.evaluate(landmarks, img_shape, current_time=now)
            telemetry = self.active_evaluator.to_telemetry_dict(has_person=True)
        else:
            self.active_evaluator.evaluate(None, img_shape, current_time=now)
            telemetry = self.active_evaluator.to_telemetry_dict(has_person=False)
            telemetry["feedback"] = "Vui lòng đứng vào tầm nhìn camera."
            telemetry["feedback_code"] = "NO_PERSON"
            if target_status in {"rejected_jump", "relock_required"}:
                self.active_evaluator.interrupt_tracking()
                telemetry["state"] = self.active_evaluator.state
                telemetry["feedback_code"] = "TARGET_LOCK_HOLD"
                telemetry["feedback"] = (
                    "Mất dấu người tập. Đứng một mình trong khung và bấm Chọn lại người tập."
                    if target_status == "relock_required"
                    else "Khung xương đổi vị trí đột ngột. Đang tạm dừng chấm."
                )

        client_landmarks = {}
        if landmarks:
            h = float(img_shape[0]) if len(img_shape) >= 2 and img_shape[0] > 0 else 720.0
            w = float(img_shape[1]) if len(img_shape) >= 2 and img_shape[1] > 0 else 1280.0
            for idx in self.ATHLETIC_LANDMARK_IDS:
                if idx in landmarks and landmarks[idx].get("vis", 0.0) > 0.20:
                    lm = landmarks[idx]
                    nx = lm["norm_x"] if "norm_x" in lm else (lm["x"] / w)
                    ny = lm["norm_y"] if "norm_y" in lm else (lm["y"] / h)
                    client_landmarks[idx] = {
                        "x": round(float(lm.get("draw_x", nx)), 4),
                        "y": round(float(lm.get("draw_y", ny)), 4),
                        "vis": round(float(lm.get("vis", 1.0)), 2),
                    }

        telemetry["fps"] = round(float(computed_fps), 1)
        telemetry["target_lock_status"] = target_status
        telemetry["landmarks"] = client_landmarks
        telemetry["raw_landmarks"] = landmarks
        return telemetry

    def process_bgr_frame(self, frame_bgr, timestamp=None, draw_skeleton=False):
        """
        Xử lý trọn gói 1 khung hình BGR từ OpenCV / WebSocket / Video:
        BGR Frame -> MediaPipe 33 Keypoints -> 1€ Filter -> 5-State Biomechanics FSM -> TelemetryFrame v2.0.
        """
        if self.detector is None:
            raise RuntimeError("PoseDetector is disabled on this BiomechanicsEngine instance.")

        now = timestamp if timestamp is not None else time.time()
        self.detector.process_frame(frame_bgr)
        detector = self.detector
        if (not detector.require_target_relock and detector._locked_torso is not None
                and now - detector._lock_last_seen >= 1.0):
            self.active_evaluator.interrupt_tracking()
        landmarks = detector.get_landmarks(frame_bgr.shape, timestamp=now)
        telemetry = self.evaluate_landmarks(landmarks, frame_bgr.shape, timestamp=now)
        # Keep partial observations for display only, never feed them into scoring.
        telemetry["person_visible"] = False
        if detector.results and detector.results.pose_landmarks:
            points = detector.results.pose_landmarks.landmark
            visible = {i: {"x": float(points[i].x), "y": float(points[i].y), "vis": float(points[i].visibility)}
                       for i, pt in enumerate(points)
                       if pt.visibility >= 0.35 and 0 <= pt.x <= 1 and 0 <= pt.y <= 1}
            telemetry["person_visible"] = len(visible) >= 2
            if telemetry["person_visible"] and not landmarks and not detector.require_target_relock:
                telemetry["landmarks"] = visible
                telemetry["target_lock_status"] = "partial"
                telemetry["feedback"] = "Đang theo dõi. Giữ vai, hông và bàn chân trong khung để chấm."

        if draw_skeleton and landmarks:
            self.detector.draw_skeleton(frame_bgr, landmarks, is_correct=telemetry["is_form_correct"])

        return telemetry

    def get_summary(self):
        return self.active_evaluator.get_summary()

    def close(self):
        if self.detector is not None:
            self.detector.close()
