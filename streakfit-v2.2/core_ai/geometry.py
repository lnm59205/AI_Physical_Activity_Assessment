import json
import math
import os
import numpy as np

_CONFIG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "biomechanics_config.json")


def load_biomechanics_config():
    with open(_CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


BIOMECHANICS_CONFIG = load_biomechanics_config()


def calculate_angle_2d(a, b, c):
    """
    Tính góc tại đỉnh B tạo bởi 3 điểm A, B, C trong không gian đẳng hướng 2D.
    a, b, c: tuple / list / array có dạng (x, y)
    Trả về: góc tính bằng độ (đơn vị: degrees, phạm vi: 0.0 -> 180.0)
    """
    a = np.array(a, dtype=np.float64)
    b = np.array(b, dtype=np.float64)
    c = np.array(c, dtype=np.float64)

    ba = a - b
    bc = c - b

    norm_ba = np.linalg.norm(ba)
    norm_bc = np.linalg.norm(bc)

    if norm_ba < 1e-6 or norm_bc < 1e-6:
        return 0.0

    cosine_angle = np.dot(ba, bc) / (norm_ba * norm_bc)
    cosine_angle = np.clip(cosine_angle, -1.0, 1.0)

    angle = np.arccos(cosine_angle)
    return float(np.degrees(angle))


def calculate_angle_3d(a, b, c):
    """
    Tính góc tại đỉnh B tạo bởi 3 điểm A, B, C trong không gian 3D (x, y, z).
    """
    a = np.array(a, dtype=np.float64)
    b = np.array(b, dtype=np.float64)
    c = np.array(c, dtype=np.float64)

    ba = a - b
    bc = c - b

    norm_ba = np.linalg.norm(ba)
    norm_bc = np.linalg.norm(bc)

    if norm_ba < 1e-6 or norm_bc < 1e-6:
        return 0.0

    cosine_angle = np.dot(ba, bc) / (norm_ba * norm_bc)
    cosine_angle = np.clip(cosine_angle, -1.0, 1.0)

    angle = np.arccos(cosine_angle)
    return float(np.degrees(angle))


def calculate_distance_2d(p1, p2):
    """Tính khoảng cách Euclid giữa 2 điểm p1, p2."""
    p1 = np.array(p1, dtype=np.float64)
    p2 = np.array(p2, dtype=np.float64)
    return float(np.linalg.norm(p1 - p2))


def calculate_vertical_angle(p1, p2):
    """
    Tính góc nghiêng của đoạn thẳng p1->p2 so với phương thẳng đứng (Trục Y).
    Góc = 0 độ khi p1 và p2 thẳng đứng hoàn toàn; 90 độ khi nằm ngang.
    """
    dx = abs(float(p2[0]) - float(p1[0]))
    dy = abs(float(p2[1]) - float(p1[1]))
    if dy < 1e-6:
        return 90.0
    angle_rad = np.arctan(dx / dy)
    return float(np.degrees(angle_rad))


def extract_landmark_coords(lm, img_shape):
    """
    Chuẩn hóa tọa độ điểm mốc khớp xương về:
    - (px, py): Tọa độ thực đẳng hướng sub-pixel theo kích thước khung hình (triệt tiêu méo 16:9 / 9:16).
    - (nx, ny): Tọa độ chuẩn hóa [0.0 .. 1.0] (dùng kiểm tra vùng biên camera & neo vị trí).
    - vis: Độ tin cậy hiển thị [0.0 .. 1.0].
    Tương thích ngược 100% với cả output của PoseDetector lẫn dict giả lập trong Unit Test.
    """
    h = float(img_shape[0]) if img_shape is not None and len(img_shape) >= 2 and img_shape[0] > 0 else 720.0
    w = float(img_shape[1]) if img_shape is not None and len(img_shape) >= 2 and img_shape[1] > 0 else 1280.0

    if lm is None:
        return None
    if 'norm_x' in lm and 'norm_y' in lm:
        nx = float(lm['norm_x'])
        ny = float(lm['norm_y'])
        px = nx * w
        py = ny * h
    else:
        px = float(lm.get('x', 0.0))
        py = float(lm.get('y', 0.0))
        nx = px / w
        ny = py / h

    vis = float(lm.get('vis', 1.0))
    return px, py, nx, ny, vis


def fuse_bilateral_angle(
    l_angle,
    r_angle,
    l_vis,
    r_vis,
    vis_thresh=0.50,
    min_valid_angle=12.0,
    single_side_symmetry=96.0,
    prev_angle=None,
    mode="guarded",
):
    """
    Hợp nhất góc khớp song phương liên tục (Smooth Softmax Visibility Fusion + Continuity Glitch Guard):
    - Dùng hàm trọng số Softmax mượt theo chênh lệch visibility (triệt tiêu nhảy bậc gián đoạn ở biên 0.15).
    - Khi một bên rõ nét hơn hẳn (vd góc chéo 45°: l_vis=0.92, r_vis=0.55), trọng số dồn ~99% về bên rõ.
    - Khi cả 2 bên cùng rõ nhưng 1 bên bị xung hoán đổi Trái/Phải đột ngột của MediaPipe, hạ trọng số bên xung nhiễu.
    Trả về: (fused_angle, symmetry_score)
    """
    cfg = BIOMECHANICS_CONFIG["fusion"]
    k_temp = float(cfg["softmax_temp"])

    l_ok = (l_vis >= vis_thresh) and (l_angle >= min_valid_angle)
    r_ok = (r_vis >= vis_thresh) and (r_angle >= min_valid_angle)

    if l_ok and r_ok:
        if mode == "legacy":
            if abs(l_vis - r_vis) > 0.15:
                return (l_angle if l_vis >= r_vis else r_angle), single_side_symmetry
            fused = (l_angle * l_vis + r_angle * r_vis) / (l_vis + r_vis)
            return fused, max(0.0, 100.0 - abs(l_angle - r_angle) * 1.8)
        dv = max(-2.0, min(2.0, float(l_vis) - float(r_vis)))
        w_l = 1.0 / (1.0 + math.exp(-k_temp * dv))
        w_r = 1.0 - w_l

        if mode == "guarded" and prev_angle is not None and abs(l_angle - r_angle) > cfg["glitch_diff_deg"]:
            dl = abs(l_angle - prev_angle)
            dr = abs(r_angle - prev_angle)
            if dl > cfg["glitch_jump_deg"] and dr < cfg["glitch_stable_deg"]:
                w_l *= cfg["glitch_penalty"]
            elif dr > cfg["glitch_jump_deg"] and dl < cfg["glitch_stable_deg"]:
                w_r *= cfg["glitch_penalty"]
            w_sum = w_l + w_r
            if w_sum > 0.0:
                w_l /= w_sum
                w_r /= w_sum

        fused = w_l * float(l_angle) + w_r * float(r_angle)
        if abs(l_vis - r_vis) > 0.15:
            symmetry = float(single_side_symmetry)
        else:
            symmetry = max(0.0, min(100.0, 100.0 - abs(float(l_angle) - float(r_angle)) * 1.8))
        return float(fused), float(symmetry)

    if l_ok and not r_ok:
        return float(l_angle), float(single_side_symmetry)
    if r_ok and not l_ok:
        return float(r_angle), float(single_side_symmetry)

    if l_vis >= r_vis:
        return float(l_angle), float(single_side_symmetry)
    return float(r_angle), float(single_side_symmetry)


def apply_slew_rate_guard(raw_angle, prev_angle, dt_sec):
    """
    Bộ chặn vận tốc góc phi vật lý (Biomechanical Angular Slew-Rate Guard):
    - Chỉ kích hoạt ở luồng video liên tục (0 < dt <= 0.12s).
    - Khớp gối/khuỷu người thật không thể bật > 450°/giây trong 1-2 khung hình;
      chặn xung nhiễu hoán đổi khớp 1-2 frame của MediaPipe mà không làm trễ rep thật.
    """
    if prev_angle is None or dt_sec is None:
        return float(raw_angle)
    cfg = BIOMECHANICS_CONFIG["fusion"]
    if 0.0 < dt_sec <= cfg["slew_max_dt_sec"]:
        max_delta = cfg["max_slew_deg_per_sec"] * dt_sec
        delta = float(raw_angle) - float(prev_angle)
        if abs(delta) > max_delta:
            return float(prev_angle) + math.copysign(max_delta, delta)
    return float(raw_angle)
