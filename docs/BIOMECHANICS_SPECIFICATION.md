# ĐẶC TẢ KHOA HỌC & THÔNG SỐ SINH CƠ HỌC HỆ THỐNG STREAK.FIT (v5.1)

Tài liệu này tổng hợp toàn bộ cơ sở lý thuyết từ các công trình nghiên cứu khoa học đã công bố, hệ phương trình hình học – lọc tín hiệu, ngưỡng góc khớp sinh cơ học của Máy trạng thái hữu hạn 5 pha (5-State Hysteresis FSM) và danh mục thông số hiển thị trên giao diện thời gian thực (60 FPS WebGL GPU & Backend Python).

---

## 1. Cơ Sở Khoa Học & Tài Liệu Tham Chiếu Chuẩn Hóa

| Thành phần mô hình | Công trình / Tiêu chuẩn quốc tế áp dụng | Vai trò trong STREAK.FIT |
| :--- | :--- | :--- |
| **Trích xuất 33 khớp cơ thể** | *Bazarevsky et al. (Google Research, CVPRW 2020)* — **BlazePose** | Trích xuất tọa độ chuẩn hóa `(x, y, z, visibility)` của 33 mốc giải phẫu thời gian thực trên GPU/CPU. |
| **Lọc tín hiệu thích nghi vận tốc** | *Casiez, Roussel & Vogel (CHI 2012)* — **1€ Filter** | Khử >83% rung giật khi giữ tĩnh nhưng mở rộng băng thông kịp thời khi hạ/đẩy nhanh trên thang tọa độ chuẩn hóa `[0, 1]` (`min_cutoff = 1.35 Hz`, `beta = 6.0`, `d_cutoff = 1.0 Hz`). |
| **Đánh giá tư thế bằng Vector hình học** | *Chen & Yang (Stanford University, 2020)* — **Pose Trainer** | Chuẩn hóa vector xương theo chiều dài thân người (`L_torso`) bất biến với khoảng cách đứng xa/gần camera. |
| **Sinh cơ học bài tập Squat** | *Escamilla (2001, Medicine & Science in Sports & Exercise)*; **NSCA** (*Essentials of Strength Training, 4th Ed.*); **IPF Technical Rules** | Xác định góc trong khớp gối khi đùi song song sàn ($\le 95^\circ$, dung sai camera đơn mục $98.5^\circ$), độ nghiêng thân trên $\le 45^\circ$, phát hiện lỗi chụm gối (*Dynamic Knee Valgus*). |
| **Sinh cơ học bài tập Push-up** | **ACSM** (*Guidelines for Exercise Testing and Prescription, 11th Ed.*) | Xác định biên độ hạ ngực góc khuỷu $\le 95^\circ$ (dung sai $98.5^\circ$), khóa thẳng tay $\ge 142^\circ$, giữ thẳng trục cứng Vai–Hông–Cổ chân $\ge 145^\circ$. |
| **Tiêu hao năng lượng (Calories)** | *Ainsworth et al. (2011)* — **Compendium of Physical Activities** | Quy đổi theo chỉ số **METs** chuẩn thực tế (Squat `MET = 5.5` $\rightarrow$ `0.35 kcal/rep`; Push-up `MET = 8.0` $\rightarrow$ `0.42 kcal/rep`). |
| **Phân loại thể trạng BMI** | **WHO** (*World Health Organization Adult BMI Cutoffs*) | Ngưỡng chuẩn quốc tế: `< 18.5` Thiếu cân, `18.5 – 24.9` Bình thường, `25.0 – 29.9` Thừa cân, `>= 30.0` Béo phì. |

---

## 2. Hệ Phương Trình Toán Học & Xử Lý Tín Hiệu

### 2.1. Không gian tọa độ thực đẳng hướng (Isotropic Metric Space)
MediaPipe xuất tọa độ chuẩn hóa $x_{norm}, y_{norm} \in [0, 1]$. Nếu tính góc trực tiếp trên $(x_{norm}, y_{norm})$ ở khung hình `16:9` (`1280×720`) hoặc `9:16` điện thoại, trục ngang bị co/giãn `1.7778` lần làm sai lệch góc khớp tới `12° – 18°`. Hệ thống quy đổi về không gian đẳng hướng trước mọi phép tính vector:
- **Python (`core_ai/geometry.py`):** $p_x = x_{norm} \cdot W, \quad p_y = y_{norm} \cdot H$
- **JS SDK (`public/core/pose_engine.js`):** $m_x = x_{norm} \cdot \frac{W}{H}, \quad m_y = y_{norm}$

### 2.2. Công thức góc trong khớp 3 điểm (Interior Joint Angle)
Với đỉnh khớp $B$ nối hai đầu xương $A$ và $C$ ($\vec{u} = A - B$, $\vec{v} = C - B$):

$$\theta_{ABC} = \arccos\left(\text{clip}\left(\frac{\vec{u} \cdot \vec{v}}{\|\vec{u}\| \cdot \|\vec{v}\|}, -1, 1\right)\right) \times \frac{180^\circ}{\pi} \in [0^\circ, 180^\circ]$$

- Quy ước giải phẫu thống nhất: **$180^\circ$ = duỗi thẳng hoàn toàn**; **$90^\circ$ = vuông góc**.

### 2.3. Công thức góc nghiêng thân người so với phương trọng lực (Vertical Inclination)
Đo góc lệch giữa trục Vai–Hông ($S \rightarrow H$) và trục thẳng đứng $Oy$:

$$\varphi_{torso} = \arctan\left(\frac{|x_H - x_S|}{|y_H - y_S|}\right) \times \frac{180^\circ}{\pi} \in [0^\circ, 90^\circ]$$

- **$0^\circ$**: thân người thẳng đứng hoàn toàn (đứng thẳng).
- **$90^\circ$**: thân người nằm ngang hoàn toàn (tư thế Plank song song sàn).

### 2.4. Bộ lọc thích nghi vận tốc 1€ Filter & Chống kéo bóng ma (Occlusion Reset)
Tần số cắt $f_c$ tự động biến thiên theo tốc độ chuyển động $|\dot{\hat{x}}|$:

$$f_c = f_{c,\min} + \beta \cdot |\dot{\hat{x}}|, \qquad \alpha = \frac{1}{1 + \frac{1}{2\pi f_c \Delta t}}$$

- Cấu hình tầng lọc nối tiếp sau MediaPipe (`smooth_landmarks=True`) hiệu chuẩn cho hệ tọa độ chuẩn hóa `[0, 1]` (`core_ai/biomechanics_config.json`): `min_cutoff = 1.35 Hz`, `beta = 6.0`, `d_cutoff = 1.0 Hz`.
- **Occlusion Guard & Slew-Rate Guard:** Nếu `visibility < 0.15` hoặc khoảng trống thời gian $\Delta t > 0.35\text{s}$, bộ lọc tự động `reset()` để khóa ngay vào vị trí thật khi khớp xuất hiện lại; đồng thời chặn xung vận tốc góc phi vật lý (`> 450°/s` ở `0 < Δt ≤ 0.12s`) nhằm triệt tiêu xung hoán đổi khớp Trái/Phải 1–2 khung hình của MediaPipe.

---

## 3. Bảng Thông Số Sinh Cơ Học & Máy Trạng Thái 5 Pha (FSM)

### 3.1. Bài tập Squat Kỹ Thuật (`SquatEvaluator` / `SquatBiomechanicsEvaluator`)
- **Các mốc giải phẫu sử dụng:** Vai (`11, 12`), Hông (`23, 24`), Đầu gối (`25, 26`), Cổ chân (`27, 28`).
- **Hợp nhất song phương mượt Softmax (`fuse_bilateral_angle`):** Trọng số liên tục $w_L = \sigma(12 \cdot (v_L - v_R)), \; w_R = 1 - w_L$ kết hợp hạ trọng số bên xung nhiễu đột ngột (triệt tiêu nhảy bậc gián đoạn ở góc quay nghiêng/chéo `45°`), đồng thời chấm độ đối xứng `Symmetry = 100 - |θ_trái - θ_phải| × 1.8`.

| Tham số / Pha chuyển động | Ngưỡng toán học chính xác | Cơ sở thực tiễn & Chống gian lận |
| :--- | :--- | :--- |
| **Khóa chuẩn đứng thẳng ban đầu (`READY` Baseline)** | `θ_gối ≥ 152°`, `φ_lưng ≤ 35°`, `Δy_đùi / L_thân ≥ 0.45`, cổ chân thấp hơn gối | Bắt buộc đứng thẳng người thật sự trước khi cho phép đếm; chặn triệt để hành vi ngồi ghế sẵn. |
| **Bắt đầu hạ trọng tâm (`READY -> DOWN`)** | `θ_gối < 138°` và cách rep trước `≥ 0.35s – 0.42s` | Tạo dải trễ Hysteresis `14°` (`152°` xuống `138°`) chống rung số đếm khi đứng nghỉ. |
| **Độ sâu đạt chuẩn (`DOWN -> BOTTOM`)** | `15.0° ≤ min(θ_gối) ≤ 98.5°` (Mục tiêu huấn luyện: `≤ 95°`) | Chuẩn đùi song song sàn NSCA/IPF (`90°–95°`) cộng `3.5°` dung sai góc chiếu nghiêng của camera đơn mục. |
| **Chuyển pha đẩy lên (`BOTTOM -> UP`)** | `θ_gối > max(102°, min_θ + 10°)` | Xác nhận người tập đã thoát khỏi đáy Squat và đang đạp lên. |
| **Khóa khớp hoàn tất Rep (`UP -> READY`)** | `θ_gối ≥ 145.0°`, thời lượng rep `≥ 0.35s – 0.42s`, `min_θ < 126°–128°` | Loại bỏ nhún gối nhẹ không phải Squat thật. |
| **Lỗi gập lưng quá mức (`Excessive Torso Lean`)** | `φ_lưng > 45.0°` kéo dài `> 40%` số frame pha hạ | Bảo vệ cột sống thắt lưng theo khuyến nghị *Escamilla (2001)*. |
| **Lỗi chụm gối (`Frontal Knee Valgus`)** | Góc trực diện (`sh_span > 0.5·L_thân`), `θ_gối < 120°–125°`, `knee_span < 0.72 · ankle_span` trong `> 45%` pha hạ | Ngăn ngừa chấn thương dây chằng chéo trước (ACL). |
| **Bảo vệ khuất khớp chân (`Occlusion Guard`)** | `min(θ_gối) < 12.0°` | Bác bỏ nhiễu gập giả khi ống chân khuất khỏi mép dưới camera. |

### 3.2. Bài tập Hít Đất Chuẩn (`PushupEvaluator` / `PushupBiomechanicsEvaluator`)
- **Các mốc giải phẫu sử dụng:** Mũi (`0`), Vai (`11, 12`), Khuỷu tay (`13, 14`), Cổ tay (`15, 16`), Hông (`23, 24`), Gối (`25, 26`), Cổ chân (`27, 28`).

| Tham số / Pha chuyển động | Ngưỡng toán học chính xác | Cơ sở thực tiễn & Chống gian lận |
| :--- | :--- | :--- |
| **Chặn ngồi ghế / đứng vẫy tay (Anti-Cheat tầng 1)** | Góc ngang: `φ_thân < 36°` bị bác bỏ. Góc trực diện: bác bỏ nếu cổ tay cao hơn vai hoặc thân dựng đứng | Triệt tiêu 100% lỗi ngồi trước bàn làm việc giơ tay lên xuống hoặc lắc tay ra ngoài màn hình. |
| **Neo bàn tay cố định trên sàn (Wrist Floor-Anchor)** | Độ trôi cổ tay `hypot(Δx_norm, Δy_norm) ≤ 0.16 – 0.18` trong suốt pha `DOWN/BOTTOM/UP` | Bàn tay chống sàn thực tế phải đứng yên; vẫy tay trong không trung sẽ hủy Rep tức thì. |
| **Khóa tư thế Plank ban đầu (`hasPlankBaseline`)** | `θ_khuỷu ≥ 140°` (giữ ổn định 3 frame trên WebGL 60 FPS) | Xác lập mặt phẳng tham chiếu Plank chuẩn trước hiệp tập. |
| **Bắt đầu hạ ngực (`READY -> DOWN`)** | `θ_khuỷu < 126.0°` | Dải trễ Hysteresis `16°` (`142°` xuống `126°`). |
| **Độ sâu chuẩn ACSM (`DOWN -> BOTTOM`)** | `38.0° ≤ min(θ_khuỷu) ≤ 98.5°` (Mục tiêu huấn luyện: `≤ 95°`) | Cánh tay trên song song mặt sàn theo chuẩn ACSM; chặn góc nhiễu `< 38°`. |
| **Chuyển pha đẩy lên (`BOTTOM -> UP`)** | `θ_khuỷu > max(100°, min_θ + 10°–12°)` | Xác nhận pha đẩy đồng tâm (concentric push). |
| **Khóa thẳng tay hoàn tất Rep (`UP -> READY`)** | `θ_khuỷu ≥ 142.0°`, thời lượng rep `≥ 0.48s`, `min_θ < 116.0°` | Chặn triệt để cử động thu người đứng dậy cực nhanh (`< 0.48s`) sau khi kết thúc hiệp tập. |
| **Lỗi võng lưng / nhô mông (`Plank Alignment`)** | Góc `Vai–Hông–Chân < 145.0°` kéo dài `> 35%` số frame pha hạ | Đồng bộ 100% với tiêu chí hiển thị `Trục Plank ≥ 145°`. |

---

## 4. Công Thức Chấm Điểm Kỹ Thuật & Năng Lượng Tiêu Hao

1. **Điểm chất lượng từng lần lặp (`Rep Quality`, thang `0 – 100`):**
   - **Squat:** $\text{Quality}_{squat} = 0.50 \cdot S_{depth} + 0.35 \cdot S_{spine} + 0.15 \cdot S_{symmetry}$
   - **Push-up:** $\text{Quality}_{pushup} = 0.55 \cdot S_{depth} + 0.30 \cdot S_{plank} + 0.15 \cdot S_{symmetry}$
2. **Điểm kỹ thuật tổng phiên (`Form Score` hiển thị trên Vòng tròn Studio & Báo cáo Video):**
   $$\text{Form Score} = 0.65 \times \left(\frac{\text{Valid Reps}}{\text{Total Attempts}} \times 100\right) + 0.35 \times \overline{\text{Quality}}_{\text{valid}}$$
3. **Tiêu hao Calo chuẩn METs (*Ainsworth et al., 2011*):**
   - **Squat** (`MET = 5.5`, thể trọng tham chiếu `70 kg`, nhịp sinh lý `~3.2s/rep`): **`0.35 kcal / rep hợp lệ`**.
   - **Push-up** (`MET = 8.0`, thể trọng tham chiếu `70 kg`, nhịp sinh lý `~3.0s/rep`): **`0.42 kcal / rep hợp lệ`**.
4. **Điểm xếp hạng ELO dự kiến (`ELO Preview`):**
   $$\Delta\text{ELO} = \text{Valid Reps} \times \begin{cases} 3, & \text{Form Score} \ge 85\% \\ 2, & \text{Form Score} < 85\% \end{cases}$$

---

## 5. Kết Quả Kiểm Chứng Thực Nghiệm Trên 7 Video Chuẩn

| Video kiểm thử thực tế | Số Rep Hợp Lệ | Số Rep Lỗi | Chu kỳ phát hiện | Điểm Kỹ Thuật (`Form Score`) | Đánh giá thực tế |
| :--- | :---: | :---: | :---: | :---: | :--- |
| `pushup_diagonal_gym_view.mp4` | **4** | **0** | 4 / 4 | **99.9%** | Chính xác tuyệt đối ở góc quay chéo phòng gym |
| `pushup_side_10reps_endurance.mp4` | **10** | **0** | 10 / 10 | **99.7%** | Đếm chuẩn 10/10, lọc sạch động tác đứng dậy cuối hiệp |
| `pushup_sample_1.mp4` | **5** | **0** | 5 / 5 | **98.6%** | Chính xác tuyệt đối 100% |
| `squat_diagonal_multi_reps.mp4` | **4** | **0** | 4 / 4 | **98.8%** | Bất biến góc quay nghiêng 45° |
| `squat_side_profile_gym.mp4` | **3** | **0** | 3 / 3 | **98.0%** | Không bị tách đôi rep khi khuất chân xa |
| `squat_sample_1.mp4` | **2** | **0** | 2 / 2 | **97.3%** | Chính xác tuyệt đối 100% |
| `squat_side_10reps_endurance.mp4` | **9** | **1** | 10 / 10 | **88.9%** | Bắt chuẩn đúng 10 chu kỳ (9 rep sâu chuẩn + 1 rep mỏi cơ nông) |
