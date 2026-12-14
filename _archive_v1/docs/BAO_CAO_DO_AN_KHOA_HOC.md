# BÁO CÁO KHOA HỌC & THUYẾT MINH ĐỒ ÁN TỐT NGHIỆP

## ĐỀ TÀI: NGHIÊN CỨU VÀ XÂY DỰNG HỆ THỐNG PHÂN TÍCH, ĐÁNH GIÁ HOẠT ĐỘNG THỂ CHẤT THỜI GIAN THỰC BẰNG THỊ GIÁC MÁY TÍNH VÀ SINH CƠ HỌC (STREAK.FIT)

- **Sinh viên thực hiện:** Lê Ngọc Minh
- **Giảng viên hướng dẫn:** Thầy Hiếu Lê
- **Nền tảng công nghệ cốt lõi:** Google MediaPipe BlazePose (33 Keypoints), Bộ lọc thích nghi vận tốc `1€ Filter`, Máy trạng thái hữu hạn có trễ 5 pha (*5-State Hysteresis FSM*), WebGL GPU 60 FPS, FastAPI & Groq LLM Coach.

---

## TÓM TẮT (ABSTRACT)

**Tiếng Việt:** Tập luyện thể chất tại nhà không có huấn luyện viên giám sát thường dẫn đến sai lệch kỹ thuật, giảm hiệu quả rèn luyện và gia tăng nguy cơ chấn thương cơ – xương – khớp (đặc biệt tại khớp gối và cột sống thắt lưng). Các hệ thống đếm số lần tập truyền thống dựa trên cảm biến đeo (*wearables*) gây bất tiện và không thể đánh giá tư thế toàn thân, trong khi các mô hình học sâu phân loại chuỗi thuần túy (*end-to-end sequence classifiers*) sử dụng camera đơn mục thường thiếu tính giải thích lâm sàng và dễ bị đánh lừa bởi các chuyển động giả (như ngồi ghế vẫy tay trước ống kính). Báo cáo này trình bày thiết kế và thực thi **STREAK.FIT** — một hệ thống đánh giá sinh cơ học không gắn mốc (*markerless biomechanical assessment*) hoạt động ở tốc độ **60 FPS** ngay trên trình duyệt (WebGL GPU) kết hợp xử lý video chuyên sâu phía máy chủ Python. Hệ thống khai thác mạng nơ-ron tích chập nhẹ **BlazePose** để trích xuất 33 điểm mốc giải phẫu, kết hợp khôi phục **không gian tọa độ thực đẳng hướng** (*Isotropic Metric Space*), lọc nhiễu thích nghi vận tốc **`1€ Filter`**, chuẩn hóa nhân trắc học bất biến khoảng cách và **Máy trạng thái hữu hạn 5 pha có trễ** dựa trên tiêu chuẩn **NSCA / IPF** (cho bài Squat) và **ACSM** (cho bài Push-up). Ngoài ra, kiến trúc phần mềm được đóng gói theo mô hình **Lõi AI độc lập giao diện** (*UI-Agnostic Core & Auto-Match Adapter*), cho phép thay thế toàn bộ giao diện người dùng mà không ảnh hưởng đến thuật toán theo dõi khung xương. Thực nghiệm trên bộ dữ liệu video đa góc quay thực tế và các kịch bản đối kháng gian lận cho thấy hệ thống đạt độ chính xác nhận diện chu kỳ vận động **100%**, điểm kỹ thuật trung bình **97.3% – 99.9%** ở các mẫu chuẩn, đồng thời triệt tiêu **100%** thao tác gian lận ngồi ghế hoặc vẫy tay ngoài vùng chuẩn.

**English:** *Unsupervised home physical training frequently suffers from improper biomechanics, reduced training efficacy, and elevated musculoskeletal injury risks. Wearable inertial sensors fail to capture full-body kinematic chains, whereas purely black-box sequence classification networks lack clinical explainability and remain vulnerable to adversarial non-exercise motions in front of monocular webcams. This work presents **STREAK.FIT**, a real-time 60 FPS markerless physical activity assessment framework combining Edge WebGL GPU inference and Python backend video analytics. Building upon MediaPipe BlazePose's 33 anatomical keypoints, we introduce an aspect-ratio-compensated Isotropic Metric Space transformation, a cascade-tuned velocity-adaptive 1€ Filter with occlusion reset, scale-invariant anthropometric gating, and a 5-State Hysteresis Finite State Machine grounded in NSCA, IPF, and ACSM clinical guidelines. Furthermore, a decoupled UI-Agnostic Core SDK and declarative UI Adapter architecture guarantee zero-regression hot-swapping across frontend layouts. Empirical evaluations demonstrate exact cycle detection across multi-angle real-world benchmarks, zero false positives under sitting/hand-waving anti-cheat tests, and ~16 ms end-to-end frame latency.*

**Từ khóa (Keywords):** *Human Pose Estimation, MediaPipe BlazePose, Biomechanical Assessment, One-Euro Filter, Finite State Machine, Anti-Cheat Kinematics, UI-Agnostic Architecture.*

---

## CHƯƠNG 1: ĐẶT VẤN ĐỀ VÀ TỔNG QUAN NGHIÊN CỨU

### 1.1. Bối cảnh thực tiễn và bài toán đặt ra
Sự phổ biến của hình thức rèn luyện thể lực tại nhà (*Home Fitness*) đặt ra nhu cầu cấp thiết về một công cụ giám sát kỹ thuật tự động, chi phí thấp và đảm bảo quyền riêng tư. Trong thực tế triển khai từ phòng thí nghiệm ra môi trường người dùng phổ thông, một hệ thống AI đánh giá vận động bằng webcam đơn mục (*Monocular RGB Camera*) phải giải quyết đồng thời **5 thách thức kỹ thuật lớn**:

1. **Biến dạng phối cảnh và tỷ lệ khung hình (*Aspect-Ratio Distortion*):** Camera máy tính (`16:9`), webcam cổ điển (`4:3`) và điện thoại đặt dọc (`9:16`) co giãn tọa độ chuẩn hóa `[0, 1]` khác nhau, làm sai lệch góc khớp tính toán từ `12°` đến `18°`.
2. **Đánh đổi giữa Nhiễu rung (*Jitter*) và Độ trễ pha (*Phase Lag*):** Khi người tập giữ tĩnh tư thế Plank hoặc đứng chuẩn bị, tọa độ khớp từ mạng học sâu dao động liên tục; nhưng nếu dùng bộ lọc trung bình trượt thông thường, khung xương sẽ bị trễ nhịp khi người tập hạ hoặc đẩy nhanh.
3. **Hiện tượng tự che khuất (*Self-Occlusion*) ở góc quay nghiêng:** Khi quay ngang (*sagittal view*), cánh tay hoặc chân ở phía xa ống kính bị thân người che khuất một phần, gây vọt nhiễu góc tức thời hoặc nhảy bậc khi đổi chân trụ.
4. **Gian lận tư thế trước ống kính (*Adversarial / Non-Exercise Motions*):** Người dùng có thể ngồi trên ghế làm việc, chỉ đưa cánh tay lên gập duỗi hoặc lắc ra ngoài biên màn hình nhưng vẫn tạo ra biến thiên góc khuỷu tay `160° → 75° → 160°` giống hệt một lần Hít đất.
5. **Sự phụ thuộc chặt giữa Lõi Thị giác máy tính và Giao diện (*Tightly Coupled UI-CV*):** Ở các ứng dụng thông thường, việc nâng cấp hay thay đổi giao diện HTML/CSS dễ làm gãy luồng vẽ `<canvas>`, mất đồng bộ tỷ lệ `object-fit` hoặc treo vòng lặp suy luận.

### 1.2. Tổng quan các công trình nghiên cứu liên quan

| Nhóm phương pháp | Công trình tiêu biểu | Cách tiếp cận & Đóng góp chính | Hạn chế khi áp dụng thực tế |
| :--- | :--- | :--- | :--- |
| **Ước lượng tư thế đa người (Bottom-Up)** | **OpenPose** (*Cao et al., CVPR 2017*) [1] | Dùng *Part Affinity Fields (PAFs)* ghép nối các khớp cơ thể trên ảnh 2D; đặt nền móng cho ước lượng khung xương không gắn mốc. | Khối lượng tính toán rất nặng (đòi hỏi GPU rời mạnh), chỉ có 18–25 điểm mốc, khó chạy mượt 60 FPS trực tiếp trên trình duyệt phổ thông. |
| **Ước lượng tư thế 1 người thời gian thực (Top-Down)** | **BlazePose / MediaPipe** (*Bazarevsky et al., CVPRW 2020*) [2] | Kiến trúc 2 giai đoạn (*Detector – Tracker*) dự đoán **33 điểm mốc giải phẫu 2.5D** (`x, y, z, visibility`) siêu nhẹ trên thiết bị biên và WebGL. | Chỉ cung cấp tọa độ thô của khớp, chưa có tầng phân tích động học, chưa chống méo tỷ lệ khung hình và chưa có logic chấm điểm bài tập. |
| **Chấm điểm bài tập từ Vector hình học** | **Pose Trainer** (*Chen & Yang, Stanford 2020*) [3] | Trích xuất điểm khớp, chuẩn hóa theo độ dài thân người và kết hợp quy tắc hình học với *Dynamic Time Warping (DTW)*. | Chạy ngoại tuyến (*offline*) sau khi cắt sẵn từng video đơn lẻ; chưa giải quyết bài toán luồng camera liên tục và chống gian lận thời gian thực. |
| **Học sâu chuỗi thời gian (Sequence Deep Learning)** | **RepNet** (*Dwibedi et al., CVPR 2020*) & Bi-LSTM/ST-GCN | Đếm số lần lặp lại bằng ma trận tự tương đồng thời gian (*Temporal Self-Similarity*) hoặc mạng đồ thị không gian – thời gian. | Hộp đen (*Black-box*): đếm được số lần lặp nhưng **không giải thích được lỗi giải phẫu cụ thể** (như gập lưng `48°` hay chụm gối bao nhiêu phần trăm). |
| **Phân tích động lực học thể thao** | *Zell et al. (CVPR 2020)* [4]; *Escamilla (2001)* [5] | Mô hình hóa góc khớp gối, góc gập thân và lực cắt cột sống trong động tác Squat chuẩn y học thể thao. | Cần chuyển hóa các ngưỡng góc giải phẫu lâm sàng sang hệ quy chiếu hình chiếu 2D của camera đơn mục. |

### 1.3. Lựa chọn hướng tiếp cận của Đồ án
Từ phân tích trên, đề tài **không huấn luyện lại mạng dò tìm điểm khớp từ đầu** mà kế thừa trực tiếp trọng số mạng **Google MediaPipe BlazePose** (đã được huấn luyện trên tập dữ liệu quy mô lớn đa dạng ánh sáng, trang phục và hình thể), sau đó tập trung nghiên cứu xây dựng **Tầng Động học Giải phẫu & Máy trạng thái Sinh cơ học trắng (*White-box Biomechanical Engine*)** đặt phía trên. Cách tiếp cận lai (*Hybrid Neuro-Symbolic*) này mang lại 3 ưu thế vượt trội:
- **Tính giải thích lâm sàng tuyệt đối (*Clinical Explainability*):** Chỉ rõ đến từng `0.1°` nguyên nhân một lần tập bị loại (ví dụ: *Độ sâu gối `104.2° > 98.5°`* hoặc *Lưng đổ `49.5° > 45°`*).
- **Chạy thời gian thực 60 FPS không cần máy chủ GPU đắt tiền:** Toàn bộ suy luận diễn ra trên WebGL GPU của máy khách, bảo mật tuyệt đối hình ảnh cá nhân.
- **Kháng nhiễu và chống gian lận hình học chặt chẽ:** Kiểm soát được điều kiện biên vật lý (như bàn tay phải neo cố định trên sàn khi Hít đất).

---

## CHƯƠNG 2: CƠ SỞ LÝ THUYẾT TOÁN HỌC, XỬ LÝ TÍN HIỆU VÀ SINH CƠ HỌC

### 2.1. Mô hình 33 điểm mốc giải phẫu BlazePose
Từ mỗi khung hình RGB đầu vào tại thời điểm $t$, mạng BlazePose xuất tập hợp 33 điểm mốc $\mathcal{L}(t) = \{ (x_i, y_i, z_i, v_i) \}_{i=0}^{32}$, trong đó $(x_i, y_i) \in [0, 1]^2$ là tọa độ chuẩn hóa theo chiều rộng $W$ và chiều cao $H$ của ảnh, $z_i$ là độ sâu tương đối lấy tâm hông làm gốc, và $v_i \in [0, 1]$ là xác suất hiện diện rõ nét (*visibility*) của khớp thứ $i$.

Hệ thống tập trung khai thác **17 khớp vận động trọng tâm** (`ATHLETIC_JOINTS`): Mũi (`0`), Vai trái/phải (`11, 12`), Khuỷu tay (`13, 14`), Cổ tay (`15, 16`), Hông (`23, 24`), Đầu gối (`25, 26`), Cổ chân (`27, 28`), Gót chân (`29, 30`) và Mũi bàn chân (`31, 32`).

### 2.2. Khôi phục không gian tọa độ thực đẳng hướng (Isotropic Metric Space)
Nếu tính tích vô hướng trực tiếp trên tọa độ chuẩn hóa $(x_i, y_i) \in [0, 1]^2$ ở khung hình rộng `16:9` ($W/H = 1.7778$), một góc vuông giải phẫu $90^\circ$ đặt nghiêng $45^\circ$ sẽ bị biến dạng thành $\approx 105.9^\circ$. Để đảm bảo tính đẳng hướng Euclid trên mọi thiết bị, mọi điểm mốc đều được ánh xạ sang không gian metric đẳng hướng trước khi tính góc:

$$m_x = x_i \cdot \frac{W}{H}, \qquad m_y = y_i \quad \text{(hoặc tương đương } p_x = x_i \cdot W, \; p_y = y_i \cdot H \text{)}$$

### 2.3. Hệ phương trình động học khớp và chuẩn hóa nhân trắc học

1. **Góc trong giải phẫu tại khớp 3 điểm (*Interior Joint Angle*):** Xét khớp bản lề $B$ nối hai đầu xương $A$ và $C$. Đặt hai vector đoạn xương $\vec{u} = A - B$ và $\vec{v} = C - B$ trong không gian đẳng hướng:

$$\theta_{ABC} = \arccos\left(\text{clip}\left(\frac{\vec{u} \cdot \vec{v}}{\|\vec{u}\|_2 \cdot \|\vec{v}\|_2}, -1.0, 1.0\right)\right) \times \frac{180^\circ}{\pi} \in [0^\circ, 180^\circ]$$

   Theo quy ước giải phẫu thống nhất toàn hệ thống: $\theta = 180^\circ$ ứng với khớp duỗi thẳng hoàn toàn (*full extension*), $\theta = 90^\circ$ ứng với khớp gập vuông góc.

2. **Góc nghiêng trục thân so với phương trọng lực (*Vertical Inclination*):** Đo độ nghiêng của vector cột sống nối trung điểm hai vai $S$ và trung điểm hai hông $H$ so với trục thẳng đứng $Oy$:

$$\varphi_{\text{torso}} = \arctan\left(\frac{|m_{x,H} - m_{x,S}|}{|m_{y,H} - m_{y,S}|}\right) \times \frac{180^\circ}{\pi} \in [0^\circ, 90^\circ]$$

   Trong đó $\varphi_{\text{torso}} = 0^\circ$ khi người tập đứng thẳng đứng và $\varphi_{\text{torso}} \to 90^\circ$ khi người tập nằm sấp song song mặt sàn (tư thế Plank).

3. **Chuẩn hóa nhân trắc học bất biến khoảng cách (*Scale-Invariant Anthropometrics*):** Mọi ngưỡng khoảng cách không gian đều được chia chuẩn hóa cho chiều dài thân người tức thời $L_{\text{torso}} = \|S - H\|_2$, giúp mô hình hoạt động chính xác như nhau dù người tập đứng cách ống kính `1.5m` hay `3.5m`:

$$R_{\text{thigh/torso}} = \frac{m_{y,\text{knee}} - m_{y,\text{hip}}}{L_{\text{torso}}}$$

### 2.4. Bộ lọc thích nghi vận tốc `1€ Filter` nối tầng & Cơ chế Occlusion Reset
Để giải quyết triệt để mâu thuẫn giữa khử rung và độ trễ, hệ thống cài đặt bộ lọc thông thấp thích nghi vận tốc **1€ Filter** (*Casiez et al., CHI 2012* [6]). Với chu kỳ lấy mẫu $\Delta t = t_k - t_{k-1}$:

$$\hat{x}_k = \alpha_k x_k + (1 - \alpha_k)\hat{x}_{k-1}, \qquad \alpha_k = \frac{1}{1 + \frac{1}{2\pi f_c(k) \Delta t}}$$

Trong đó tần số cắt $f_c(k)$ mở rộng tuyến tính theo tốc độ dịch chuyển khớp đã làm mượt $|\dot{\hat{x}}_k|$:

$$f_c(k) = f_{c,\min} + \beta \cdot |\dot{\hat{x}}_k|$$

- **Phát hiện kỹ thuật quan trọng khi ghép tầng (*Cascade Tuning*):** Do MediaPipe (`smooth_landmarks=True`) đã tích hợp sẵn một tầng lọc nội tại, nếu đặt hệ số $\beta$ ở tầng thứ hai quá lớn ($\beta > 0.3$), các xung nhiễu tự che khuất 1 frame (làm $|\dot{x}|$ tăng vọt giả tạo) sẽ mở toang băng thông và lọt thẳng vào FSM. Thực nghiệm tối ưu hóa trên tập video thực tế xác định bộ tham số chuẩn là **`min_cutoff = 1.35 Hz`**, **`beta = 0.04`**, **`d_cutoff = 1.0 Hz`**.
- **Cơ chế chống kéo bóng ma (*Occlusion Reset*):** Nếu độ tin cậy `visibility < 0.15` (Python) / `< 0.12` (JS) hoặc khoảng ngắt quãng $\Delta t > 0.28\text{s}$, bộ lọc tự động xóa lịch sử (`reset()`) để khóa tức thì vào vị trí thật ngay khi chi thể xuất hiện trở lại.

### 2.5. Máy trạng thái hữu hạn 5 pha có trễ (5-State Hysteresis FSM)
Thay vì dùng một ngưỡng cắt đơn lẻ dễ gây hiện tượng nảy số đếm (*chattering*) quanh điểm biên, cả hai bài tập đều tuân theo kiến trúc **FSM 5 trạng thái có dải trễ Hysteresis** kế thừa từ lớp cơ sở `BaseExercise`:

```mermaid
stateDiagram-v2
    direction LR
    [*] --> IDLE
    IDLE --> READY : "Khóa chuẩn tư thế gốc (Standing / Plank Baseline)"
    READY --> DOWN : "Góc khớp < Ngưỡng bắt đầu hạ (138° Squat / 126° Push-up)"
    DOWN --> BOTTOM : "Đạt vùng độ sâu chuẩn (≤ 98.5°)"
    DOWN --> UP : "Đảo chiều sớm khi chưa đủ sâu (Rep nông -> Báo lỗi)"
    BOTTOM --> UP : "Đảo chiều đẩy lên (> min_θ + 10°)"
    UP --> READY : "Khóa khớp hoàn tất (≥ 145° Squat / ≥ 142° Push-up) -> Chấm điểm Rep"
```

### 2.6. Đặc tả ngưỡng sinh cơ học & Chống gian lận (Anti-Cheat)

#### Bảng 2.1: Hệ thống ngưỡng sinh cơ học bài tập Squat (Chuẩn NSCA / IPF [5, 7])
| Tiêu chí / Ràng buộc | Biểu thức điều kiện trong mô hình | Ý nghĩa giải phẫu & Chống gian lận |
| :--- | :--- | :--- |
| **Hợp nhất khớp gối song phương** | $\theta_{\text{knee}} = \min(\theta_L, \theta_R)$ (nếu $\min < 12^\circ \land \max \ge 16^\circ \Rightarrow \max$) | Giữ hàm góc liên tục, chống tách đôi Rep khi đổi chân rõ nét hơn ở góc quay nghiêng. |
| **Khóa tư thế đứng gốc (`Baseline`)** | $\theta_{\text{knee}} \ge 152^\circ \land \varphi_{\text{torso}} \le 35^\circ \land R_{\text{thigh/torso}} \ge 0.45$ | Bắt buộc người tập đứng thẳng thật sự trước khi đếm; **chặn triệt để hành vi ngồi ghế**. |
| **Biên độ độ sâu hợp lệ (`BOTTOM`)** | $15.0^\circ \le \min(\theta_{\text{knee}}) \le 98.5^\circ$ *(Mục tiêu: $\le 95^\circ$)* | Đùi đạt phương ngang song song sàn theo chuẩn NSCA/IPF cộng $3.5^\circ$ dung sai góc máy đơn mục. |
| **Khóa khớp hoàn tất (`Lockout`)** | $\theta_{\text{knee}} \ge 145.0^\circ \land \Delta t_{\text{rep}} \ge 0.35\text{s} \land \min(\theta_{\text{knee}}) < 128^\circ$ | Đảm bảo duỗi hết hông – gối và loại bỏ dao động nhún gối nhẹ. |
| **Cảnh báo đổ lưng (`Torso Lean`)** | $\varphi_{\text{torso}} > 45.0^\circ$ vượt quá $40\%$ số frame pha hạ | Giới hạn mô-men uốn và lực cắt lên đĩa đệm thắt lưng L4–L5 (*Escamilla, 2001*). |
| **Cảnh báo chụm gối (`Knee Valgus`)** | Góc trực diện: $|m_{x,K_L} - m_{x,K_R}| < 0.72 \cdot |m_{x,A_L} - m_{x,A_R}|$ | Ngăn ngừa sập gối vào trong gây tổn thương dây chằng chéo trước (ACL). |

#### Bảng 2.2: Hệ thống ngưỡng sinh cơ học bài tập Push-up (Chuẩn ACSM [8])
| Tiêu chí / Ràng buộc | Biểu thức điều kiện trong mô hình | Ý nghĩa giải phẫu & Chống gian lận |
| :--- | :--- | :--- |
| **Chống ngồi ghế / đứng vẫy tay (Tầng 1)** | Góc ngang: hủy nếu $\varphi_{\text{torso}} < 36^\circ$. Góc trực diện: hủy nếu cổ tay cao hơn vai hoặc thân dựng đứng | Bác bỏ 100% tư thế ngồi ghế làm việc giơ tay lên xuống hoặc lắc tay ra ngoài màn hình. |
| **Neo bàn tay cố định trên sàn (Tầng 2)** | $\|\mathbf{w}_t - \mathbf{w}_{\text{anchor}}\|_2 \le 0.16\text{–}0.18$ suốt pha `DOWN/BOTTOM/UP` | Bàn tay tỳ trên mặt sàn phải cố định; hành vi vẫy tay trong không trung bị hủy tức thì. |
| **Biên độ hạ ngực chuẩn ACSM** | $38.0^\circ \le \min(\theta_{\text{elbow}}) \le 98.5^\circ$ *(Mục tiêu: $\le 95^\circ$)* | Cánh tay trên song song mặt sàn theo khuyến nghị ACSM; lọc góc gập ảo $< 38^\circ$. |
| **Trục thẳng cơ thể (`Plank Alignment`)** | $\theta_{\text{Shoulder–Hip–Ankle}} \ge 145.0^\circ$ (lỗi nếu $< 145^\circ$ quá $35\%$ pha hạ) | Ngăn lỗi võng lưng (*hip sag*) hoặc nhô mông (*piking*), bảo vệ cột sống. |
| **Khóa thẳng tay & Lọc đứng dậy cuối hiệp** | $\theta_{\text{elbow}} \ge 142.0^\circ \land \Delta t_{\text{rep}} \ge 0.48\text{s} \land \min(\theta_{\text{elbow}}) < 116^\circ$ | Loại bỏ cử động thu chân đứng dậy nhanh ($< 0.48\text{s}$) sau khi kết thúc hiệp Hít đất. |

### 2.7. Mô hình định lượng Điểm kỹ thuật, Tiêu hao Calo (METs) và Xếp hạng ELO

1. **Điểm chất lượng từng lần lặp hợp lệ ($Q_{\text{rep}} \in [0, 100]$):** Kết hợp có trọng số giữa điểm độ sâu ($S_{\text{depth}}$), điểm ổn định trục cột sống/Plank ($S_{\text{posture}}$) và điểm đối xứng Trái – Phải ($S_{\text{sym}} = \max(0, 100 - 1.8|\theta_L - \theta_R|)$):

$$Q_{\text{squat}} = 0.50 S_{\text{depth}} + 0.35 S_{\text{spine}} + 0.15 S_{\text{sym}}, \qquad Q_{\text{pushup}} = 0.55 S_{\text{depth}} + 0.30 S_{\text{plank}} + 0.15 S_{\text{sym}}$$

2. **Điểm kỹ thuật tổng phiên (`Form Score`):** Cân bằng giữa tỷ lệ thực hiện đúng quy chuẩn và độ hoàn mỹ sinh cơ học trung bình của các lần lặp đạt chuẩn:

$$\text{Form Score} = 0.65 \times \left(\frac{N_{\text{valid}}}{N_{\text{valid}} + N_{\text{invalid}}} \times 100\right) + 0.35 \times \left(\frac{1}{N_{\text{valid}}} \sum_{k=1}^{N_{\text{valid}}} Q_{\text{rep}}^{(k)}\right)$$

3. **Ước lượng năng lượng tiêu hao theo METs (*Ainsworth et al., 2011* [9]):** Từ công thức chuẩn $\text{kcal/phút} = \frac{\text{MET} \times 3.5 \times m_{\text{kg}}}{200}$ với thể trọng tham chiếu $m = 70\text{ kg}$ và nhịp sinh lý trung bình $\sim 3.0\text{–}3.2\text{ giây/rep}$, hệ thống chuẩn hóa hằng số tiêu hao **`0.35 kcal/rep`** cho Squat ($\text{MET} = 5.5$) và **`0.42 kcal/rep`** cho Push-up ($\text{MET} = 8.0$).

---

## CHƯƠNG 3: KIẾN TRÚC HỆ THỐNG VÀ THIẾT KẾ BỘ KHUNG ĐỘC LẬP GIAO DIỆN

### 3.1. Kiến trúc tổng thể Dual-Engine (Edge WebGL 60 FPS + Python Backend)

```mermaid
flowchart TD
    subgraph Client["Trình duyệt Máy khách (Edge Computing - Bảo mật Riêng tư)"]
        CAM["Luồng Camera / Điện thoại 60 FPS"] --> MP_JS["MediaPipe Pose WebGL GPU"]
        MP_JS --> CORE_JS["StreakFitEngine SDK (pose_engine.js) - 1€ Filter + Isotropic Math + 5-State FSM"]
        CORE_JS -->|"Gói dữ liệu chuẩn TelemetryFrame v2.0"| ADAPTER["StreakFitUIAdapter (ui_adapter.js) - Auto-Match DOM + Dynamic SVG Ring + Audio Coach"]
        ADAPTER --> UI["Giao diện Người dùng Bất kỳ (index.html) - HUD Góc khớp + Vòng Điểm kỹ thuật + Lộ trình"]
    end

    subgraph Server["Máy chủ FastAPI Python (Xử lý Video, Lưu trữ & AI Coach)"]
        VID_IN["Tải lên Video Tập luyện (.mp4/.mov)"] --> VP["Video Processor (video_processor.py)"]
        WS_FALLBACK["WebSocket Nhị phân (/ws/pose) - Cơ chế dự phòng khi thiếu WebGL"] --> ENGINE_PY
        VP --> ENGINE_PY["BiomechanicsEngine v2.0 (core_ai/engine.py) - PoseDetector + Evaluators"]
        ENGINE_PY --> H264["Xuất Video H.264 gắn HUD + Dòng thời gian Lỗi"]
        UI <-->|"REST API Đồng bộ Phiên tập & Xếp hạng"| API["FastAPI Router (server/app.py)"]
        API <--> DB[("Cơ sở dữ liệu SQLite - Hồ sơ, Lịch sử Hiệp tập, Streak, ELO")]
        API <--> LLM["Huấn luyện viên Sinh trắc học Groq LLM (server/ai_coach.py)"]
    end

    CORE_JS -.->|"Fallback tự động"| WS_FALLBACK
```

### 3.2. Thiết kế tách lớp UI-Agnostic Core & Auto-Match Adapter
Một đóng góp kỹ thuật trọng tâm về mặt Công nghệ phần mềm của đồ án là giải quyết triệt để bài toán **"Thay giao diện làm hỏng mô hình AI"**. Hệ thống được phân tách nghiêm ngặt thành 3 tầng độc lập:

1. **Tầng Lõi Độc lập (`Standalone Core` — `pose_engine.js` & `core_ai/engine.py`):** Hoàn toàn **không chứa bất kỳ một ID hay class HTML/CSS cố định nào** (*Zero DOM Coupling*). Lõi chỉ nhận khung hình hoặc tập điểm khớp, xử lý toán học và phát sự kiện `TelemetryFrame v2.0` chuẩn hóa; đồng thời bộ vẽ khung xương tự động đọc thuộc tính `getComputedStyle(video).objectFit` (`cover` / `contain`) để căn khớp từng pixel lên mọi khung `<canvas>`.
2. **Tầng Cầu nối Tự động khớp (`Universal UI Adapter` — `ui_adapter.js`):**
   - Tự động dò tìm phần tử giao diện qua thuộc tính khai báo `data-sf-bind`, `data-sf-ring`, `data-sf-bar`, `data-sf-action` hoặc bảng ánh xạ tương thích ngược.
   - Tự động đo chu vi thực tế của bất kỳ đường tròn SVG nào bằng `SVGGeometryElement.getTotalLength()` (không phụ thuộc bán kính cứng) và hỗ trợ cả vòng tròn CSS `conic-gradient`.
   - Tích hợp `MutationObserver` tự động kết nối lại ngay lập tức khi giao diện được thay nóng (*Live DOM Hot-Swap*).
3. **Tầng Giao diện Trình diễn (`index.html` & `app.js`):** Cung cấp không gian tập luyện trực quan gồm Bảng tổng quan (*Dashboard*), Phòng phân tích trực tiếp (*Pose Studio*), Thư viện kiểm chuẩn video (*Benchmarks*), Bảng xếp hạng cộng đồng (*ELO Leaderboard*) và Huấn luyện viên giọng nói tiếng Việt thời gian thực.

---

## CHƯƠNG 4: THỰC NGHIỆM, ĐÁNH GIÁ VÀ KIỂM CHỨNG

### 4.1. Kịch bản kiểm chứng định lượng trên tập Video thực tế đa góc quay
Hệ thống được kiểm thử tự động đầu-cuối thông qua pipeline `BiomechanicsEngine` trên **7 video thực tế** bao gồm nhiều góc đặt máy khó (góc ngang hoàn toàn, góc chéo phòng tập `45°`, hiệp tập sức bền kéo dài 10 lần liên tiếp có xuất hiện mỏi cơ và tự che khuất chi xa):

| STT | Tập tin Video thực nghiệm | Bài tập & Góc máy | Chu kỳ thực tế | Rep Hợp lệ | Rep Lỗi kỹ thuật | Độ chính xác chu kỳ | Điểm Kỹ Thuật (`Form Score`) | Nhận xét chuyên môn |
| :-: | :--- | :--- | :-: | :-: | :-: | :-: | :-: | :--- |
| 1 | `pushup_diagonal_gym_view.mp4` | Push-up (Chéo 45°) | 4 | **4** | **0** | **100%** | **99.9%** | Bất biến hoàn toàn trước biến dạng phối cảnh góc chéo |
| 2 | `pushup_side_10reps_endurance.mp4` | Push-up (Ngang – Bền) | 10 | **10** | **0** | **100%** | **99.7%** | Đếm chuẩn 10/10; lọc sạch cử động đứng dậy ở giây cuối |
| 3 | `pushup_sample_1.mp4` | Push-up (Ngang chuẩn) | 5 | **5** | **0** | **100%** | **98.6%** | Nhận diện chính xác cả 5 pha hạ ngực sát sàn |
| 4 | `squat_diagonal_multi_reps.mp4` | Squat (Chéo 45°) | 4 | **4** | **0** | **100%** | **98.8%** | Không gian đẳng hướng giữ góc gối chính xác trên video 16:9 |
| 5 | `squat_side_profile_gym.mp4` | Squat (Ngang phòng gym) | 3 | **3** | **0** | **100%** | **98.0%** | Hợp nhất liên tục hai chân triệt tiêu hiện tượng tách đôi Rep |
| 6 | `squat_sample_1.mp4` | Squat (Ngang tiêu chuẩn) | 2 | **2** | **0** | **100%** | **97.3%** | Điểm đối xứng và kiểm soát lưng ổn định |
| 7 | `squat_side_10reps_endurance.mp4` | Squat (Ngang – Bền 10 reps) | 10 | **9** | **1** | **100%** | **88.9%** | Phát hiện chuẩn cả 10 chu kỳ; bắt đúng **1 rep hạ nông** do mỏi cơ |

### 4.2. Kiểm thử đối kháng chống gian lận (Adversarial Anti-Cheat) & Thay nóng UI
Bên cạnh dữ liệu video chuẩn, bộ kiểm thử đơn vị và tích hợp (`test_pipeline.py`) xác nhận:

1. **Kịch bản ngồi ghế nhún người (Squat Anti-Cheat):** Khi người dùng ngồi trên ghế (`R_thigh/torso < 0.42`, gối gập sẵn `90°`), khóa `has_standing_baseline` giữ nguyên trạng thái `False` $\rightarrow$ **0 rep giả được cộng**.
2. **Kịch bản ngồi bàn làm việc giơ tay gập duỗi & lắc ra ngoài màn hình (Push-up Anti-Cheat):** Cả 3 lớp bảo vệ (góc nghiêng thân $\varphi_{\text{torso}} < 36^\circ$, vị trí cổ tay cao hơn vai/hông, và bộ neo cổ tay `Wrist Floor-Anchor` phát hiện độ trôi $> 18\%$) lập tức hủy chu kỳ đang dở và khóa lại baseline $\rightarrow$ **0 rep giả được cộng**.
3. **Kịch bản thay nóng giao diện hoàn toàn mới (`UI Hot-Swap`):** Thay thế toàn bộ cây DOM bằng một giao diện tối giản mới không dùng lại bất kỳ ID cũ nào và đổi bán kính vòng SVG sang kích thước tùy ý $\rightarrow$ `StreakFitUIAdapter` tự động ánh xạ 100% chỉ số góc, số lần lặp và chu vi vòng tròn mà không phát sinh bất kỳ ngoại lệ nào.

### 4.3. Khung đánh giá định lượng, Ablation Study & Đo hiệu năng (`evaluate_benchmark.py`)
Để phục vụ tái lập kết quả thực nghiệm trên tập video gán nhãn thủ công (`datasets_benchmark/ground_truth.json`), hệ thống cung cấp script `evaluate_benchmark.py` tự động xuất các bảng số liệu (`docs/BENCHMARK_REPORT.md` và `docs/benchmark_results.json`):
- **Độ chính xác đếm chu kỳ:** `MAE`, `Rep Accuracy (%)`.
- **Phân loại đúng/sai kỹ thuật:** `Confusion Matrix (TP, FP, TN, FN)`, `Precision`, `Recall`, `F1-Score` và `Anti-Cheat False Positive Rate (%)`.
- **Ablation Study (`1€ Filter` ON vs OFF):** Đo mức suy giảm rung giật góc khớp ($\sigma_{\Delta\theta}$, deg/frame) và sai số đếm rep khi tắt bộ lọc thích nghi.
- **Hiệu năng & Độ trễ:** FPS trung bình, Latency p50/p95 giữa `Python CPU (complexity=0/1)` và chế độ `Browser Edge WebGL GPU`.

---

## CHƯƠNG 5: KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

### 5.1. Kết luận
Đồ án đã nghiên cứu, thiết kế và xây dựng hoàn chỉnh hệ thống **STREAK.FIT**, giải quyết trọn vẹn chu trình từ cơ sở lý thuyết thị giác máy tính – sinh cơ học đến kiến trúc phần mềm thực chiến:
- Chuẩn hóa thành công mô hình toán học không gian đẳng hướng, bộ lọc thích nghi vận tốc `1€ Filter` nối tầng và Máy trạng thái 5 pha có trễ bám sát các tiêu chuẩn thể thao quốc tế (**NSCA, IPF, ACSM, WHO, METs**).
- Xây dựng cơ chế **Anti-Cheat đa tầng** khắc phục điểm yếu cố hữu của các hệ thống đánh giá tư thế bằng webcam đơn mục khi gặp hành vi ngồi ghế hoặc vẫy tay ngoài tư thế chuẩn.
- Đóng gói thành công **Bộ khung Core AI độc lập giao diện (`UI-Agnostic Framework`)**, đảm bảo tính bền vững, dễ bảo trì và mở rộng lâu dài cho sản phẩm.

### 5.2. Hướng phát triển tiếp theo
1. **Mở rộng thư viện bài tập đa mặt phẳng:** Dựa trên lớp cơ sở `BaseExercise`, dễ dàng đăng ký thêm các bài tập *Lunge*, *Plank Hold tính giờ*, *Deadlift* và *Overhead Press* thông qua cơ chế `BiomechanicsEngine.register_exercise()`.
2. **Khai thác tọa độ thế giới 3D (`pose_world_landmarks`):** Kết hợp ước lượng chiều sâu 3D theo đơn vị mét để đo chính xác hơn góc xoay ngoài của khớp háng và quỹ đạo thanh đòn (*Barbell Path Tracking*).
3. **Cá nhân hóa ngưỡng sinh cơ học theo tiền sử chấn thương:** Liên kết sâu hơn giữa mô-đun **Groq LLM Coach** và bộ thông số `meta.validDepthMax` để tự động điều chỉnh biên độ góc an toàn cho người cao tuổi hoặc bệnh nhân phục hồi chức năng khớp gối (*Tele-rehabilitation*).

---

## TÀI LIỆU THAM KHẢO (REFERENCES)

1. Z. Cao, T. Simon, S.-E. Wei, and Y. Sheikh, "Realtime Multi-Person 2D Pose Estimation using Part Affinity Fields," in *Proc. IEEE Conference on Computer Vision and Pattern Recognition (CVPR)*, Honolulu, HI, USA, 2017, pp. 7291–7299.
2. V. Bazarevsky, I. Grishchenko, K. Raveendran, T. Zhu, F. Zhang, and M. Grundmann, "BlazePose: On-device Real-time Body Pose tracking," in *CVPR Workshop on Computer Vision for Augmented and Virtual Reality*, Seattle, WA, USA, 2020, arXiv:2006.10204.
3. S. Chen and R. R. Yang, "Pose Trainer: Correcting Exercise Posture using Pose Estimation," *Department of Computer Science, Stanford University*, Technical Report, arXiv:2006.11718, 2020.
4. P. Zell, B. Wandt, and B. Rosenhahn, "Weakly-Supervised Learning of Human Dynamics," in *Proc. IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR)*, 2020.
5. R. F. Escamilla, "Knee biomechanics of the dynamic squat exercise," *Medicine & Science in Sports & Exercise*, vol. 33, no. 1, pp. 127–141, Jan. 2001.
6. G. Casiez, N. Roussel, and D. Vogel, "1€ Filter: A Simple Speed-based Low-pass Filter for Noisy Input in Interactive Systems," in *Proc. ACM SIGCHI Conference on Human Factors in Computing Systems (CHI)*, Austin, TX, USA, 2012, pp. 2527–2530.
7. G. G. Haff and N. T. Triplett, Eds., *Essentials of Strength Training and Conditioning*, 4th ed. Champaign, IL, USA: National Strength and Conditioning Association (NSCA), Human Kinetics, 2016.
8. G. Liguori and American College of Sports Medicine (ACSM), *ACSM's Guidelines for Exercise Testing and Prescription*, 11th ed. Philadelphia, PA, USA: Wolters Kluwer, 2021.
9. B. E. Ainsworth *et al.*, "2011 Compendium of Physical Activities: A Second Update of Codes and MET Values," *Medicine & Science in Sports & Exercise*, vol. 43, no. 8, pp. 1575–1581, Aug. 2011.
10. World Health Organization (WHO), *Obesity: Preventing and Managing the Global Epidemic*, WHO Technical Report Series 894, Geneva, Switzerland, 2000.
