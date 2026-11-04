# STREAK.FIT Core AI & UI-Agnostic Framework (v2.0)

Tài liệu kỹ thuật mô tả kiến trúc đóng gói độc lập của hệ thống Thị giác máy tính & Sinh cơ học (**Core Biomechanics SDK**) tách rời hoàn toàn khỏi tầng Giao diện người dùng (**Auto-Matching UI Adapter**).

---

## 1. Kiến trúc 3 tầng độc lập (Zero UI Coupling)

```
┌─────────────────────────────────────────────────────────────────────────┐
│ TẦNG 1: CORE AI & BIOMECHANICS ENGINE (Độc lập 100% với HTML / CSS)     │
│  • Frontend GPU 60 FPS : public/core/pose_engine.js (StreakFitEngine)   │
│  • Backend Python      : core_ai/engine.py (BiomechanicsEngine)         │
│  • Xử lý tín hiệu      : Bộ lọc thích nghi vận tốc 1€ Filter + Reset    │
│  • Hình học đẳng hướng : Chuẩn hóa Aspect-Ratio (16:9, 4:3, 9:16 dọc)   │
│  • Chống gian lận      : Scale-Invariant Posture + Wrist Floor-Anchor   │
│  • Chuẩn lâm sàng      : NSCA / IPF (Squat) & ACSM (Push-up) 5-Pha FSM  │
└───────────────────────────────────┬─────────────────────────────────────┘
                                    │ Xuất gói chuẩn TelemetryFrame v2.0
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ TẦNG 2: UNIVERSAL AUTO-MATCH UI ADAPTER                                 │
│  • File: public/core/ui_adapter.js (StreakFitUIAdapter)                 │
│  • Tự động dò tìm phần tử theo `data-sf-*` HOẶC các ID truyền thống     │
│  • Tự đo chu vi SVG (`getTotalLength()`) cho mọi kích thước vòng tròn   │
│  • Tự đồng bộ `object-fit` & `scaleX(-1)` giữa `<video>` và `<canvas>`  │
│  • Tự lắng nghe `MutationObserver`: thay nóng HTML mà không mất trạng   │
│    thái đang tập hoặc gây lỗi `null` crash                              │
└───────────────────────────────────┬─────────────────────────────────────┘
                                    │ Tự động khớp (Auto-Bind)
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ TẦNG 3: BẤT KỲ GIAO DIỆN NÀO (HTML / Tailwind / Custom CSS / React)     │
│  • Chỉ cần gắn thuộc tính `data-sf-*` lên thẻ HTML bất kỳ               │
│  • Hoặc dùng biến CSS động: `--sf-reps`, `--sf-progress-pct`, ...       │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Cách thay Giao diện (UI) mới mà không bao giờ lỗi

Khi thay đổi thiết kế giao diện HTML/CSS, bạn **không cần sửa bất kỳ dòng code mô hình nào**. Chỉ cần đặt các thuộc tính `data-sf-*` lên giao diện mới:

### Khung Camera & Khung xương
| Thuộc tính HTML | Vai trò tự động |
| :--- | :--- |
| `data-sf-root` | Khung gốc nhận biến CSS động (`--sf-*`) và trạng thái `data-sf-state` |
| `data-sf-video` | Thẻ `<video>` nhận luồng webcam 60 FPS |
| `data-sf-canvas` | Thẻ `<canvas>` tự căn khớp tỷ lệ khung hình & vẽ khung xương |
| `data-sf-overlay="calibration"` | Lớp phủ đếm ngược chuẩn bị 3–2–1–GO! |

### Hiển thị thông số thời gian thực (`data-sf-bind="..."`)
| Giá trị `data-sf-bind` | Dữ liệu hiển thị |
| :--- | :--- |
| `reps` | Số lần lặp (Valid Reps) hợp lệ |
| `reps_slash` | Mục tiêu dạng `/ 15` |
| `reps_left` | Số lần lặp còn lại |
| `reps_completed` | Nhãn tổng kết `Đã hoàn thành: X/Y` |
| `progress_pct` | Phần trăm hoàn thành mục tiêu số rep (`0%` – `100%`) |
| `form_score` | Điểm kỹ thuật sinh cơ học thời gian thực (`0%` – `100%`) |
| `score_title` | Tiêu đề đánh giá chất lượng kỹ thuật động |
| `score_desc` | Gợi ý sinh cơ học động theo bài tập đang chọn |
| `primary_angle` | Góc khớp chính thời gian thực (`Góc gối` hoặc `Góc khuỷu`) |
| `torso_angle` | Góc nghiêng lưng / trục thẳng cơ thể Plank |
| `fps` | Tốc độ khung hình & độ trễ suy luận (`8.2ms \| 60 FPS (GPU)`) |
| `timer` | Đồng hồ phiên tập (`MM:SS`) |
| `elo_preview` | Điểm ELO dự kiến nhận được (`+28 ELO`) |
| `state_prefix` | Nhãn trạng thái FSM (`[ĐỘ SÂU ĐẠT CHUẨN]`, `[CẢNH BÁO KỸ THUẬT]`, ...) |
| `feedback` | Lời nhắc huấn luyện viên AI theo thời gian thực |

### Thanh tiến độ & Nút điều khiển tự động
| Thuộc tính HTML | Vai trò tự động |
| :--- | :--- |
| `data-sf-ring="progress"` | Tự cập nhật vòng tròn tiến độ số Reps cho mọi thẻ SVG `<circle>`, `<path>` hoặc `div` CSS |
| `data-sf-ring="form_score"` | Tự cập nhật vòng tròn Điểm kỹ thuật (`0–100%`, tự đổi màu Xanh / Vàng / Đỏ theo chất lượng form) |
| `data-sf-segments="reps"` | Tự sinh vạch chia tiến độ theo số Reps mục tiêu (tương thích cả `flex` và `grid`) |
| `data-sf-bar="primary_angle"` | Thanh đo góc khớp chính trực quan (`width: 0%..100%`) |
| `data-sf-bar="torso_angle"` | Thanh đo góc trục lưng / thân người |
| `data-sf-action="toggle-camera"` | Nút Bật / Tắt Camera |
| `data-sf-action="recalibrate"` | Nút Hiệu chuẩn lại 3 giây |
| `data-sf-action="select-exercise" data-sf-exercise="squat\|pushup"` | Nút chuyển đổi bài tập |

---

## 3. Mở rộng bài tập mới không cần sửa Core

- **Trên Python (`core_ai/engine.py`):**
  ```python
  engine = BiomechanicsEngine()
  engine.register_exercise("lunge", LungeEvaluator)
  ```
- **Trên Browser JS (`public/core/pose_engine.js`):**
  ```javascript
  window.streakFitEngine.registerExercise('lunge', new LungeBiomechanicsEvaluator());
  ```
