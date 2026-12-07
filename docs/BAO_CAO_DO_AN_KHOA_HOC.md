# BÁO CÁO KHOA HỌC & THUYẾT MINH ĐỒ ÁN TỐT NGHIỆP

## ĐỀ TÀI: NGHIÊN CỨU VÀ XÂY DỰNG HỆ THỐNG PHÂN TÍCH, ĐÁNH GIÁ HOẠT ĐỘNG THỂ CHẤT THỜI GIAN THỰC BẰNG THỊ GIÁC MÁY TÍNH VÀ SINH CƠ HỌC (STREAK.FIT)

- **Sinh viên thực hiện:** Lê Ngọc Minh
- **Giảng viên hướng dẫn:** Thầy Lê Trung Hiếu
- **Nền tảng công nghệ cốt lõi:** Google MediaPipe BlazePose (33 Keypoints), Bộ lọc thích nghi vận tốc `1€ Filter`, Máy trạng thái hữu hạn có trễ 5 pha (*5-State Hysteresis FSM*), WebGL GPU 60 FPS, FastAPI & Groq LLM Coach.

---

## TÓM TẮT (ABSTRACT)

**Tiếng Việt:** Tập luyện thể chất tại nhà không có huấn luyện viên giám sát thường dẫn đến sai lệch kỹ thuật, giảm hiệu quả rèn luyện và gia tăng nguy cơ chấn thương cơ – xương – khớp (đặc biệt tại khớp gối và cột sống thắt lưng). Các hệ thống đếm số lần tập truyền thống dựa trên cảm biến đeo (*wearables*) gây bất tiện và không thể đánh giá tư thế toàn thân, trong khi các mô hình học sâu phân loại chuỗi thuần túy (*end-to-end sequence classifiers*) sử dụng camera đơn mục thường thiếu tính giải thích lâm sàng và dễ bị đánh lừa bởi các chuyển động giả (như ngồi ghế, bật nhảy hay vẫy tay trước ống kính). Báo cáo này trình bày thiết kế, thực thi và kiểm chứng định lượng **STREAK.FIT** — một hệ thống đánh giá sinh cơ học không gắn mốc (*markerless biomechanical assessment*) hoạt động theo kiến trúc **Dual-Engine** (WebGL GPU biên trên trình duyệt kết hợp máy chủ Python FastAPI) trong phạm vi hai bài tập trọng tâm **Squat** và **Push-up**. Hệ thống khai thác mạng **BlazePose** để trích xuất 33 điểm mốc giải phẫu, kết hợp khôi phục **không gian tọa độ thực đẳng hướng** (*Isotropic Metric Space*, triệt tiêu sai số chiếu `±31.28°` về `0°`), lọc nhiễu thích nghi vận tốc **`1€ Filter`** hiệu chuẩn thang `[0, 1]` (`beta = 6.0`), **Hợp nhất song phương mượt Softmax** kèm bộ chặn vận tốc góc phi vật lý (`450°/s`), và **Máy trạng thái hữu hạn 5 pha có trễ** dựa trên tiêu chuẩn **NSCA / IPF** và **ACSM**. Ngoài ra, kiến trúc phần mềm được đóng gói theo mô hình **Lõi AI độc lập giao diện** (*UI-Agnostic Core SDK*) với tệp đặc tả ngưỡng dùng chung (`biomechanics_config.json`). Thực nghiệm trên bộ dữ liệu mô phỏng có ghép rep theo thời gian, **13 video người thật trích từ bộ chuẩn công khai Qualcomm `QEVD-FIT-COACH`** (17 lượt chạy) và **7 video đa góc quay thực tế** cho thấy hệ thống đạt **F1 = 100%** trên tập mô phỏng, **đồng nhất 100% Python ↔ JavaScript** trên cả tập mô phỏng (`11/11`) lẫn dữ liệu người thật QEVD (`17/17`), **0.0% False Positive Rate** trên toàn bộ 8 lượt kiểm thử đối kháng Anti-Cheat người thật, đồng thời phân tích rõ giới hạn vật lý của góc chiếu 2D ở góc máy chính diện `0°`.

**English:** *Unsupervised home physical training frequently suffers from improper biomechanics, reduced training efficacy, and elevated musculoskeletal injury risks. Wearable inertial sensors fail to capture full-body kinematic chains, whereas purely black-box sequence classification networks lack clinical explainability and remain vulnerable to adversarial non-exercise motions in front of monocular webcams. This work presents **STREAK.FIT**, a real-time markerless physical activity assessment framework for **Squat** and **Push-up** combining Edge WebGL GPU inference and Python backend video analytics. Building upon MediaPipe BlazePose's 33 anatomical keypoints, we introduce an aspect-ratio-compensated Isotropic Metric Space transformation (reducing ±31.28° projection distortion to 0°), a normalized-scale velocity-adaptive 1€ Filter (`min_cutoff = 1.35 Hz, beta = 6.0`) with occlusion reset, Smooth Softmax Bilateral Fusion with a physical angular slew-rate guard (`450°/s`), multi-layer geometric anti-cheat gating, and a 5-State Hysteresis Finite State Machine grounded in NSCA, IPF, and ACSM clinical guidelines. Furthermore, a decoupled UI-Agnostic Core SDK backed by a shared specification guarantees 100% cross-engine parity between Python and browser JavaScript (`11/11` synthetic, `17/17` real-world QEVD runs). Empirical evaluations across synthetic rep-matched benchmarks, 13 real human clips from the public **Qualcomm QEVD-FIT-COACH** dataset, and 7 multi-angle gym videos demonstrate 100% rep-matched F1 on controlled trajectories, 0.0% false positive rate across 8 real-world anti-cheat runs, `0.118 ms` p50 core math+FSM latency, and transparent error analysis of monocular 2D foreshortening limits.*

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

- **Hiệu chuẩn tham số theo thang tọa độ chuẩn hóa `[0, 1]`:** Do tọa độ đầu ra của MediaPipe nằm trong miền chuẩn hóa $[0, 1]$ (vận tốc dịch chuyển khớp khi tập vào khoảng $0.3\text{–}0.8\text{ đơn vị/giây}$), nếu đặt $\beta$ quá nhỏ ($\beta = 0.04$) bộ lọc sẽ bị phẳng đỉnh (*over-damping*) ở các pha gập/võng lưng nhanh. Kết quả tối ưu hóa định lượng xác định bộ tham số thống nhất giữa Python và JavaScript (`core_ai/biomechanics_config.json`) là **`min_cutoff = 1.35 Hz`**, **`beta = 6.0`**, **`d_cutoff = 1.0 Hz`** — giảm **83.35%** rung giật tĩnh đồng thời giảm **33%** sai số đỉnh góc so với lọc EMA tĩnh.
- **Cơ chế chống kéo bóng ma (*Occlusion Reset*) & Chặn xung vận tốc góc (*Slew-Rate Guard*):** Nếu độ tin cậy `visibility < 0.15` hoặc khoảng ngắt quãng $\Delta t > 0.35\text{s}$, bộ lọc tự động xóa lịch sử (`reset()`); đồng thời chặn xung nhảy góc phi vật lý ($|\Delta\theta / \Delta t| > 450^\circ/\text{s}$ ở $\Delta t \le 0.12\text{s}$) để chống hiện tượng hoán đổi khớp Trái/Phải 1–2 frame của MediaPipe.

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
| **Hợp nhất khớp gối song phương mượt** | $w_L = \sigma(12(v_L - v_R)), \; \theta_{\text{knee}} = w_L\theta_L + (1-w_L)\theta_R$ kèm chặn xung liên tục | Trọng số mượt Softmax theo `visibility`, ưu tiên chi gần ở góc chéo `45°` và không nhảy bậc ở góc ngang `90°`. |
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
        WS_FALLBACK["WebSocket Nhị phân (/ws/live) - Cơ chế dự phòng khi thiếu WebGL"] --> ENGINE_PY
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

### 4.1. Đánh giá định lượng có kiểm soát, Đối chiếu Python ↔ JS và Ablation Study (`evaluate_benchmark.py`)
Hệ thống được kiểm chứng tái lập trên **11 kịch bản mô phỏng có nhiễu Gaussian (`σ = 2.0 px`)** qua cả lõi Python và lõi JavaScript (`test_parity_py_js.py`), chấm điểm theo **ghép từng rep theo mốc thời gian (`±1.5s`)** để tránh hiện tượng bù trừ sai số theo tổng clip (chi tiết tại `docs/BENCHMARK_REPORT.md`):
- **Đếm chu kỳ & Phân loại kỹ thuật (Rep-Level Timestamp Matched):** `MAE = 0.0`, `Precision = 100.0%`, `Recall = 100.0%`, `F1-Score = 100.0%` (`TP=20, FP=0, TN=13, FN=0`), độ chính xác mã lỗi (`SHALLOW_DEPTH`, `TORSO_LEAN`, `KNEE_VALGUS`, `HIP_SAG`) đạt **`100.0%`**.
- **Đồng nhất lõi Python ↔ JavaScript:** Đạt **`11/11 (100.0%)`** trên cả cấu hình `biomechanics_config.json`, số rep, mã lỗi và `Form Score`.
- **Ablation Study — Lọc tín hiệu (`1€ Filter` vs `EMA tĩnh α=0.35` vs `Không lọc`):** `1€ Filter` (`min_cutoff=1.35 Hz, beta=6.0`) giảm **`83.35%`** nhiễu rung ở trạng thái tĩnh, đồng thời giữ sai số đỉnh góc chỉ **`6.83°`** so với **`10.24°`** của lọc EMA tĩnh (giảm **`33%`** độ phẳng đỉnh).
- **Ablation Study — Không gian Đẳng hướng (`Isotropic Metric Space`):** Với góc vuông giải phẫu `90°` đặt nghiêng `45°`, tính góc trực tiếp trên tọa độ chuẩn hóa `[0, 1]` gây sai lệch **`±31.28°`** (`121.28°` trên `16:9`, `58.72°` trên `9:16`), trong khi không gian đẳng hướng trả về chính xác **`90.00°`** (sai số `0.0°`).

### 4.2. Thực nghiệm trên bộ dữ liệu người thật công khai `QEVD-FIT-COACH` (Qualcomm) & Tập đa góc quay
Để đánh giá khách quan trên nhiều người tập thật, hệ thống được kiểm chứng trên **13 phân đoạn video người thật** (10 người tập khác nhau, tổng 17 lượt chạy) trích từ bộ benchmark công khai **Qualcomm Exercise Video Dataset (`QEVD-FIT-COACH`)** [11] thông qua script tái lập `datasets_benchmark/fetch_qevd_subset.py` (chi tiết tại `docs/BENCHMARK_REPORT_QEVD_AND_REAL.md`):

| Nhóm kiểm thử trên `QEVD-FIT-COACH` | Số lượt chạy | Đồng nhất Python ↔ JS | Kết quả thực nghiệm chính |
| :--- | :---: | :---: | :--- |
| **Bài tập chuẩn (Squat & Push-up — 4 người tập)** | 4 | **4/4 (100%)** | Phát hiện ổn định 29 rep hợp lệ (`10/0`, `6/0`, `5/0`, `8/0`), `Form Score` đạt **`97.7% – 99.6%`**. |
| **Bài tập có lỗi kỹ thuật theo nhãn HLV QEVD** | 5 | **5/5 (100%)** | `4/5` clip đạt **0 rep hợp lệ giả**; `1/5` clip *Knee Push-up* (`qevd_0154`) đạt 1 rep với điểm giảm còn `89.6%`. |
| **Chống gian lận người thật (Jumping Jacks, Vẫy tay, Plank tĩnh, Đứng nghỉ)** | 8 | **8/8 (100%)** | **Clip FPR = `0.0%` (`0/8`)**, `0.0` rep giả/phút; lớp chặn nằm sấp mới giảm `qevd_0019 (squat)` từ `3` lỗi giả về **`0`**. |
| **Ablation `1€ Filter` trên toàn bộ 13 video thật QEVD** | 17 | **17/17 (100%)** | Giảm rung giật góc trung bình **`-6.47%`** (`3.651 → 3.415 deg/frame`) và giảm **`-42.5%`** khi giữ Plank tĩnh (`1.86 → 1.07`). |

Bên cạnh QEVD, kiểm thử đối chứng trên **7 video đa góc quay thực tế tại máy** (`90°` ngang, `45°` chéo, dọc `9:16`, độ phân giải 1080p–4K) cho thấy **3/3 video Push-up khớp tuyệt đối** (`5/0`, `4/0`, `10/0`, điểm `98.0% – 99.7%`), `squat_sample_1.mp4` khớp `2/0` (`97.3%`), `squat_diagonal_multi_reps.mp4` bắt đủ cả 5 rep sâu (`5/0`, `98.2%`), và `squat_side_10reps_endurance.mp4` khắc phục mạnh lỗi tách rep từ `6/11` (17 rep ở bản cắt cứng cũ) xuống **`10/0`** (`INTER_LINEAR`) / **`9/3`** (`INTER_AREA`) nhờ Softmax Bilateral Fusion + Slew-Rate Guard.

### 4.3. Đo hiệu năng & Độ trễ thực tế trên khung hình người thật
Thay vì đo trên khung hình trống không có người, hiệu năng CPU Python được đo trực tiếp trên **60 khung hình có người tập thật** (`datasets_benchmark/squat/squat_sample_1.mp4`, độ phân giải `608×1080`, bỏ qua 5 khung hình khởi động):

| Chế độ thực thi | FPS trung bình | Độ trễ p50 (ms) | Độ trễ p95 (ms) |
| :--- | :---: | :---: | :---: |
| Riêng lõi Toán học + `1€ Filter` + FSM (Python) | - | **0.118** | **0.241** |
| Python CPU MediaPipe (`complexity=0`) | **35.6 – 40.4** | **23.78 – 27.81** | **33.95 – 39.03** |
| Python CPU MediaPipe (`complexity=1`) | **16.2 – 30.5** | **32.34 – 54.66** | **44.17 – 104.36** |
| Trình duyệt Edge WebGL GPU (`pose_engine.js`) | *Đo trực tiếp qua `engine.getPerformanceReport()` trên máy trình diễn* | *Theo cấu hình GPU máy khách* | *Theo cấu hình GPU máy khách* |

### 4.4. Kiểm thử tự động hệ thống & Bảo mật
Hệ thống tích hợp 3 bộ kiểm thử tự động chạy hoàn toàn độc lập:
1. **`test_pipeline.py` (11/11 PASS):** Kiểm thử hình học đẳng hướng, `1€ Filter` & Occlusion Reset, Squat/Push-up FSM, Anti-Cheat ngồi ghế / vẫy tay / nằm sấp Plank, Bilateral Fusion 45°, thống kê đồng thời đa lỗi và Timeout 5s/1s.
2. **`test_parity_py_js.py` (11/11 PASS):** Kiểm thử đồng nhất 100% giữa lõi Python và JavaScript SDK qua Node.js.
3. **`test_server_security.py` (PASS 100%, cô lập SQLite tạm & mock SMTP):** Kiểm thử phân quyền Bearer token, chống rò rỉ `password_hash`, chống Path Traversal, chặn tệp tải lên độc hại, chống cộng đúp rep và kiểm chuẩn HUD BGR/ASCII.

### 4.5. Phân tích lỗi và Giới hạn nghiên cứu (Error Analysis & Limitations)
1. **Hiệu ứng rút ngắn phối cảnh 2D ở góc quay chính diện `0°`:** Trên 3 clip Squat nông góc `0°` của QEVD (`0006`, `0010`, `0013`), chuyển động gập gối diễn ra chủ yếu theo trục chiều sâu $Z$, khiến góc chiếu 2D vẫn giữ trên `140°`. Hệ thống đảm bảo an toàn **không cộng nhầm rep hợp lệ (`0` FP)** nhưng chưa phát cảnh báo nông ở góc `0°` thuần túy; do đó góc đặt máy khuyến nghị là **`45°` chéo hoặc `90°` ngang**.
2. **Biến thể chống đẩy quỳ gối (`Knee Push-up`):** Khi dùng khớp gối làm điểm dự phòng cho trục thân (`qevd_0154`), hệ thống chưa tách riêng chuẩn *Standard Push-up* và *Knee Push-up*.
3. **Nhiễu hoán đổi khớp Trái/Phải của BlazePose ở góc ngang `90°`:** Khi hai chi chồng khít nhiều khung hình liên tiếp (`squat_side_10reps_endurance.mp4`), kết quả vẫn nhạy nhẹ với bộ nội suy ảnh đầu vào (`INTER_AREA` vs `INTER_LINEAR`).
4. **Phạm vi bài tập & Điều kiện đo WebGL:** Phiên bản hiện tại tập trung sâu vào 2 bài tập **Squat** và **Push-up** cho 1 người tập trước camera đủ sáng; hiệu năng WebGL 60 FPS phụ thuộc phần cứng GPU trình duyệt máy khách và cần ghi nhận trực tiếp bằng `engine.getPerformanceReport()` trên máy bảo vệ.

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
11. Qualcomm AI Research, *QEVD-FIT-COACH: Qualcomm Exercise Video Dataset Benchmark for Real-Time Fitness Coaching*, Hugging Face Open Dataset (`Voxel51/qualcomm-exercise-video-dataset-benchmark`), 2024–2025.
