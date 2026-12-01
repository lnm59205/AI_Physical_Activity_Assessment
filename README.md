# STREAK.FIT — Hệ Thống Phân Tích và Đánh Giá Hoạt Động Thể Chất Bằng AI (60 FPS Biomechanics)
### *Real-Time Computer Vision & Biomechanical Assessment System*

- **Đề án tốt nghiệp ngành:** Công nghệ thông tin
- **Sinh viên thực hiện:** Lê Ngọc Minh — Lớp CNTT 17-02 (MSSV: 1771020471)
- **Giảng viên hướng dẫn:** Thầy Lê Trung Hiếu

---

## 1. Điểm Nổi Bật Của Kiến Trúc Hệ Thống (v5.1)

1. **Dual-Engine 60 FPS (Edge WebGL GPU + Python FastAPI Backend):**
   - Trích xuất **33 điểm mốc giải phẫu** (*MediaPipe BlazePose*) trực tiếp trên GPU trình duyệt với độ trễ `~16ms`, bảo mật tuyệt đối luồng video cá nhân, kèm cơ chế tự động chuyển sang Binary WebSocket (`/ws/pose`) khi thiết bị không hỗ trợ WebGL.
2. **Toán Học Không Gian Đẳng Hướng & Lọc Tín Hiệu Thích Nghi `1€ Filter`:**
   - Triệt tiêu biến dạng góc chiếu trên mọi tỷ lệ khung hình (`16:9`, `4:3`, `9:16`) và khử rung giật tọa độ khớp kèm cơ chế tự ngắt bóng ma khi che khuất (*Occlusion Reset*).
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
  - [`docs/BAO_CAO_DO_AN_KHOA_HOC.md`](docs/BAO_CAO_DO_AN_KHOA_HOC.md): Báo cáo thuyết minh Đồ án tốt nghiệp 5 chương chuẩn học thuật & IEEE.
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

### Bước 2: Khởi động Web App (60 FPS Studio + Dashboard)
```bash
python run_server.py
```

### Đánh giá định lượng & Ablation Study
```bash
# Chạy trên bộ dữ liệu mô phỏng (không cần video .mp4)
python evaluate_benchmark.py --synthetic --ablation --perf

# Chạy trên tập video thực tế đã gán nhãn (copy ground_truth.example.json -> ground_truth.json)
python evaluate_benchmark.py --ground-truth datasets_benchmark/ground_truth.json --ablation --perf
```
- Truy cập trên máy tính: **`http://localhost:8000`**

### Bước 3: Chạy bộ kiểm thử tự động Core AI & Anti-Cheat
```bash
python test_pipeline.py
```
