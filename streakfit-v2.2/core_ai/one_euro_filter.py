import math
from core_ai.geometry import BIOMECHANICS_CONFIG


class LowPassFilter:
    def __init__(self, alpha=0.5):
        self.alpha = float(alpha)
        self.hat_x_prev = None

    def reset(self):
        self.hat_x_prev = None

    def filter(self, x, alpha=None):
        if alpha is not None:
            self.alpha = float(alpha)
        x_val = float(x)
        if self.hat_x_prev is None:
            self.hat_x_prev = x_val
            return x_val
        hat_x = self.alpha * x_val + (1.0 - self.alpha) * self.hat_x_prev
        self.hat_x_prev = hat_x
        return hat_x


class OneEuroFilter:
    """
    Bộ lọc thích nghi vận tốc 1€ Filter (Casiez et al., CHI 2012):
    - Hiệu chuẩn theo thang tọa độ chuẩn hóa [0, 1] (min_cutoff=1.35 Hz, beta=6.0, d_cutoff=1.0 Hz):
      khử >80% nhiễu rung giật khi giữ tĩnh nhưng mở rộng băng thông kịp thời khi hạ/đẩy nhanh,
      tránh hiện tượng làm phẳng đỉnh góc khớp (over-damping).
    - Tự động reset trạng thái nếu điểm khớp bị khuất (staleness > max_gap_sec) tránh kéo bóng ma.
    """
    def __init__(
        self,
        t0=0.0,
        x0=0.0,
        min_cutoff=None,
        beta=None,
        d_cutoff=None,
        max_gap_sec=None,
    ):
        cfg = BIOMECHANICS_CONFIG["filter"]
        self.min_cutoff = float(cfg["min_cutoff"] if min_cutoff is None else min_cutoff)
        self.beta = float(cfg["beta"] if beta is None else beta)
        self.d_cutoff = float(cfg["d_cutoff"] if d_cutoff is None else d_cutoff)
        self.max_gap_sec = float(cfg["max_gap_sec"] if max_gap_sec is None else max_gap_sec)
        self.x_filter = LowPassFilter()
        self.dx_filter = LowPassFilter()
        self.t_prev = float(t0)
        self.hat_x_prev = float(x0)
        self.is_first = True

    def _alpha(self, cutoff, te):
        r = 2.0 * math.pi * cutoff * te
        return r / (r + 1.0)

    def filter(self, x, t):
        x_val = float(x)
        t_val = float(t)

        if self.is_first:
            self.is_first = False
            self.t_prev = t_val
            self.hat_x_prev = x_val
            self.x_filter.hat_x_prev = x_val
            self.dx_filter.hat_x_prev = 0.0
            return x_val

        te = t_val - self.t_prev

        # Nếu điểm khớp vừa tái xuất hiện sau khoảng khuất > max_gap_sec, khóa trực tiếp vị trí mới
        if te > self.max_gap_sec or te < -1e-6:
            self.reset()
            self.is_first = False
            self.t_prev = t_val
            self.hat_x_prev = x_val
            self.x_filter.hat_x_prev = x_val
            self.dx_filter.hat_x_prev = 0.0
            return x_val

        if te <= 0.0005:
            te = 0.008

        # Ước lượng vận tốc đạo hàm bậc 1
        dx = (x_val - self.hat_x_prev) / te
        edx = self.dx_filter.filter(dx, self._alpha(self.d_cutoff, te))

        # Tần số cắt thích nghi tuyến tính theo tốc độ dịch chuyển chuẩn hóa
        cutoff = self.min_cutoff + self.beta * abs(edx)

        # Lọc giá trị tín hiệu
        hat_x = self.x_filter.filter(x_val, self._alpha(cutoff, te))
        self.t_prev = t_val
        self.hat_x_prev = hat_x
        return hat_x

    def reset(self):
        self.is_first = True
        self.x_filter.reset()
        self.dx_filter.reset()


class FixedEMAFilter:
    """
    Bộ lọc trung bình trượt mũ cố định (Static Exponential Moving Average)
    dùng làm đường cơ sở đối chứng (Ablation Study) với 1€ Filter.
    """
    def __init__(self, alpha=None, max_gap_sec=None):
        cfg = BIOMECHANICS_CONFIG["filter"]
        self.alpha = float(cfg.get("ema_alpha", 0.35) if alpha is None else alpha)
        self.max_gap_sec = float(cfg["max_gap_sec"] if max_gap_sec is None else max_gap_sec)
        self.low_pass = LowPassFilter(alpha=self.alpha)
        self.t_prev = None

    def filter(self, x, t):
        x_val = float(x)
        t_val = float(t)
        if self.t_prev is None or (t_val - self.t_prev) > self.max_gap_sec or (t_val - self.t_prev) < -1e-6:
            self.low_pass.reset()
        self.t_prev = t_val
        return self.low_pass.filter(x_val, alpha=self.alpha)

    def reset(self):
        self.t_prev = None
        self.low_pass.reset()
