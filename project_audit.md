# PROJECT AUDIT — STREAK.FIT (`streakfit-v2.2`)

> Phạm vi khảo sát: mã nguồn hiện hành tại `streakfit-v2.2/`, thư mục gốc `AI_Physical/` (bỏ qua `_archive_v1/`, `node_modules`, `.git`, `__pycache__`, assets/ảnh, file lock) và các tài liệu đề cương hiện có.

---

## 1. Tech Stack & Kiến trúc tổng thể

| Thành phần | Công nghệ / Thư viện | Vai trò thực tế trong hệ thống |
| :--- | :--- | :--- |
| **Frontend** | HTML5, CSS3, Vanilla JS (ES6+), HTML5 Canvas, Web Speech API | SPA giao diện Dashboard, Studio webcam, Video kiểm thử, Bảng xếp hạng, Admin; render skeleton & HUD; đọc nhắc lỗi bằng giọng nói (`speechSynthesis`). |
| **Client AI Engine** | MediaPipe BlazePose (WebGL/WASM offline tại `public/mediapipe/`), `public/core/pose_engine.js`, `ui_adapter.js` | Trích xuất 33 keypoints trên GPU trình duyệt, lọc `1€ Filter`, chuẩn hóa đẳng hướng, FSM 5 pha đếm rep & chấm lỗi độc lập DOM. |
| **Backend** | Python 3.12, FastAPI (`>=0.115.0`), Uvicorn (`>=0.30.0`), WebSockets (`>=13.0`), Pydantic (`>=2.0.0`) | REST API, WebSocket `/ws/live` dự phòng (nhận binary JPEG từ client), xác thực HMAC token, xử lý video nền. |
| **Server AI & Video** | `mediapipe` (`>=0.10.14,<0.10.30`), `opencv-python` (`>=4.10.0`), `numpy` (`>=1.26.0`), `imageio-ffmpeg` (`>=0.5.1`) | Chạy `BiomechanicsEngine` phía server cho upload video & WS fallback; vẽ góc/HUD và transcode H.264 qua `ffmpeg`. |
| **Database** | SQLite (`streakfit-v2.2/database/streak_fit.db`), file JSON phụ (`user_state.json`, `email_config.json`) | Lưu người dùng, OTP, lịch sử tập, sự kiện/thử thách; cấu hình SMTP và state dự phòng. |
| **Dịch vụ / API ngoài** | Groq Chat Completions API (`qwen/qwen3.8-27b`, tùy chọn qua `GROQ_API_KEY`), SMTP (`smtplib`) | Sinh đánh giá thể trạng & giáo án 4 bước (có fallback rule-based nếu thiếu key); gửi email OTP xác thực/quên mật khẩu. |
| **Kiểm thử & Benchmark** | Python `unittest`, Node.js (`measure_browser.mjs`, `test_studio_live.mjs`), `scipy` (training) | Kiểm thử pipeline, parity Python ↔ JS, bảo mật API, benchmark trên dữ liệu tổng hợp & video công khai (CFRep, QEVD, Kaggle, Mendeley). |

---

## 2. Cấu trúc thư mục chính

- `streakfit-v2.2/`: Mã nguồn chính của hệ thống v2.2 (server, core AI, frontend, kiểm thử, thực nghiệm).
- `streakfit-v2.2/core_ai/`: Lõi toán học hình học 2D/3D, bộ lọc `1€ Filter`, `PoseDetector` (Torso-Lock), `BiomechanicsEngine` và `biomechanics_config.json` dùng chung.
- `streakfit-v2.2/exercises/`: Máy trạng thái 5 pha và bộ chấm lỗi sinh cơ học (`base_exercise.py`, `squat.py`, `pushup.py`, `squat_technique.py`).
- `streakfit-v2.2/server/`: Máy chủ FastAPI (`app.py`), SQLite (`database.py`), HMAC auth (`auth_token.py`), gamification (`gamification.py`), video H.264 (`video_processor.py`), Groq coach (`ai_coach.py`), SMTP (`email_service.py`).
- `streakfit-v2.2/public/`: Giao diện web (`index.html`, `app.js`, `i18n.js`, `style.css`), Core SDK JS (`public/core/pose_engine.js`, `ui_adapter.js`) và MediaPipe WASM/TFLite offline.
- `streakfit-v2.2/models/`: Các mô hình/tham số đã huấn luyện (`core_form_mendeley_v3.json`, `squat_rep_cfrep.json`, `squat_rep_v2_kaggle.joblib`).
- `streakfit-v2.2/datasets_benchmark/`: Script tải, tạo manifest SHA-256 và bộ video mẫu (`squat/`, `pushup/`, `annotation_work/`).
- `streakfit-v2.2/research_data/`: Dữ liệu thực nghiệm, clip review trực quan và kết quả đối chiếu trong quá trình nghiên cứu.
- `streakfit-v2.2/notebooks/`: Các Jupyter notebook và script huấn luyện/đánh giá trên Kaggle & bộ replay.
- `streakfit-v2.2/docs/`: Đề cương, báo cáo đồ án, báo cáo benchmark, đặc tả SRS/sinh cơ học và kết quả JSON/CSV.
- `_archive_v1/`: Phiên bản cũ (v1) được lưu trữ lại, không tham gia chạy v2.2.

---

## 3. Kiểm kê chức năng trong code thực tế

### Đã hoàn thiện / chạy thật
- **Nhận diện & chấm kỹ thuật thời gian thực (Webcam + WebGL / WS Fallback):** Trích xuất 33 điểm mốc BlazePose, lọc `1€ Filter`, hợp nhất góc hai bên Softmax + chặn slew rate `450°/s`, khóa người tập chính (`PoseTargetLock`), chuyển đổi 2D/3D theo góc quay, đếm rep qua FSM 5 pha và phân loại 3 mức (đạt / lỗi kèm lý do / chưa đủ dữ liệu) cho **Squat** và **Push-up** (`public/core/pose_engine.js`, `core_ai/`, `exercises/`).
- **Chống gian lận & bắt lỗi chuyên sâu:** Squat kiểm tra độ sâu gối, đổ lưng (`torso_lean_max`), chụm gối (`Knee Valgus`), nhấc gót (`heel_rise`), khóa tư thế đứng gốc chống ngồi ghế; Push-up kiểm tra độ sâu khuỷu, trục plank `Vai–Hông–Chân`, neo cổ tay trên sàn (`Wrist Floor-Anchor`) chống vẫy tay.
- **Tải video & xuất video gắn khung xương:** `/api/upload-video` và `/api/analyze-benchmark` chạy `process_video_file` bằng OpenCV + `BiomechanicsEngine`, vẽ skeleton/HUD và encode H.264 qua `imageio-ffmpeg`.
- **Đồng bộ cấu hình & Parity Python ↔ JS:** Dùng chung ngưỡng từ `core_ai/biomechanics_config.json` (đồng bộ sang `pose_engine.js`), có script `test_parity_py_js.py` kiểm chứng.
- **Xác thực & Quản trị cơ bản:** Đăng ký, OTP email (có fallback dev khi `ALLOW_DEV_OTP_FALLBACK=1`), đăng nhập PBKDF2-SHA256 + HMAC token (`auth_token.py`), cập nhật hồ sơ, đổi mật khẩu, quản lý sự kiện/thử thách (admin CRUD).
- **Giáo án & AI Coach:** Giáo án 7 ngày cố định (`CURRICULA` trong `gamification.py`), đánh giá BMI + sinh micro-circuit 4 bước qua Groq API hoặc rule-based fallback (`ai_coach.py`), phản hồi giọng nói qua `window.speechSynthesis`.
- **Bộ kiểm thử & tái lập thực nghiệm:** `test_pipeline.py`, `test_parity_py_js.py`, `test_server_security.py`, `test_core_form.py`, `test_pose_target.py`, `test_research.py`, `evaluate_research.py`, `measure_browser.mjs`.

### Mới làm khung / dùng dữ liệu giả (mock) / đang dở dang
- **Bảng xếp hạng (Leaderboard):** `GLOBAL_TOP_100_DATA`, `FRIENDS_COMPETITORS`, `WEEKLY_COMPETITORS` trong `server/gamification.py` là dữ liệu giả lập viết cứng (hardcode); chỉ chèn thêm đúng người dùng hiện tại từ SQLite, không xếp hạng giữa các tài khoản thật với nhau, và trường `form_score` của `user_entry` đang gán cứng `96.0`.
- **Các mô hình ML trong `models/`:** Đã có script train và artifact (`core_form_mendeley_v3.json`, `squat_rep_cfrep.json`, `squat_rep_v2_kaggle.joblib`), nhưng chưa được tích hợp vào luồng chạy chính của `server/` hay `public/`; hệ thống thực tế vẫn chạy hoàn toàn bằng luật sinh cơ học + FSM.
- **Quản lý file `user_state.json`:** `STATE_FILE` vẫn tồn tại trong `gamification.py` dù dữ liệu chính đã chuyển sang SQLite (`streak_fit.db`).

### Thiếu hoặc có dấu hiệu lỗi logic rõ rệt
- **Lỗ hổng IDOR trên API đọc dữ liệu người dùng:** Các endpoint `GET /api/user-state`, `GET /api/user/monthly-activity`, `GET /api/user/workout-history` trong `server/app.py` nhận `user_id` hoặc `email` qua query string nhưng **không** dùng `Depends(get_current_user)`, cho phép truy vấn thông tin/lịch sử của bất kỳ người dùng nào (hoặc rơi về user mặc định khi thiếu tham số).
- **Upload & xử lý video không yêu cầu xác thực và thiếu dọn dẹp:** `POST /api/upload-video` (giới hạn 150 MB) và `POST /api/analyze-benchmark` không yêu cầu đăng nhập; thư mục `server/processed/` lưu file `*_analyzed.mp4` mà không có cơ chế TTL/dọn dẹp tự động.
- **Thiếu ràng buộc khóa ngoại trong SQLite:** Bảng `workouts` và `user_events` có `user_id`, `event_id` nhưng không khai báo `FOREIGN KEY` trong `CREATE TABLE`.
- **Thông tin tài khoản admin mặc định viết cứng trong code:** `server/database.py` tự động seed `admin@streak.fit` / `streakfit123` khi khởi tạo DB nếu chưa tồn tại.

---

## 4. Dữ liệu & API cốt lõi

### Cơ sở dữ liệu SQLite (`streakfit-v2.2/database/streak_fit.db`)
| Bảng | Vai trò chính | Quan hệ / Ghi chú |
| :--- | :--- | :--- |
| `users` | Hồ sơ người dùng, mật khẩu PBKDF2, ELO, rank tier, streak, mục tiêu ngày, cấu hình voice/alert, chỉ số cơ thể (`age`, `height_cm`, `weight_kg`, `gender`), `custom_circuit_json` | Bảng trung tâm; chứa cả tài khoản `athlete` và `admin`. |
| `otp_codes` | Lưu mã OTP 6 số (`register` / `forgot_password`), thời hạn `expires_at`, trạng thái `used` | Liên kết logic qua `email` (không có FK). |
| `workouts` | Nhật ký buổi tập: `exercise`, `reps`, `invalid_reps`, `form_score`, `calories`, `created_at` | Tham chiếu logic `user_id -> users.id` (chưa khai báo FK). |
| `events` | Danh sách giải đấu/thử thách: `exercise`, `target_reps`, `min_form_score`, `reward_elo`, `reward_xp`, `start_date`, `end_date`, `is_active` | Bảng cấu hình thử thách do Admin quản lý. |
| `user_events` | Tiến độ tham gia thử thách của user: `progress_reps`, `form_score`, `is_completed`, `completed_at` | Tham chiếu logic `user_id -> users.id`, `event_id -> events.id`, ràng buộc `UNIQUE(user_id, event_id)`. |

### Các nhóm Endpoint / Service chính (`server/app.py`)
- **UI & Static:** `GET /`, `GET /demo`, mount `/static`, `/processed`, `/benchmarks`.
- **Auth & Security:** `POST /api/auth/register`, `/verify-email`, `/login`, `/forgot-password-request`, `/forgot-password-verify`, `/resend-otp`.
- **User, Gamification & Plans:** `GET /api/user-state`, `/api/rank-tiers`, `/api/leaderboard`, `/api/user/monthly-activity`, `/api/user/workout-history`; `POST /api/toggle-alert`, `/api/end-workout`, `/api/plans/select`, `/api/plans/select-day`, `/api/user/events/join`, `/api/settings/update-profile`, `/api/settings/change-password`.
- **AI Coach:** `POST /api/ai/generate-assessment` (Groq LLM hoặc fallback).
- **Pose Analysis & Video:** `GET /api/exercises`, `GET /api/benchmark-samples`, `POST /api/analyze-benchmark`, `POST /api/upload-video`, `WS /ws/live`.
- **Admin & SMTP:** `GET/POST /api/settings/smtp-config`, `POST /api/settings/test-smtp`, `GET /api/admin/system-stats`, `GET/POST/DELETE /api/admin/events*`.

---

## 5. Tóm tắt đề cương hiện tại

Trong workspace có **2 phiên bản đề cương** của cùng sinh viên Lê Ngọc Minh (1771020471):
1. **Bản rút gọn tại gốc (`De_cuong_DATN_LeNgocMinh.docx`):**
   - **Cấu trúc:** Các mục đề cương chuẩn + dự kiến **4 chương** báo cáo, kế hoạch **12 tuần** (GVHD: TS. Lê Trung Hiếu).
   - **Cam kết:** Tập trung vào bài toán cốt lõi — tầng theo dõi tư thế MediaPipe 33 điểm mốc (`1€ Filter`, chuẩn hóa đẳng hướng, khóa người tập), máy trạng thái chấm từng rep Squat & Push-up (đạt / lỗi kèm lý do / chưa đủ dữ liệu), web 2 luồng (webcam trực tiếp + kiểm thử video xem lại từng rep), kiểm chứng định lượng theo từng rep và đo độ trễ webcam.
2. **Bản mở rộng trong docs (`streakfit-v2.2/docs/DE_CUONG_DO_AN_TOT_NGHIEP.md` & `.docx`):**
   - **Cấu trúc:** **13 mục**, dự kiến báo cáo **5 chương**, kế hoạch **10 tuần** (01/10/2026 – 15/12/2026).
   - **Cam kết bổ sung:** Kiến trúc Dual-Engine (WebGL trình duyệt + Python FastAPI/WebSocket) tách rời UI, đồng nhất 100% Python ↔ JS từ 1 file config, đọc lỗi bằng giọng nói tiếng Việt, SQLite 5 bảng (OTP, lịch sử, ELO, streak, sự kiện), Groq LLM API, xuất video H.264, tiêu chí định lượng (F1 đếm rep `≥ 0.85` ở góc phù hợp, 0% false positive trên non-exercise, xử lý toán học `< 1 ms/frame`, WebGL `≥ 20 FPS` ở `640×360` trên GPU tích hợp).

---

## 6. Đối chiếu độ vênh (Gap Analysis)

### Đề cương có ghi nhưng code chưa làm (hoặc chưa đạt đầy đủ)
- **Cam kết ở bản mở rộng nhưng mới dừng ở mức khung/mô phỏng:** Bảng xếp hạng cạnh tranh thực tế giữa các người dùng (hiện dùng danh sách bot hardcode trong `gamification.py`).
- **Tích hợp mô hình học máy thực nghiệm:** Thư mục `models/` đã huấn luyện mô hình từ CFRep/Kaggle/Mendeley nhưng chưa được đưa vào luồng chạy chính của ứng dụng.
- **Đề cương bản rút gọn (4 chương) vs bản mở rộng (5 chương):** Hai file đề cương đang song song tồn tại với cấu trúc chương (4 vs 5) và tiến độ (12 tuần vs 10 tuần) khác nhau, dễ gây lệch khi đối chiếu với hội đồng.

### Code đã làm nhưng đề cương chưa nêu (hoặc nêu rất mờ)
- **Bản đề cương gốc (`De_cuong_DATN_LeNgocMinh.docx`)** chưa đề cập đến hệ thống tài khoản, OTP/SMTP, bảng xếp hạng ELO, streak/freeze, giáo án 7 ngày, Groq AI Coach, đa ngôn ngữ (`i18n.js`), trang Admin quản lý sự kiện và cơ chế `ui_adapter.js` (`data-sf-*`).
- **Tài liệu hóa & bộ test tự động sâu:** Trong code đã có `test_server_security.py`, `test_parity_py_js.py`, `evaluate_sampling_rate.py`, `render_research_figures.py`, `measure_browser.mjs` và nhiều báo cáo thực nghiệm (`XAC_THUC_CORE.md`, `CORE_READINESS.md`) vượt chi tiết mô tả trong đề cương.

### 3–5 điểm yếu kỹ thuật lớn nhất cần ưu tiên sửa nếu nâng cấp
1. **Bảo mật truy cập dữ liệu & endpoint nặng:** Cần gắn `Depends(get_current_user)` và kiểm tra quyền sở hữu cho `/api/user-state`, `/api/user/monthly-activity`, `/api/user/workout-history`; cân nhắc giới hạn/xác thực cho `/api/upload-video` và bỏ seed mật khẩu admin mặc định trong code.
2. **Trùng lặp logic giữa Python (`core_ai/`, `exercises/`) và JavaScript (`public/core/pose_engine.js` ~3.240 dòng):** Tuy có `biomechanics_config.json` chung và test parity, mọi thay đổi thuật toán vẫn phải sửa thủ công ở 2 ngôn ngữ, dễ phát sinh lệch hành vi khi mở rộng thêm bài tập.
3. **Dữ liệu giả lập ở Gamification & thiếu tính nhất quán trạng thái:** `GLOBAL_TOP_100_DATA` / `WEEKLY_COMPETITORS` là dữ liệu tĩnh, `form_score` bị gán cứng `96.0`, vẫn còn tàn dư `user_state.json` song song với SQLite.
4. **Ràng buộc toàn vẹn DB & dọn dẹp tài nguyên:** SQLite chưa khai báo `FOREIGN KEY` giữa `workouts`/`user_events` với `users`/`events`; thư mục `server/processed/` chưa có cơ chế tự động xóa video đã xử lý.
5. **Độ bao phủ bài tập & hướng khai thác `models/`:** Hệ thống mới hỗ trợ 2 bài tập (`squat`, `pushup`) và hoàn toàn dựa vào rule/FSM; các mô hình đã train trong `models/` chưa có pipeline nạp hoặc đánh giá kết hợp trong runtime.
