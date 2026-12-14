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

    # 3. Hông ngang gối chưa xác nhận độ sâu. Cần hai mẫu dưới gối.
    evaluator.evaluate(make_lm(550, 550, 700, knee_x=720), img_shape, current_time=1.6)
    assert evaluator.state == "DOWN"
    lm_bottom = make_lm(hip_y=565, knee_y=550, ankle_y=700, knee_x=720)
    evaluator.evaluate(lm_bottom, img_shape, current_time=1.7)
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
    assert not evaluator.has_plank_baseline
    for t in (2.05, 2.1):
        evaluator.evaluate(make_plank(420,405,520), img_shape, current_time=t)
    assert evaluator.has_plank_baseline and evaluator.state == "READY"
    phases = [(2.50, 480, 455, 545), (2.90, 545, 495, 550),
              (3.20, 480, 455, 545), (3.60, 420, 405, 520)]
    for left, right in zip(phases, phases[1:]):
        for step in range(8):
            weight = step / 8
            ts, sh_y, el_x, el_y = (a + (b - a) * weight for a, b in zip(left, right))
            evaluator.evaluate(make_plank(sh_y, el_x, el_y), img_shape, current_time=ts)
    ts, sh_y, el_x, el_y = phases[-1]
    evaluator.evaluate(make_plank(sh_y, el_x, el_y), img_shape, current_time=ts)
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


def test_squat_diagonal_bilateral_fusion():
    print("6. Kiểm tra Bilateral Fusion góc nghiêng 45° cho Squat...")
    evaluator = SquatEvaluator()
    img_shape = (720, 1280, 3)
    # Chân trái rõ (vis=0.92, góc ~130°), chân phải bị che một phần & nhiễu (vis=0.55, góc ~60°)
    lm = {
        11: {'x': 600, 'y': 150, 'vis': 0.95},
        12: {'x': 650, 'y': 150, 'vis': 0.95},
        23: {'x': 600, 'y': 340, 'vis': 0.92},
        25: {'x': 650, 'y': 470, 'vis': 0.92},
        27: {'x': 600, 'y': 620, 'vis': 0.92},
        24: {'x': 650, 'y': 340, 'vis': 0.55},
        26: {'x': 770, 'y': 410, 'vis': 0.55},
        28: {'x': 650, 'y': 470, 'vis': 0.55},
    }
    evaluator.evaluate(lm, img_shape, current_time=1.0)
    assert evaluator.current_knee_angle > 120.0, f"Bị chân nhiễu kéo tụt góc: {evaluator.current_knee_angle}"
    print(f"   [OK] Squat Bilateral Fusion ưu tiên chân rõ nét: {evaluator.current_knee_angle:.1f}°!")


def test_squat_simultaneous_torso_and_valgus():
    print("7. Kiểm tra thống kê đồng thời lỗi gập lưng + chụm gối trong Squat...")
    evaluator = SquatEvaluator()
    img_shape = (720, 1280, 3)
    # Standing baseline (frontal stance: sh_span > 0.5*torso_len, ankle_span > 0.35*torso_len)
    stand = {
        11: {'x': 550, 'y': 160, 'vis': 0.95}, 12: {'x': 730, 'y': 160, 'vis': 0.95},
        23: {'x': 570, 'y': 340, 'vis': 0.95}, 24: {'x': 710, 'y': 340, 'vis': 0.95},
        25: {'x': 570, 'y': 500, 'vis': 0.95}, 26: {'x': 710, 'y': 500, 'vis': 0.95},
        27: {'x': 570, 'y': 650, 'vis': 0.95}, 28: {'x': 710, 'y': 650, 'vis': 0.95},
    }
    evaluator.evaluate(stand, img_shape, current_time=1.0)
    assert evaluator.has_standing_baseline
    # Descending with BOTH excessive torso lean (>52°) AND knee valgus (knee_span < 0.72 * ankle_span, knee_angle < 120°)
    bad_down = {
        11: {'x': 800, 'y': 280, 'vis': 0.95}, 12: {'x': 980, 'y': 280, 'vis': 0.95},
        23: {'x': 560, 'y': 450, 'vis': 0.95}, 24: {'x': 720, 'y': 450, 'vis': 0.95},
        25: {'x': 630, 'y': 520, 'vis': 0.95}, 26: {'x': 650, 'y': 520, 'vis': 0.95},
        27: {'x': 560, 'y': 640, 'vis': 0.95}, 28: {'x': 720, 'y': 640, 'vis': 0.95},
    }
    evaluator.evaluate(bad_down, img_shape, current_time=1.5)
    evaluator.evaluate(bad_down, img_shape, current_time=1.6)
    assert evaluator.posture_error_frames >= 2 and evaluator.valgus_frames >= 2, (
        f"posture={evaluator.posture_error_frames}, valgus={evaluator.valgus_frames}"
    )
    print("   [OK] Đếm đủ cả lỗi lưng và lỗi chụm gối khi xảy ra đồng thời!")


def test_pushup_down_sagging_not_overridden():
    print("8. Kiểm tra Push-up không ghi đè is_form_correct khi võng lưng ở độ sâu chuẩn...")
    evaluator = PushupEvaluator()
    img_shape = (720, 1280, 3)
    stand = {
        0: {'x': 300, 'y': 400, 'vis': 0.95},
        11: {'x': 400, 'y': 420, 'vis': 0.95}, 12: {'x': 400, 'y': 420, 'vis': 0.95},
        13: {'x': 405, 'y': 520, 'vis': 0.95}, 14: {'x': 405, 'y': 520, 'vis': 0.95},
        15: {'x': 400, 'y': 620, 'vis': 0.95}, 16: {'x': 400, 'y': 620, 'vis': 0.95},
        23: {'x': 720, 'y': 455, 'vis': 0.95}, 24: {'x': 720, 'y': 455, 'vis': 0.95},
        27: {'x': 1040, 'y': 610, 'vis': 0.95}, 28: {'x': 1040, 'y': 610, 'vis': 0.95},
    }
    for t in (1.,1.05,1.1):
        evaluator.evaluate(stand, img_shape, current_time=t)
    desc = {
        0: {'x': 300, 'y': 460, 'vis': 0.95},
        11: {'x': 400, 'y': 480, 'vis': 0.95}, 12: {'x': 400, 'y': 480, 'vis': 0.95},
        13: {'x': 455, 'y': 545, 'vis': 0.95}, 14: {'x': 455, 'y': 545, 'vis': 0.95},
        15: {'x': 400, 'y': 620, 'vis': 0.95}, 16: {'x': 400, 'y': 620, 'vis': 0.95},
        23: {'x': 720, 'y': 515, 'vis': 0.95}, 24: {'x': 720, 'y': 515, 'vis': 0.95},
        27: {'x': 1040, 'y': 610, 'vis': 0.95}, 28: {'x': 1040, 'y': 610, 'vis': 0.95},
    }
    evaluator.evaluate(desc, img_shape, current_time=1.3)
    # Elbow ~75 deg (good depth) BUT hip drops low (sagging body_angle < 145 deg)
    sag = {
        0: {'x': 300, 'y': 520, 'vis': 0.95},
        11: {'x': 400, 'y': 545, 'vis': 0.95}, 12: {'x': 400, 'y': 545, 'vis': 0.95},
        13: {'x': 495, 'y': 550, 'vis': 0.95}, 14: {'x': 495, 'y': 550, 'vis': 0.95},
        15: {'x': 400, 'y': 620, 'vis': 0.95}, 16: {'x': 400, 'y': 620, 'vis': 0.95},
        23: {'x': 720, 'y': 670, 'vis': 0.95}, 24: {'x': 720, 'y': 670, 'vis': 0.95},
        27: {'x': 1040, 'y': 540, 'vis': 0.95}, 28: {'x': 1040, 'y': 540, 'vis': 0.95},
    }
    evaluator.evaluate(sag, img_shape, current_time=1.6)
    assert evaluator.is_form_correct is False, "Võng lưng không được phép bị ghi đè is_form_correct=True!"
    print("   [OK] Push-up giữ nguyên cảnh báo võng lưng ngay cả khi đạt độ sâu!")


def test_fsm_timeout_and_lost_person_reset():
    print("9. Kiểm tra FSM Timeout (5s) và Lost-Person Timeout (1s) qua Engine...")
    engine = BiomechanicsEngine(exercise_type="squat", enable_pose_detector=False)
    img_shape = (720, 1280, 3)
    stand = {
        11: {'x': 600, 'y': 140, 'vis': 0.95}, 12: {'x': 680, 'y': 140, 'vis': 0.95},
        23: {'x': 600, 'y': 320, 'vis': 0.95}, 24: {'x': 680, 'y': 320, 'vis': 0.95},
        25: {'x': 600, 'y': 470, 'vis': 0.95}, 26: {'x': 680, 'y': 470, 'vis': 0.95},
        27: {'x': 600, 'y': 620, 'vis': 0.95}, 28: {'x': 680, 'y': 620, 'vis': 0.95},
    }
    down = {
        11: {'x': 640, 'y': 220, 'vis': 0.95}, 12: {'x': 720, 'y': 220, 'vis': 0.95},
        23: {'x': 580, 'y': 400, 'vis': 0.95}, 24: {'x': 660, 'y': 400, 'vis': 0.95},
        25: {'x': 660, 'y': 480, 'vis': 0.95}, 26: {'x': 740, 'y': 480, 'vis': 0.95},
        27: {'x': 600, 'y': 620, 'vis': 0.95}, 28: {'x': 680, 'y': 620, 'vis': 0.95},
    }
    engine.evaluate_landmarks(stand, img_shape, timestamp=1.0)
    engine.evaluate_landmarks(down, img_shape, timestamp=1.5)
    assert engine.active_evaluator.state == "DOWN"
    # Mất người 1.2s -> reset về READY
    pkt = engine.evaluate_landmarks(None, img_shape, timestamp=2.7)
    assert pkt["state"] == "READY" and pkt["reps_count"] == 0, f"Lost person did not reset: {pkt['state']}"

    # Kiểm tra timeout 5s khi kẹt ở DOWN
    engine.evaluate_landmarks(stand, img_shape, timestamp=3.0)
    engine.evaluate_landmarks(down, img_shape, timestamp=3.5)
    assert engine.active_evaluator.state == "DOWN"
    pkt2 = engine.evaluate_landmarks(down, img_shape, timestamp=8.6)
    assert pkt2["state"] == "READY" and pkt2["reps_count"] == 0, f"FSM timeout did not reset: {pkt2['state']}"
    print("   [OK] FSM Timeout (5s) & Lost-Person Timeout (1s) hoạt động chính xác!")


def test_pushup_diagonal_bilateral_fusion():
    print("10. Kiểm tra Bilateral Fusion góc nghiêng 45° cho Push-up...")
    evaluator = PushupEvaluator()
    img_shape = (720, 1280, 3)
    # Tay trái gần camera (vis=0.92, góc ~120°), tay phải xa bị nhiễu góc nhọn giả (vis=0.40, góc ~30°)
    lm = {
        0: {'x': 300, 'y': 400, 'vis': 0.95},
        11: {'x': 400, 'y': 460, 'vis': 0.92},
        13: {'x': 455, 'y': 545, 'vis': 0.92},
        15: {'x': 400, 'y': 620, 'vis': 0.92},
        12: {'x': 400, 'y': 460, 'vis': 0.40},
        14: {'x': 410, 'y': 580, 'vis': 0.40},
        16: {'x': 400, 'y': 480, 'vis': 0.40},
        23: {'x': 720, 'y': 495, 'vis': 0.92},
        24: {'x': 720, 'y': 495, 'vis': 0.40},
        27: {'x': 1040, 'y': 610, 'vis': 0.92},
        28: {'x': 1040, 'y': 610, 'vis': 0.40},
    }
    evaluator.evaluate(lm, img_shape, current_time=1.0)
    assert evaluator.current_elbow_angle > 100.0, f"Bị tay xa nhiễu kéo tụt góc: {evaluator.current_elbow_angle}"
    print(f"   [OK] Push-up Bilateral Fusion ưu tiên tay rõ nét: {evaluator.current_elbow_angle:.1f}°!")


def test_squat_prone_floor_anticheat():
    print("11. Kiểm tra Squat Anti-Cheat khi chuyển từ đứng sang nằm sấp Plank (phát hiện từ QEVD-0019)...")
    evaluator = SquatEvaluator()
    img_shape = (720, 1280, 3)
    stand = {
        11: {'x': 600, 'y': 140, 'vis': 0.95}, 12: {'x': 680, 'y': 140, 'vis': 0.95},
        23: {'x': 600, 'y': 330, 'vis': 0.95}, 24: {'x': 680, 'y': 330, 'vis': 0.95},
        25: {'x': 600, 'y': 480, 'vis': 0.95}, 26: {'x': 680, 'y': 480, 'vis': 0.95},
        27: {'x': 600, 'y': 630, 'vis': 0.95}, 28: {'x': 680, 'y': 630, 'vis': 0.95},
    }
    prone = {
        11: {'x': 350, 'y': 520, 'vis': 0.95}, 12: {'x': 360, 'y': 520, 'vis': 0.95},
        23: {'x': 650, 'y': 535, 'vis': 0.95}, 24: {'x': 660, 'y': 535, 'vis': 0.95},
        25: {'x': 850, 'y': 560, 'vis': 0.95}, 26: {'x': 860, 'y': 560, 'vis': 0.95},
        27: {'x': 1020, 'y': 580, 'vis': 0.95}, 28: {'x': 1030, 'y': 580, 'vis': 0.95},
    }
    evaluator.evaluate(stand, img_shape, current_time=1.0)
    assert evaluator.has_standing_baseline
    evaluator.evaluate(prone, img_shape, current_time=1.8)
    assert not evaluator.has_standing_baseline and evaluator.state == "READY"
    assert evaluator.reps_count == 0 and evaluator.invalid_reps == 0
    print("   [OK] Squat hủy chu kỳ và khóa lại baseline khi người tập nằm sấp Plank!")


if __name__ == "__main__":
    print("=== BẮT ĐẦU KIỂM TRA TOÀN DIỆN CORE AI & BỘ KHUNG ĐỘC LẬP UI ===\n")
    test_geometry()
    test_one_euro_filter()
    test_squat_fsm_and_anticheat()
    test_pushup_fsm_and_handwave_anticheat()
    test_standalone_biomechanics_engine()
    test_squat_diagonal_bilateral_fusion()
    test_squat_simultaneous_torso_and_valgus()
    test_pushup_down_sagging_not_overridden()
    test_fsm_timeout_and_lost_person_reset()
    test_pushup_diagonal_bilateral_fusion()
    test_squat_prone_floor_anticheat()
    print("\n=== TẤT CẢ MODULE CORE AI & ANTI-CHEAT ĐẠT CHUẨN 100%! ===")
