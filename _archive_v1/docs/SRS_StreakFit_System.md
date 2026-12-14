# ĐẶC TẢ YÊU CẦU PHẦN MỀM (SRS - SOFTWARE REQUIREMENTS SPECIFICATION)
## HỆ THỐNG PHÂN TÍCH VÀ ĐÁNH GIÁ HOẠT ĐỘNG THỂ CHẤT BẰNG THỊ GIÁC MÁY TÍNH (STREAKFIT AI)
### Standard: IEEE/ISO/IEC 29148:2018 Systems and Software Engineering — Life Cycle Processes — Requirements Engineering

---

**Thông tin đề tài đồ án tốt nghiệp:**
- **Tên đề tài:** Hệ thống phân tích và đánh giá hoạt động thể chất bằng thị giác máy tính (StreakFit Biomechanics AI)
- **Sinh viên thực hiện:** Lê Ngọc Minh - Lớp CNTT 17-02 (MSSV: 1771020471)
- **Giảng viên hướng dẫn:** Thầy Hiếu Lê
- **Phiên bản tài liệu:** 2.0.0 (Release Candidate)
- **Ngày lập:** Tháng 10/2026

---

## MỤC LỤC TỔNG QUAN
1. [CHƯƠNG 1: GIỚI THIỆU TỔNG QUAN (INTRODUCTION)](#chương-1-giới-thiệu-tổng-quan-introduction)
   - 1.1 Mục đích tài liệu
   - 1.2 Phạm vi sản phẩm (Product Scope)
   - 1.3 Thuật ngữ và từ viết tắt (Definitions & Acronyms)
   - 1.4 Bối cảnh và Tính cấp thiết của đề tài
   - 1.5 Tiêu chuẩn sinh cơ học & Thể thao tham chiếu
2. [CHƯƠNG 2: MÔ TẢ TỔNG QUAN HỆ THỐNG (OVERALL DESCRIPTION)](#chương-2-mô-tả-tổng-quan-hệ-thống-overall-description)
   - 2.1 Kiến trúc hệ thống tổng thể (System Architecture)
   - 2.2 Các tác nhân và vai trò người dùng (User Classes & Roles)
   - 2.3 Môi trường vận hành và cấu hình khuyến nghị
   - 2.4 Giả định và ràng buộc thiết kế
3. [CHƯƠNG 3: YÊU CẦU CHỨC NĂNG CHI TIẾT (FUNCTIONAL REQUIREMENTS)](#chương-3-yêu-cầu-chức-năng-chi-tiết-functional-requirements)
   - 3.1 Phân hệ 1: Thị giác máy tính & Động học thời gian thực (Computer Vision Engine)
   - 3.2 Phân hệ 2: Logic bài tập và Máy trạng thái hữu hạn (Exercise FSM & Form Assessment)
   - 3.3 Phân hệ 3: Trợ lý Huấn luyện viên AI Biomechanics (LLM AI Coach via Groq)
   - 3.4 Phân hệ 4: Cơ chế Gamification, Giáo án & Chuỗi kỷ luật (Gamification & Curricula)
   - 3.5 Phân hệ 5: Xác thực người dùng, Bảo mật & Dịch vụ OTP (Auth & Security)
   - 3.6 Phân hệ 6: Quản trị hệ thống & Quản lý giải đấu (Admin & Event Management)
4. [CHƯƠNG 4: YÊU CẦU PHI CHỨC NĂNG (NON-FUNCTIONAL REQUIREMENTS - NFR)](#chương-4-yêu-cầu-phi-chức-năng-non-functional-requirements---nfr)
   - 4.1 Hiệu năng và Độ trễ (Performance & Real-time Latency)
   - 4.2 Độ chính xác và Khả năng khử nhiễu (Accuracy & Robustness)
   - 4.3 Khả năng mở rộng và Tính module (Scalability & Modularity)
   - 4.4 Trải nghiệm người dùng và Đa ngôn ngữ (UI/UX & Accessibility)
   - 4.5 Độ tin cậy và An toàn dữ liệu (Reliability & Security)
5. [CHƯƠNG 5: THIẾT KẾ CƠ SỞ DỮ LIỆU & GIAO TIẾP HỆ THỐNG (DATA & API DESIGN)](#chương-5-thiết-kế-cơ-sở-dữ-liệu-giao-tiếp-hệ-thống-data--api-design)
   - 5.1 Sơ đồ cơ sở dữ liệu quan hệ (Entity-Relationship Model)
   - 5.2 Đặc tả giao tiếp RESTful API & WebSocket Streaming
   - 5.3 Sơ đồ luồng dữ liệu (Data Flow Diagrams - DFD Level 0 & 1)
   - 5.4 Sơ đồ tuần tự xử lý video và camera trực tiếp (Sequence Diagrams)
6. [CHƯƠNG 6: MA TRẬN TRUY XUẤT NGUỒN GỐC & LỘ TRÌNH THỰC HIỆN (TRACEABILITY & ROADMAP)](#chương-6-ma-trận-truy-xuất-nguồn-gốc--lộ-trình-thực-hiện-traceability--roadmap)
   - 6.1 Ma trận truy xuất yêu cầu (Requirements Traceability Matrix - RTM)
   - 6.2 Lộ trình thực hiện chi tiết (Milestones & Phased Plan)
   - 6.3 Tiêu chí nghiệm thu đề án (Acceptance Criteria)

---

## CHƯƠNG 1: GIỚI THIỆU TỔNG QUAN (INTRODUCTION)

### 1.1 Mục đích tài liệu
Tài liệu Đặc tả Yêu cầu Phần mềm (SRS) này thiết lập cơ sở kỹ thuật chuẩn xác, toàn diện và có thể kiểm chứng được cho hệ thống **StreakFit AI** (Hệ thống phân tích và đánh giá hoạt động thể chất bằng thị giác máy tính).
Tài liệu đóng vai trò là "kim chỉ nam" định hướng toàn bộ quá trình thiết kế kiến trúc, phát triển mã nguồn, kiểm thử độ chính xác, và nghiệm thu đề án tốt nghiệp kỹ sư Công nghệ Thông tin.

Đối tượng phục vụ của tài liệu bao gồm:
- **Sinh viên thực hiện đề tài:** Nắm vững phạm vi, luồng dữ liệu, thuật toán lõi và các giao diện cần lập trình, loại bỏ hoàn toàn sự mông lung khi code.
- **Giảng viên hướng dẫn & Hội đồng đánh giá:** Thẩm định tính khả thi, tính khoa học, độ phức tạp thuật toán và mức độ hoàn thiện của sản phẩm phần mềm.
- **Kỹ sư bảo trì/phát triển tương lai:** Kế thừa và mở rộng hệ thống thêm các bài tập mới hoặc tích hợp lên nền tảng di động (Mobile App).

### 1.2 Phạm vi sản phẩm (Product Scope)
Hệ thống StreakFit AI là một giải pháp chuyển đổi số toàn diện trong lĩnh vực Thể dục Thể thao ứng dụng Trí tuệ Nhân tạo (Fitness Tech & Sports Biomechanics). 
Hệ thống sử dụng camera thông thường (Webcam laptop, Camera máy tính bảng, hoặc Video người dùng tải lên) để:
1. Phát hiện khung xương người 33 điểm mốc giải phẫu thời gian thực (Real-time 33 Pose Landmarks).
2. Tự động tính toán các góc động học khớp xương (Kinematics Angles: gập gối, gập khuỷu, góc trục thân người so với phương thẳng đứng, độ thẳng cột sống).
3. Đếm số lần thực hiện bài tập (Repetitions Counting) với bộ máy trạng thái hữu hạn (Finite State Machine - FSM) chống hiện tượng đếm nhảy số kép (Anti-double-count debounce).
4. Phân loại kỹ thuật: Rep hợp lệ (Valid Reps) và Rep phạm lỗi (Invalid Reps), đồng thời cung cấp phản hồi sửa sai bằng âm thanh giọng nói (Audio Voice Coach) và hiển thị trực quan trên màn hình (Visual HUD).
5. Tích hợp Trợ lý Trí tuệ Nhân tạo AI Coach (LLM Qwen 3.8 / Llama 3 qua Groq) để phân tích thể trạng theo chỉ số BMI và thiết kế lộ trình rèn luyện cá nhân hóa (Personalized Circuit).
6. Ứng dụng Gamification với hệ thống ELO Biomechanics, 7 hạng bậc (Rank Tiers), chuỗi ngày liên tục (Streaks), các thử thách thi đấu và bảng xếp hạng cộng đồng.

### 1.3 Thuật ngữ và từ viết tắt (Definitions & Acronyms)
| Thuật ngữ / Viết tắt | Ý nghĩa kỹ thuật |
| :--- | :--- |
| **SRS** | Software Requirements Specification (Tài liệu đặc tả yêu cầu phần mềm). |
| **MediaPipe Pose** | Thư viện thị giác máy tính mã nguồn mở của Google, hỗ trợ phát hiện 33 điểm mốc (keypoints/landmarks) của cơ thể người trong không gian 3D. |
| **Landmark** | Tọa độ chuẩn hóa $(x, y, z)$ và độ tin cậy hiển thị ($visibility$) của một khớp cơ thể. |
| **1€ Filter (One-Euro Filter)** | Bộ lọc tín hiệu thích ứng bậc một với tần số cắt động, chuyên dụng để khử hiện tượng rung giật (jitter) tại tốc độ di chuyển chậm trong khi vẫn loại bỏ độ trễ (lag) tại tốc độ di chuyển nhanh. |
| **Kinematics (Động học)** | Ngành vật lý học nghiên cứu chuyển động của các vật thể (ở đây là các khớp xương và góc gập) mà không xét đến nguyên nhân gây ra chuyển động. |
| **FSM (Finite State Machine)** | Máy trạng thái hữu hạn; mô hình toán học dùng để mô tả chu kỳ của một lần tập (ví dụ: IDLE $\rightarrow$ READY $\rightarrow$ DOWN $\rightarrow$ BOTTOM $\rightarrow$ UP $\rightarrow$ LOCKOUT). |
| **Hysteresis** | Ngưỡng trễ kích hoạt trạng thái nhằm tránh tình trạng đổi trạng thái liên tục khi góc khớp dao động quanh một ngưỡng biên giới. |
| **Debounce** | Kỹ thuật lọc bỏ các tín hiệu kích hoạt liên tiếp nhau trong một khoảng thời gian ngắn không hợp lệ về mặt sinh lý học ($< 0.8s$). |
| **Rep / Repetition** | Một chu kỳ chuyển động hoàn chỉnh của bài tập. |
| **Valid Rep / Invalid Rep** | Lần tập đạt đầy đủ tiêu chuẩn biên độ góc khớp (Valid) vs Lần tập ăn gian hoặc sai tư thế nguy hiểm (Invalid). |
| **HUD (Heads-Up Display)** | Lớp phủ đồ họa hiển thị trực tiếp trên luồng video (khung xương, góc khớp, bộ đếm, cảnh báo). |
| **ELO Rating System** | Hệ thống chấm điểm kỹ năng toán học phái sinh từ cờ vua, áp dụng để lượng hóa độ chuẩn form và thành tích thể lực của vận động viên. |

### 1.4 Bối cảnh và Tính cấp thiết của đề tài
- **Thực trạng:** Xu hướng tập luyện tại nhà (Calisthenics, Home Workout, Bodyweight Training) tăng trưởng mạnh mẽ sau đại dịch. Tuy nhiên, hơn 68% người tự tập luyện gặp phải các chấn thương cơ xương khớp (đau khớp gối khi Squat sai góc, tổn thương cột sống thắt lưng khi Hít đất võng lưng) do không có Huấn luyện viên cá nhân (PT) trực tiếp giám sát và chỉnh sửa kỹ thuật.
- **Rào cản:** Chi phí thuê PT trực tiếp rất đắt đỏ, không phải ai cũng tiếp cận được. Các ứng dụng tập luyện truyền thống trên di động hiện nay chỉ phát video mẫu một chiều mà không có khả năng "nhìn" và "sửa lỗi" cho người tập.
- **Giải pháp của đề tài:** Xây dựng hệ thống StreakFit sử dụng webcam kết hợp Trí tuệ Nhân tạo thị giác máy tính, đóng vai trò như một Huấn luyện viên AI chuyên nghiệp túc trực 24/7, tự động sửa lỗi kỹ thuật theo thời gian thực với chi phí 0 đồng phần cứng bổ sung.

### 1.5 Tiêu chuẩn sinh cơ học & Thể thao tham chiếu
Hệ thống StreakFit chuẩn hóa các quy tắc đánh giá dựa trên các tài liệu y học thể thao quốc tế:
1. **NSCA (National Strength and Conditioning Association):** Tiêu chuẩn góc uốn khớp gối khi Squat đùi song song với mặt sàn ($\le 95^\circ$) và độ nghiêng thân người ($\le 45^\circ$).
2. **IPF (International Powerlifting Federation):** Quy chuẩn biên độ khóa khớp (lockout) khi hoàn thành chuyển động.
3. **ACSM (American College of Sports Medicine):** Hướng dẫn trục thẳng cơ thể khi thực hiện Plank và Push-up (góc Vai - Hông - Mắt cá chân $\ge 140^\circ$).

---

## CHƯƠNG 2: MÔ TẢ TỔNG QUAN HỆ THỐNG (OVERALL DESCRIPTION)

### 2.1 Kiến trúc hệ thống tổng thể (System Architecture)
Hệ thống được thiết kế theo kiến trúc 3 tầng phân tán (Layered 3-Tier Architecture) kết hợp mô hình xử lý Hybrid Edge-Cloud:

```
+-----------------------------------------------------------------------------------+
|                            TẦNG 1: CLIENT FRONTEND (HUD)                          |
|  - HTML5 Canvas HUD Overlay (Hiển thị Skeleton 33 điểm mốc, góc khớp, màu trạng thái)  |
|  - Web Audio / Web Speech API (Huấn luyện viên giọng nói tiếng Việt)              |
|  - MediaPipe JS & Camera API (Xử lý tiền trích xuất trên trình duyệt)             |
|  - Modern Dark Neomorphic UI (Dashboard, Heatmap, Bảng xếp hạng, Quản lý sự kiện) |
+-----------------------------------------------------------------------------------+
                                         |
                       HTTP REST API / WebSocket (Bidirectional)
                                         |
+-----------------------------------------------------------------------------------+
|                        TẦNG 2: BACKEND & BIOMECHANICS ENGINE                      |
|  - FastAPI (Asynchronous Python Web Framework):                                    |
|      * /ws/live: WebSocket xử lý frame hình webcam thời gian thực                 |
|      * /api/upload-video & /api/analyze-benchmark: Pipeline phân tích video offline |
|  - Core AI Engine:                                                                |
|      * PoseDetector: Tích hợp Google MediaPipe Pose 33 Landmarks                  |
|      * OneEuroFilter: Bộ lọc khử rung sai số điểm mốc                             |
|      * Geometry Kinematics: Thuật toán tính góc vector 2D/3D & độ dốc thẳng đứng  |
|      * Exercise FSM: SquatEvaluator, PushupEvaluator (Hysteresis & Debounce)     |
|  - AI Coach Engine:                                                               |
|      * Groq Cloud API LLM (Qwen 3.8-27b) sinh thực đơn & giáo án theo BMI         |
|  - Gamification Engine:                                                           |
|      * ELO Calculation, 7 Rank Tiers, 7-Day Curricula, Streak Engine              |
+-----------------------------------------------------------------------------------+
                                         |
                                         | ORM / SQLite Native Driver
                                         v
+-----------------------------------------------------------------------------------+
|                         TẦNG 3: PERSISTENCE & STORAGE TIER                        |
|  - SQLite Database (streak_fit.db): Lưu trữ Người dùng, Lịch sử tập luyện,        |
|    Sự kiện thi đấu, Mã OTP xác thực, Chỉ số ELO, Chuỗi Streak.                   |
|  - File System Storage: Thư mục chứa video gốc (uploads/) và video kết quả (processed/) |
+-----------------------------------------------------------------------------------+
```

### 2.2 Các tác nhân và vai trò người dùng (User Classes & Roles)
Hệ thống định nghĩa 3 nhóm người dùng và 1 tác nhân hệ thống tự động:

1. **Khách vãng lai (Guest User):**
   - Trải nghiệm thử các tính năng phân tích camera trực tiếp và tải video lên mà không cần tạo tài khoản.
   - Dữ liệu tập luyện được lưu tạm thời trên bộ nhớ cục bộ (Local Storage/Session).
2. **Vận động viên đã xác thực (Registered Athlete):**
   - Đăng ký qua email có xác thực mã OTP 6 số.
   - Lưu trữ lịch sử rèn luyện trọn đời (tổng reps, số lần sai, form trung bình, calo tiêu hao).
   - Được AI Coach lập giáo án theo thông số BMI và định hướng cá nhân.
   - Tham gia thăng hạng ELO, giữ chuỗi ngày Streak, mở khóa danh hiệu và so tài trên bảng xếp hạng.
3. **Quản trị viên hệ thống (Administrator):**
   - Tài khoản đặc quyền (mặc định: `admin@streak.fit`).
   - Giám sát toàn bộ chỉ số thống kê hệ thống (tổng user, tổng reps, điểm form toàn hệ thống).
   - Tạo, bật/tắt hoặc xóa bỏ các Giải đấu / Thử thách rèn luyện (Events Management).
4. **Tác nhân tự động - Huấn luyện viên AI (AI Voice & Kinematics Coach):**
   - Tác nhân nền phân tích chuyển động liên tục, phát âm thanh cảnh báo lỗi khi góc khớp sai lệch.

### 2.3 Môi trường vận hành và cấu hình khuyến nghị
- **Phía Người dùng (Client):**
  - Trình duyệt: Google Chrome 100+, Microsoft Edge 100+, Firefox 100+, Safari 15+ (Hỗ trợ WebAssembly, WebGL, WebSocket, HTML5 Video & Canvas).
  - Thiết bị ngoại vi: Webcam tối thiểu 720p @ 30 FPS.
  - Đường truyền mạng: Băng thông tối thiểu 2 Mbps (ổn định cho luồng WebSocket).
- **Phía Máy chủ (Server):**
  - Hệ điều hành: Windows 10/11, Ubuntu 20.04/22.04 LTS, macOS.
  - Môi trường chạy: Python 3.10 hoặc 3.11 (64-bit).
  - Phần cứng tối thiểu: CPU 4 cores (Intel Core i5 Gen 8 hoặc AMD Ryzen 5 trở lên), RAM 8 GB.
  - Phần cứng khuyến nghị: Hỗ trợ GPU (NVIDIA CUDA) giúp tăng tốc độ trích xuất MediaPipe Pose khi xử lý video dung lượng lớn.

### 2.4 Giả định và ràng buộc thiết kế
- **Ràng buộc tầm nhìn (Field of View):** Người tập phải đứng/nằm cách camera từ 1.8m - 2.5m sao cho toàn bộ cơ thể (từ đỉnh đầu đến mắt cá chân) nằm trọn trong khung hình.
- **Ràng buộc ánh sáng:** Không gian tập luyện có ánh sáng đồng đều, tránh ngược sáng mạnh làm mất dấu mốc khớp xương.
- **Ràng buộc an toàn thể chất:** Hệ thống đưa ra cảnh báo mang tính hỗ trợ kỹ thuật rèn luyện, không thay thế hoàn toàn cho chẩn đoán y tế chuyên khoa phục hồi chức năng.

---

## CHƯƠNG 3: YÊU CẦU CHỨC NĂNG CHI TIẾT (FUNCTIONAL REQUIREMENTS)

### 3.1 Phân hệ 1: Thị giác máy tính & Động học thời gian thực (Core AI Vision Engine)

#### FR-1.1: Trích xuất 33 điểm mốc cơ thể (MediaPipe Pose Extraction)
- **Mô tả:** Hệ thống tiếp nhận luồng hình ảnh BGR từ webcam hoặc tệp video, chuyển đổi sang không gian màu RGB và đưa qua mô hình Google MediaPipe Pose để trích xuất 33 điểm mốc sinh học.
- **Đầu vào:** Khung hình ảnh kích thước $(W \times H)$.
- **Đầu ra:** Mảng 33 phần tử, mỗi phần tử chứa $(x, y, z)$ và độ tin cậy hiển thị ($visibility$).
- **Điểm mốc trọng yếu:**
  - Khớp vai: Mốc 11 (Trái), Mốc 12 (Phải).
  - Khớp khuỷu tay: Mốc 13 (Trái), Mốc 14 (Phải).
  - Khớp cổ tay: Mốc 15 (Trái), Mốc 16 (Phải).
  - Khớp hông: Mốc 23 (Trái), Mốc 24 (Phải).
  - Khớp đầu gối: Mốc 25 (Trái), Mốc 26 (Phải).
  - Khớp mắt cá chân: Mốc 27 (Trái), Mốc 28 (Phải).

#### FR-1.2: Bộ lọc khử rung giật thời gian thực One-Euro Filter (1€ Filter)
- **Mô tả:** Do nhiễu cảm biến camera và ánh sáng, tọa độ điểm mốc của MediaPipe thường bị rung nhẹ (jitter) kể cả khi người dùng đứng yên. Hệ thống tích hợp bộ lọc One-Euro Filter trên cả 3 trục $(x, y, z)$ của từng điểm mốc.
- **Công thức thích ứng:**
  $$\alpha = \frac{1}{1 + \frac{\tau}{\Delta t}}, \quad \text{với } \tau = \frac{1}{2\pi f_c}$$
  $$f_c = f_{c,\min} + \beta \cdot |\dot{x}|$$
- **Tham số cấu hình:** Tần số cắt tối thiểu $f_{c,\min} = 1.0\text{ Hz}$, hệ số tăng tốc $\beta = 0.007$.
- **Kết quả:** Khi đứng yên, triệt tiêu $99\%$ hiện tượng rung; khi chuyển động nhanh, độ trễ lọc $< 5\text{ms}$.

#### FR-1.3: Mô đun tính toán góc Động học (Kinematics Calculation)
- **Mô tả:** Cung cấp các hàm toán học vector tính toán góc uốn giữa 3 điểm mốc $(A, B, C)$ trong mặt phẳng 2D:
  $$\cos(\theta) = \frac{\vec{BA} \cdot \vec{BC}}{|\vec{BA}| \cdot |\vec{BC}|} \implies \theta = \arccos\left(\frac{(x_A - x_B)(x_C - x_B) + (y_A - y_B)(y_C - y_B)}{\sqrt{(x_A - x_B)^2 + (y_A - y_B)^2} \cdot \sqrt{(x_C - x_B)^2 + (y_C - y_B)^2}}\right) \times \frac{180}{\pi}$$
- **Tính toán góc nghiêng trục đứng (Vertical Angle):**
  $$\theta_{\text{vertical}} = \arctan\left(\frac{|x_A - x_B|}{|y_A - y_B|}\right) \times \frac{180}{\pi}$$

---

### 3.2 Phân hệ 2: Logic bài tập và Máy trạng thái hữu hạn (Exercise FSM)

#### FR-2.1: Đánh giá bài tập Squat (SquatEvaluator)
- **Máy trạng thái FSM 5 bước:**
  1. `IDLE / READY`: Người dùng đứng thẳng, góc đầu gối $> 155^\circ$, độ chênh lệch chiều dọc háng - gối $\Delta y > 0.16$.
  2. `DESCENDING`: Bắt đầu hạ người, góc đầu gối giảm từ $155^\circ$ xuống dưới $140^\circ$.
  3. `BOTTOM`: Chạm đáy Squat, góc đầu gối đạt $\le 95^\circ$ (Dung sai $98^\circ$).
  4. `ASCENDING`: Bắt đầu đẩy người đứng lên, góc đầu gối tăng vượt $105^\circ$.
  5. `LOCKOUT / COMPLETED`: Trở về tư thế đứng thẳng hoàn toàn (Góc đầu gối $\ge 148^\circ$).
- **Quy tắc bắt lỗi kỹ thuật Squat:**
  - **Lỗi 1 - Thiếu độ sâu (Shallow Depth):** Nếu người dùng bắt đầu đứng lên khi góc gối chưa chạm ngưỡng $\le 98^\circ$ $\rightarrow$ Ghi nhận "Squat chưa đủ sâu (Chưa đạt đùi song song)", trừ điểm form, tính là *Invalid Rep*.
  - **Lỗi 2 - Nghiêng lưng quá mức (Excessive Torso Lean):** Nếu góc nghiêng thân người so với phương thẳng đứng $> 45^\circ$ trong quá trình hạ người $\rightarrow$ Cảnh báo "Lưng quá nghiêng về trước, siết chặt cơ bụng".
  - **Cơ chế Hợp nhất thị giác song phương (Bilateral Landmark Fusion):** Khi camera nhìn thấy cả hai chân, hệ thống tự động chọn chân có độ gập sâu hơn để triệt tiêu hiện tượng góc gối nhảy qua lại giữa 2 chân khi xoay góc quay.
  - **Cơ chế chống đếm khi ngồi ghế (Sitting Gating):** Khi chưa có baseline đứng thẳng mà người dùng ngồi trên ghế, hệ thống nhắc nhở đứng dậy thay vì đếm nhầm.

#### FR-2.2: Đánh giá bài tập Hít đất (PushupEvaluator)
- **Máy trạng thái FSM 5 bước:**
  1. `READY`: Vào tư thế Plank chống tay, góc khuỷu tay $> 155^\circ$.
  2. `DESCENDING`: Hạ ngực xuống, góc khuỷu tay co lại.
  3. `BOTTOM`: Chạm đáy hít đất, góc khuỷu tay $\le 95^\circ$.
  4. `ASCENDING`: Đẩy người nâng cơ thể lên.
  5. `LOCKOUT`: Duỗi thẳng hoàn toàn tay (Góc khuỷu tay $\ge 155^\circ$).
- **Quy tắc nhận diện góc nhìn tự thích ứng (Adaptive Viewpoint):**
  - **Góc nhìn chính diện (Front View):** Khi khoảng cách hai vai rộng hơn nhiều so với hình chiếu dọc thân người, hệ thống đánh giá độ hạ ngực dựa trên góc gập khuỷu tay và tính đối xứng hai bên, tránh lỗi kỳ dị toán học do phép chiếu 2D làm mất trục lưng.
  - **Góc nhìn nghiêng (Side View):** Bắt buộc góc thân người (Vai - Hông - Mắt cá chân) phải đạt chuẩn Plank $\ge 140^\circ$. Nếu góc này $< 135^\circ$ liên tục trên $30\%$ chu kỳ $\rightarrow$ Bắt lỗi "Võng lưng hoặc nhô mông, hãy khóa thẳng trục cột sống".

#### FR-2.3: Bộ điều hòa chống đếm số kép (Anti-Double-Trigger Debounce)
- Khóa kích hoạt rep trong khoảng thời gian $\Delta t_{\text{debounce}} < 0.8\text{ giây}$. Mọi tín hiệu hoàn thành chu kỳ xuất hiện nhanh hơn 0.8 giây đều bị loại bỏ vì không phù hợp với giới hạn chuyển động của con người.

#### FR-2.4: Video Processor Pipeline (Xử lý tệp video ngoại tuyến)
- Tiếp nhận video định dạng `.mp4`, `.avi`, `.mov`, `.webm`.
- Xử lý từng khung hình, vẽ khung xương đổi màu (Xanh lá = Chuẩn, Đỏ neon = Sai form), thanh đo góc khớp trực quan, bảng tóm tắt HUD.
- Xuất video nén chuẩn H.264 kèm danh sách mốc thời gian lỗi (Error Timeline with clickable timestamps).

---

### 3.3 Phân hệ 3: Trợ lý Huấn luyện viên AI Biomechanics (LLM AI Coach Engine)

#### FR-3.1: Đánh giá thể trạng dựa trên BMI & Chỉ số sinh trắc học
- **Đầu vào:** Chiều cao ($cm$), cân nặng ($kg$), độ tuổi, giới tính, mục tiêu thể chất (Strength, Hypertrophy, Fat Loss, Calisthenics), số buổi tập/tuần.
- **Tính toán:** $\text{BMI} = \frac{\text{Cân nặng (kg)}}{(\text{Chiều cao (m)})^2}$.
- **Phân loại:** Cần tăng cân ($< 18.5$), Lý tưởng ($18.5 - 24.9$), Thừa cân nhẹ ($25.0 - 29.9$), Béo phì ($\ge 30.0$).

#### FR-3.2: Tích hợp Mô hình Ngôn ngữ Lớn (LLM via Groq API)
- Gửi yêu cầu với Prompt System được chuẩn hóa cho chuyên gia sinh cơ học tới Groq API (Mô hình: `qwen/qwen3.8-27b` hoặc `llama-3.3-70b-versatile`).
- **Ràng buộc đầu ra:** Định dạng chuẩn JSON duy nhất (Strict JSON Output), không kèm văn bản thừa.
- **Nội dung trả về:**
  1. Phân tích áp lực khớp gối và cột sống theo thể trạng người dùng.
  2. 3 khuyến nghị an toàn chuyển động thiết thực.
  3. Lập Giáo án Hôm nay (Daily Micro-Circuit) gồm 4 bước (bài tập, số rep mục tiêu) kết nối trực tiếp vào giao diện HUD tập luyện của hệ thống.

---

### 3.4 Phân hệ 4: Cơ chế Gamification, Giáo án & Chuỗi kỷ luật (Gamification & Curricula)

#### FR-4.1: Hệ thống Bậc Hạng ELO Biomechanics (7 Rank Tiers)
Hệ thống sử dụng thang điểm ELO thể chất để phân cấp vận động viên:
1. **Recruit Tier (Hạng Tân Binh):** $0 - 299$ ELO. Yêu cầu làm quen form cơ bản.
2. **Bronze Tier (Hạng Đồng):** $300 - 599$ ELO. Độ sâu và nhịp độ ổn định, form $> 75\%$.
3. **Silver Tier (Hạng Bạc):** $600 - 999$ ELO. Trọng tâm vững chắc, kiểm soát tốt giai đoạn hạ/nâng.
4. **Gold Tier (Hạng Vàng):** $1000 - 1499$ ELO. Góc khớp chuẩn xác ngay cả khi mỏi cơ.
5. **Platinum Tier (Bạch Kim):** $1500 - 1999$ ELO. Kỹ thuật vận động viên đỉnh cao, nhịp độ bùng nổ.
6. **Diamond Tier (Kim Cương):** $2000 - 2499$ ELO. Hiệu suất sinh cơ học hoàn hảo trên mọi bài tập.
7. **Grandmaster Titan (Đại Kiện Tướng):** $\ge 2500$ ELO. Top 0.1% bảng xếp hạng thể chất toàn cầu.

#### FR-4.2: Chuỗi ngày rèn luyện (Streak Days) & Khiên bảo vệ (Streak Freeze)
- Mỗi ngày hoàn thành tối thiểu 1 buổi tập $\rightarrow$ Chuỗi `streak_days` tăng thêm 1 ngày.
- Cung cấp tính năng "Đóng băng chuỗi" (Streak Freeze) với tối đa 2 lần dự trữ: nếu người dùng bỏ lỡ 1 ngày vì lý do bận hoặc nghỉ cơ, khiên sẽ tự động kích hoạt bảo toàn chuỗi rèn luyện.

#### FR-4.3: Giáo án lộ trình 7 ngày (7-Day Curricula)
Hệ thống tích hợp sẵn 3 giáo án chuyên sâu chia theo từng ngày:
- **Giáo án 1: Sức Mạnh Đột Phá (Strength & Hypertrophy):** Tập trung tối ưu độ sâu gối và lưng thẳng.
- **Giáo án 2: Calisthenics Khóa Trục Cốt Lõi (Olympic Calisthenics & Core Lock):** Tập trung kiểm soát trục thẳng cơ thể và lực đẩy bả vai.
- **Giáo án 3: Đốt Mỡ Thần Tốc (High-Intensity Calorie Burn):** Tập trung nhịp độ bùng nổ, tăng sức bền tim mạch.

#### FR-4.4: Bản đồ nhiệt rèn luyện tháng (Monthly Activity Heatmap)
- Hiển thị trực quan mức độ chuyên cần theo lịch tháng:
  - Màu xám (`rest`): 0 reps (Không tập).
  - Màu xanh nhạt (`active`): 1 - 49 reps.
  - Màu xanh neon đậm (`intense`): $\ge 50$ reps.

#### FR-4.5: Đấu trường bóng ma cá nhân (Ghost Arena / Personal Bests)
- Tự động trích xuất kỷ lục tốt nhất trong quá khứ của chính người dùng (số reps tối đa, điểm form cao nhất).
- Hiển thị thanh tiến độ so găng thời gian thực khi đang tập: so sánh số rep hiện tại với "bóng ma kỷ lục cũ" để thúc đẩy vượt qua giới hạn bản thân.

---

### 3.5 Phân hệ 5: Xác thực người dùng, Bảo mật & Dịch vụ OTP (Auth & Security)

#### FR-5.1: Đăng ký & Kích hoạt qua OTP Email thực tế
- Người dùng cung cấp Họ tên, Email, Mật khẩu.
- Hệ thống khởi tạo tài khoản ở trạng thái `is_verified = 0`.
- Tạo mã OTP ngẫu nhiên 6 chữ số có hiệu lực trong 10 phút, lưu trữ mã băm và thời gian hết hạn trong bảng `otp_codes`.
- Gửi email xác thực thực tế qua giao thức SMTP (hỗ trợ cấu hình máy chủ Gmail hoặc SMTP doanh nghiệp).
- Sau khi nhập đúng mã OTP $\rightarrow$ Tài khoản chuyển sang `is_verified = 1`.

#### FR-5.2: Cơ chế mã hóa và Quản lý phiên làm việc
- Mật khẩu người dùng được băm an toàn bằng thuật toán SHA-256 kết hợp chuỗi muối bảo mật riêng của hệ thống (`salt = "streak_fit_biomechanics_salt_2026"`).
- Hỗ trợ đổi mật khẩu và quên mật khẩu qua quy trình xác minh OTP.
- Tài khoản quản trị viên đặc quyền mặc định: `admin@streak.fit` / `streakfit123`.
- Tài khoản thử nghiệm mẫu (Demo Athlete): `demo@streak.fit` / `streakfit123` được nạp sẵn dữ liệu tập luyện lịch sử phong phú phục vụ kiểm thử và báo cáo.

---

### 3.6 Phân hệ 6: Quản trị hệ thống & Quản lý giải đấu (Admin & Event Management)

#### FR-6.1: Bảng điều khiển Quản trị viên (Admin Dashboard)
- Chỉ tài khoản có `role = 'admin'` mới có quyền truy cập các endpoint `/api/admin/*`.
- Thống kê toàn diện: Tổng số vận động viên, số tài khoản đã xác thực, tổng số rep đã thực hiện, điểm form trung bình toàn hệ sinh thái, số lượng sự kiện đang kích hoạt.
- Danh sách quản lý tất cả vận động viên trong cơ sở dữ liệu.

#### FR-6.2: Quản lý Thử thách & Giải đấu (Events CRUD)
- **Tạo sự kiện mới:** Tiêu đề, mô tả, bài tập áp dụng (Squat, Push-up hoặc Tất cả), số rep mục tiêu, điểm form tối thiểu, phần thưởng ELO, phần thưởng XP, ngày bắt đầu, ngày kết thúc.
- **Kích hoạt / Tắt sự kiện (Toggle Active):** Tạm dừng hoặc mở lại giải đấu.
- **Xóa sự kiện:** Loại bỏ sự kiện khỏi hệ thống.
- **Cơ chế cộng dồn thành tích tự động:** Khi người dùng tham gia giải đấu và tập luyện, mỗi rep đạt chuẩn form sẽ được tự động cộng dồn vào tiến độ giải đấu. Khi hoàn thành $100\%$, hệ thống tự động thưởng ELO và XP vinh danh.

---

## CHƯƠNG 4: YÊU CẦU PHI CHỨC NĂNG (NON-FUNCTIONAL REQUIREMENTS - NFR)

### 4.1 Hiệu năng và Độ trễ (Performance & Real-time Latency)
- **NFR-1.1 (Tốc độ khung hình):** Luồng phân tích camera trực tiếp phải duy trì tối thiểu $25 - 30\text{ FPS}$ trên máy tính cấu hình tiêu chuẩn (Core i5 Gen 8, đồ họa tích hợp).
- **NFR-1.2 (Độ trễ truyền nhận):** Độ trễ khứ hồi qua WebSocket (Round-Trip Time - RTT) từ lúc camera gửi frame đến khi nhận kết quả vẽ HUD không vượt quá $40\text{ ms}$.
- **NFR-1.3 (Tốc độ phân tích Video Offline):** Tốc độ xử lý video tải lên đạt tối thiểu $1.2\times$ so với thời gian thực (video 60 giây xử lý xong trong dưới 50 giây trên CPU tiêu chuẩn).

### 4.2 Độ chính xác và Khả năng khử nhiễu (Accuracy & Robustness)
- **NFR-2.1 (Độ chuẩn xác đếm Rep):** Tỷ lệ đếm chính xác số lần tập hợp lệ (Precision & Recall) phải đạt $\ge 95\%$ trên bộ video kiểm chuẩn chuẩn tắc (`datasets_benchmark/`).
- **NFR-2.2 (Triệt tiêu sai số nhảy số kép):** Tỷ lệ đếm lặp sai do rung lắc camera (False Double Count Rate) bằng $0\%$.
- **NFR-2.3 (Khả năng chịu đựng che khuất):** Hệ thống phải duy trì ổn định khi một phần chân hoặc cẳng tay bị che khuất tạm thời dưới 5 khung hình liên tiếp.

### 4.3 Khả năng mở rộng và Tính module (Scalability & Modularity)
- **NFR-3.1 (Kiến trúc cắm rút - Pluggable Exercises):** Toàn bộ các bài tập thể chất phải kế thừa từ lớp trừu tượng `BaseExercise`. Việc bổ sung bài tập mới (ví dụ: Pull-up, Lunge, Plank) chỉ cần cài đặt hàm `evaluate()` mà không phải sửa đổi mã nguồn của máy chủ WebSocket hay tầng lưu trữ.
- **NFR-3.2 (Mở rộng cơ sở dữ liệu):** Cấu trúc bảng và câu lệnh SQL tương thích hoàn toàn để có thể di trú từ SQLite sang PostgreSQL trong tương lai khi số lượng người dùng tăng cao.

### 4.4 Trải nghiệm người dùng và Đa ngôn ngữ (UI/UX & Accessibility)
- **NFR-4.1 (Giao diện Dark Mode tương lai):** Thiết kế theo phong cách giao diện tối giản hiện đại (Futuristic HUD), độ tương phản cao đạt chuẩn WCAG 2.1 AA.
- **NFR-4.2 (Đa ngôn ngữ i18n):** Hỗ trợ chuyển đổi 4 ngôn ngữ giao diện tức thì: Tiếng Việt (vi), Tiếng Anh (en), Tiếng Trung (zh), Tiếng Nhật (ja).
- **NFR-4.3 (Phản hồi âm thanh):** Huấn luyện viên AI phát giọng nói rõ ràng bằng tiếng Việt ngay khi người dùng hoàn thành 1 rep hoặc phạm lỗi kỹ thuật.

### 4.5 Độ tin cậy và An toàn dữ liệu (Reliability & Security)
- **NFR-5.1 (Khả năng tự phục hồi):** Nếu luồng WebSocket bị ngắt quãng do mạng chập chờn, máy khách tự động thực hiện tái kết nối (auto-reconnect) sau 2 giây mà không làm mất số liệu của buổi tập đang diễn ra.
- **NFR-5.2 (Bảo vệ thông tin cá nhân):** Mọi mật khẩu phải được băm muối SHA-256; dữ liệu video upload được phân lập theo UUID ngẫu nhiên, không để lộ đường dẫn tĩnh của người khác.

---

## CHƯƠNG 5: THIẾT KẾ CƠ SỞ DỮ LIỆU & GIAO TIẾP HỆ THỐNG (DATA & API DESIGN)

### 5.1 Sơ đồ cơ sở dữ liệu quan hệ (Entity-Relationship Model)

Hệ thống sử dụng cơ sở dữ liệu quan hệ SQLite (`streak_fit.db`) gồm 5 bảng chính được chuẩn hóa theo dạng chuẩn 3NF:

```mermaid
erDiagram
    USERS ||--o{ WORKOUTS : "logs"
    USERS ||--o{ USER_EVENTS : "participates"
    EVENTS ||--o{ USER_EVENTS : "includes"
    USERS ||--o{ OTP_CODES : "verifies"

    USERS {
        int id PK
        string name
        string callsign
        string email UK
        string password_hash
        int is_verified
        int elo
        string tier
        string next_tier
        int elo_needed
        int streak_days
        int personal_best_streak
        int streak_freezes
        int max_freezes
        int alert_enabled
        string alert_time
        int daily_objective
        int daily_completed
        string primary_focus
        string role
        int age
        float height_cm
        float weight_kg
        string gender
        int days_per_week
        string fitness_goal
        string ai_assessment
        string custom_circuit_json
        string avatar
        timestamp created_at
    }

    WORKOUTS {
        int id PK
        int user_id FK
        string exercise
        int reps
        int invalid_reps
        float form_score
        float calories
        timestamp created_at
    }

    EVENTS {
        int id PK
        string title
        string description
        string exercise
        int target_reps
        float min_form_score
        int reward_elo
        int reward_xp
        string badge_icon
        string start_date
        string end_date
        int is_active
        timestamp created_at
    }

    USER_EVENTS {
        int id PK
        int user_id FK
        int event_id FK
        int progress_reps
        float form_score
        int is_completed
        timestamp joined_at
        timestamp completed_at
    }

    OTP_CODES {
        int id PK
        string email
        string code
        string action
        float created_at
        float expires_at
        int used
    }
```

### 5.2 Đặc tả giao tiếp RESTful API & WebSocket Streaming

#### A. Danh mục Endpoint RESTful:
| Phương thức | Đường dẫn | Tham số chính | Chức năng | Phân quyền |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/` | Không | Trả về giao diện Web Dashboard chính (`index.html`) | Mọi đối tượng |
| `GET` | `/api/user-state` | `user_id`, `email` | Lấy toàn bộ trạng thái vận động viên, circuit, bảng xếp hạng | Athlete |
| `POST` | `/api/auth/register` | `name`, `email`, `password`, `focus` | Đăng ký tài khoản và gửi mã OTP qua email | Khách |
| `POST` | `/api/auth/verify-email` | `email`, `code` | Xác minh mã OTP 6 số để kích hoạt tài khoản | Khách |
| `POST` | `/api/auth/login` | `email`, `password` | Đăng nhập hệ thống (hỗ trợ tài khoản Admin & Demo nhanh) | Mọi đối tượng |
| `POST` | `/api/auth/forgot-password` | `email` | Gửi mã OTP khôi phục mật khẩu | Khách |
| `POST` | `/api/auth/reset-password` | `email`, `code`, `new_password` | Đặt lại mật khẩu mới với mã OTP | Khách |
| `POST` | `/api/auth/update-profile` | Thông tin cá nhân, chiều cao, cân nặng | Cập nhật hồ sơ & sinh lại AI assessment | Athlete |
| `POST` | `/api/end-workout` | `reps`, `form_score`, `exercise`, `calories` | Lưu buổi tập, cộng điểm ELO, cập nhật Streak & Event | Athlete |
| `GET` | `/api/rank-tiers` | Không | Lấy thông tin chi tiết 7 bậc xếp hạng ELO | Mọi đối tượng |
| `GET` | `/api/leaderboard` | `type` (weekly / all_time) | Bảng xếp hạng điểm ELO cộng đồng | Mọi đối tượng |
| `POST` | `/api/plans/select` | `plan_id` (`strength`, `calisthenics`, ...) | Chọn giáo án rèn luyện lộ trình 7 ngày | Athlete |
| `GET` | `/api/user/heatmap` | `year`, `month`, `user_id` | Lấy dữ liệu bản đồ nhiệt rèn luyện tháng | Athlete |
| `GET` | `/api/user/personal-bests` | `user_id` | Lấy kỷ lục tốt nhất phục vụ Đấu trường bóng ma | Athlete |
| `POST` | `/api/upload-video` | Form-data: `file`, `exercise` | Tải lên video ngoại tuyến và nhận kết quả phân tích HUD | Mọi đối tượng |
| `GET` | `/api/benchmark-samples` | Không | Lấy danh sách video mẫu kiểm chuẩn chuẩn tắc | Mọi đối tượng |
| `POST` | `/api/analyze-benchmark` | `rel_path`, `exercise` | Chạy phân tích tệp video mẫu kiểm thử | Mọi đối tượng |
| `GET` | `/api/events` | Không | Lấy danh sách giải đấu đang kích hoạt | Mọi đối tượng |
| `POST` | `/api/user/events/join` | `event_id`, `user_id` | Đăng ký tham gia một giải đấu | Athlete |
| `GET` | `/api/admin/system-stats` | `user_id`, `email` | Lấy số liệu thống kê tổng thể toàn hệ thống | **Chỉ Admin** |
| `GET` | `/api/admin/events` | `user_id`, `email` | Lấy danh sách toàn bộ giải đấu | **Chỉ Admin** |
| `POST` | `/api/admin/events` | Thông số sự kiện mới | Tạo giải đấu mới | **Chỉ Admin** |
| `POST` | `/api/admin/events/{id}/toggle` | `event_id` | Bật/tắt trạng thái giải đấu | **Chỉ Admin** |
| `DELETE`| `/api/admin/events/{id}` | `event_id` | Xóa giải đấu khỏi cơ sở dữ liệu | **Chỉ Admin** |
| `POST` | `/api/admin/smtp-config` | Thông số SMTP host, port, user, pass | Cấu hình máy chủ gửi thư điện tử thực tế | **Chỉ Admin** |

#### B. Giao thức Truyền phát Thời gian thực (WebSocket Streaming):
- **Đường dẫn:** `ws://127.0.0.1:8000/ws/live`
- **Cơ chế hoạt động:**
  1. Client kết nối WebSocket và gửi gói tin cấu hình ban đầu:
     ```json
     {"action": "set_exercise", "exercise": "squat"}
     ```
  2. Định kỳ mỗi khung hình từ camera (tần số 30 FPS), Client gửi dữ liệu Base64 JPEG hoặc mảng tọa độ Landmarks:
     ```json
     {"image": "data:image/jpeg;base64,/9j/4AAQSkZJRg..."}
     ```
  3. Server tiếp nhận, giải mã hình ảnh qua OpenCV, chạy PoseDetector và SquatEvaluator/PushupEvaluator, sau đó phản hồi tức thì:
     ```json
     {
       "reps": 12,
       "invalid_reps": 1,
       "state": "BOTTOM",
       "feedback": "Tốt! Độ sâu chuẩn đùi song song.",
       "form_score": 96.5,
       "angle": 91.2,
       "torso_angle": 28.4,
       "is_correct": true,
       "voice_alert": "Độ sâu đạt chuẩn",
       "landmarks": [ {"x": 320, "y": 240, "z": -0.1, "vis": 0.98}, ... ]
     }
     ```

### 5.3 Sơ đồ luồng dữ liệu (Data Flow Diagrams - DFD Level 0 & 1)

#### Sơ đồ ngữ cảnh hệ thống (DFD Level 0):
```
                       +---------------------------------------+
                       |                                       |
                       |           VẬN ĐỘNG VIÊN               |
                       |       (Athlete / User / Client)       |
                       |                                       |
                       +---------------------------------------+
                           |               ^               ^
   Hình ảnh Webcam/Video   |               | HUD Skeleton  | Giọng nói âm thanh
   Thông tin thể chất      |               | Thống kê Form | Khuyến nghị AI
                           v               | ELO / Badges  |
                       +---------------------------------------+
                       |                                       |
                       |        HỆ THỐNG STREAKFIT AI          |
                       |    (Computer Vision Assessment)       |
                       |                                       |
                       +---------------------------------------+
                           ^               ^               ^
             Yêu cầu cấu hình |     Báo cáo số liệu   Thông số giải đấu
             và tạo giải đấu|     toàn hệ thống     và tài khoản người dùng
                           v               |               v
                       +---------------------------------------+
                       |                                       |
                       |         QUẢN TRỊ VIÊN HỆ THỐNG        |
                       |             (Administrator)           |
                       |                                       |
                       +---------------------------------------+
```

### 5.4 Sơ đồ tuần tự xử lý Video & Streaming Webcam (Sequence Diagrams)

```mermaid
sequenceDiagram
    autonumber
    actor Athlete as Vận Động Viên
    participant Browser as Trình duyệt (Web Client HUD)
    participant WS as WebSocket Endpoint (/ws/live)
    participant CoreAI as PoseDetector & 1€ Filter
    participant FSM as Squat / Pushup Evaluator
    participant DB as SQLite Database

    Athlete->>Browser: Đứng trước webcam & chọn bài tập Squat
    Browser->>WS: Mở kết nối ws://... & gửi {"exercise": "squat"}
    WS-->>Browser: Xác nhận kết nối (Connection ACK)

    loop Tần số 30 khung hình / giây
        Browser->>WS: Gửi khung hình nén Base64 (Frame Data)
        WS->>CoreAI: Giải mã ảnh & trích xuất 33 Landmarks
        CoreAI->>CoreAI: Lọc nhiễu khử rung bằng OneEuroFilter
        CoreAI->>FSM: Truyền Landmarks đã khử rung
        FSM->>FSM: Tính góc uốn khớp gối & độ nghiêng cột sống
        FSM->>FSM: Cập nhật máy trạng thái FSM (DOWN -> BOTTOM -> UP)
        alt Động tác hoàn thành (Lockout)
            FSM->>FSM: Đánh giá tiêu chuẩn form (Độ sâu & Lưng thẳng)
            FSM->>FSM: Tăng bộ đếm (Valid Rep hoặc Invalid Rep)
        end
        FSM-->>WS: Trả về kết quả (State, Angles, Reps, Feedback)
        WS-->>Browser: Gửi JSON phản hồi thời gian thực (< 35ms)
        Browser->>Browser: Vẽ khung xương Skeleton neon lên Canvas HUD
        opt Có cảnh báo kỹ thuật hoặc rep mới
            Browser->>Athlete: Phát âm thanh giọng nói tiếng Việt (Web Speech)
        end
    end

    Athlete->>Browser: Nhấn "Kết Thúc Buổi Tập"
    Browser->>DB: POST /api/end-workout (Reps, Form Score, Calories)
    DB->>DB: Ghi nhận vào bảng workouts & user_events
    DB->>DB: Tính toán thăng hạng ELO & cập nhật chuỗi Streak
    DB-->>Browser: Trả về bảng tổng kết & huy hiệu đạt được
    Browser->>Athlete: Hiển thị màn hình vinh danh & biểu đồ tiến độ
```

---

## CHƯƠNG 6: MA TRẬN TRUY XUẤT NGUỒN GỐC & LỘ TRÌNH THỰC HIỆN (TRACEABILITY & ROADMAP)

### 6.1 Ma trận truy xuất yêu cầu (Requirements Traceability Matrix - RTM)

| Mã Yêu cầu (Req ID) | Tên chức năng | Tệp mã nguồn phụ trách | Bảng CSDL liên quan | Mức độ ưu tiên | Trạng thái hiện tại |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **FR-1.1** | Trích xuất 33 Landmarks | `core_ai/pose_detector.py` | Không | Bắt buộc (P0) | Đã hoàn thành |
| **FR-1.2** | Khử rung giật 1€ Filter | `core_ai/one_euro_filter.py` | Không | Bắt buộc (P0) | Đã hoàn thành |
| **FR-1.3** | Tính góc vector động học | `core_ai/geometry.py` | Không | Bắt buộc (P0) | Đã hoàn thành |
| **FR-2.1** | Đánh giá & đếm bài tập Squat | `exercises/squat.py` | Không | Bắt buộc (P0) | Đã hoàn thành |
| **FR-2.2** | Đánh giá & đếm bài Push-up | `exercises/pushup.py` | Không | Bắt buộc (P0) | Đã hoàn thành |
| **FR-2.3** | Lọc lặp số kép Debounce | `exercises/base_exercise.py` | Không | Bắt buộc (P0) | Đã hoàn thành |
| **FR-2.4** | Xử lý video ngoại tuyến HUD | `server/video_processor.py` | Không | Quan trọng (P1) | Đã hoàn thành |
| **FR-3.1** | Tính toán phân loại BMI | `server/ai_coach.py` | `users` | Quan trọng (P1) | Đã hoàn thành |
| **FR-3.2** | Sinh giáo án AI Coach (Groq) | `server/ai_coach.py` | `users` | Quan trọng (P1) | Đã hoàn thành |
| **FR-4.1** | 7 Bậc hạng ELO Biomechanics | `server/gamification.py` | `users` | Quan trọng (P1) | Đã hoàn thành |
| **FR-4.2** | Chuỗi ngày rèn luyện Streak | `server/gamification.py` | `users` | Quan trọng (P1) | Đã hoàn thành |
| **FR-4.3** | Giáo án 7 ngày Curricula | `server/gamification.py` | `users` | Quan trọng (P1) | Đã hoàn thành |
| **FR-4.4** | Bản đồ nhiệt Heatmap tháng | `server/database.py` | `workouts` | Tiêu chuẩn (P2) | Đã hoàn thành |
| **FR-4.5** | Đấu trường bóng ma Ghost Arena | `server/database.py` | `workouts` | Tiêu chuẩn (P2) | Đã hoàn thành |
| **FR-5.1** | Đăng ký & Xác thực OTP Email | `server/email_service.py` | `users`, `otp_codes` | Quan trọng (P1) | Đã hoàn thành |
| **FR-5.2** | Bảo mật mật khẩu SHA-256 | `server/database.py` | `users` | Bắt buộc (P0) | Đã hoàn thành |
| **FR-6.1** | Bảng quản trị hệ thống Admin | `server/app.py`, `database.py` | Tất cả bảng | Quan trọng (P1) | Đã hoàn thành |
| **FR-6.2** | Quản lý Giải đấu Thử thách | `server/database.py` | `events`, `user_events` | Quan trọng (P1) | Đã hoàn thành |

### 6.2 Lộ trình thực hiện chi tiết (Milestones & Phased Plan)

Để xóa bỏ hoàn toàn cảm giác "mông lung", dự án được phân rã thành 4 giai đoạn cụ thể với các mốc kiểm soát rõ ràng:

#### GIAI ĐOẠN 1: Chuẩn hóa lõi AI Động học và Thuật toán nhận diện (Core AI Milestone)
- **Mục tiêu:** Đảm bảo mắt xích xử lý hình ảnh và thuật toán toán học hoạt động với độ chính xác cao nhất trước khi tích hợp lên giao diện.
- **Công việc cụ thể:**
  1. Kiểm thử module `core_ai/pose_detector.py` với MediaPipe Pose trên luồng webcam trực tiếp.
  2. Đo đạc độ lệch góc của bộ lọc `one_euro_filter.py` so với tín hiệu thô để kiểm chứng khả năng khử rung.
  3. Tinh chỉnh các ngưỡng góc trong `exercises/squat.py` ($\le 95^\circ$ gập gối, $\le 45^\circ$ nghiêng lưng) và `exercises/pushup.py` ($\le 95^\circ$ khuỷu tay, $\ge 140^\circ$ trục thân plank).
  4. Chạy tệp kịch bản `python main_demo.py` để quan sát cửa sổ OpenCV hiển thị trực quan và xác nhận đếm rep chính xác $100\%$ trên người thật.

#### GIAI ĐOẠN 2: Hoàn thiện Web Full-stack & Kết nối WebSocket thời gian thực (Fullstack Milestone)
- **Mục tiêu:** Đưa hệ thống lên trình duyệt web với độ trễ thấp, loại bỏ sự phụ thuộc vào ứng dụng desktop.
- **Công việc cụ thể:**
  1. Khởi chạy FastAPI backend (`server/app.py`) phục vụ các endpoint REST và kết nối WebSocket `/ws/live`.
  2. Kiểm tra giao diện Web Client (`public/index.html`, `public/app.js`), kiểm thử khả năng vẽ Canvas HUD Skeleton đa sắc (Xanh = Chuẩn, Đỏ = Sai).
  3. Kiểm thử tính năng tải lên video ngoại tuyến (`/api/upload-video`): xác nhận video đầu ra render đúng khung xương và bảng thời gian lỗi click tua được.
  4. Kiểm thử tính năng phát âm thanh Huấn luyện viên AI tiếng Việt qua Web Speech API.

#### GIAI ĐOẠN 3: Hệ thống Hóa Gamification, AI Coach Groq & Quản trị Admin (Platform Milestone)
- **Mục tiêu:** Biến một công cụ đếm động tác thành một Nền tảng Thể thao Trực tuyến hoàn chỉnh, hấp dẫn và giữ chân người dùng.
- **Công việc cụ thể:**
  1. Hoàn thiện bảng cơ sở dữ liệu SQLite (`server/database.py`): kiểm thử tạo tài khoản, gửi OTP xác thực qua email thực tế (`server/email_service.py`).
  2. Kích hoạt kết nối Groq LLM trong `server/ai_coach.py`: đảm bảo phân tích BMI và tạo Daily Circuit 4 bước tự động hiển thị mượt mà trên giao diện.
  3. Kiểm thử cơ chế tính điểm ELO, thăng 7 bậc hạng, chuỗi ngày Streak, đóng băng chuỗi và bản đồ nhiệt rèn luyện tháng.
  4. Đăng nhập với tài khoản quản trị viên (`admin@streak.fit` / `streakfit123`) để kiểm tra bảng điều khiển thống kê và các thao tác tạo/bật/tắt sự kiện thi đấu.

#### GIAI ĐOẠN 4: Đánh giá Benchmark thực nghiệm & Soạn thảo Báo cáo Đồ án (Evaluation & Defense Milestone)
- **Mục tiêu:** Thu thập số liệu khoa học chứng minh hiệu quả của hệ thống để phục vụ hội đồng chấm đồ án tốt nghiệp.
- **Công việc cụ thể:**
  1. Chạy đánh giá trên bộ video mẫu kiểm chuẩn trong thư mục `datasets_benchmark/` (gồm 11 video đa dạng góc nhìn: 90 độ ngang, 45 độ chéo, chính diện, định dạng dọc di động, độ dài từ 16 giây đến 4.1 phút).
  2. Lập bảng so sánh số rep người đếm bằng tay (Ground Truth) so với số rep hệ thống AI nhận diện để tính toán chỉ số:
     - Độ chính xác (Accuracy / Precision / Recall).
     - Sai số góc trung bình (Mean Absolute Error - MAE).
     - Tốc độ khung hình trung bình (Average FPS).
  3. Tổng hợp số liệu vào báo cáo luận văn tốt nghiệp và chuẩn bị slide thuyết trình bảo vệ trước hội đồng.

### 6.3 Tiêu chí nghiệm thu đề án (Acceptance Criteria)
Một phiên bản đề án hoàn chỉnh sẵn sàng cho buổi bảo vệ tốt nghiệp phải thỏa mãn tất cả các tiêu chí định lượng sau:
1. **Tiêu chí AI Vision:**
   - Đếm đúng số lần Squat và Push-up với độ chính xác $\ge 95\%$ trên video người thật.
   - Bắt chính xác lỗi kỹ thuật (không đủ sâu, cong lưng, võng mông) và cảnh báo tức thời.
   - Không xuất hiện hiện tượng đếm nhảy số kép hoặc đếm nhầm khi người dùng đang ngồi nghỉ.
2. **Tiêu chí Kỹ thuật Web:**
   - Hệ thống khởi động đơn giản với một dòng lệnh duy nhất (`python run_server.py`) và tự động mở trình duyệt.
   - Luồng streaming webcam hoạt động trơn tru trên trình duyệt ở tốc độ $\ge 25\text{ FPS}$.
   - Tải lên video xuất ra tệp phân tích có HUD hoàn chỉnh và dòng thời gian lỗi nhấp tua được.
3. **Tiêu chí Nền tảng:**
   - Đăng ký tài khoản, gửi mã xác thực OTP hoạt động tin cậy.
   - Dữ liệu rèn luyện (reps, form, calo, ELO, streak) được lưu vết vĩnh viễn trong CSDL SQLite.
   - Trợ lý AI Coach sinh giáo án chuẩn xác bằng Tiếng Việt dựa trên chỉ số BMI của người dùng.
   - Bảng điều khiển Quản trị viên cập nhật đầy đủ số liệu vận động viên và sự kiện thi đấu.

---

*Tài liệu Đặc tả Yêu cầu Phần mềm (SRS) được biên soạn chuẩn hóa theo khung quy chuẩn công nghệ phần mềm quốc tế, phục vụ công tác nghiên cứu, phát triển và nghiệm thu đề án tốt nghiệp kỹ sư Công nghệ Thông tin.*
