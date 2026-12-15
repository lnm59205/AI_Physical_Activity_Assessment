# STREAK.FIT · Bàn giao ngày 15/12/2026

## Chạy tiếp ở nhà

Từ thư mục gốc sau khi clone hoặc giải nén, mở PowerShell với Python 3.12 x64.

```powershell
Set-Location streakfit-v2.2
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe run_server.py
```

Mở [demo](http://127.0.0.1:8000/demo) hoặc [công cụ gán nhãn](http://127.0.0.1:8000/annotate). Xem [README](../streakfit-v2.2/README.md) để chạy lại các kiểm thử, tạo cache và báo cáo.

**Trước khi rời máy**, nếu cần chạy lại thực nghiệm, chuyển riêng hai thư mục `streakfit-v2.2/research_data/cfrep_sources/` và `streakfit-v2.2/research_data/qevd_sources/` khi có quyền sử dụng. Giữ nguyên tên và đường dẫn. Git và ZIP mã nguồn loại video, cache, dữ liệu đăng nhập và cơ sở dữ liệu. Có thể tạo lại cache bằng `python cache_landmarks.py --skip-existing`. Bản sao trước sửa, nhật ký và trang đối chiếu có video nằm cục bộ trong `_local_acceptance/`.

## Đối chiếu với kế hoạch

- **M0** · Đã lưu bản trước sửa và kiểm tra SHA-256 của 30 video nguồn. Tách mẫu thiết kế khỏi dữ liệu đã quan sát.
- **M1** · Webcam và tải video dùng chung lõi Python cho Squat, Push-up, Sit-up, Pike Push-up và Good Morning. Có thẻ rep, chỉ số thời gian, phát lại và chọn lại người sau khi mất dấu. Khi trình diễn, tập một rep, ra khỏi hình hơn một giây, quay lại và bấm **Chọn lại người tập**. Kiểm tra rep đã hoàn thành còn nguyên.
- **M2–M3** · Đã sửa phép đo, lọc, điều kiện từ chối, kiểm tra chọn sai bài và gián đoạn. Khóa người bằng hình học có thể nhầm khi hai người chồng lấp. Ba bài mở rộng mới có kiểm thử điều khiển đầu vào, chưa đủ video thật để kết luận độ chính xác.
- **M4** · Đã có manifest, trang gán nhãn và kiểm tra trước khi khóa. 0/88 video tự quay, gồm 20 vị trí hiệu chuẩn, 48 kiểm thử theo cặp góc và 20 ngoại lệ đang chờ quay. Chưa khóa ngưỡng. Bắt đầu với 10 video thử S01, kiểm tra nhãn chéo rồi mới quay tiếp.
- **M5** · [Bảng 4.1–4.7](../streakfit-v2.2/docs/acceptance/CHAPTER4_TABLES.md), [ma trận](../streakfit-v2.2/docs/acceptance/FIG_4_1_CONFUSION_MATRIX.png) và [tín hiệu](../streakfit-v2.2/docs/acceptance/FIG_4_2_FILTER_FSM_TRACE.png) là kết quả sơ bộ trên 16 video công khai, 5 cấu hình. Các ô thiếu nhãn hay phép đo giữ N/A. Chưa có bộ nghiệm thu độc lập.

## Kết quả tự kiểm thử

- Máy phát triển chạy qua 27/27 ca unittest, 5 script Python và các kiểm tra Node. Ca so sánh cache với video dùng 40 khung hình. Bản cài sạch qua 26 ca, bỏ qua 1 ca cần video gốc. Môi trường gồm Python 3.12.10, MediaPipe 0.10.21 và OpenCV 4.11.0.86.
- [Chrome với camera giả](../streakfit-v2.2/docs/webcam360slow.json) ở 640 × 360, clip Squat phát nửa tốc độ, nhận 2 thẻ, 5,3 FPS, trung vị 143 ms, P95 246,6 ms, bỏ 142 khung. Ở tốc độ gốc khi máy chịu tải, có lượt 4,8 FPS không nhận rep nào. Cần đo lại bằng webcam thật ở 360p và 720p trên máy bảo vệ.
- Giao diện dựng 15 thẻ với dữ liệu kiểm soát, không ghi nhận lỗi JavaScript ở lượt chạy thành công. Tải cùng clip Squat qua 5 chế độ đều phát H.264, tua được khi có rep. Squat đếm 2 rep chưa đủ điều kiện chấm, 4 bài khác đếm 0. Không suy rộng thành 5 bài đã được xác nhận bằng camera thật.

## Đánh giá và việc cần ưu tiên

| Chỉ số CFRep trên 15 video Squat, 184 rep | [Mốc cũ](../streakfit-v2.2/docs/acceptance/baseline.json) | Bản hiện tại |
|---|---:|---:|
| Ghép đúng / dư / bỏ sót trong ±0,5 giây | 156 / 3 / 28 | 153 / 3 / 31 |
| F1 sự kiện | 90,96% | 90,00% |
| MAE đếm | 1,6667 | 1,8667 |
| Độ phủ chấm trên rep ghép đúng | 71,15% | 73,86% |
| Đồng thuận nhị phân trên rep chấm được | 42/111 | 44/113 |

Độ phủ tăng nhưng mất thêm 3 sự kiện. [Đối chiếu mốc cũ](../streakfit-v2.2/docs/acceptance/review.csv) có 69 bất đồng, gồm 67 lỗi thiếu sâu và 2 lỗi nghiêng thân. Chưa có người chấm độc lập phân xử. Kiểm tra riêng các rep cuối giây 2 và 5 của squat_diag_m1_6_7 về chênh lệch hai chân và độ sâu sát biên. Với squat_diag_m4_5_7 ở giây 2,07 cần xem lại góc thân và người trong nền.

**Ưu tiên tiếp theo** là kiểm tra đoạn QEVD Push-up 83–100,3 giây bị bỏ sót 8/8 rep, đối chiếu chiều xoay, điểm khớp và chuyển trạng thái. Sau đó đo tải webcam, gán nhãn thử và hiệu chuẩn theo [kế hoạch](ke_hoach_hoan_thien.md). Không tối ưu theo chính video dùng báo cáo. Bản này đủ để tiếp tục phát triển và trình diễn có kiểm soát. Chưa đủ bằng chứng để chấm điểm nghiệm thu cao.
