import time
import cv2
import mediapipe as mp
from core_ai.one_euro_filter import OneEuroFilter


class PoseDetector:
    """
    Module nhận diện và trích xuất 33 điểm khớp cơ thể bằng Google MediaPipe Pose,
    tích hợp bộ lọc thích nghi One-Euro Filter khử rung giật thời gian thực và
    cơ chế tự động ngắt nhiễu khi khớp bị che khuất (occlusion guard).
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

    def __init__(self, mode=False, complexity=1, smooth=True,
                 enable_segmentation=False, detection_con=0.60, track_con=0.65,
                 use_filter=True, min_cutoff=1.35, beta=0.04):
        self.mode = mode
        self.complexity = complexity
        self.smooth = smooth
        self.enable_segmentation = enable_segmentation
        self.detection_con = detection_con
        self.track_con = track_con
        self.use_filter = use_filter
        self.min_cutoff = min_cutoff
        self.beta = beta

        self.mp_pose = mp.solutions.pose
        self.pose = self.mp_pose.Pose(
            static_image_mode=self.mode,
            model_complexity=self.complexity,
            smooth_landmarks=self.smooth,
            enable_segmentation=self.enable_segmentation,
            min_detection_confidence=self.detection_con,
            min_tracking_confidence=self.track_con
        )
        self.mp_draw = mp.solutions.drawing_utils
        self.results = None

        # Khởi tạo bộ lọc 1€ cho 33 điểm mốc (x, y, z)
        self.filters = {}
        if self.use_filter:
            for i in range(33):
                self.filters[f"{i}_x"] = OneEuroFilter(min_cutoff=self.min_cutoff, beta=self.beta)
                self.filters[f"{i}_y"] = OneEuroFilter(min_cutoff=self.min_cutoff, beta=self.beta)
                self.filters[f"{i}_z"] = OneEuroFilter(min_cutoff=self.min_cutoff, beta=self.beta)

    def reset_filters(self):
        """Đặt lại toàn bộ trạng thái bộ lọc 1€ cho phiên tập mới."""
        for flt in self.filters.values():
            flt.reset()

    def process_frame(self, img_bgr):
        """Xử lý 1 khung hình BGR từ camera hoặc video."""
        img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
        self.results = self.pose.process(img_rgb)
        return self.results

    def get_landmarks(self, img_shape, timestamp=None):
        """
        Trích xuất danh sách 33 landmarks đã khử nhiễu.
        Trả về dict { id: { 'x': px, 'y': py, 'norm_x': x, 'norm_y': y, 'z': z, 'vis': vis } }
        """
        if not self.results or not self.results.pose_landmarks:
            self.reset_filters()
            return None

        h, w = img_shape[:2]
        now = timestamp if timestamp is not None else time.time()
        landmarks = {}
        strong_athletic = 0
        core_torso = 0
        athletic_ids = {11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28}
        core_ids = {11, 12, 23, 24}

        for idx, lm in enumerate(self.results.pose_landmarks.landmark):
            norm_x, norm_y, norm_z = float(lm.x), float(lm.y), float(lm.z)
            vis = float(lm.visibility)
            in_bounds = (-0.05 <= norm_x <= 1.05) and (-0.05 <= norm_y <= 1.05)
            if vis >= 0.45 and in_bounds:
                if idx in athletic_ids:
                    strong_athletic += 1
                if idx in core_ids:
                    core_torso += 1

            if self.use_filter:
                if vis < 0.15:
                    # Khớp khuất khỏi khung hình: reset bộ lọc để không kéo lệch khi khớp xuất hiện lại
                    self.filters[f"{idx}_x"].reset()
                    self.filters[f"{idx}_y"].reset()
                    self.filters[f"{idx}_z"].reset()
                else:
                    norm_x = self.filters[f"{idx}_x"].filter(norm_x, now)
                    norm_y = self.filters[f"{idx}_y"].filter(norm_y, now)
                    norm_z = self.filters[f"{idx}_z"].filter(norm_z, now)

            px = int(round(norm_x * w))
            py = int(round(norm_y * h))

            landmarks[idx] = {
                'id': idx,
                'x': px,
                'y': py,
                'norm_x': norm_x,
                'norm_y': norm_y,
                'z': norm_z,
                'vis': vis
            }

        if strong_athletic < 4 or core_torso < 2:
            self.reset_filters()
            return None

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

        for start_id, end_id in connections:
            if start_id in landmarks and end_id in landmarks:
                p1 = (landmarks[start_id]['x'], landmarks[start_id]['y'])
                p2 = (landmarks[end_id]['x'], landmarks[end_id]['y'])
                if (
                    landmarks[start_id]['vis'] >= 0.45
                    and landmarks[end_id]['vis'] >= 0.45
                    and -0.05 <= landmarks[start_id].get('norm_x', 0.5) <= 1.05
                    and -0.05 <= landmarks[start_id].get('norm_y', 0.5) <= 1.05
                    and -0.05 <= landmarks[end_id].get('norm_x', 0.5) <= 1.05
                    and -0.05 <= landmarks[end_id].get('norm_y', 0.5) <= 1.05
                ):
                    cv2.line(img, p1, p2, color, 3, cv2.LINE_AA)

        for idx in [11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28]:
            if (
                idx in landmarks
                and landmarks[idx]['vis'] >= 0.45
                and -0.05 <= landmarks[idx].get('norm_x', 0.5) <= 1.05
                and -0.05 <= landmarks[idx].get('norm_y', 0.5) <= 1.05
            ):
                pt = (landmarks[idx]['x'], landmarks[idx]['y'])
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
