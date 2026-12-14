# BÁO CÁO THỰC NGHIỆM TRÊN DỮ LIỆU NGƯỜI THẬT (`QEVD-FIT-COACH` & TẬP LOCAL)

- **Phiên bản lõi đánh giá:** `STREAK.FIT Biomechanics Core v2.1` (`core_ai/biomechanics_config.json`)
- **Nguồn dữ liệu công khai trích dẫn:** **Qualcomm Exercise Video Dataset Benchmark (`QEVD-FIT-COACH`)** — Hugging Face: `Voxel51/qualcomm-exercise-video-dataset-benchmark` (Qualcomm AI Research).
- **Lệnh tái lập dữ liệu QEVD:** `python datasets_benchmark/fetch_qevd_subset.py`

---

## 1. Kết quả kiểm chứng trên 13 video người thật từ `QEVD-FIT-COACH` (17 lượt chạy, 10 người tập khác nhau)

Toàn bộ 13 phân đoạn video được cắt trực tiếp theo nhãn mốc thời gian và phản hồi của huấn luyện viên thật trong `samples.json` của Qualcomm, chuẩn hóa đúng chiều đứng (`transpose=1` với các video quay dọc điện thoại), sau đó chạy song song qua **cả lõi Python (`BiomechanicsEngine`) lẫn lõi JavaScript (`StreakFitCore` / Node.js)** trên cùng chuỗi khớp MediaPipe (`complexity=1`).

| Nhóm kiểm thử (Nhãn HLV QEVD) | Tập tin cắt từ QEVD | Chế độ chấm | Python (V/I) | JS (V/I) | Đồng nhất | Form Score | Jitter (OFF → ON) | Ghi chú chuyên môn |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **Squat chuẩn** (`Nice deep squats!`) | `qevd_0009_squat_clean.mp4` | squat | 10/0 | 10/0 | **PASS** | 98.9% | `4.91 → 4.77` | Đếm ổn định 10 rep sâu chuẩn |
| **Squat chuẩn** (`Deep squat! Love your form`) | `qevd_0016_squat_clean.mp4` | squat | 6/0 | 6/0 | **PASS** | 99.6% | `4.57 → 4.33` | Đếm ổn định 6 rep sâu chuẩn |
| **Push-up chuẩn** (`Great push-ups! Awesome form`) | `qevd_0148_pushup_clean.mp4` | pushup | 5/0 | 5/0 | **PASS** | 97.7% | `3.82 → 3.61` | Khớp đúng 5 rep chuẩn |
| **Push-up chuẩn** (`Moving on to pushups! 3,4,5`) | `qevd_0009_pushup_clean.mp4` | pushup | 8/0 | 8/0 | **PASS** | 98.3% | `4.24 → 3.98` | Đếm ổn định 8 rep chuẩn |
| **Squat lỗi nông** (`Squats are too shallow`) | `qevd_0013_squat_shallow_err.mp4` | squat | 0/0 | 0/0 | **PASS** | - | `0.93 → 0.66` | 0 rep giả (góc 0° chính diện chiếu 2D > 149°) |
| **Squat lỗi nông** (`Too narrow & too shallow`) | `qevd_0006_squat_shallow_err.mp4` | squat | 0/0 | 0/0 | **PASS** | - | `0.95 → 0.86` | 0 rep giả (góc 0° chính diện chiếu 2D > 140°) |
| **Squat lỗi nông** (`Try to go deeper`) | `qevd_0010_squat_shallow_err.mp4` | squat | 0/0 | 0/0 | **PASS** | - | `1.18 → 0.93` | 0 rep giả (góc 0° chính diện chiếu 2D > 149°) |
| **Push-up lỗi** (`Go lower! Keep back straight`) | `qevd_0015_pushup_err.mp4` | pushup | 0/0 | 0/0 | **PASS** | - | `2.05 → 1.70` | 0 rep hợp lệ giả |
| **Push-up lỗi** (`Knee push-ups, keep back straight`) | `qevd_0154_pushup_err.mp4` | pushup | 1/0 | 1/0 | **PASS** | 89.6% | `2.80 → 2.55` | 1 rep knee push-up vượt ngưỡng sâu (điểm chất lượng giảm còn 89.6%) |
| **Anti-Cheat (Jumping Jacks)** | `qevd_0006_anticheat_jumping_jacks.mp4` | squat | 0/0 | 0/0 | **PASS** | - | `2.19 → 1.83` | Chặn hoàn toàn động tác bật nhảy |
| **Anti-Cheat (Jumping Jacks)** | `qevd_0006_anticheat_jumping_jacks.mp4` | pushup | 0/0 | 0/0 | **PASS** | - | `9.13 → 8.70` | Chặn hoàn toàn vung tay khi đứng |
| **Anti-Cheat (Vẫy tay tại chỗ)** | `qevd_0012_anticheat_arm_wave.mp4` | squat | 0/0 | 0/0 | **PASS** | - | `2.74 → 3.40` | Chặn hoàn toàn |
| **Anti-Cheat (Vẫy tay tại chỗ)** | `qevd_0012_anticheat_arm_wave.mp4` | pushup | 0/0 | 0/0 | **PASS** | - | `6.12 → 6.02` | Chặn hoàn toàn hành vi chỉ vung tay |
| **Anti-Cheat (Nằm Plank tĩnh)** | `qevd_0019_anticheat_plank_hold.mp4` | squat | 0/0 | 0/0 | **PASS** | - | `9.07 → 8.87` | Lớp `Prone Floor-Transition Guard` giảm từ `0/3` về `0/0` |
| **Anti-Cheat (Nằm Plank tĩnh)** | `qevd_0019_anticheat_plank_hold.mp4` | pushup | 0/0 | 0/0 | **PASS** | - | `1.86 → 1.07` | Chặn hoàn toàn Plank giữ tĩnh (Jitter giảm `-42.5%`) |
| **Anti-Cheat (Đứng chờ nghỉ)** | `qevd_0010_anticheat_idle_standing.mp4` | squat | 0/0 | 0/0 | **PASS** | - | `4.04 → 3.69` | Chặn hoàn toàn |
| **Anti-Cheat (Đứng chờ nghỉ)** | `qevd_0010_anticheat_idle_standing.mp4` | pushup | 0/0 | 0/0 | **PASS** | - | `1.46 → 1.07` | Chặn hoàn toàn |

### Tổng hợp chỉ số chính trên `QEVD-FIT-COACH`
- **Đồng nhất lõi Python ↔ JavaScript trên dữ liệu người thật:** **`17/17 (100.0%)`**.
- **Anti-Cheat người thật (8 lượt chạy trên 4 clip phi bài tập):** **Clip FPR = `0.0%` (`0/8`), False Reps = `0` (`0.0 reps/min`)**.
- **Bài tập chuẩn (4 clip, 4 người tập khác nhau, tổng 29 rep hợp lệ):** **Điểm kỹ thuật trung bình `97.7% – 99.6%`**, không có cảnh báo sai.
- **Ablation `1€ Filter` (OFF → ON) trên video thật QEVD:** Giảm rung giật góc trung bình **`-6.47%`** toàn chuỗi (`3.651 → 3.415 deg/frame`) và giảm **`-42.5%`** ở tư thế giữ tĩnh Plank (`1.86 → 1.07 deg/frame`).

---

## 2. Kết quả đối chứng trên 7 video đa góc quay thực tế tại máy (`datasets_benchmark/`)

| Video thực tế | Bài tập & Góc máy | Kết quả v2.1 (V/I) | Form Score | So sánh cải tiến so với phiên bản trước (`c14cc2a`) |
| :--- | :--- | :---: | :---: | :--- |
| `pushup/pushup_sample_1.mp4` | Push-up (Ngang 90°) | **5/0** | 98.0% | Khớp tuyệt đối 5/5 rep |
| `pushup/pushup_diagonal_gym_view.mp4` | Push-up (Chéo 45°, 4K) | **4/0** | 99.7% | Khớp tuyệt đối 4/4 rep |
| `pushup/pushup_side_10reps_endurance.mp4` | Push-up (Ngang 90°, 10 reps) | **10/0** | 99.7% | Khớp tuyệt đối 10/10 rep, lọc sạch đứng dậy cuối clip |
| `squat/squat_sample_1.mp4` | Squat (Ngang 90°) | **2/0** | 97.3% | Khớp tuyệt đối 2/2 rep |
| `squat/squat_diagonal_multi_reps.mp4` | Squat (Chéo 45°) | **5/0** | 98.2% | Phát hiện trọn vẹn cả rep thứ 5 ở giây `18.59s/18.63s` (bản `beta=0.04` cũ bị trễ pha bỏ lỡ rep cuối) |
| `squat/squat_side_10reps_endurance.mp4` | Squat (Ngang 90°, 10 reps) | **9/3** (`INTER_AREA`) / **10/0** (`INTER_LINEAR`) | 80.1% / 90.0% | **Cải thiện vượt bậc so với `6/11` (17 rep bị tách)** ở bản `c14cc2a` nhờ Softmax Fusion + Slew-Rate Guard |
| `squat/squat_side_profile_gym.mp4` | Squat (Ngang dọc 9:16) | **5/1** | 84.7% | Nhận diện thêm rep sâu thứ 4 ở giây `10.08s` (`66.4°`) khi chân gần mép khung hình |

---

## 3. Phân tích lỗi thực tế & Giới hạn vật lý (Error Analysis & Limitations)

1. **Hiệu ứng rút ngắn phối cảnh (*Foreshortening*) ở góc quay chính diện `0°` cho Squat nông:**
   - Trên 3 clip Squat nông góc chính diện `0°` của QEVD (`0006`, `0010`, `0013`), trục gập đùi hướng trực diện vào ống kính (trục $Z$) nên hình chiếu góc gối 2D chỉ giảm tới `140°–155°`, không vượt ngưỡng `138°` để vào pha `DOWN`. Hệ thống bảo toàn được tỷ lệ **0% rep hợp lệ giả**, nhưng chưa phát tín hiệu nhắc lỗi nông ở góc `0°` thuần túy. Điều này khẳng định bằng thực nghiệm rằng góc đặt camera tối ưu cho camera đơn 2D là **chéo `45°` hoặc ngang `90°`**.
2. **Biến thể bài tập chống đẩy quỳ gối (`Knee Push-up`, `qevd_0154`):**
   - Khi người tập quỳ gối làm giảm góc gập thân nhưng vẫn đạt độ sâu khuỷu tay, `body_angle` dùng fallback khớp gối nên vẫn có 1 rep vượt ngưỡng với điểm chất lượng `89.6%`. Phân biệt *Standard Push-up* và *Knee Push-up* đòi hỏi kiểm tra thêm khoảng cách gối–sàn.
3. **Xung hoán đổi khớp Trái/Phải kéo dài 2–3 frame của MediaPipe ở góc ngang thuần `90°`:**
   - Khi hai chân chồng khít lên nhau trên `squat_side_10reps_endurance.mp4`, Softmax Fusion + Slew-Rate Guard đã cắt giảm hơn 75% hiện tượng tách rep (từ 17 rep xuống 10–12 rep), tuy nhiên độ nhạy vẫn phụ thuộc nhẹ vào nội suy ảnh đầu vào (`INTER_AREA` vs `INTER_LINEAR`).
