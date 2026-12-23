# Kiểm tra offline StreakFit v2.2

- PASS · 4 tệp HTML/CSS không tham chiếu tài nguyên ngoài qua thẻ hoặc CSS đã kiểm tra.
- PASS · HTTP 200 cho /, /demo, /annotate, /api/exercises qua TestClient.
- PASS · SQLite tạm, chọn strength → ngày 2 → kết thúc → lịch sử ghi đúng 5 lần.
- PASS · BiomechanicsEngine · `squat_diag_m1_6_7.mp4` · 30 khung hình trong 2.394 s · **12.53 FPS** · nhận diện người ở 30/30 khung hình.

Tốc độ gồm giải mã và phân tích, không tính khởi tạo mô hình. Chưa kiểm tra yêu cầu mạng động của JavaScript trong trình duyệt ngắt mạng.
