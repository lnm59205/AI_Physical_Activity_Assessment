import math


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
    - Khử nhiễu rung giật (jitter) tọa độ khớp xương khi giữ tĩnh / chuyển động chậm.
    - Mở rộng băng thông tức thì khi chuyển động nhanh để triệt tiêu độ trễ pha (phase lag).
    - Tự động reset trạng thái nếu điểm khớp bị khuất (staleness > max_gap_sec) tránh kéo bóng ma.
    """
    def __init__(self, t0=0.0, x0=0.0, min_cutoff=1.35, beta=0.04, d_cutoff=1.0, max_gap_sec=0.35):
        self.min_cutoff = float(min_cutoff)
        self.beta = float(beta)
        self.d_cutoff = float(d_cutoff)
        self.max_gap_sec = float(max_gap_sec)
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

        if te <= 0.0:
            te = 0.001

        # Ước lượng vận tốc đạo hàm bậc 1
        dx = (x_val - self.hat_x_prev) / te
        edx = self.dx_filter.filter(dx, self._alpha(self.d_cutoff, te))

        # Tần số cắt thích nghi tuyến tính theo tốc độ góc / dài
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
