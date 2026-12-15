class BaseExercise:
    """
    Lớp cơ sở trừu tượng (Abstract Base Class) cho toàn bộ các bộ đánh giá bài tập sinh cơ học.
    Chuẩn hóa Máy trạng thái hữu hạn 5 pha (5-State Hysteresis FSM):
      IDLE / READY -> DOWN -> BOTTOM -> UP -> READY
    Đồng thời xuất chuẩn dữ liệu v2.0 (TelemetryFrame) hoàn toàn độc lập với giao diện (UI-Agnostic).
    """
    VALID_COUNTER_MODES = ("fsm", "simple_threshold")

    def __init__(self, name="Exercise", exercise_id="exercise", counter_mode="fsm"):
        self.name = name
        self.exercise_id = exercise_id
        self.counter_mode = self._validate_counter_mode(counter_mode)
        self.meta = {
            "id": exercise_id,
            "name": name,
            "validDepthMin": 50.0,
            "validDepthMax": 98.0,
            "lockoutAngle": 145.0,
            "caloriesPerRep": 0.30,
        }
        self.state = "IDLE"
        self.reps_count = 0
        self.invalid_reps = 0
        self.unassessed_reps = 0
        self.current_errors = []
        self.all_errors_history = []
        self.feedback_message = "Ready position"
        self.hud_message = "Ready position"
        self.feedback_code = "READY"
        self.form_score = 100.0
        self.is_form_correct = True
        self.calories_burned = 0.0
        self.last_rep_time = 0.0

        # Telemetry mở rộng v2.0
        self.current_primary_angle = 180.0
        self.current_torso_angle = 0.0
        self.symmetry_score = 100.0
        self.rep_quality_scores = []
        self.rep_details = []
        self.rep_just_completed = False
        self.last_rep_detail = None
        self._simple_in_rep = False
        self._simple_min_angle = 180.0
        self.assessment_status = "READY"

    @classmethod
    def _validate_counter_mode(cls, mode):
        norm = str(mode or "fsm").strip().lower()
        if norm not in cls.VALID_COUNTER_MODES:
            raise ValueError(f"Unknown counter_mode: {mode}. Expected one of {cls.VALID_COUNTER_MODES}")
        return norm

    def set_counter_mode(self, mode):
        self.counter_mode = self._validate_counter_mode(mode)
        self.reset()
        return self.counter_mode

    def _step_simple_threshold(self, angle: float, threshold: float):
        """
        Cắt ngưỡng đơn không có pha trễ/debounce (dùng cho Ablation Study Mục 4.3).
        Trả về (completed: bool, min_angle: float).
        """
        if not self._simple_in_rep:
            if angle <= threshold:
                self._simple_in_rep = True
                self._simple_min_angle = angle
                self.state = "DOWN"
            else:
                self.state = "READY"
            return False, self._simple_min_angle

        if angle < self._simple_min_angle:
            self._simple_min_angle = angle
        if angle > threshold:
            min_ang = self._simple_min_angle
            self._simple_in_rep = False
            self._simple_min_angle = 180.0
            self.state = "READY"
            return True, min_ang
        return False, self._simple_min_angle

    def evaluate(self, landmarks, img_shape, current_time=0.0):
        """Đánh giá tọa độ khớp xương trong khung hình hiện tại. Được ghi đè bởi lớp con."""
        raise NotImplementedError

    def reset(self):
        self.state = "IDLE"
        self.reps_count = 0
        self.invalid_reps = 0
        self.unassessed_reps = 0
        self.current_errors.clear()
        self.all_errors_history.clear()
        self.feedback_message = "Ready position"
        self.hud_message = "Ready position"
        self.feedback_code = "READY"
        self.form_score = 100.0
        self.is_form_correct = True
        self.calories_burned = 0.0
        self.last_rep_time = 0.0
        self.current_primary_angle = 180.0
        self.current_torso_angle = 0.0
        self.symmetry_score = 100.0
        self.rep_quality_scores.clear()
        self.rep_details.clear()
        self.rep_just_completed = False
        self.last_rep_detail = None
        self._simple_in_rep = False
        self._simple_min_angle = 180.0
        self.assessment_status = "READY"

    def _update_overall_form_score(self):
        total = self.reps_count + self.invalid_reps
        if total == 0:
            self.form_score = 100.0
            return
        accuracy = (self.reps_count / total) * 100.0
        if self.rep_quality_scores:
            avg_quality = sum(self.rep_quality_scores) / len(self.rep_quality_scores)
            self.form_score = round(0.65 * accuracy + 0.35 * avg_quality, 1)
        else:
            self.form_score = round(accuracy, 1)

    def to_telemetry_dict(self, has_person=True):
        """Xuất gói dữ liệu chuẩn v2.0 cho mọi tầng giao diện hoặc WebSocket."""
        p_angle = round(float(self.current_primary_angle), 1)
        is_valid_depth = (
            has_person
            and p_angle >= self.meta.get("validDepthMin", 40.0)
            and p_angle <= self.meta.get("validDepthMax", 98.0)
        )
        return {
            "schema_version": "2.0",
            "exercise": self.exercise_id,
            "exercise_meta": dict(self.meta),
            "has_person": bool(has_person),
            "state": self.state if self.state != "IDLE" else "READY",
            "reps_count": self.reps_count,
            "invalid_reps": self.invalid_reps,
            "unassessed_reps": self.unassessed_reps,
            "invalid_reps_count": self.invalid_reps,
            "form_score": round(self.form_score, 1) if self.reps_count + self.invalid_reps else None,
            "calories": round(self.calories_burned, 2),
            "feedback": self.feedback_message,
            "feedback_code": self.feedback_code,
            "is_form_correct": bool(self.is_form_correct),
            "is_valid_depth": bool(is_valid_depth),
            "current_errors": list(self.current_errors),
            "primary_angle": p_angle if has_person else 0.0,
            "torso_angle": round(float(self.current_torso_angle), 1) if has_person else 0.0,
            "symmetry_score": round(float(self.symmetry_score), 1),
            "rep_just_completed": bool(self.rep_just_completed),
            "last_rep_detail": self.last_rep_detail,
            "counter_mode": self.counter_mode,
            "assessment_status": self.assessment_status,
        }

    def get_summary(self):
        total = self.reps_count + self.invalid_reps
        accuracy = (self.reps_count / total * 100.0) if total > 0 else None
        return {
            "exercise_name": self.name,
            "total_reps": total + self.unassessed_reps,
            "valid_reps": self.reps_count,
            "invalid_reps": self.invalid_reps,
            "unassessed_reps": self.unassessed_reps,
            "assessed_reps": total,
            "accuracy_percentage": round(accuracy, 1) if total else None,
            "form_score": round(self.form_score, 1) if self.reps_count + self.invalid_reps else None,
            "calories_burned": round(self.calories_burned, 1),
            "errors_summary": list(set(self.all_errors_history)),
            "rep_details": list(self.rep_details),
        }
