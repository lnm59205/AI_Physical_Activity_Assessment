import sys
import os

if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from core_ai.geometry import calculate_angle_2d, calculate_vertical_angle, calculate_distance_2d, extract_landmark_coords
from core_ai.one_euro_filter import OneEuroFilter
from core_ai.engine import BiomechanicsEngine
from exercises.squat import SquatEvaluator
from exercises.pushup import PushupEvaluator


def test_geometry():
    print("1. Kiểm tra Module Hình học Đẳng hướng & Tính góc (core_ai/geometry.py)...")
    A = (0, 1)
    B = (0, 0)
    C = (1, 0)
    ang = calculate_angle_2d(A, B, C)
    assert abs(ang - 90.0) < 1e-4, f"Lỗi tính góc vuông: {ang}"

    D = (0, -1)
    ang_straight = calculate_angle_2d(A, B, D)
    assert abs(ang_straight - 180.0) < 1e-4, f"Lỗi tính góc thẳng: {ang_straight}"

    dist = calculate_distance_2d((0, 0), (3, 4))
    assert abs(dist - 5.0) < 1e-4, f"Lỗi tính khoảng cách: {dist}"

    # Kiểm tra chuẩn hóa sub-pixel cho cả dict thường lẫn dict MediaPipe
    px, py, nx, ny, vis = extract_landmark_coords({'norm_x': 0.5, 'norm_y': 0.25, 'vis': 0.92}, (720, 1280, 3))
    assert abs(px - 640.0) < 1e-4 and abs(py - 180.0) < 1e-4 and abs(nx - 0.5) < 1e-4
    print("   [OK] Tính toán góc vector 2D & tọa độ đẳng hướng chính xác 100%!")


def test_one_euro_filter():
    print("2. Kiểm tra Bộ lọc 1€ Filter & Khử trễ khi khuất khớp (core_ai/one_euro_filter.py)...")
    flt = OneEuroFilter(t0=0.0, x0=100.0)
    v1 = flt.filter(100.0, t=0.0)
    v2 = flt.filter(102.5, t=0.033)
    assert 100.0 <= v2 <= 102.5, f"Bộ lọc không làm mượt tín hiệu: {v2}"

    # Giả lập khớp bị khuất > 0.35s rồi xuất hiện ở vị trí mới -> phải nhảy thẳng không kéo bóng ma
    v_reenter = flt.filter(300.0, t=1.0)
    assert abs(v_reenter - 300.0) < 1e-4, f"Occlusion reset thất bại: {v_reenter}"
    print("   [OK] One-Euro Filter & Occlusion Reset hoạt động hoàn hảo!")


def test_squat_fsm_and_anticheat():
    print("3. Kiểm tra Máy trạng thái FSM Squat & Chống gian lận ngồi ghế (exercises/squat.py)...")
    evaluator = SquatEvaluator()
    img_shape = (720, 1280, 3)

    def make_lm(hip_y, knee_y, ankle_y, hip_x=600, knee_x=600, ankle_x=600):
        return {
            11: {'x': hip_x, 'y': 200, 'vis': 0.95},
            12: {'x': hip_x, 'y': 200, 'vis': 0.95},
            23: {'x': hip_x, 'y': hip_y, 'vis': 0.95},
            24: {'x': hip_x, 'y': hip_y, 'vis': 0.95},
            25: {'x': knee_x, 'y': knee_y, 'vis': 0.95},
            26: {'x': knee_x, 'y': knee_y, 'vis': 0.95},
            27: {'x': ankle_x, 'y': ankle_y, 'vis': 0.95},
            28: {'x': ankle_x, 'y': ankle_y, 'vis': 0.95},
        }

    # Anti-cheat: Ngồi sẵn trên ghế trước khi đứng thẳng -> không được đếm rep
    lm_sitting = make_lm(hip_y=520, knee_y=530, ankle_y=700, knee_x=720)
    evaluator.evaluate(lm_sitting, img_shape, current_time=0.1)
    assert not evaluator.has_standing_baseline, "Ngồi ghế không được phép khóa baseline đứng!"

    # 1. Đứng thẳng chuẩn bị
    lm_ready = make_lm(hip_y=400, knee_y=550, ankle_y=700)
    evaluator.evaluate(lm_ready, img_shape, current_time=1.0)
    assert evaluator.state == "READY" and evaluator.has_standing_baseline, f"State: {evaluator.state}"

    # 2. Hạ xuống
    lm_down = make_lm(hip_y=450, knee_y=550, ankle_y=700, knee_x=650)
    evaluator.evaluate(lm_down, img_shape, current_time=1.4)
    assert evaluator.state == "DOWN", f"State: {evaluator.state}"

    # 3. Chạm đáy chuẩn NSCA (<= 95°)
    lm_bottom = make_lm(hip_y=550, knee_y=550, ankle_y=700, knee_x=720)
    evaluator.evaluate(lm_bottom, img_shape, current_time=1.8)
    assert evaluator.state == "BOTTOM", f"State: {evaluator.state}"

    # 4. Đẩy lên & khóa khớp đứng thẳng
    evaluator.evaluate(lm_down, img_shape, current_time=2.1)
    evaluator.evaluate(lm_ready, img_shape, current_time=2.4)
    assert evaluator.reps_count == 1 and evaluator.invalid_reps == 0, f"Reps: {evaluator.reps_count}"
    print(f"   [OK] Đếm Reps Squat chuẩn NSCA thành công: {evaluator.reps_count} rep, điểm Form: {evaluator.form_score}%!")


def test_pushup_fsm_and_handwave_anticheat():
    print("4. Kiểm tra FSM Push-up & Chống gian lận ngồi vẫy tay (exercises/pushup.py)...")
    evaluator = PushupEvaluator()
    img_shape = (720, 1280, 3)

    # Giả lập ngồi trước bàn làm việc đưa tay lên lắc qua trái/phải
    lm_chair_wave = {
        0: {'x': 640, 'y': 180, 'vis': 0.95},
        11: {'x': 540, 'y': 300, 'vis': 0.95},
        12: {'x': 740, 'y': 300, 'vis': 0.95},
        13: {'x': 460, 'y': 380, 'vis': 0.95},
        14: {'x': 820, 'y': 380, 'vis': 0.95},
        15: {'x': 440, 'y': 260, 'vis': 0.95},  # Giơ tay cao ngang vai/đầu
        16: {'x': 840, 'y': 260, 'vis': 0.95},
        23: {'x': 560, 'y': 620, 'vis': 0.90},
        24: {'x': 720, 'y': 620, 'vis': 0.90},
        27: {'x': 560, 'y': 710, 'vis': 0.20},
        28: {'x': 720, 'y': 710, 'vis': 0.20},
    }
    evaluator.evaluate(lm_chair_wave, img_shape, current_time=1.0)
    assert not evaluator.has_plank_baseline and evaluator.reps_count == 0, "Phải chặn triệt để hành vi ngồi ghế giơ tay!"

    # Giả lập tư thế Plank ngang chuẩn ACSM -> Hạ ngực -> Đẩy lên
    def make_plank(sh_y, el_x, el_y):
        return {
            0: {'x': 300, 'y': sh_y - 20, 'vis': 0.95},
            11: {'x': 400, 'y': sh_y, 'vis': 0.95},
            12: {'x': 400, 'y': sh_y, 'vis': 0.95},
            13: {'x': el_x, 'y': el_y, 'vis': 0.95},
            14: {'x': el_x, 'y': el_y, 'vis': 0.95},
            15: {'x': 400, 'y': 620, 'vis': 0.95},
            16: {'x': 400, 'y': 620, 'vis': 0.95},
            23: {'x': 720, 'y': sh_y + 35, 'vis': 0.95},
            24: {'x': 720, 'y': sh_y + 35, 'vis': 0.95},
            27: {'x': 1040, 'y': 610, 'vis': 0.95},
            28: {'x': 1040, 'y': 610, 'vis': 0.95},
        }

    evaluator.evaluate(make_plank(sh_y=420, el_x=405, el_y=520), img_shape, current_time=2.0)  # Lockout ~174°
    assert evaluator.has_plank_baseline and evaluator.state == "READY"
    evaluator.evaluate(make_plank(sh_y=480, el_x=455, el_y=545), img_shape, current_time=2.5)  # Descending ~115°
    evaluator.evaluate(make_plank(sh_y=545, el_x=495, el_y=550), img_shape, current_time=2.9)  # Bottom ~75°
    evaluator.evaluate(make_plank(sh_y=480, el_x=455, el_y=545), img_shape, current_time=3.2)  # Ascending
    evaluator.evaluate(make_plank(sh_y=420, el_x=405, el_y=520), img_shape, current_time=3.6)  # Lockout
    assert evaluator.reps_count == 1 and evaluator.invalid_reps == 0, f"Push-up reps={evaluator.reps_count}"
    print(f"   [OK] Push-up FSM & Chống vẫy tay chuẩn xác: {evaluator.reps_count} rep hợp lệ, 0 gian lận!")


def test_standalone_biomechanics_engine():
    print("5. Kiểm tra Bộ khung Độc lập UI (core_ai/engine.py - BiomechanicsEngine v2.0)...")
    engine = BiomechanicsEngine(exercise_type="squat", enable_pose_detector=False)
    pkt = engine.evaluate_landmarks(None, img_shape=(720, 1280, 3), timestamp=1.0)
    assert pkt["schema_version"] == "2.0" and pkt["has_person"] is False
    engine.set_exercise("pushup")
    assert engine.current_exercise == "pushup"
    print("   [OK] BiomechanicsEngine v2.0 xuất chuẩn TelemetryFrame hoàn toàn độc lập UI!")


if __name__ == "__main__":
    print("=== BẮT ĐẦU KIỂM TRA TOÀN DIỆN CORE AI & BỘ KHUNG ĐỘC LẬP UI ===\n")
    test_geometry()
    test_one_euro_filter()
    test_squat_fsm_and_anticheat()
    test_pushup_fsm_and_handwave_anticheat()
    test_standalone_biomechanics_engine()
    print("\n=== TẤT CẢ MODULE CORE AI & ANTI-CHEAT ĐẠT CHUẨN 100%! ===")
