# STREAK.FIT — Hệ thống phân tích và đánh giá hoạt động thể chất bằng AI
### *Real-Time Computer Vision & Biomechanical Assessment System*

**Bản thực nghiệm v2.2.** Xem [báo cáo đối chứng và phân tích lỗi](docs/BAO_CAO_THUC_NGHIEM_V22.md). Mục tiêu 60 FPS phụ thuộc thiết bị và chế độ xử lý. Dùng kết quả đo đi kèm để trình bày hiệu năng thực tế.

**Cải tiến lõi và gán nhãn độc lập.** Xem [đối chứng neo cổ tay và quy trình xác thực từng lỗi](docs/XAC_THUC_CORE.md).

**Kiểm chứng mở rộng trên video công khai.** Xem [kết quả theo bài tập và góc quay](docs/CORE_READINESS.md).

**Huấn luyện lõi độc lập.** Xem [dữ liệu, đối chứng theo người tập và lệnh chấm video](docs/CORE_FORM_TRAINING.md).

**Kiểm chứng theo rep.** Xem [đánh giá góc quay, sai số đếm và các trường hợp chưa đủ dữ liệu](docs/CORE_READINESS.md).

- **Đề án tốt nghiệp ngành:** Công nghệ thông tin
- **Sinh viên thực hiện:** Lê Ngọc Minh — Lớp CNTT 17-02 (MSSV: 1771020471)
- **Giảng viên hướng dẫn:** Thầy Lê Trung Hiếu

---

## Phân tích trực tiếp qua webcam

Chạy `python run_server.py` để mở bản demo tại [localhost:8000/demo](http://localhost:8000/demo). Chọn **Squat** hoặc **Hít đất** và bật camera. Đặt một người trong khung hình, ưu tiên góc ngang và giữ những khớp cần chấm trong ảnh. Studio vẽ khung xương, hiển thị số rep đạt, rep lỗi kèm lý do và rep chưa đủ dữ liệu để chấm. Khi mất dấu, đưa người tập vào khung và bấm **Chọn lại người tập** để tiếp tục với số rep đã hoàn tất. Mở **Video kiểm thử** để tải một clip, xem video gắn khung xương và đối chiếu lỗi theo từng lần lặp.

## 1. Điểm Nổi Bật Của Kiến Trúc Hệ Thống (v5.1)

1. **Dual-Engine (WebGL trong trình duyệt + Python FastAPI):**
   - Trích xuất **33 điểm mốc giải phẫu** (*MediaPipe BlazePose*) trực tiếp trên GPU trình duyệt (có `engine.getPerformanceReport()` đo FPS và độ trễ p50/p95 thực tế), bảo mật tuyệt đối luồng video cá nhân, kèm cơ chế tự động chuyển sang Binary WebSocket (`/ws/live`) khi thiết bị không hỗ trợ WebGL.
2. **Toán Học Không Gian Đẳng Hướng, Lọc `1€ Filter` & Hợp Nhất Song Phương Mượt:**
   - Triệt tiêu biến dạng góc chiếu trên mọi tỷ lệ khung hình (`16:9`, `4:3`, `9:16`), lọc thích nghi `1€ Filter` hiệu chuẩn thang `[0, 1]` (`min_cutoff=1.35 Hz, beta=6.0`) kết hợp **Hợp nhất song phương Softmax** + **Chặn vận tốc góc phi vật lý (`450°/s`)** và **Shared Config** (`core_ai/biomechanics_config.json`) đồng nhất 100% Python ↔ JavaScript.
3. **Máy Trạng Thái Sinh Cơ Học 5 Pha (NSCA / IPF / ACSM) & Chống Gian Lận Đa Tầng:**
   - **Squat:** Kiểm định độ sâu góc gối `≤ 95°` (dung sai `98.5°`), góc nghiêng thân `≤ 45°`, phát hiện chụm gối (*Knee Valgus*) và khóa tư thế đứng gốc chống ngồi ghế.
   - **Push-up:** Kiểm định độ sâu khuỷu tay `≤ 95°`, trục thẳng cơ thể `Vai–Hông–Chân ≥ 145°` và neo cố định bàn tay trên sàn (*Wrist Floor-Anchor*) chống ngồi vẫy tay trước webcam.
4. **Bộ Khung Lõi Độc Lập Giao Diện (`UI-Agnostic Core SDK & Universal UI Adapter`):**
   - Tách rời 100% lõi AI (`public/core/pose_engine.js`, `core_ai/engine.py`) khỏi HTML/CSS DOM; tự động khớp mọi giao diện mới qua `public/core/ui_adapter.js`.

---

## 2. Cấu Trúc Thư Mục & Tài Liệu Đồ Án

- **`core_ai/`**: Bộ khung Python Core (`engine.py`, `pose_detector.py`, `geometry.py`, `one_euro_filter.py`).
- **`exercises/`**: Máy trạng thái hữu hạn 5 pha cho các bài tập (`base_exercise.py`, `squat.py`, `pushup.py`).
- **`public/core/`**: Bộ SDK 60 FPS WebGL GPU độc lập giao diện (`pose_engine.js`) và cầu nối tự khớp DOM (`ui_adapter.js`).
- **`public/`**: Giao diện Web Dashboard, Phòng phân tích tư thế, Xếp hạng ELO, Đa ngôn ngữ (`index.html`, `app.js`, `i18n.js`) & mô hình MediaPipe WASM/TFLite ngoại tuyến (`public/mediapipe/`).
- **`server/`**: Máy chủ FastAPI, WebSocket, Xuất video H.264 gắn HUD (`video_processor.py`), Huấn luyện viên Groq AI (`ai_coach.py`) & Gamification (`gamification.py`).
- **`docs/`**: **Hồ sơ tài liệu học thuật & kỹ thuật phục vụ bảo vệ Đồ án:**
  - [`docs/DE_CUONG_DO_AN_TOT_NGHIEP.md`](docs/DE_CUONG_DO_AN_TOT_NGHIEP.md) & [`docs/De_cuong_Do_an_tot_nghiep_STREAKFIT.docx`](docs/De_cuong_Do_an_tot_nghiep_STREAKFIT.docx): Đề cương Đồ án tốt nghiệp 13 mục chuẩn mẫu Khoa CNTT – Đại học Đại Nam (bản Markdown & bản Word sẵn sàng nộp).
  - [`docs/BAO_CAO_DO_AN_KHOA_HOC.md`](docs/BAO_CAO_DO_AN_KHOA_HOC.md): Báo cáo Đồ án tốt nghiệp 5 chương đồng bộ 1:1 với Đề cương Khoa CNTT (cập nhật đầy đủ số liệu đối chứng v2.2–v2.3).
  - [`docs/DONG_GOP_VA_ON_BAO_VE.md`](docs/DONG_GOP_VA_ON_BAO_VE.md): Tổng hợp 4 đóng góp cốt lõi & bộ 10 câu hỏi phản biện Hội đồng.
  - [`docs/BENCHMARK_REPORT.md`](docs/BENCHMARK_REPORT.md): Báo cáo đánh giá định lượng, Ablation Study & đồng nhất Python ↔ JS.
  - [`docs/BENCHMARK_REPORT_QEVD_AND_REAL.md`](docs/BENCHMARK_REPORT_QEVD_AND_REAL.md): Báo cáo thực nghiệm trên bộ dữ liệu công khai Qualcomm `QEVD-FIT-COACH` (13 video thật) & tập đa góc quay.
  - [`docs/BIOMECHANICS_SPECIFICATION.md`](docs/BIOMECHANICS_SPECIFICATION.md): Đặc tả chi tiết toàn bộ công thức, ngưỡng góc khớp, điểm kỹ thuật và METs.
  - [`docs/CORE_FRAMEWORK_UI_GUIDE.md`](docs/CORE_FRAMEWORK_UI_GUIDE.md): Hướng dẫn tích hợp và thay đổi giao diện với Core SDK.
  - [`docs/SRS_StreakFit_System.md`](docs/SRS_StreakFit_System.md): Đặc tả yêu cầu phần mềm hệ thống (SRS).

---

## 3. Hướng Dẫn Cài Đặt & Chạy Hệ Thống

### Bước 1: Cài đặt thư viện Python
```bash
pip install -r requirements.txt
```
*(Tùy chọn: Sao chép `.env.example` thành `.env` và điền `GROQ_API_KEY` nếu muốn bật tư vấn giáo án qua Groq LLM; nếu để trống, hệ thống tự động dùng bộ suy diễn sinh cơ học nội bộ).*

### Bước 2: Khởi động Web App
```bash
python run_server.py
```

### Đánh giá định lượng, Đối chiếu Python ↔ JS & Ablation Study
```bash
# Chạy trên bộ dữ liệu mô phỏng (kèm Ablation 1€ vs EMA, hiệu năng CPU & đối chiếu Python-JS)
python evaluate_benchmark.py --synthetic --ablation --perf --parity

# Chạy trên tập video thực tế đã gán nhãn (copy ground_truth.example.json -> ground_truth.json)
python evaluate_benchmark.py --ground-truth datasets_benchmark/ground_truth.json --ablation --perf
```
- Truy cập trên máy tính: **`http://localhost:8000`**

### Bước 3: Chạy bộ kiểm thử tự động Core AI, Đối chiếu Python ↔ JS & Bảo mật
```bash
python test_pipeline.py
python test_parity_py_js.py
python test_server_security.py
python test_research.py
```

### Tái lập thực nghiệm v2.2

```bash
python datasets_benchmark/fetch_research_data.py
python datasets_benchmark/build_research_manifest.py
python evaluate_research.py
python evaluate_sampling_rate.py
python render_research_figures.py
```

- Lệnh tải dùng danh sách nguồn có kích thước và SHA-256 đã ghi. Video và tệp nhãn nguồn nằm trong `research_data/`, ngoài thư mục video tĩnh của ứng dụng.
- `evaluate_research.py` chia sẻ các điểm khớp đầu vào cho từng cấu hình trên một clip. Kết quả biên thời gian, lần đếm thừa và lần bỏ sót nằm trong `docs/RESEARCH_RESULTS.json`.
- Để đo webcam giả lập và tải video qua Chrome trên Windows, chạy:

```bash
node measure_browser.mjs research_data/cfrep_sources/squat_side_m1_12_0.mp4
```

### Tái lập đối chứng mở rộng

```bash
python datasets_benchmark/fetch_research_data.py
python datasets_benchmark/fetch_research_data.py --lock datasets_benchmark/hardening_sources.json
python datasets_benchmark/fetch_research_data.py --lock datasets_benchmark/kaggle_pushup_source.json
python -m zipfile -e research_data/kaggle_pushup.zip research_data/kaggle_pushup_sources
python build_validation_manifest.py
python cache_validation_poses.py --workers 2
python evaluate_cached_validation.py
```

Mỗi phương án xử lý cùng tập điểm khớp đã lưu và cùng mốc thời gian. Báo cáo tách phép đo phát hiện rep, nhãn đúng/sai của trọng tài và nhãn ở cấp clip. Các nhãn ở cấp clip không được dùng làm mốc cho từng rep.
