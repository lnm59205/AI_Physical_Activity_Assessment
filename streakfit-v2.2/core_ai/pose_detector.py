import math
import time
import cv2
import mediapipe as mp
from core_ai.geometry import BIOMECHANICS_CONFIG
from core_ai.one_euro_filter import OneEuroFilter, FixedEMAFilter


class PoseDetector:
    """
    Module nhận diện và trích xuất 33 điểm khớp cơ thể bằng Google MediaPipe Pose,
    tích hợp bộ lọc thích nghi One-Euro Filter khử rung giật thời gian thực,
    lọc khung xương ma (ghost-skeleton gate), khóa thân người chống nhảy mục tiêu
    (Auto Torso-Lock) và trích xuất đồng thời tọa độ 3D World Landmarks.
    """
    LANDMARKS = {
        'NOSE': 0,
        'LEFT_SHOULDER': 11, 'RIGHT_SHOULDER': 12,
        'LEFT_ELBOW': 13,    'RIGHT_ELBOW': 14,
        'LEFT_WRIST': 15,    'RIGHT_WRIST': 16,
        'LEFT_HIP': 23,      'RIGHT_HIP': 24,
        'LEFT_KNEE': 25,     'RIGHT_KNEE': 26,
        'LEFT_ANKLE': 27,    'RIGHT_ANKLE': 28,
        'LEFT_HEEL': 29,     'RIGHT_HEEL': 30,
        'LEFT_FOOT_INDEX': 31, 'RIGHT_FOOT_INDEX': 32
    }
    ATHLETIC_IDS = (0, 11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32)

    VALID_FILTER_MODES = ("one_euro", "ema", "none")

    def __init__(self, mode=False, complexity=1, smooth=True,
                 enable_segmentation=False, detection_con=0.55, track_con=0.60,
                 use_filter=True, filter_mode=None, min_cutoff=None, beta=None,
                 enable_target_lock=True, require_target_relock=False, init_pose=True):
        fcfg = BIOMECHANICS_CONFIG["filter"]
        self.mode = mode
        self.complexity = complexity
        self.smooth = smooth
        self.enable_segmentation = enable_segmentation
        self.detection_con = detection_con
        self.track_con = track_con
        if filter_mode is None:
            resolved_mode = "one_euro" if use_filter else "none"
        else:
            resolved_mode = str(filter_mode).strip().lower()
        if resolved_mode not in self.VALID_FILTER_MODES:
            raise ValueError(f"Unknown filter_mode: {filter_mode}. Expected one of {self.VALID_FILTER_MODES}")
        self.filter_mode = resolved_mode
        self.use_filter = self.filter_mode != "none"
        self.enable_target_lock = enable_target_lock
        self.require_target_relock = require_target_relock
        self.min_cutoff = float(fcfg["min_cutoff"] if min_cutoff is None else min_cutoff)
        self.beta = float(fcfg["beta"] if beta is None else beta)
        self.ema_alpha = float(fcfg.get("ema_alpha", 0.35))
        self.vis_reset_thresh = float(fcfg["vis_reset_thresh"])

        self.mp_pose = mp.solutions.pose
        self.pose = self.mp_pose.Pose(
            static_image_mode=self.mode,
            model_complexity=self.complexity,
            smooth_landmarks=self.smooth,
            enable_segmentation=self.enable_segmentation,
            min_detection_confidence=self.detection_con,
            min_tracking_confidence=self.track_con
        ) if init_pose else None
        self.mp_draw = mp.solutions.drawing_utils
        self.results = None

        # Auto Torso-Lock state (prevents jumping to bystanders & rejects ghost skeletons)
        self._locked_torso = None
        self._lock_last_seen = 0.0
        self.target_status = "searching"

        # Khởi tạo bộ lọc (1€ hoặc EMA tĩnh) cho 33 điểm mốc (x, y, z)
        self.foot_anchors = {}
        self.filters = {}
        self._build_filters()

    def _build_filters(self):
        self.filters = {}
        if self.filter_mode == "one_euro":
            for i in range(33):
                self.filters[f"{i}_x"] = OneEuroFilter(min_cutoff=self.min_cutoff, beta=self.beta)
                self.filters[f"{i}_y"] = OneEuroFilter(min_cutoff=self.min_cutoff, beta=self.beta)
                self.filters[f"{i}_z"] = OneEuroFilter(min_cutoff=self.min_cutoff, beta=self.beta)
        elif self.filter_mode == "ema":
            for i in range(33):
                self.filters[f"{i}_x"] = FixedEMAFilter(alpha=self.ema_alpha)
                self.filters[f"{i}_y"] = FixedEMAFilter(alpha=self.ema_alpha)
                self.filters[f"{i}_z"] = FixedEMAFilter(alpha=self.ema_alpha)

    def set_filter_mode(self, filter_mode):
        resolved = str(filter_mode).strip().lower()
        if resolved not in self.VALID_FILTER_MODES:
            raise ValueError(f"Unknown filter_mode: {filter_mode}")
        self.filter_mode = resolved
        self.use_filter = self.filter_mode != "none"
        self._build_filters()
        self.foot_anchors = {}

    def reset_filters(self):
        """Đặt lại toàn bộ trạng thái bộ lọc 1€ và khóa mục tiêu cho phiên tập mới."""
        self._reset_smoothing()
        self._locked_torso = None
        self._lock_last_seen = 0.0
        self.target_status = "searching"

    def _reset_smoothing(self):
        self.foot_anchors = {}
        for flt in self.filters.values():
            flt.reset()

    @staticmethod
    def _extract_torso(raw_lms, aspect):
        sides = []
        for sh_id, hip_id in ((11, 23), (12, 24)):
            sh, hip = raw_lms[sh_id], raw_lms[hip_id]
            if min(float(sh.visibility), float(hip.visibility)) < 0.35:
                continue
            ax, ay = float(sh.x) * aspect, float(sh.y)
            bx, by = float(hip.x) * aspect, float(hip.y)
            if not all(math.isfinite(v) for v in (ax, ay, bx, by)):
                continue
            span = math.hypot(ax - bx, ay - by)
            if span >= 0.012:
                sides.append(((ax + bx) * 0.5, (ay + by) * 0.5, span))
        if not sides:
            return None
        n = float(len(sides))
        cx = sum(s[0] for s in sides) / n
        cy = sum(s[1] for s in sides) / n
        torso_span = sum(s[2] for s in sides) / n
        sh_span = 0.0
        if min(float(raw_lms[11].visibility), float(raw_lms[12].visibility)) >= 0.35:
            sh_span = math.hypot(
                (float(raw_lms[11].x) - float(raw_lms[12].x)) * aspect,
                float(raw_lms[11].y) - float(raw_lms[12].y),
            )
        return (cx, cy, max(torso_span, sh_span, 0.06))

    def process_frame(self, img_bgr):
        """Xử lý 1 khung hình BGR từ camera hoặc video."""
        img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
        self.results = self.pose.process(img_rgb)
        return self.results

    def get_landmarks(self, img_shape, timestamp=None):
        """
        Trích xuất danh sách 33 landmarks đã khử nhiễu (kèm 3D world landmarks nếu có).
        Trả về dict { id: { 'x': px, 'y': py, 'norm_x': x, 'norm_y': y, 'z': z, 'vis': vis, 'world': (wx,wy,wz), 'world_vis': wv } }
        """
        now = timestamp if timestamp is not None else time.time()
        expired = self._locked_torso is not None and now - self._lock_last_seen >= 1.0
        if expired and self.require_target_relock:
            self._reset_smoothing()
            self.target_status = "relock_required"
            return None
        if expired:
            self.reset_filters()

        if not self.results or not self.results.pose_landmarks:
            self._reset_smoothing()
            self.target_status = "searching"
            return None

        h, w = img_shape[:2]
        aspect = float(w) / h if h > 0 else 16.0 / 9.0
        raw_lms = self.results.pose_landmarks.landmark

        athletic_vis = sum(1 for idx in self.ATHLETIC_IDS if float(raw_lms[idx].visibility) >= 0.35
                           and 0 <= raw_lms[idx].x <= 1 and 0 <= raw_lms[idx].y <= 1)
        torso = self._extract_torso(raw_lms, aspect)
        if torso is None or athletic_vis < 4:
            self._reset_smoothing()
            self.target_status = "searching"
            return None

        if self.enable_target_lock:
            if self._locked_torso is None:
                self._locked_torso = torso
            else:
                px, py, pscale = self._locked_torso
                cx, cy, cscale = torso
                displacement = math.hypot(cx - px, cy - py) / max(pscale, 0.08)
                scale_change = cscale / max(pscale, 0.08)
                if displacement > 0.55 or not (0.65 <= scale_change <= 1.54):
                    self._reset_smoothing()
                    self.target_status = "rejected_jump"
                    return None
                self._locked_torso = (
                    0.7 * cx + 0.3 * px,
                    0.7 * cy + 0.3 * py,
                    0.7 * cscale + 0.3 * pscale,
                )
            self._lock_last_seen = now
        self.target_status = "locked"

        world_lms = (
            self.results.pose_world_landmarks.landmark
            if getattr(self.results, "pose_world_landmarks", None) is not None
            else None
        )
        landmarks = {}

        for idx, lm in enumerate(raw_lms):
            norm_x, norm_y, norm_z = float(lm.x), float(lm.y), float(lm.z)
            vis = float(lm.visibility)

            foot = 29 <= idx <= 32
            if foot and (vis < BIOMECHANICS_CONFIG["squat"]["technique_visibility_min"] or not (0 <= norm_x <= 1 and 0 <= norm_y <= 1)):
                vis = 0.
                self.foot_anchors.pop(idx, None)
            if self.use_filter:
                if vis < self.vis_reset_thresh:
                    # Khớp khuất khỏi khung hình: reset bộ lọc để không kéo lệch khi khớp xuất hiện lại
                    self.filters[f"{idx}_x"].reset()
                    self.filters[f"{idx}_y"].reset()
                    self.filters[f"{idx}_z"].reset()
                else:
                    norm_x = self.filters[f"{idx}_x"].filter(norm_x, now)
                    norm_y = self.filters[f"{idx}_y"].filter(norm_y, now)
                    norm_z = self.filters[f"{idx}_z"].filter(norm_z, now)

            # Only steady the overlay. The evaluator receives measured coordinates.
            draw_x, draw_y = norm_x, norm_y
            if 27 <= idx <= 32 and self.use_filter:
                anchor = self.foot_anchors.get(idx)
                pending = False
                if vis < self.vis_reset_thresh:
                    self.foot_anchors.pop(idx, None)
                else:
                    if anchor and 0 < now-anchor[2] <= .35:
                        radius = .012 if foot else .006
                        shift = math.hypot((norm_x-anchor[0])*w/h, norm_y-anchor[1])
                        pending = radius <= shift < 3*radius and not anchor[3]
                        if shift < radius or pending:
                            draw_x, draw_y = anchor[:2]
                    self.foot_anchors[idx] = draw_x, draw_y, now, pending
            px = int(round(norm_x * w))
            py = int(round(norm_y * h))

            entry = {
                'id': idx,
                'x': px,
                'y': py,
                'norm_x': norm_x,
                'norm_y': norm_y,
                'raw_y_px': float(lm.y) * h,
                'z': norm_z,
                'vis': vis
            }
            if world_lms is not None and idx < len(world_lms):
                wlm = world_lms[idx]
                entry['world'] = (float(wlm.x), float(wlm.y), float(wlm.z))
                entry['world_vis'] = float(getattr(wlm, 'visibility', vis))
            if 27 <= idx <= 32:
                entry.update(draw_x=draw_x, draw_y=draw_y)
            landmarks[idx] = entry

        return landmarks

    def draw_skeleton(self, img, landmarks, is_correct=True):
        """
        Vẽ khung xương cơ thể với màu sắc trực quan:
        - Xanh lá cây (Green) khi động tác đúng form.
        - Đỏ cam (Red/Orange) khi động tác phát hiện lỗi sai.
        """
        color = (34, 197, 94) if is_correct else (0, 0, 239)  # BGR
        joint_color = (255, 255, 255)

        connections = [
            (11, 12), (11, 13), (13, 15),  # Cánh tay trái
            (12, 14), (14, 16),            # Cánh tay phải
            (11, 23), (12, 24), (23, 24),  # Thân người
            (23, 25), (25, 27),            # Chân trái
            (24, 26), (26, 28)             # Chân phải
        ]

        if not landmarks:
            return img
        def pixel(point):
            if "draw_x" in point:
                return round(point["draw_x"]*img.shape[1]), round(point["draw_y"]*img.shape[0])
            return point["x"], point["y"]

        for start_id, end_id in connections:
            if start_id in landmarks and end_id in landmarks:
                p1 = pixel(landmarks[start_id])
                p2 = pixel(landmarks[end_id])
                if landmarks[start_id]['vis'] > 0.35 and landmarks[end_id]['vis'] > 0.35:
                    cv2.line(img, p1, p2, color, 3, cv2.LINE_AA)

        for idx in [11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28]:
            if idx in landmarks and landmarks[idx]['vis'] > 0.35:
                pt = pixel(landmarks[idx])
                cv2.circle(img, pt, 6, joint_color, -1, cv2.LINE_AA)
                cv2.circle(img, pt, 8, color, 2, cv2.LINE_AA)

        return img

    def close(self):
        if self.pose is not None:
            try:
                self.pose.close()
            except Exception:
                pass
            self.pose = None
