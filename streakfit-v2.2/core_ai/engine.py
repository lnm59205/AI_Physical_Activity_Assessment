import time
from core_ai.pose_detector import PoseDetector
from core_ai.occlusion_gate import OcclusionViewpointGate
from exercises.squat import SquatEvaluator
from exercises.pushup import PushupEvaluator
from exercises.configurable_exercise import ConfigurableExerciseEvaluator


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
        "situp": "situp",
        "sit-up": "situp",
        "sit_up": "situp",
        "situps": "situp",
        "pike_pushup": "pike_pushup",
        "pike-pushup": "pike_pushup",
        "pike_push_up": "pike_pushup",
        "pikepushup": "pike_pushup",
        "good_morning": "good_morning",
        "good-morning": "good_morning",
        "goodmorning": "good_morning",
        "bodyweight_good_morning": "good_morning",
    }

    ATHLETIC_LANDMARK_IDS = (0, 7, 8, 11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32)

    def __init__(
        self,
        exercise_type="squat",
        complexity=1,
        use_filter=True,
        filter_mode=None,
        counter_mode="fsm",
        enable_pose_detector=True,
        enable_occlusion_gate=True,
        squat_depth_mode="auto",
        require_target_relock=False,
    ):
        self.filter_mode = (
            ("one_euro" if use_filter else "none")
            if filter_mode is None
            else str(filter_mode).strip().lower()
        )
        self.counter_mode = str(counter_mode or "fsm").strip().lower()
        self.enable_occlusion_gate = bool(enable_occlusion_gate)
        self.occlusion_gate = OcclusionViewpointGate() if self.enable_occlusion_gate else None

        self._registry = {}
        self.register_exercise("squat", SquatEvaluator(depth_mode=squat_depth_mode, counter_mode=self.counter_mode))
        self.register_exercise("pushup", PushupEvaluator(counter_mode=self.counter_mode))
        for ex_id in ("situp", "pike_pushup", "good_morning"):
            self.register_exercise(ex_id, ConfigurableExerciseEvaluator(ex_id, counter_mode=self.counter_mode))

        self.detector = (
            PoseDetector(
                complexity=complexity,
                smooth=True,
                use_filter=use_filter,
                filter_mode=self.filter_mode,
                require_target_relock=require_target_relock,
            )
            if enable_pose_detector
            else None
        )

        self.current_exercise = "squat"
        self.active_evaluator = self._registry["squat"]
        self.set_exercise(exercise_type)
        self._prev_ts = time.time()

    def set_ablation_modes(self, filter_mode=None, counter_mode=None):
        """Chuyển đổi nhanh chế độ bộ lọc (one_euro/ema/none) và bộ đếm (fsm/simple_threshold) cho Ablation."""
        if filter_mode is not None:
            resolved_fm = str(filter_mode).strip().lower()
            if self.detector is not None:
                self.detector.set_filter_mode(resolved_fm)
            self.filter_mode = resolved_fm
        if counter_mode is not None:
            resolved_cm = str(counter_mode).strip().lower()
            for ev in self._registry.values():
                if hasattr(ev, "set_counter_mode"):
                    ev.set_counter_mode(resolved_cm)
            self.counter_mode = resolved_cm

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
        if self.occlusion_gate is not None:
            self.occlusion_gate.reset()
        if self.detector is not None:
            self.detector.reset_filters()

    def relock_target(self):
        self.active_evaluator.interrupt_tracking()
        self.active_evaluator._simple_in_rep = False
        self.active_evaluator.rep_just_completed = False
        self.active_evaluator.last_rep_detail = None
        if self.occlusion_gate is not None:
            self.occlusion_gate.reset()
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
        gate_res = (
            self.occlusion_gate.check(self.current_exercise, landmarks, img_shape, now)
            if self.occlusion_gate is not None
            else None
        )

        ev = self.active_evaluator
        ev.rep_just_completed, ev.last_rep_detail = False, None
        if not landmarks or gate_res and not gate_res.assessable:
            ev._simple_in_rep = False
        if target_status in {"rejected_jump", "relock_required"}:
            ev.interrupt_tracking()
            telemetry = ev.to_telemetry_dict(has_person=False)
            telemetry.update(assessment_status="UNASSESSABLE", state="UNASSESSABLE",
                             feedback_code="TARGET_LOCK_HOLD", is_form_correct=False,
                             feedback=("Mất dấu. Đứng một mình và bấm Chọn lại người tập."
                                       if target_status == "relock_required" else "Vị trí thay đổi đột ngột. Tạm dừng chấm."))
        elif gate_res is not None and not gate_res.assessable:
            # Bước 2: Cổng kiểm tra khuất khớp / ngoài biên -> tạm dừng pha, không đoán bừa
            if hasattr(self.active_evaluator, "interrupt_tracking"):
                self.active_evaluator.interrupt_tracking()
            telemetry = self.active_evaluator.to_telemetry_dict(has_person=bool(landmarks))
            telemetry["assessment_status"] = "UNASSESSABLE"
            telemetry["state"] = "UNASSESSABLE"
            telemetry["feedback_code"] = "UNASSESSABLE"
            telemetry["feedback"] = gate_res.reason
            telemetry["is_form_correct"] = False
            telemetry["occlusion_reason"] = gate_res.reason
            telemetry["missing_joints"] = gate_res.missing_joints
            telemetry["out_of_bounds_joints"] = gate_res.out_of_bounds_joints
        elif gate_res and (gate_res.missing_joints or gate_res.out_of_bounds_joints or not landmarks):
            # Never advance through a missing compulsory observation.
            if ev.state in ("DOWN","BOTTOM","UP"):
                ev.interrupt_tracking()
                ev._simple_in_rep = False
            telemetry = ev.to_telemetry_dict(has_person=bool(landmarks))
            telemetry.update(assessment_status="PENDING", feedback_code="VISIBILITY_WARN",
                             feedback="Giữ các khớp trong khung hình. Trở về tư thế bắt đầu.",
                             is_form_correct=False, primary_angle=0, torso_angle=0)
        elif landmarks:
            # Bước 4 & 5: Trích xuất đặc trưng đẳng hướng + Đếm rep & Đánh giá lỗi
            self.active_evaluator.evaluate(landmarks, img_shape, current_time=now)
            telemetry = self.active_evaluator.to_telemetry_dict(has_person=True)
            if self.active_evaluator.last_rep_detail and self.active_evaluator.rep_just_completed:
                telemetry["assessment_status"] = self.active_evaluator.last_rep_detail.get("verdict", "ASSESSED")
            else:
                telemetry["assessment_status"] = "UNASSESSABLE" if ev.feedback_code == "CHECK_EXERCISE" else "ASSESSED"
        else:
            self.active_evaluator.evaluate(None, img_shape, current_time=now)
            telemetry = self.active_evaluator.to_telemetry_dict(has_person=False)
            telemetry["feedback"] = "Vui lòng đứng vào tầm nhìn camera."
            telemetry["feedback_code"] = "NO_PERSON"
            telemetry["assessment_status"] = "NO_PERSON"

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
        telemetry["filter_mode"] = self.filter_mode
        telemetry["counter_mode"] = self.counter_mode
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
        started = time.perf_counter()
        self.detector.process_frame(frame_bgr)
        inferred = time.perf_counter()
        detector = self.detector
        if (not detector.require_target_relock and detector._locked_torso is not None
                and now - detector._lock_last_seen >= 1.0):
            self.active_evaluator.interrupt_tracking()
        landmarks = detector.get_landmarks(frame_bgr.shape, timestamp=now)
        telemetry = self.evaluate_landmarks(landmarks, frame_bgr.shape, timestamp=now)
        telemetry["inference_ms"] = round((inferred - started) * 1000, 2)
        telemetry["math_ms"] = round((time.perf_counter() - inferred) * 1000, 2)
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
