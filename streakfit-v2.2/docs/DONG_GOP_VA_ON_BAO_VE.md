# TỔNG HỢP ĐÓNG GÓP ĐỀ TÀI & CẨM NANG BẢO VỆ ĐỒ ÁN TỐT NGHIỆP (STREAK.FIT v2.1)

Tài liệu này giúp bạn nắm chắc **những gì hệ thống đã làm được**, **4 đóng góp khoa học – kỹ thuật cốt lõi của riêng đề tài**, và **cách trả lời tự tin 10 câu hỏi phản biện khó nhất từ Hội đồng bảo vệ**.

---

## PHẦN 1: 4 ĐÓNG GÓP CỐT LÕI CỦA ĐỀ TÀI (THESIS CONTRIBUTIONS)

> **Thông điệp cốt lõi trước hội đồng:** Đề tài không huấn luyện lại mạng dò điểm khớp từ đầu mà kế thừa trọng số *MediaPipe BlazePose*, tập trung nghiên cứu và đóng góp **4 thành phần kiến trúc – toán học – thực nghiệm ở tầng xử lý tín hiệu và đánh giá sinh cơ học thời gian thực**:

### Đóng góp 1 — Tầng Hình học Đẳng hướng & Xử lý tín hiệu Sinh cơ học Thích nghi
- **Vấn đề giải quyết:** Tọa độ chuẩn hóa `[0, 1]` từ MediaPipe bị méo góc tới **±31,28°** trên khung hình `16:9` / `9:16`; bộ lọc tĩnh (EMA/Moving Average) làm phẳng đỉnh chuyển động; bộ lọc `1€` nếu giữ `beta=0.04` trên thang `[0,1]` bị trễ pha làm lọt lỗi võng lưng; phép hợp nhất 2 chân kiểu `min()` bị nhiễu chi xa ở góc chéo `45°`, còn ngưỡng cắt cứng `|v_L - v_R| > 0.15` gây nhảy bậc tách rep ở góc ngang `90°`.
- **Giải pháp của đề tài:**
  1. **Không gian metric đẳng hướng (`Isotropic Metric Space`):** Khử sai số góc từ **±31,28° → 0,0°** trên mọi tỷ lệ khung hình.
  2. **Hiệu chuẩn `1€ Filter` đúng thang tọa độ `[0, 1]` (`min_cutoff=1.35 Hz, beta=6.0`):** Giảm **83,35%** nhiễu rung tĩnh, giảm **42,5%** rung khi giữ Plank thật (QEVD-0019), đồng thời giảm **33%** sai số đỉnh góc so với lọc EMA tĩnh (`6,83°` vs `10,24°`).
  3. **Hợp nhất song phương mượt Softmax (`k=12`) + Bộ chặn vận tốc góc phi vật lý (`Slew-Rate Guard 450°/s`):** Triệt tiêu nhảy bậc gián đoạn, cải thiện video `squat_side_10reps_endurance.mp4` từ `6/11` (17 rep bị tách) về `10/0` (`INTER_LINEAR`) / `9/3` (`INTER_AREA`), đồng thời giữ nguyên độ chính xác góc chéo `45°`.

### Đóng góp 2 — Máy trạng thái Sinh cơ học Giải thích được (*White-Box 5-State FSM*) & Chống gian lận Đa tầng
- **Vấn đề giải quyết:** Các mô hình học sâu hộp đen (*RepNet, Bi-LSTM*) đếm được rep nhưng không chỉ ra được lỗi giải phẫu cụ thể; còn các bộ đếm góc đơn giản dễ bị đánh lừa khi người tập ngồi ghế, vẫy tay trước webcam, bật nhảy Jumping Jacks hoặc nằm Plank giữ tĩnh.
- **Giải pháp của đề tài:**
  1. **FSM 5 pha có trễ Hysteresis** bám sát tiêu chuẩn **NSCA / IPF** (Squat) và **ACSM** (Push-up), xuất mã lỗi chuẩn hóa (`SHALLOW_DEPTH`, `TORSO_LEAN`, `KNEE_VALGUS`, `HIP_SAG`, `OCCLUSION`, `UNNATURAL_ANGLE`) và điểm chất lượng từng lần lặp đến từng `0,1°`.
  2. **Chống gian lận 4 lớp:** Khóa tư thế đứng gốc bất biến tỷ lệ (`thigh_to_torso_ratio ≥ 0.45`), chặn chuyển tư thế nằm sấp khi đang tập Squat (`prone_abort_torso_angle = 72°`), chặn góc nghiêng thân ngồi/đứng khi Hít đất (`< 36°`), và **neo cổ tay trên sàn (`Wrist Floor-Anchor ≤ 0.18`)**.
  3. **Bằng chứng thực nghiệm:** Đạt **0,0% False Positive Rate (`0/8` lượt chạy)** trên 4 clip Anti-Cheat người thật từ **Qualcomm QEVD-FIT-COACH** (Jumping Jacks, vẫy tay, nằm Plank tĩnh, đứng chờ) và **0,0% FPR** trên 2 kịch bản đối kháng mô phỏng.

### Đóng góp 3 — Kiến trúc Dual-Engine Đồng nhất 100% Python ↔ JavaScript & Độc lập Giao diện
- **Vấn đề giải quyết:** Các hệ thống chạy AI trên trình duyệt và trên máy chủ thường bị lệch kết quả chấm điểm giữa 2 ngôn ngữ và gắn chặt vào HTML/CSS DOM.
- **Giải pháp của đề tài:**
  1. Thiết kế nguồn cấu hình duy nhất `core_ai/biomechanics_config.json` đồng bộ 1:1 với `public/core/pose_engine.js`, kèm `test_parity_py_js.py` kiểm chứng tự động.
  2. **Bằng chứng thực nghiệm:** Khớp **11/11 (100,0%)** trên bộ kịch bản mô phỏng và **17/17 (100,0%)** trên **13 video người thật QEVD-FIT-COACH**.
  3. Tách lớp `UI-Agnostic Core SDK` (`pose_engine.js`) + `Universal UI Adapter` (`ui_adapter.js`), tích hợp `engine.getPerformanceReport()` đo trực tiếp FPS và độ trễ p50/p95 WebGL GPU trên máy khách.

### Đóng góp 4 — Khung Đánh giá Định lượng Tái lập (*Reproducible Benchmark & Ablation Framework*)
- Xây dựng trọn bộ công cụ tái lập gồm `evaluate_benchmark.py`, `datasets_benchmark/fetch_qevd_subset.py` (tải và cắt tự động bộ chuẩn công khai **Qualcomm QEVD-FIT-COACH**), `test_pipeline.py` (11/11), `test_parity_py_js.py` (11/11) và `test_server_security.py` (cô lập DB tạm + mock SMTP).
- Đánh giá minh bạch ở cả **3 mức**: (1) Mô phỏng ghép rep theo mốc thời gian (`F1 = 100%`), (2) Bộ dữ liệu người thật quốc tế **QEVD-FIT-COACH**, và (3) Video thực tế đa góc quay tại phòng gym, kèm **Phân tích lỗi trung thực**.

---

## PHẦN 2: 10 CÂU HỎI PHẢN BIỆN KHÓ NHẤT & CÁCH TRẢ LỜI

1. **Hỏi: *Em dùng MediaPipe có sẵn, vậy phần nào là em tự nghiên cứu và tự làm?***
   - **Trả lời:** MediaPipe BlazePose chỉ trả ra 33 tọa độ thô `(x, y, z, visibility)` bị rung và méo theo tỷ lệ khung hình, hoàn toàn không biết bài tập là gì hay đúng/sai ra sao. Đóng góp của em là toàn bộ tầng phía trên: không gian đẳng hướng khử sai số ±31,3°, hiệu chuẩn `1€ Filter` thang `[0,1]`, hợp nhất song phương Softmax + chặn vận tốc góc `450°/s`, máy trạng thái 5 pha chuẩn NSCA/ACSM, chống gian lận 4 lớp, đồng nhất 100% Python–JS và khung thực nghiệm Ablation trên QEVD.

2. **Hỏi: *Tại sao em không dùng LSTM / ST-GCN / Deep Learning phân loại đúng–sai mà dùng FSM luật hình học?***
   - **Trả lời:** Cách tiếp cận lai (*Hybrid Neuro-Symbolic*) dùng mạng học sâu BlazePose để trích khớp và FSM sinh cơ học trắng (*White-box*) để đánh giá có 3 ưu điểm vượt trội cho bài toán thể thao: (1) **Giải thích được lâm sàng** đến từng độ góc thay vì hộp đen; (2) **Chạy thời gian thực trên trình duyệt** (`Core Math + FSM` chỉ tốn **`0,118 ms`** p50 trên Python) không cần máy chủ GPU; (3) **Kiểm soát chặt điều kiện vật lý** (như neo cổ tay trên sàn chống gian lận).

3. **Hỏi: *Tại sao phải quy đổi sang không gian đẳng hướng? Nếu giữ nguyên `[0, 1]` của MediaPipe thì sai bao nhiêu?***
   - **Trả lời:** Em đã chạy thực nghiệm Ablation trong `evaluate_benchmark.py`: với một góc vuông giải phẫu `90°` đặt nghiêng `45°`, nếu tính trực tiếp trên tọa độ chuẩn hóa `[0,1]` thì ở khung hình `16:9` góc bị méo thành **`121,28°`** (sai **`+31,28°`**) và ở điện thoại `9:16` bị méo thành **`58,72°`** (sai **`-31,28°`**). Quy đổi về không gian đẳng hướng `(x·W/H, y)` đưa sai số về **`0,0°`**.

4. **Hỏi: *Tại sao chọn `1€ Filter` với `beta = 6.0` thay vì EMA hay `beta = 0.04`?***
   - **Trả lời:** Trên tọa độ chuẩn hóa `[0, 1]`, tốc độ khớp khi tập chỉ khoảng `0,3–0,8 đơn vị/giây`. Nếu đặt `beta = 0.04`, thành phần thích nghi `beta·|dx| ≈ 0,02 Hz` gần như bằng 0, làm bộ lọc bị phẳng đỉnh (*over-damping*) khiến góc lưng võng `135,8°` bị kéo lên `144°` và lọt kiểm duyệt. Khi hiệu chuẩn `beta = 6.0`, `1€ Filter` vừa giảm **83,35%** nhiễu tĩnh, vừa giảm **33%** sai số đỉnh góc so với lọc EMA tĩnh (`6,83°` vs `10,24°`).

5. **Hỏi: *Bilateral Fusion của em xử lý góc quay chéo 45° và góc ngang 90° khác gì nhau?***
   - **Trả lời:** Trước đây dùng `min(θ_L, θ_R)` bị chi xa khuất kéo tụt góc ở `45°`; còn dùng ngưỡng cắt cứng `|v_L - v_R| > 0.15` lại gây nhảy bậc liên tục ở góc `90°` làm tách 10 rep thành 17 rep. Em thay bằng trọng số **Softmax mượt** `w_L = 1/(1 + exp(-12(v_L - v_R)))`: ở góc `45°` (chênh visibility lớn) trọng số dồn ~99% về chi rõ nét; ở góc `90°` chuyển tiếp liên tục không nhảy bậc, kết hợp bộ chặn vận tốc góc `450°/s` lọc xung hoán đổi Trái/Phải của MediaPipe.

6. **Hỏi: *Chống gian lận hoạt động thế nào nếu người dùng ngồi ghế, vẫy tay hoặc bật nhảy trước camera?***
   - **Trả lời:** Em xây dựng 4 tầng kiểm soát: (1) khóa tư thế đứng gốc (`thigh_to_torso_ratio ≥ 0.45`, chặn ngồi ghế); (2) chặn tư thế nằm sấp khi đang tập Squat (`torso > 72°`, chặn việc nằm xuống sàn Plank bị đếm nhầm); (3) chặn tư thế ngồi/đứng vẫy tay khi Hít đất (`torso < 36°` hoặc cổ tay cao hơn vai/hông); và (4) neo cổ tay cố định trên sàn (`drift ≤ 0.18`). Thực nghiệm trên 4 clip người thật QEVD (Jumping Jacks, vẫy tay, Plank tĩnh, đứng chờ — 8 lượt chạy) đạt **0,0% False Positive Rate**.

7. **Hỏi: *Làm sao đảm bảo web chạy bằng JS và server phân tích video bằng Python chấm điểm giống nhau?***
   - **Trả lời:** Em tách toàn bộ ngưỡng vào file cấu hình duy nhất `core_ai/biomechanics_config.json`, đồng bộ 1:1 vào `public/core/pose_engine.js` và viết kiểm thử đối chiếu tự động `test_parity_py_js.py`. Kết quả đạt **11/11 (100%)** trên dữ liệu mô phỏng và **17/17 (100%)** trên 13 video thật từ **Qualcomm QEVD-FIT-COACH**.

8. **Hỏi: *Tại sao trên 3 clip Squat nông của QEVD (`0006, 0010, 0013`) hệ thống trả về `0/0` thay vì báo `0/k` rep lỗi?***
   - **Trả lời:** Đây là giới hạn vật lý của camera đơn 2D ở góc quay chính diện `0°` mà em phân tích rõ trong mục *Error Analysis*: khi người tập quay mặt thẳng vào camera và chỉ hạ rất nông, xương đùi gập theo chiều sâu trục $Z$ nên hình chiếu 2D của góc gối vẫn `> 140°` (không đạt ngưỡng `138°` để bắt đầu chu kỳ). Hệ thống đã xử lý an toàn ở chỗ **không bao giờ cộng nhầm thành rep hợp lệ (`0` FP)**, đồng thời chứng minh lý do cần khuyến nghị góc đặt máy `45°–90°` hoặc kết hợp tọa độ thế giới 3D ở hướng phát triển tiếp theo.

9. **Hỏi: *Con số `60 FPS / ~16ms` em đo ở đâu? CPU Python chạy thực tế được bao nhiêu FPS?***
   - **Trả lời:** Em phân tách rõ 2 môi trường đo: trên **Python CPU** (đo thực tế trên video người thật `608×1080`, 60 frame sau 5 frame warmup), riêng tầng toán học + FSM chỉ tốn **`0,118 ms`** (p50), còn trọn gói kèm MediaPipe đạt **`35,6–40,4 FPS`** (`complexity=0`) và **`16,2–30,5 FPS`** (`complexity=1`). Còn chế độ **WebGL GPU trình duyệt** có hàm `engine.getPerformanceReport()` đo trực tiếp FPS và độ trễ p50/p95 trên chính cấu hình máy trình chiếu khi bảo vệ.

10. **Hỏi: *Nếu mở rộng thêm bài tập mới (Lunge, Plank, Deadlift) thì có phải sửa lõi không?***
    - **Trả lời:** Không cần sửa lõi hay giao diện. Chỉ cần viết 1 lớp kế thừa `BaseExercise` (Python) và lớp Evaluator tương ứng (JS), đăng ký qua `BiomechanicsEngine.register_exercise()` / `StreakFitEngine.registerExercise()`, toàn bộ HUD, vòng điểm kỹ thuật, đếm rep và WebSocket sẽ tự động khớp nhờ kiến trúc `UI-Agnostic Core SDK` + `StreakFitUIAdapter`.
