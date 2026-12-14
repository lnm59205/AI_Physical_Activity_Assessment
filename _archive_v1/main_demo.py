import cv2
import time
import sys
import os

if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

# Đảm bảo đường dẫn import hoạt động chuẩn
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from core_ai.pose_detector import PoseDetector
from exercises.squat import SquatEvaluator
from exercises.pushup import PushupEvaluator

def draw_hud(img, exercise, fps):
    h, w = img.shape[:2]

    # 1. Header Bar trên cùng (Màu đen trong suốt)
    overlay = img.copy()
    cv2.rectangle(overlay, (0, 0), (w, 85), (20, 24, 33), -1)
    cv2.addWeighted(overlay, 0.75, img, 0.25, 0, img)

    # Tiêu đề bài tập (BGR)
    cv2.putText(img, f"BAI TAP: {exercise.name.upper()}", (20, 32),
                cv2.FONT_HERSHEY_DUPLEX, 0.8, (212, 182, 6), 2, cv2.LINE_AA)
    cv2.putText(img, f"Trang thai: {exercise.state}", (20, 65),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1, cv2.LINE_AA)

    # Bộ đếm Reps (Số lần)
    cv2.putText(img, "REPS", (w - 320, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (160, 160, 160), 1, cv2.LINE_AA)
    cv2.putText(img, f"{exercise.reps_count}", (w - 320, 68),
                cv2.FONT_HERSHEY_DUPLEX, 1.1, (129, 185, 16), 2, cv2.LINE_AA)

    # Lỗi (Failed)
    cv2.putText(img, "LOI", (w - 220, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (160, 160, 160), 1, cv2.LINE_AA)
    cv2.putText(img, f"{exercise.invalid_reps}", (w - 220, 68),
                cv2.FONT_HERSHEY_DUPLEX, 1.1, (94, 63, 244), 2, cv2.LINE_AA)

    # Điểm Form (Form Score)
    cv2.putText(img, "DIEM", (w - 120, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (160, 160, 160), 1, cv2.LINE_AA)
    score_color = (129, 185, 16) if exercise.form_score >= 80 else (11, 158, 245)
    cv2.putText(img, f"{int(exercise.form_score)}%", (w - 120, 68),
                cv2.FONT_HERSHEY_DUPLEX, 1.1, score_color, 2, cv2.LINE_AA)

    # 2. Banner Feedback phía dưới đáy màn hình
    overlay_bot = img.copy()
    cv2.rectangle(overlay_bot, (0, h - 60), (w, h), (42, 23, 15), -1)
    cv2.addWeighted(overlay_bot, 0.8, img, 0.2, 0, img)

    status_icon = "[OK]" if exercise.is_form_correct else "[CANH BAO]"
    msg_color = (129, 185, 16) if exercise.is_form_correct else (94, 63, 244)
    hud_msg = getattr(exercise, "hud_message", None) or exercise.feedback_message
    cv2.putText(img, f"{status_icon} {hud_msg}", (25, h - 22),
                cv2.FONT_HERSHEY_DUPLEX, 0.7, msg_color, 1, cv2.LINE_AA)

    # Hiển thị FPS và Hướng dẫn phím bấm
    cv2.putText(img, f"FPS: {int(fps)} | Phim: [1] Squat [2] Push-up [R] Reset [Q] Thoat", 
                (w - 530, h - 22), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (180, 180, 180), 1, cv2.LINE_AA)

def main():
    print("=" * 65)
    print(" HỆ THỐNG PHÂN TÍCH VÀ ĐÁNH GIÁ HOẠT ĐỘNG THỂ CHẤT BẰNG AI")
    print(" Đồ án tốt nghiệp: Lê Ngọc Minh - CNTT 17-02")
    print("=" * 65)
    print("Đang khởi động Camera và mô hình MediaPipe Pose...")

    cap = cv2.VideoCapture(0) # 0: Camera mặc định / USB Webcam
    if not cap.isOpened():
        print("LỖI: Không thể mở Camera. Vui lòng kiểm tra cổng cắm hoặc quyền truy cập.")
        return

    # Thiết lập độ phân giải chuẩn
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

    detector = PoseDetector(complexity=1, smooth=True, use_filter=True)
    squat_eval = SquatEvaluator()
    pushup_eval = PushupEvaluator()

    current_exercise = squat_eval
    prev_time = time.time()

    print("\n✓ Đã kết nối Camera thành công!")
    print("Phím tắt điều khiển:")
    print(" [1] Chuyển bài tập Squat")
    print(" [2] Chuyển bài tập Push-up (Hít đất)")
    print(" [R] Reset đếm số")
    print(" [Q] Thoát chương trình\n")

    while True:
        success, img = cap.read()
        if not success:
            print("Mất tín hiệu camera...")
            break

        # Lật ngang hình ảnh như soi gương cho người tập tự nhiên
        img = cv2.flip(img, 1)
        now = time.time()

        # 1. Nhận diện khung xương
        detector.process_frame(img)
        landmarks = detector.get_landmarks(img.shape, timestamp=now)

        # 2. Đánh giá bài tập bằng Máy Trạng Thái FSM
        is_correct = current_exercise.evaluate(landmarks, img.shape, current_time=now)

        # 3. Vẽ khung xương với màu trực quan (Xanh = Đúng, Đỏ = Lỗi)
        img = detector.draw_skeleton(img, landmarks, is_correct=is_correct)

        # 4. Tính toán FPS
        fps = 1.0 / (now - prev_time) if (now - prev_time) > 0 else 30.0
        prev_time = now

        # 5. Vẽ HUD thông tin
        draw_hud(img, current_exercise, fps)

        cv2.imshow("AI Physical Activity Assessment - Do An Tot Nghiep", img)

        key = cv2.waitKey(1) & 0xFF
        if key == ord('q') or key == ord('Q') or key == 27:
            break
        elif key == ord('1'):
            current_exercise = squat_eval
            print("-> Đã chuyển sang bài tập: SQUAT")
        elif key == ord('2'):
            current_exercise = pushup_eval
            print("-> Đã chuyển sang bài tập: PUSH-UP")
        elif key == ord('r') or key == ord('R'):
            current_exercise.reset()
            print(f"-> Đã reset bộ đếm bài tập: {current_exercise.name}")

    cap.release()
    cv2.destroyAllWindows()
    print("\nTổng kết buổi tập:")
    print(current_exercise.get_summary())

if __name__ == "__main__":
    main()
