# KẾ HOẠCH TINH GỌN HỆ THỐNG, LỘ TRÌNH CODE & KỊCH BẢN THỰC NGHIỆM (`STREAK.FIT`)

> **Tài liệu triển khai kỹ thuật đồng bộ 100% với `docs/de_cuong_plan.md`:** Dựa trực tiếp trên hiện trạng mã nguồn trong `project_audit.md` (`streakfit-v2.2/`), không phát sinh tính năng ngoài cam kết đề cương, tối ưu công sức để tập trung tối đa cho chiều sâu Chương 3 và Chương 4.

---

## 1. Quyết định Kiến trúc Cốt lõi: Chốt 01 Lõi xử lý Python duy nhất

### 1.1. Quyết định kỹ thuật
- **Lõi chính thức duy nhất để phát triển mới, chạy ứng dụng và đo thực nghiệm:** **Python (`streakfit-v2.2/core_ai/` + `streakfit-v2.2/exercises/`)**.
- **Giao diện Web (`streakfit-v2.2/public/`):** Chuyển thành **lớp hiển thị mỏng (Thin UI/Canvas Client)** giao tiếp với lõi Python qua 02 luồng sẵn có trong `server/app.py`:
  1. **Luồng Webcam trực tiếp:** Trình duyệt thu hình ở độ phân giải `640×360` (hoặc `480×360`), gửi frame qua `WS /ws/live` về server Python (`localhost`) xử lý và nhận JSON vẽ khung xương, góc khớp, kết luận từng rep.
  2. **Luồng Phân tích Video:** Tải tệp video qua `POST /api/upload-video` (hoặc `/api/analyze-benchmark`) để `BiomechanicsEngine` xử lý bằng OpenCV, xuất video H.264 gắn khung xương kèm bảng chi tiết từng rep.
- **Ứng xử với lõi JS hiện có (`public/core/pose_engine.js` ~3.240 dòng):** **Đóng băng nguyên trạng 100%**. Tuyệt đối không viết thêm 03 bài tập mới sang JS, ngừng duy trì `test_parity_py_js.py` và xóa bỏ hoàn toàn cam kết đồng nhất Python ↔ JS.

### 1.2. Lý do chốt phương án
- Phía Python đã tách mô-đun sạch (`core_ai/`, `exercises/base_exercise.py`, `biomechanics_config.json`), cho phép mở rộng thêm 03 bài tập mới rất nhanh mà không phải sửa tệp đơn khối JS ~3.240 dòng.
- Đảm bảo **mã nguồn chạy ứng dụng demo và mã nguồn chạy script thực nghiệm Chương 4 là cùng một engine 100%**, triệt tiêu rủi ro sai lệch kết quả.

---

## 2. Danh mục Cắt bỏ & Đóng băng ngay lập tức

| Nhóm hạng mục trong `streakfit-v2.2/` | Trạng thái | Việc cần làm cụ thể trong code |
| :--- | :---: | :--- |
| **Xếp hạng ELO, Rank Tier, Sự kiện & Bot giả lập** (`server/gamification.py`: `GLOBAL_TOP_100_DATA`, `WEEKLY_COMPETITORS`, `user_state.json`, bảng `events`, `user_events`) | **CẮT BỎ KHỎI UI & LUỒNG CHÍNH** | Ẩn hoàn toàn tab Bảng xếp hạng / Thử thách trên `public/index.html` & `app.js`; vô hiệu hóa các endpoint `/api/leaderboard`, `/api/rank-tiers`, `/api/user/events/join`, `/api/admin/events*` (loại bỏ triệt để rủi ro bị hội đồng soi dữ liệu bot hardcode và `form_score = 96.0` gán cứng). |
| **Xác thực OTP Email / SMTP** (`server/email_service.py`, bảng `otp_codes`, các route `/verify-email`, `/resend-otp`, `/settings/smtp-config`) | **CẮT BỎ** | Tắt bắt buộc đăng nhập OTP; cho phép mở thẳng màn hình Phân tích Webcam và Phân tích Video khi khởi chạy ứng dụng; vô hiệu hóa các route `/api/user-state`, `/api/user/monthly-activity`, `/api/user/workout-history` đang bị lỗi thiếu `Depends(get_current_user)` (IDOR) nếu không dùng tới. |
| **Tính Calo MET & Giáo án / Groq LLM AI Coach** (`server/ai_coach.py`, `CURRICULA`, `GROQ_API_KEY`) | **CẮT BỎ** | Ẩn ô hiển thị Calo trên HUD kết quả buổi tập; ẩn tab Giáo án / AI Coach trên giao diện; gỡ route `POST /api/ai/generate-assessment`. |
| **Lõi JS song song & Parity Test** (`public/core/pose_engine.js`, `test_parity_py_js.py`, `measure_browser.mjs`) | **ĐÓNG BĂNG** | Không xóa file để tránh vỡ import cũ nếu có, nhưng chuyển cấu hình mặc định của Studio Web sang dùng lõi Python qua `WS /ws/live` cho cả 05 bài tập. |
| **Mô hình ML rời rạc & Dataset thừa** (`models/*.joblib`, `models/*.json`, script tải `Mendeley`, `Kaggle`, `PushUpBench`) | **ĐÓNG BĂNG / LƯU TRỮ RIÊNG** | Không nạp vào runtime; trong `datasets_benchmark/` chỉ giữ manifest SHA-256 của đúng **30 video** (`15 Squat` + `15 Push-up` từ `QEVD-FIT-COACH` / `CFRep`) thực sự đưa vào Tập Kiểm thử độc lập. |

---

## 3. Lộ trình Kỹ thuật 04 Giai đoạn (Khớp 100% cam kết Đề cương)

### Giai đoạn 1: Chuẩn hóa Pipeline 01 Lõi Python & Cổng `"Không thể đánh giá"` (`core_ai/`)
1. **Chuẩn hóa luồng xử lý 5 bước tuần tự trong `BiomechanicsEngine`:**
   - **Bước 1 — `Pose Estimation & Target Lock`:** MediaPipe BlazePose trích xuất 33 điểm mốc `(x, y, z, visibility)` + khóa người tập chính (`Torso-Lock`).
   - **Bước 2 — `Occlusion & Viewpoint Gate` (Cổng kiểm tra ngoại lệ bắt buộc):**
     - Đối chiếu tập điểm mốc bắt buộc (`required_landmarks`) theo từng bài tập trong `biomechanics_config.json`.
     - Nếu `visibility < min_visibility` kéo dài vượt ngưỡng thời gian ngắn (ví dụ `> 0.25 s`), tọa độ khớp rơi ra sát/ngoài biên ảnh, hoặc góc hình chiếu suy biến không đủ cơ sở hình học (ví dụ: không chấm riêng tiêu chí *Knee Valgus* khi góc quay là ngang thuần 90°) $\rightarrow$ trả về trạng thái `UNASSESSABLE` (`"Không thể đánh giá"` kèm lý do cụ thể như *"Khuất khớp cổ chân"* / *"Góc quay không đủ dữ liệu mặt phẳng trán"*), tạm dừng cập nhật pha để **không đoán bừa**.
   - **Bước 3 — `Signal Filtering` (Hỗ trợ cờ Ablation):**
     - Tham số hóa `filter_mode` gồm 3 chế độ ngay trong engine: `"one_euro"` (mặc định), `"ema"` (lọc trung bình trượt mũ cố định để đối chứng) và `"none"` (tín hiệu thô).
     - Tự động đặt lại (reset) bộ nhớ bộ lọc khi điểm mốc vừa khôi phục sau khoảng mất dấu.
   - **Bước 4 — `Isotropic Feature Extraction`:** Quy đổi tọa độ theo kích thước khung hình thực `(W, H)` chống méo tỷ lệ `16:9` / `9:16`, tính góc khớp và độ lệch trục sinh cơ học.
   - **Bước 5 — `Repetition Counter & Fault Evaluator` (Hỗ trợ cờ Ablation):**
     - Tham số hóa `counter_mode` gồm 2 chế độ: `"fsm"` (`FSM 5 pha có trễ` — mặc định) và `"simple_threshold"` (cắt ngưỡng đơn không có pha trễ để chạy Ablation Mục `4.3`).
     - Kết thúc mỗi chu kỳ, gán nhãn rep vào đúng 1 trong 3 trạng thái: `VALID` (`Đạt`), `FAULT` (`Lỗi` + danh sách mã lỗi vi phạm), hoặc `UNASSESSABLE` (`Không thể đánh giá` nếu mất dấu khớp trọng yếu ở pha đáy/đỉnh).
2. **Dọn dẹp kỹ thuật:** Bổ sung hàm tự dọn tệp video tạm quá hạn trong `server/processed/` và bỏ tài khoản admin mật khẩu mặc định viết cứng trong `server/database.py`.

---

### Giai đoạn 2: Mở rộng 03 Bài tập mới theo Kiến trúc Cấu hình chung (`exercises/` & `public/`)
1. **Chuẩn hóa cấu hình `core_ai/biomechanics_config.json` cho đủ 05 bài tập (Tổng 13 mã lỗi):**
   - **Nhóm Tầng 1 — Nòng cốt chuyên sâu (Giữ nguyên & rà soát cổng khuất khớp):**
     - `squat` (Đùi & Mông — khớp `11,12, 23–32`): 4 lỗi (`shallow_squat`, `forward_lean`, `knee_valgus` — có kiểm tra điều kiện góc chéo, `heel_rise`).
     - `pushup` (Ngực & Tay sau — khớp `11–16, 23,24, 27,28`): 3 lỗi (`shallow_pushup`, `hip_sag`, `hip_pike`).
   - **Nhóm Tầng 2 — Mở rộng theo cấu hình tham số chung (100% tay không, kế thừa trực tiếp `exercises/base_exercise.py`):**
     - `situp` (Cơ bụng — khớp `7,8, 11,12, 23–30`): Góc điều khiển FSM là góc gập thân `Vai–Hông–Gối`; bắt đúng 2 lỗi phẳng dọc: `incomplete_rom` (gập thân chưa đạt ngưỡng đỉnh) và `foot_lift` (nhấc bàn chân rời sàn lấy đà).
     - `pike_pushup` (Cơ vai — khớp `11–16, 23,24, 27,28`): Góc điều khiển FSM là góc gập khuỷu `Vai–Khuỷu–Cổ tay` trong tư thế gập hông chữ V ngược (`Vai–Hông–Cổ chân` giữ trong vùng `~75°–115°`); bắt đúng 2 lỗi phẳng dọc: `shallow_pike_pushup` (hạ khuỷu chưa đủ sâu) và `collapsed_hip_angle` (duỗi tuột góc hông / sụp tư thế chữ V biến thành chống đẩy thường).
     - `good_morning` (Cơ lưng — `Bodyweight Good Morning`, khớp `7,8, 11,12, 23–28`): Góc điều khiển FSM là góc gập bản lề hông `Vai–Hông–Gối` với khớp gối giữ gần cố định (`150°–175°`); bắt đúng 2 lỗi phẳng dọc: `incomplete_hip_hinge` (gập thân chưa đạt biên độ mục tiêu) và `excessive_knee_flexion` (khuỵu gối sâu `< 135°` biến thành Squat).
2. **Cập nhật API & UI tối giản:**
   - Đăng ký đủ 05 bài tập vào `GET /api/exercises`, `WS /ws/live` và `POST /api/upload-video`.
   - Giao diện `public/` chỉ giữ gọn 02 chế độ: **Phân tích Webcam trực tiếp** và **Phân tích & Xem lại Video theo từng rep**, hiển thị rõ 3 trạng thái màu (`Đạt` / `Lỗi + Mã lỗi` / `Không thể đánh giá + Lý do`).

---

### Giai đoạn 3: Thu thập, Chuẩn hóa & Gán nhãn Bộ dữ liệu (`118 video`)
1. **Tổ chức quay đồng bộ 2 camera (Góc ngang 90° & Góc chéo 45° tại `1280×720 @ 30 FPS`):**
   - Quay `08 tình nguyện viên` cho `Squat` & `Push-up` (`08 người × 2 bài × 2 góc = 32 video`, 10 rep/video = `320 rep`).
   - Quay `06 tình nguyện viên` (trong nhóm 08 người trên) cho `Sit-up`, `Pike Push-up`, `Bodyweight Good Morning` (`06 người × 3 bài × 2 góc = 36 video`, 8 rep/video = `288 rep`).
   - Quay `20 video` kịch bản ngoại lệ (`Exception Set`: che khuất khớp dưới/trên, lùi ra mép khung hình, góc chính diện 0°, đi lại/vẫy tay không tập).
   - Chốt danh sách `30 video` công khai (`15 Squat` + `15 Push-up` từ `QEVD-FIT-COACH` / `CFRep`) kèm mã băm SHA-256.
2. **Gán nhãn & Khóa phân chia tập dữ liệu (`ground_truth_manifest.json`):**
   - Ghi nhãn từng rep (`t_start`, `t_peak`, `t_end`, `gt_status`, `gt_faults`) và nhãn `split` cố định:
     - `split = "calibration"`: **20 video (`176 rep`)** của đúng **02 người tập đầu tiên** (`8 video` nòng cốt + `12 video` mở rộng) $\rightarrow$ dùng để chỉnh tham số `biomechanics_config.json`, xong khóa cứng.
     - `split = "test"`: **98 video** còn lại (`24 video` nòng cốt của 06 người + `24 video` mở rộng của 04 người + `20 video` ngoại lệ + `30 video` công khai) $\rightarrow$ chỉ dùng cho Giai đoạn 4 xuất số liệu Chương 4.

---

### Giai đoạn 4: Kịch bản Thực nghiệm Tự động xuất Số liệu & Biểu đồ Chương 4

Nâng cấp `evaluate_research.py` và `render_research_figures.py` theo quy trình **2 bước tách biệt** để đảm bảo tốc độ chạy lại dưới vài giây và công bằng tuyệt đối giữa các cấu hình:

- **Bước tiền xử lý thực nghiệm (`cache_landmarks.py`):** Chạy MediaPipe BlazePose 01 lần duy nhất trên toàn bộ `98 video Test`, lưu chuỗi 33 landmarks thô theo từng frame kèm thời gian suy luận (`blazepose_ms`) ra thư mục cache `.npz`/`.json`.
- **Bộ 03 kịch bản đánh giá tự động đọc từ cache (Khớp 1-1 với Mục `4.2`, `4.3`, `4.4` của báo cáo):**

| Kịch bản Script | Tiểu mục Chương 4 | Cấu hình chạy & Đầu vào | Bảng số liệu (CSV/Markdown) & Biểu đồ (PNG/PDF) xuất ra tự động |
| :--- | :---: | :--- | :--- |
| **Kịch bản 1: Đánh giá Đếm rep & Phát hiện lỗi** | **Mục `4.2`** | Chạy cấu hình chuẩn (`1€ Filter + FSM + Occlusion Gate`) trên `48 video Test` tự quay (cả 5 bài) và `30 video` công khai (Squat, Push-up). | • **Bảng 4.1:** `MAE`, `Exact Acc`, `OBO Acc`, `Rep Event Precision/Recall/F1` ($\pm 0.5\text{ s}$) cho từng bài trong 5 bài tập (tách riêng tập tự quay và tập công khai ngoài miền).<br>• **Bảng 4.2:** `Precision`, `Recall`, `F1-score` cho toàn bộ **13 mã lỗi kỹ thuật** và `Macro-F1` theo từng bài tập.<br>• **Hình 4.1:** Ma trận nhầm lẫn (`Confusion Matrix`) chi tiết của Squat và Push-up. |
| **Kịch bản 2: Ablation Study (`1€ Filter` & `FSM`)** | **Mục `4.3`** | Chạy ma trận tổ hợp trên tập Test của **02 bài nòng cốt (`Squat`, `Push-up`)**:<br>1. `None + Simple Threshold`<br>2. `1€ + Simple Threshold`<br>3. `None + FSM 5 pha`<br>4. `EMA tĩnh + FSM 5 pha`<br>5. `1€ + FSM 5 pha` *(Đề xuất)* | • **Bảng 4.3 (Vai trò bộ lọc):** So sánh `None` vs `EMA tĩnh` vs `1€ Filter` qua `Jitter Index` (°/frame²), `%ΔJitter`, độ trễ đỉnh $\Delta t_{\text{peak}}$ (ms) và độ hụt biên độ đáy $\Delta\theta_{\text{peak}}$ (°).<br>• **Bảng 4.4 (Ma trận Ablation $2 \times 2$):** So sánh `MAE`, `Rep F1` và `Spurious Count Rate` (số lần đếm ảo/100 rep) khi bật/tắt `1€` và `FSM`.<br>• **Hình 4.2:** Đồ thị chồng đường cong góc khớp theo thời gian (`Raw` vs `EMA` vs `1€` cùng vạch chuyển pha `FSM`) trên 1 chu kỳ rep thực tế. |
| **Kịch bản 3: Góc quay, Ngoại lệ & Hiệu năng** | **Mục `4.4`** | • Cặp video đồng bộ `90° Ngang` vs `45° Chéo` trong `48 video Test` bài tập.<br>• `20 video` tập ngoại lệ/khuất khớp.<br>• Benchmark thời gian thực thi trên luồng video `720p` & `640×360`. | • **Bảng 4.5 (Đối sánh góc quay):** So sánh cặp `90°` vs `45°` về `MAE`, `Macro-F1`, `mean visibility` khớp xa và `Rejection Rate` theo từng bài tập.<br>• **Bảng 4.6 (Kiểm định `"Không thể đánh giá"`):** `Rejection Rate` trên video đủ điều kiện so với `True Rejection Recall` và `False-Guess Rate` trên `20 video` ngoại lệ.<br>• **Bảng 4.7 (Hiệu năng):** Trung bình & phân vị P95 của `FPS`, `BlazePose Latency (ms/frame)` và `Math + 1€ + FSM Latency (ms/frame)`. |
