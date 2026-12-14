import numpy as np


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

    if norm_ba == 0.0 or norm_bc == 0.0:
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

    if norm_ba == 0.0 or norm_bc == 0.0:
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
    if dy == 0.0:
        return 90.0
    angle_rad = np.arctan(dx / dy)
    return float(np.degrees(angle_rad))


def extract_landmark_coords(lm, img_shape):
    """
    Chuẩn hóa tọa độ điểm mốc khớp xương về:
    - (px, py): Tọa độ thực đẳng hướng sub-pixel theo kích thước khung hình (dùng tính góc vector 2D chính xác, không méo tỷ lệ khung hình).
    - (nx, ny): Tọa độ chuẩn hóa [0.0 .. 1.0] (dùng kiểm tra vùng biên camera & neo vị trí).
    - vis: Độ tin cậy hiển thị [0.0 .. 1.0].
    Tương thích ngược 100% với cả output của PoseDetector lẫn dict giả lập trong Unit Test.
    """
    h = float(img_shape[0]) if img_shape is not None and len(img_shape) >= 2 and img_shape[0] > 0 else 720.0
    w = float(img_shape[1]) if img_shape is not None and len(img_shape) >= 2 and img_shape[1] > 0 else 1280.0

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
):
    """
    Hợp nhất góc khớp song phương dựa trên độ tin cậy (visibility):
    - Khi đứng nghiêng / chéo 45 độ (|l_vis - r_vis| > 0.15): ưu tiên bên rõ hơn, tránh chi xa bị nhiễu kéo tụt góc.
    - Khi cả 2 bên rõ ngang nhau: loại bỏ góc lỗi vật lý (< min_valid_angle) nếu bên kia hợp lệ,
      ngược lại tính trung bình có trọng số theo visibility.
    Trả về: (fused_angle, symmetry_score)
    """
    if l_vis >= vis_thresh and r_vis >= vis_thresh:
        if abs(l_vis - r_vis) > 0.15:
            return (l_angle if l_vis >= r_vis else r_angle), single_side_symmetry
        l_valid = l_angle >= min_valid_angle
        r_valid = r_angle >= min_valid_angle
        if not l_valid and r_valid:
            return r_angle, single_side_symmetry
        if not r_valid and l_valid:
            return l_angle, single_side_symmetry
        total_vis = l_vis + r_vis
        fused = (l_angle * l_vis + r_angle * r_vis) / total_vis if total_vis > 0.0 else (l_angle + r_angle) / 2.0
        symmetry = max(0.0, min(100.0, 100.0 - abs(l_angle - r_angle) * 1.8))
        return fused, symmetry
    if l_vis >= r_vis:
        return l_angle, single_side_symmetry
    return r_angle, single_side_symmetry
