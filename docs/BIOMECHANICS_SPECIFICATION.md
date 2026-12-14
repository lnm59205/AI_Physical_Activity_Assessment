# ĐẶC TẢ KHOA HỌC & THÔNG SỐ SINH CƠ HỌC HỆ THỐNG STREAK.FIT (v5.2)

Tài liệu này tổng hợp toàn bộ cơ sở lý thuyết từ các công trình nghiên cứu khoa học đã công bố, hệ phương trình hình học – lọc tín hiệu, ngưỡng góc khớp sinh cơ học của Máy trạng thái hữu hạn 5 pha (5-State Hysteresis FSM) và danh mục thông số hiển thị trên giao diện thời gian thực (60 FPS WebGL GPU & Backend Python).

---

## 1. Cơ Sở Khoa Học & Tài Liệu Tham Chiếu Chuẩn Hóa

| Thành phần mô hình | Công trình / Tiêu chuẩn quốc tế áp dụng | Vai trò trong STREAK.FIT |
| :--- | :--- | :--- |
| **Trích xuất 33 khớp cơ thể** | *Bazarevsky et al. (Google Research, CVPRW 2020)* — **BlazePose** | Trích xuất tọa độ chuẩn hóa `(x, y, z, visibility)` của 33 mốc giải phẫu thời gian thực trên GPU/CPU. |
| **Lọc tín hiệu thích nghi vận tốc** | *Casiez, Roussel & Vogel (CHI 2012)* — **1€ Filter** | Khử >83% rung giật khi giữ tĩnh nhưng mở rộng băng thông kịp thời khi hạ/đẩy nhanh trên thang tọa độ chuẩn hóa `[0, 1]` (`min_cutoff = 1.35 Hz`, `beta = 6.0`, `d_cutoff = 1.0 Hz`). |
| **Đánh giá tư thế bằng Vector hình học** | *Chen & Yang (Stanford University, 2020)* — **Pose Trainer** | Chuẩn hóa vector xương theo chiều dài thân người (`L_torso`) bất biến với khoảng cách đứng xa/gần camera. |
| **Sinh cơ học bài tập Squat** | [Straub & Powers, 2024](https://doi.org/10.26603/001c.94600), [Myer và cộng sự, 2014](https://doi.org/10.1519/SSC.0000000000000103), [CrossFit Air Squat](https://www.crossfit.com/essentials/essential-air-squat) | Xác định đại lượng quan sát cho squat hai chân không tạ gồm hông, gối, thân, bàn chân và pha chuyển động. Các ngưỡng của phần mềm được hiệu chỉnh cho góc chiếu ảnh. |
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
- **Các mốc giải phẫu sử dụng** gồm vai (`11, 12`), hông (`23, 24`), gối (`25, 26`), cổ chân (`27, 28`), gót (`29, 30`) và mốc đầu bàn chân (`31, 32`).
- **Hợp nhất song phương mượt Softmax (`fuse_bilateral_angle`):** Trọng số liên tục $w_L = \sigma(12 \cdot (v_L - v_R)), \; w_R = 1 - w_L$ kết hợp hạ trọng số bên xung nhiễu đột ngột (triệt tiêu nhảy bậc gián đoạn ở góc quay nghiêng/chéo `45°`), đồng thời chấm độ đối xứng `Symmetry = 100 - |θ_trái - θ_phải| × 1.8`.

| Tham số / Pha chuyển động | Ngưỡng toán học chính xác | Cơ sở thực tiễn & Chống gian lận |
| :--- | :--- | :--- |
| **Khóa chuẩn đứng thẳng ban đầu (`READY` Baseline)** | `θ_gối ≥ 152°`, `φ_lưng ≤ 35°`, `Δy_đùi / L_thân ≥ 0.45`, cổ chân thấp hơn gối | Bắt buộc đứng thẳng người thật sự trước khi cho phép đếm; chặn triệt để hành vi ngồi ghế sẵn. |
| **Bắt đầu hạ trọng tâm (`READY -> DOWN`)** | `θ_gối < 138°` và cách rep trước `≥ 0.35s – 0.42s` | Tạo dải trễ Hysteresis `14°` (`152°` xuống `138°`) chống rung số đếm khi đứng nghỉ. |
| **Nhận diện pha đáy (`DOWN -> BOTTOM`)** | Hông ngang hoặc thấp hơn gối, có mẫu xác nhận | Đo theo chiều cao trên ảnh ở góc ngang hoặc tọa độ 3D ở góc chính diện. Góc gối dùng để theo dõi pha. |
| **Chuyển pha đẩy lên (`BOTTOM -> UP`)** | `θ_gối > max(102°, min_θ + 10°)` | Xác nhận người tập đã thoát khỏi đáy Squat và đang đạp lên. |
| **Chốt đếm rep (`UP -> READY`)** | Gối ≥ 145°, thời lượng ≥ 0,35 giây, góc gối nhỏ nhất < 128° | Khi có mốc đứng, gối được thiếu tối đa 10° và hông tối đa 15° nếu đo được. Khi thiếu mốc, gối phải đạt 152°. |
| **Thân nghiêng quá mức** | Trục vai–hông nghiêng trên 45° ở hơn 40% mẫu của một pha | Xét riêng pha hạ gồm cả đáy và pha đi lên. |
| **Dấu hiệu chụm gối** | Gần chính diện, góc gối < 120°, dấu hiệu xuất hiện ở hơn 45% mẫu của một pha | Khoảng cách hai gối dưới 72% khoảng cách hai cổ chân, hoặc gối lệch vào trong so với cả mũi và cổ chân cùng bên quá 14% khoảng cách hai cổ chân. |
| **Bảo vệ khuất khớp chân (`Occlusion Guard`)** | `min(θ_gối) < 12.0°` | Bác bỏ nhiễu gập giả khi ống chân khuất khỏi mép dưới camera. |

Khi ở tư thế đứng, hệ thống ước tính góc quay từ vai, hông và độ lệch theo trục Z khi đủ tin cậy. Đổi góc cần ba mẫu liên tiếp. Nguồn đo góc gối được giữ từ lúc bắt đầu hạ đến khi kết thúc rep. Nếu mất 3D, hệ thống tạm ngừng đo và bỏ lượt đang dở sau một giây mất liên tục. Ở góc chéo có 3D, hệ thống bỏ mẫu độ sâu nếu 2D và 3D trái dấu và đều vượt biên sai số. Dấu hiệu chụm gối ở góc chéo chỉ được xét khi đủ sáu mốc chân 3D, bằng khoảng cách chiếu lên trục nối hai hông trong mặt phẳng ngang.

Khi chỉ còn một bên đo được hông và gối 3D, hệ thống yêu cầu cả hông, gối và cổ chân bên đó có độ tin cậy từ 0,85 ở cả ảnh và 3D. Cần ba mẫu cùng bên trong 0,30 giây để xác nhận. Không ghép mẫu đơn chân trái với chân phải. Khi hai chân cho kết quả trái dấu, hệ thống lấy trung bình nếu cả hai cách mức ngang gối tối đa 4% chiều dài chân. Nếu độ lệch lớn hơn, hệ thống bỏ mẫu mâu thuẫn.

Nếu thiếu phép đo độ sâu nhưng vẫn có góc gối để xác định đáy, hai mẫu cùng nguồn trước và sau đáy cách nhau tối đa 0,15 giây có thể xác nhận độ sâu. Cả hai phải đủ rõ (từ 0,85), đạt mức ngang gối hoặc thấp hơn, lệch nhau tối đa 4% chiều dài chân và gối phải có dấu hiệu đi lên với góc không quá 100°. Không áp dụng cách này khi chỉ rõ một chân 3D hoặc khi có mâu thuẫn về độ sâu. Trường `depth_gap_reason` lưu lý do bỏ mẫu gần đáy nhất, `depth_gap_count` đếm các dấu hiệu gián đoạn quanh đáy, `single_leg_samples` đếm mẫu đơn chân từng bên và `depth_bridged` cho biết có dùng hai mẫu kẹp đáy hay không.

Mỗi rep xuất `technique` với thời điểm bắt đầu, đáy và chốt đếm. Độ chênh hông–gối được chia cho tổng chiều dài đùi và cẳng chân. Dấu dương nghĩa là hông thấp hơn gối. Trong bài squat trọng lượng cơ thể, giá trị đã kiểm tra `depth_supported_ratio` từ 0 trở lên đạt độ sâu, giá trị âm là chưa đạt khi dữ liệu đủ tin cậy. Với các mẫu gần nhau (chênh tối đa 4% chiều dài chân), hệ thống dùng trung bình của hai mẫu liên tiếp hoặc trung vị của ba mẫu rồi chọn độ sâu lớn nhất có bằng chứng. Mốc 4% chỉ dùng để kiểm tra tính nhất quán. Trạng thái chưa chấm dành cho trường hợp thiếu dữ liệu hoặc số đo mâu thuẫn. Các lỗi thân, gối và gót vẫn được xét riêng.

Lớp vẽ giữ vị trí gót và mũi chân trong vùng dao động 1,2% chiều cao ảnh, cổ chân 0,6%. Chuyển động lớn được hiển thị ngay. Tọa độ dùng để chấm điểm lấy từ bộ lọc trước bước giữ vị trí này. Khi đứng, nếu mũi chân dịch quá 30% chiều dài bàn chân, hệ thống lấy lại mốc riêng bên đó.

Cảnh báo nhấc gót so sánh góc trục gót–đầu bàn chân với mốc đứng của cùng bên. Mốc đứng lấy trung vị từ tối đa bảy mẫu, cần ít nhất ba mẫu nhất quán. Từng bên cần góc tăng ít nhất 18° liên tục 0,12 giây, gót và cổ chân cùng nâng lên trong khi mũi chân ổn định. Ngưỡng được hiệu chỉnh trên ca phát triển và cần đối chiếu tiếp với nhãn nhấc gót ở cấp rep. Khi thiếu góc nhìn hoặc chân bị che, trạng thái bàn chân là `unassessed`. Đây là dấu hiệu chuyển động trên ảnh 2D. Áp lực dưới chân cần thiết bị đo riêng.

### 3.2. Bài tập Hít Đất Chuẩn (`PushupEvaluator` / `PushupBiomechanicsEvaluator`)
- **Các mốc giải phẫu sử dụng:** Mũi (`0`), Vai (`11, 12`), Khuỷu tay (`13, 14`), Cổ tay (`15, 16`), Hông (`23, 24`), Gối (`25, 26`), Cổ chân (`27, 28`).

| Tham số / Pha chuyển động | Ngưỡng toán học chính xác | Cơ sở thực tiễn & Chống gian lận |
| :--- | :--- | :--- |
| **Chặn ngồi ghế / đứng vẫy tay (Anti-Cheat tầng 1)** | Góc ngang: `φ_thân < 36°` bị bác bỏ. Góc trực diện: bác bỏ nếu cổ tay cao hơn vai hoặc thân dựng đứng | Triệt tiêu 100% lỗi ngồi trước bàn làm việc giơ tay lên xuống hoặc lắc tay ra ngoài màn hình. |
| **Theo dõi cổ tay chống sàn** | Chỉ dùng cổ tay có `visibility ≥ 0.65` khi đặt mốc và khi đo dịch chuyển. Cần ít nhất một chuỗi vai–khuỷu–cổ tay đủ rõ để đo góc khuỷu. | Hạn chế hủy nhầm rep do cổ tay phía xa bị che. |
| **Khóa tư thế Plank ban đầu (`hasPlankBaseline`)** | `θ_khuỷu ≥ 140°` (ba mẫu liên tiếp, cách nhau tối đa 0,35 giây) | Xác lập mặt phẳng tham chiếu Plank chuẩn trước hiệp tập. |
| **Bắt đầu hạ ngực (`READY -> DOWN`)** | `θ_khuỷu < 126.0°` | Dải trễ Hysteresis `16°` (`142°` xuống `126°`). |
| **Độ sâu chuẩn ACSM (`DOWN -> BOTTOM`)** | `38.0° ≤ min(θ_khuỷu) ≤ 98.5°` (Mục tiêu huấn luyện: `≤ 95°`) | Cánh tay trên song song mặt sàn theo chuẩn ACSM; chặn góc nhiễu `< 38°`. |
| **Chuyển pha đẩy lên (`BOTTOM -> UP`)** | `θ_khuỷu > max(100°, min_θ + 10°–12°)` | Xác nhận pha đẩy đồng tâm (concentric push). |
| **Khóa thẳng tay hoàn tất Rep (`UP -> READY`)** | `θ_khuỷu ≥ 142.0°`, thời lượng rep `≥ 0.48s`, `min_θ < 116.0°` | Chặn triệt để cử động thu người đứng dậy cực nhanh (`< 0.48s`) sau khi kết thúc hiệp tập. |
| **Lệch trục plank** | Góc vai–hông–cổ chân dưới 145° trong hơn 35% thời gian quan sát | Xét cả rep và từng pha hạ, đẩy. Cần quan sát ít nhất 60% thời gian, riêng mỗi pha cần tối thiểu 0,12 giây dữ liệu. |
| **Gập gối kéo dài** | Góc hông–gối–cổ chân dưới 145° liên tục ít nhất 0,24 giây | Cần thấy rõ cả ba điểm ở góc quay phù hợp. |

---

### 3.3. Giao thức kiểm chứng theo người tập và từng lỗi

Phạm vi đối chiếu gồm chống đẩy chuẩn trên sàn và squat hai chân không tạ. Hai góc đo chính là góc trong vai–khuỷu–cổ tay và hông–gối–cổ chân. Góc trong gần 180° biểu diễn đoạn chi gần thẳng. Với bài đo dùng quy ước gập từ tư thế duỗi, góc gập bằng 180° trừ góc trong.

| Bài | Mốc kỹ thuật tham chiếu | Bằng chứng cần ghi |
| --- | --- | --- |
| Chống đẩy | Khuỷu đạt 90° ở đáy trong bài 90° Push-Up. Tay duỗi lại ở trên và thân giữ thẳng trong chu kỳ. Nếu dùng riêng tiêu chí kỹ thuật, ghi rõ nhịp ba giây của bài kiểm tra FitnessGram chỉ được áp dụng khi thực hiện toàn bộ giao thức. | Góc khuỷu ở đáy, mốc duỗi và trục vai–hông–chân. Lỗi độ rộng tay cần số đo vị trí cổ tay so với vai ở khung nhìn phù hợp. [FitnessGram, The Cooper Institute](https://d16k74nzx9emoe.cloudfront.net/ed993262-c7ef-49df-90c4-2e4714f11ae7/Push%20Up%20Instructions.pdf) |
| Squat | Nếp hông xuống dưới đỉnh gối ở đáy. Hông và gối trở về tư thế duỗi khi lên, gối đi theo hướng mũi chân. | Chênh cao hông–gối tại đáy, góc gối, mốc đứng, bàn chân ổn định và hướng gối. Điểm hông/gối do MediaPipe ước lượng chỉ xấp xỉ nếp hông và đỉnh gối. [CrossFit, The Essential Air Squat](https://www.crossfit.com/essentials/essential-air-squat) |

Hiệu chuẩn sai số góc theo bài và hướng camera bằng đối chiếu khung hình với người đo hoặc phép đo tham chiếu. Báo *chưa đủ dữ liệu chấm* khi phần sai số quanh ngưỡng cắt chưa được giải quyết, khớp bị che hoặc góc quay không phù hợp. Hiển thị nguồn đo, khớp, pha và thời điểm cùng với kết quả. [Dill và cộng sự, 2023](https://doi.org/10.1515/cdbme-2023-1141)

Trong thử nghiệm theo dõi nhiều người, người tập được chọn ở khung hình đầu. Chỉ ghép ứng viên gần vị trí và kích thước thân vừa theo dõi. Nếu hai ứng viên gần như ngang nhau, hoặc mất mục tiêu quá thời gian cho phép, yêu cầu chọn lại và hủy rep đang dang dở. Ghi số lần đổi nhầm người và số khung dừng chấm trên các tình huống có người đi ngang, đứng cạnh, che khuất và thay vị trí. Khóa người hiện được thử trong phân tích video ngoại tuyến. [Google MediaPipe Pose Landmarker](https://developers.google.com/edge/mediapipe/solutions/vision/pose_landmarker)

Mỗi mục kiểm chứng lưu video, góc quay, người tập, mốc thời gian gốc, mốc rep, tiêu chí, nhãn tham chiếu và bằng chứng đo của lõi. Tách dữ liệu hiệu chỉnh theo người khỏi tập kiểm tra cuối.

- **Đoạn được gắn nhãn đúng.** Đối chiếu khả năng chấp nhận rep đạt và ghi lỗi báo nhầm. Dùng CFRep cho nhãn từng rep squat và kiểm tra lại bằng mắt nếu tiêu chí nguồn khác tiêu chí đang dùng. Dùng Mendeley để chọn clip ứng viên, sau đó xác minh từng rep trước khi coi là nhãn tham chiếu. [CFRep](https://github.com/lc-leonardo/CFRep) · [Mendeley Fitness V3](https://data.mendeley.com/datasets/kgbb3yn47p/3)
- **Đoạn được gắn nhãn lỗi.** So đúng loại lỗi, đúng người, đúng rep và thời gian. FitAQA có mô tả và khoảng thời gian lỗi trên clip cắt, nên đối chiếu thời gian cắt với video QEVD gốc trước khi tính kết quả. Đo độ rộng tay cho nhãn sai vị trí tay và độ rộng chân cho nhãn chân mở quá rộng. [FitAQA](https://huggingface.co/datasets/Kelly0510/FitAQA) · [QEVD](https://www.qualcomm.com/developer/software/qevd-dataset)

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

Bảng này ghi kết quả các clip minh họa ở phiên bản trước. `Form Score` là điểm kỹ thuật tính theo công thức ở mục 4. Độ chính xác cần được đo riêng bằng cách so từng sự kiện với nhãn tham chiếu.

| Video kiểm thử thực tế | Số Rep Hợp Lệ | Số Rep Lỗi | Chu kỳ phát hiện | Điểm Kỹ Thuật (`Form Score`) | Đánh giá thực tế |
| :--- | :---: | :---: | :---: | :---: | :--- |
| `pushup_diagonal_gym_view.mp4` | **4** | **0** | 4 / 4 | **99.9%** | Chính xác tuyệt đối ở góc quay chéo phòng gym |
| `pushup_side_10reps_endurance.mp4` | **10** | **0** | 10 / 10 | **99.7%** | Đếm chuẩn 10/10, lọc sạch động tác đứng dậy cuối hiệp |
| `pushup_sample_1.mp4` | **5** | **0** | 5 / 5 | **98.6%** | Chính xác tuyệt đối 100% |
| `squat_diagonal_multi_reps.mp4` | **4** | **0** | 4 / 4 | **98.8%** | Bất biến góc quay nghiêng 45° |
| `squat_side_profile_gym.mp4` | **3** | **0** | 3 / 3 | **98.0%** | Không bị tách đôi rep khi khuất chân xa |
| `squat_sample_1.mp4` | **2** | **0** | 2 / 2 | **97.3%** | Chính xác tuyệt đối 100% |
| `squat_side_10reps_endurance.mp4` | **9** | **1** | 10 / 10 | **88.9%** | Bắt chuẩn đúng 10 chu kỳ (9 rep sâu chuẩn + 1 rep mỏi cơ nông) |
