# KẾ HOẠCH CHỈNH SỬA & NỘI DUNG CHỐT ĐỀ CƯƠNG ĐỒ ÁN TỐT NGHIỆP (`STREAK.FIT`)

> **Tài liệu chuẩn hóa để nộp Đề cương:** Tổng hợp trên cơ sở đối chiếu hiện trạng hệ thống (`project_audit.md`), biểu mẫu đề cương Khoa CNTT (`De_cuong_DATN_LeNgocMinh.docx`) và yêu cầu bắt buộc từ Giảng viên hướng dẫn (TS. Lê Trung Hiếu).
> **Nguyên tắc cốt lõi:** Chỉ sử dụng **01 tệp đề cương chính thức duy nhất** theo khung **04 chương** và **03 mục tiêu cụ thể** dưới đây; hủy sử dụng bản đề cương mở rộng 05 chương cũ để tránh lệch cam kết khi bảo vệ.

---

## 1. Bảng ánh xạ chỉnh sửa từ Đề cương cũ sang Đề cương mới

### 1.1. Ánh xạ các mục thuyết minh đầu đề cương

| Mục trong đề cương cũ | Vấn đề cần xử lý theo góp ý của GVHD | Hành động | Nội dung chốt sau chỉnh sửa |
| :--- | :--- | :---: | :--- |
| **Lý do chọn đề tài / Tính cấp thiết** | Chỉ bó hẹp ở Squat & Push-up; lan man sang xử lý phía trình duyệt giữ riêng tư. | **SỬA** | Đặt trọng tâm vào bài toán phân tích tư thế, đếm số lần lặp và phát hiện lỗi kỹ thuật từ camera đơn cho các động tác rèn luyện nhóm cơ chính bằng trọng lượng cơ thể (100% tay không, không cần dụng cụ) tại nhà; nhấn mạnh thách thức nhiễu điểm mốc, sai lệch góc quay (ngang/chéo) và che khuất khớp. |
| **Mục đích / Mục tiêu nghiên cứu** *(Cũ: 4 ý)* | Dài, ôm đồm đồng bộ song song 2 lõi Python ↔ JS, nhắc giọng nói, quản trị tài khoản. | **THU GỌN (ĐÚNG 3 Ý)** | Thay bằng **03 mục tiêu cụ thể** tại Mục 3.1 bên dưới. Lược bỏ hoàn toàn cam kết Dual-Engine Python ↔ JS và các tiện ích quản lý phụ. |
| **Đối tượng & Phạm vi nghiên cứu** | Liệt kê ELO, OTP, tính calo MET, AI gợi ý giáo án; liệt kê 5 dataset công khai nhưng không dùng hết. | **XÓA & SỬA** | **XÓA:** OTP, ELO, xếp hạng, sự kiện, tính calo MET, AI gợi ý giáo án, `Mendeley v3`, `Kaggle Push-up`, `PushUpBench`.<br>**SỬA:** Áp dụng phạm vi phân tầng 100% tay không gồm **02 bài nòng cốt chuyên sâu** (`Squat`, `Push-up`) + **03 bài mở rộng phủ đủ nhóm cơ** (`Sit-up`, `Pike Push-up`, `Bodyweight Good Morning`); **01 lõi xử lý Python chính**; đánh giá riêng **góc ngang (90°)**, **góc chéo (45°)** và trạng thái `"Không thể đánh giá"`. |
| **Phương pháp nghiên cứu & Công nghệ** | Đưa vào Groq LLM API, SMTP/OTP, Node.js Chrome Headless test đồng nhất Python ↔ JS, SQLite 5 bảng. | **XÓA & SỬA** | **XÓA:** Groq LLM API, SMTP/OTP, kiểm thử đồng nhất Python ↔ JS.<br>**SỬA:** Chuyển trọng tâm sang phương pháp thực nghiệm định lượng, thiết kế đối chứng cắt bỏ thành phần (*Ablation Study* cho `1€ Filter` và `FSM`) và phân chia tập dữ liệu độc lập theo người tập. |
| **Kết cấu của đồ án** *(Cũ: 4 chương lệch khung hoặc 5 chương)* | Chưa khớp khung 4 chương chuẩn của GVHD; còn mục kiểm thử đồng nhất 2 lõi và bảo mật API. | **THAY MỚI 100%** | Thay bằng đúng **Khung 04 chương (20 tiểu mục `1.1`–`4.5`)** của GVHD tại Mục 2 bên dưới; tập trung chiều sâu cho **Chương 3** và **Chương 4**. |
| **Tài liệu tham khảo dự kiến** | Có tài liệu tính calo MET (`Ainsworth`) và các dataset bị cắt bỏ. | **XÓA & SỬA** | Xóa tài liệu MET tính calo và link các dataset không dùng; giữ tài liệu BlazePose, `1€ Filter`, chuẩn sinh cơ học NSCA/ACSM, Pose Trainer, RepNet và nguồn `QEVD-FIT-COACH` / `CFRep`. |

---

## 2. Kết cấu Báo cáo Đồ án Tốt nghiệp (Khớp 100% khung của GVHD)

- **Chương 1. Đặt vấn đề và khảo sát bài toán**
  - `1.1.` Bối cảnh và lý do lựa chọn đề tài
  - `1.2.` Khảo sát thực trạng và nhu cầu phân tích hoạt động thể chất
  - `1.3.` Phát biểu bài toán phân tích và đánh giá động tác thể chất
  - `1.4.` Mục tiêu và phạm vi thực hiện
  - `1.5.` Những thách thức và định hướng giải quyết bài toán
- **Chương 2. Các nghiên cứu liên quan và công nghệ sử dụng**
  - `2.1.` Tổng quan các nghiên cứu về phân tích hoạt động thể chất
  - `2.2.` Các phương pháp ước lượng tư thế người
  - `2.3.` Các phương pháp phân tích góc khớp và đếm lần lặp
  - `2.4.` Các phương pháp lọc tín hiệu và đánh giá kỹ thuật động tác
  - `2.5.` Phân tích, lựa chọn phương pháp và công nghệ sử dụng
- **Chương 3. Dữ liệu, phân tích, thiết kế và xây dựng hệ thống**
  - `3.1.` Thu thập, tiền xử lý và gán nhãn dữ liệu
  - `3.2.` Phân tích yêu cầu và thiết kế kiến trúc tổng thể
  - `3.3.` Xây dựng phương pháp ước lượng tư thế và phân tích đặc trưng chuyển động
  - `3.4.` Xây dựng phương pháp đếm lần lặp và đánh giá kỹ thuật động tác
  - `3.5.` Xây dựng và tích hợp hệ thống STREAK.FIT
- **Chương 4. Thực nghiệm và đánh giá**
  - `4.1.` Thiết lập thực nghiệm và các độ đo đánh giá
  - `4.2.` Thực nghiệm đánh giá khả năng đếm lần lặp và phát hiện lỗi kỹ thuật
  - `4.3.` Thực nghiệm so sánh các phương pháp xử lý
  - `4.4.` Đánh giá ảnh hưởng của góc quay và hiệu năng hệ thống
  - `4.5.` Phân tích kết quả và hạn chế
- **KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN**
- **TÀI LIỆU THAM KHẢO**

### Bảng phân bổ nội dung trọng tâm vào 4 chương (Hướng dẫn viết báo cáo)

| Chương / Tiểu mục | Nguồn kế thừa & Hướng triển khai chi tiết |
| :--- | :--- |
| **Chương 1 (`1.1` – `1.5`)** | Tách toàn bộ lý thuyết cũ đẩy sang Chương 2. Phát biểu rõ bài toán tại `1.3`: Đầu vào là luồng khung hình RGB 1 người tập chính từ camera đơn $\rightarrow$ Đầu ra là số lần lặp hoàn thành, nhãn đánh giá kỹ thuật từng rep (`Đạt` / `Lỗi` kèm mã lỗi cụ thể) hoặc trạng thái từ chối an toàn (`"Không thể đánh giá"`). |
| **Chương 2 (`2.1` – `2.5`)** | Trình bày tổng quan nghiên cứu (`Pose Trainer`, `RepNet`, hướng rule-based vs hộp đen học sâu), mô hình 33 điểm mốc MediaPipe BlazePose, hình học góc khớp đẳng hướng, nguyên lý bộ lọc thích nghi vận tốc `1€ Filter` và máy trạng thái hữu hạn có trễ (`FSM`). Tại `2.5`, biện luận rõ lý do chọn **01 lõi xử lý Python thống nhất** kết hợp `BlazePose + 1€ Filter + FSM tham số hóa`. |
| **Chương 3 (`3.1` – `3.5`)** | **Chương trọng tâm 1:**<br>• `3.1`: Quy trình thu thập `118 video`, quy tắc gán nhãn từng rep và chia tập độc lập người tập (`Calibration` vs `Held-out Test`).<br>• `3.2`: Kiến trúc tinh gọn 1 lõi Python phục vụ phân tích webcam (`WS /ws/live`) và tệp video (`POST /api/upload-video`).<br>• `3.3`: Khóa đối tượng chính (`Torso-Lock`), cổng kiểm tra độ tin cậy/che khuất (`Occlusion & Viewpoint Gate`), lọc `1€ Filter` và trích xuất góc khớp đẳng hướng.<br>• `3.4`: Thiết kế `FSM 5 pha` dùng cấu hình tham số chung cho 5 bài tập, bộ quy tắc 13 lỗi kỹ thuật và điều kiện kích hoạt `"Không thể đánh giá"`.<br>• `3.5`: Tích hợp giao diện trực quan hóa khung xương, đồ thị góc khớp và kết luận từng rep trên STREAK.FIT. |
| **Chương 4 (`4.1` – `4.5`)** | **Chương trọng tâm 2:**<br>• `4.1`: Thiết lập môi trường, tập dữ liệu kiểm thử độc lập (`98 video Test`) và công thức bộ độ đo.<br>• `4.2`: Kết quả đếm rep & bắt lỗi kỹ thuật trên 5 bài tập (phân tích sâu Confusion Matrix cho Squat, Push-up; đánh giá tính tổng quát hóa trên Sit-up, Pike Push-up, Bodyweight Good Morning).<br>• `4.3`: Ablation Study $2 \times 2$ bật/tắt `1€ Filter` và `FSM` (kèm đối chiếu lọc EMA tĩnh) trên nhóm bài nòng cốt.<br>• `4.4`: Đối sánh cặp đồng bộ **Góc ngang (90°)** vs **Góc chéo (45°)**, kiểm định trạng thái `"Không thể đánh giá"` trên tập khuất khớp và đo hiệu năng `FPS / Latency`.<br>• `4.5`: Phân tích nguyên nhân sai số biên (trang phục, tốc độ tập quá nhanh, ánh sáng, giới hạn chiếu 2D của camera đơn và việc BlazePose không có điểm mốc đốt sống lưng trung gian giữa Vai và Hông). |

---

## 3. Bốn nội dung lõi chốt sẵn (Chép trực tiếp vào Đề cương)

### 3.1. Ba mục tiêu cụ thể của đề tài

1. **Nghiên cứu và xây dựng quy trình ước lượng tư thế, lọc nhiễu và trích xuất đặc trưng chuyển động từ camera đơn:** Ứng dụng mô hình MediaPipe BlazePose kết hợp chuẩn hóa tọa độ đẳng hướng, bộ lọc thích nghi vận tốc `1€ Filter` và cơ chế kiểm định độ tin cậy điểm mốc nhằm ổn định tín hiệu góc khớp, đồng thời nhận diện chính xác các tình huống khuất khớp hoặc thiếu dữ liệu để trả về trạng thái `"Không thể đánh giá"`.
2. **Thiết kế phương pháp đếm số lần lặp và phát hiện lỗi kỹ thuật dựa trên máy trạng thái hữu hạn (FSM) tham số hóa:** Xây dựng lõi xử lý trung tâm tập trung chuyên sâu vào hai bài tập nòng cốt là Squat và Push-up, đồng thời mở rộng theo cấu hình tham số chung cho các động tác đại diện các nhóm cơ chính (bụng, vai, lưng) để phân tách pha chuyển động, hạn chế đếm nhầm và cảnh báo lỗi kỹ thuật theo từng lần lặp.
3. **Tích hợp hệ thống STREAK.FIT và thực nghiệm đánh giá định lượng đa chiều:** Xây dựng ứng dụng phục vụ phân tích qua webcam và tệp video trên một lõi xử lý thống nhất; tổ chức thu thập, gán nhãn dữ liệu và thực nghiệm đo lường độ chính xác đếm lặp, khả năng phát hiện lỗi, hiệu quả đối chứng khi bật/tắt `1€ Filter` và `FSM`, mức độ ảnh hưởng của góc quay (góc ngang, góc chéo), hiệu năng thời gian thực cùng các giới hạn của phương pháp.

---

### 3.2. Danh mục 05 bài tập phân tầng (Phủ đủ 05 nhóm cơ chính — 100% Tay không)

> **Chiến lược phạm vi:** Toàn bộ 05 bài tập đều là bài tập trọng lượng cơ thể (*Pure Bodyweight*, không cần tạ hay dụng cụ). Lấy **Squat** và **Push-up** làm hai bài tập nòng cốt để thực nghiệm chuyên sâu toàn bộ các bài toán (Ablation `1€/FSM`, đối sánh góc quay và kiểm chứng ngoài miền); mở rộng kiến trúc cấu hình tham số chung cho **03 bài tập** có quỹ đạo chính trên mặt phẳng đứng dọc (`Sit-up`, `Pike Push-up`, `Bodyweight Good Morning`) nhằm bao phủ đủ nhóm cơ chính và kiểm chứng tính tổng quát hóa của mô hình.

| Phân tầng | Bài tập | Nhóm cơ & Mục đích rèn luyện | Điểm mốc theo dõi (BlazePose 33 mốc) | Các lỗi kỹ thuật mục tiêu cam kết bắt *(Tổng: 13 mã lỗi)* | Mức độ đánh giá tại Chương 4 |
| :---: | :--- | :--- | :--- | :--- | :--- |
| **Tầng 1: Nòng cốt** *(Chuyên sâu)* | **1. Squat** | **Đùi & Mông:** Phát triển sức mạnh chi dưới, kiểm soát ổn định khớp gối – hông. | Vai (`11,12`), Hông (`23,24`), Gối (`25,26`), Cổ chân (`27,28`), Gót (`29,30`), Mũi chân (`31,32`) | 1. Hạ chưa đủ sâu (*Shallow Squat*)<br>2. Đổ lưng về trước quá mức (*Forward Lean*)<br>3. Chụm đầu gối (*Knee Valgus* — chỉ xét khi góc chéo 45° đủ quan sát; từ chối tiêu chí này ở góc ngang 90°)<br>4. Nhấc gót chân (*Heel Rise*) | **Toàn diện:** Mục `4.2` (Đếm + 4 lỗi) + Mục `4.3` (Ablation `1€/FSM`) + Mục `4.4` (Góc 90° vs 45° + Tập công khai ngoài miền). |
| **Tầng 1: Nòng cốt** *(Chuyên sâu)* | **2. Push-up** | **Ngực & Tay sau:** Phát triển sức mạnh đẩy ngang thân trên và giữ ổn định trục thân. | Vai (`11,12`), Khuỷu (`13,14`), Cổ tay (`15,16`), Hông (`23,24`), Cổ chân (`27,28`) | 1. Hạ khuỷu chưa đủ sâu (*Shallow Push-up*)<br>2. Võng thắt lưng / sụp hông (*Hip Sag*)<br>3. Nhổng cao hông (*Hip Pike*) | **Toàn diện:** Mục `4.2` (Đếm + 3 lỗi) + Mục `4.3` (Ablation `1€/FSM`) + Mục `4.4` (Góc 90° vs 45° + Tập công khai ngoài miền). |
| **Tầng 2: Mở rộng** *(Tham số hóa)* | **3. Sit-up** | **Cơ bụng (Core):** Đánh giá vận động gập thân trên và kiểm soát cơ trọng tâm. | Tai (`7,8`), Vai (`11,12`), Hông (`23,24`), Gối (`25,26`), Cổ chân/Gót (`27–30`) | 1. Gập thân chưa đạt biên độ đỉnh (*Incomplete ROM*)<br>2. Nhấc bàn chân rời sàn lấy đà (*Foot Lift*) | **Cơ bản (Mục `4.2` & `4.4`):** Đánh giá đếm rep, bắt 2 lỗi chính và tỷ lệ từ chối đánh giá ở góc 90° / 45°. |
| **Tầng 2: Mở rộng** *(Tham số hóa)* | **4. Pike Push-up** | **Cơ vai:** Đánh giá chuyển động chống đẩy chữ V ngược tác động vào cơ vai trước/giữa mà không cần tạ. | Vai (`11,12`), Khuỷu (`13,14`), Cổ tay (`15,16`), Hông (`23,24`), Cổ chân (`27,28`) | 1. Hạ khuỷu chưa đủ sâu (*Shallow Pike Push-up*)<br>2. Duỗi tuột góc hông / sụp tư thế chữ V (*Collapsed Hip Angle*) | **Cơ bản (Mục `4.2` & `4.4`):** Đánh giá đếm rep, bắt 2 lỗi chính và tỷ lệ từ chối đánh giá ở góc 90° / 45°. |
| **Tầng 2: Mở rộng** *(Tham số hóa)* | **5. Bodyweight Good Morning** | **Cơ lưng:** Đánh giá chuyển động gập bản lề hông tay không tác động vào nhóm cơ dựng sống lưng (*Erector Spinae*) và chuỗi cơ sau. | Tai (`7,8`), Vai (`11,12`), Hông (`23,24`), Gối (`25,26`), Cổ chân (`27,28`) | 1. Gập thân chưa đạt biên độ (*Incomplete Hip Hinge*)<br>2. Khuỵu gối quá mức biến thành Squat (*Excessive Knee Flexion*) | **Cơ bản (Mục `4.2` & `4.4`):** Đánh giá đếm rep, bắt 2 lỗi chính và tỷ lệ từ chối đánh giá ở góc 90° / 45°. |

---

### 3.3. Thiết kế phương án dữ liệu khả thi & minh bạch (`118 video`)

1. **Nguồn 1 — Tập dữ liệu tự thu thập đa góc quay đồng bộ (`88 video` gồm `68 video` bài tập = `608 rep` và `20 video` ngoại lệ):**
   - **Người tham gia:** **08 tình nguyện viên** (nam/nữ độ tuổi 18–25; toàn bộ 08 người thực hiện 02 bài nòng cốt và 06 người trong số đó thực hiện thêm 03 bài mở rộng).
   - **Thiết lập ghi hình đồng bộ:** Sử dụng **02 camera cố định quay đồng thời** ở độ phân giải `1280×720 @ 30 FPS`, khoảng cách `2.2–2.8 m`, chiều cao tripod `~0.9 m` tại **Góc ngang (90° — Side view)** và **Góc chéo (45° — Oblique view)** nhằm thu được cặp video đối chứng trên cùng một lần lặp thực tế:
     - *Nhóm bài nòng cốt (`Squat`, `Push-up`):* `08 người × 2 bài × 2 góc quay = 32 video` (mỗi video 10 rep gồm 6 rep đúng kỹ thuật + 4 rep lỗi mục tiêu $\rightarrow$ **320 rep**).
     - *Nhóm bài mở rộng (`Sit-up`, `Pike Push-up`, `Bodyweight Good Morning`):* `06 người × 3 bài × 2 góc quay = 36 video` (mỗi video 8 rep gồm 5 rep đúng + 3 rep lỗi mục tiêu $\rightarrow$ **288 rep**).
     - *Nhóm kịch bản ngoại lệ & che khuất (`Exception Set`):* **20 video** cố ý tạo tình huống vật cản che khuất khớp bắt buộc, người tập lùi mất khớp khỏi khung hình, góc chính diện 0° suy biến chiều sâu, hoặc đi lại/vẫy tay không phải bài tập.
2. **Nguồn 2 — Tập dữ liệu công khai chọn lọc ngoài miền (`30 video`, `~240 rep`):**
   - Sử dụng đúng **30 video người thật** đã kiểm tra mã băm SHA-256 trong kho benchmark hiện có (**15 video Squat** và **15 video Push-up** trích từ `QEVD-FIT-COACH` và `CFRep`) để kiểm chứng độc lập ngoài miền (*Out-of-domain test*) cho 02 bài tập nòng cốt.
   - **Cắt bỏ hoàn toàn** các tập dữ liệu không tham gia đánh giá (`Mendeley v3`, `Kaggle Push-up`, `PushUpBench`).
3. **Quy trình gán nhãn Ground-Truth:**
   - Gán nhãn thủ công độc lập từng video vào tệp chuẩn JSON (`ground_truth_manifest.json`) gồm: `video_id`, `subject_id`, `exercise`, `view_angle` (`90_side` | `45_oblique` | `occluded`), tổng số rep thực tế và danh sách từng lần lặp `[{rep_id, t_start, t_peak, t_end, gt_status: "valid" | "fault" | "unassessable", gt_faults: [...]}]`.
4. **Cách chia tập dữ liệu độc lập theo người tập (*Subject-independent Split* — tổng `20 + 98 = 118 video`):**
   - **Tập Hiệu chuẩn tham số (*Calibration Set* — `20 video`, `176 rep`):** Tách riêng toàn bộ video bài tập của **02 người tập đầu tiên** (`2 người × 2 bài nòng cốt × 2 góc = 8 video` + `2 người × 3 bài mở rộng × 2 góc = 12 video`) chỉ để tinh chỉnh hệ số `1€ Filter` (`min_cutoff`, `beta`), ngưỡng `visibility` và ngưỡng góc `FSM`.
   - **Tập Kiểm thử độc lập (*Held-out Test Set* — `98 video`, `~672 rep` bài tập + `20 video` ngoại lệ):** Gồm toàn bộ video bài tập của những người tham gia còn lại (`24 video` Squat/Push-up của 06 người + `24 video` mở rộng của 04 người = `48 video`), cộng toàn bộ `20 video` ngoại lệ và `30 video` công khai ngoài miền. Toàn bộ tham số hệ thống được khóa cứng trước khi đánh giá trên tập này.

---

### 3.4. Bộ độ đo (Metrics) chuẩn hóa cho Chương 4

| Nhóm thực nghiệm | Độ đo sử dụng | Định nghĩa / Ý nghĩa đánh giá |
| :--- | :--- | :--- |
| **1. Đếm số lần lặp** *(Mục 4.2)* | **MAE** (*Mean Absolute Error*) | $\text{MAE} = \frac{1}{N}\sum_{i=1}^{N} \lvert \hat{c}_i - c_i \rvert$ (rep/video): Sai số đếm tuyệt đối trung bình mỗi video. |
| | **Exact / OBO Accuracy** | Tỷ lệ % video đếm khớp tuyệt đối ($\hat{c}_i = c_i$) và sai lệch tối đa 1 lần ($\lvert \hat{c}_i - c_i \rvert \le 1$). |
| | **Rep-level Event F1** | Ghép cặp mốc hoàn thành rep với nhãn thực trong cửa sổ $\pm 0.5\text{ s}$ để tính Precision, Recall, F1 — tách rõ lỗi đếm thiếu (FN) và đếm thừa do nhiễu/chuyển động giả (FP). |
| **2. Phát hiện lỗi kỹ thuật** *(Mục 4.2)* | **Confusion Matrix** | Ma trận nhầm lẫn cấp độ từng rep (`Đạt` vs `Lỗi`) và cho từng mã lỗi kỹ thuật. |
| | **Precision, Recall, F1, Macro-F1** | Đánh giá độ chính xác phát hiện cho từng lỗi kỹ thuật và trung bình không trọng số trên toàn bài tập (tính trên các rep đủ điều kiện quan sát). |
| **3. Đối chứng `1€ Filter` & `FSM`** *(Mục 4.3 — Squat & Push-up)* | **Jitter Index (`%ΔJitter`)** | Căn bậc hai trung bình sai phân bậc hai của chuỗi góc khớp (°/frame²), đo mức giảm nhiễu rung của `1€ Filter` so với tín hiệu thô. |
| | **Peak Lag ($\Delta t_{\text{peak}}$) & Attenuation ($\Delta\theta_{\text{peak}}$)** | Độ trễ thời gian (ms) và độ hụt góc cực trị (°) tại đáy động tác khi so sánh `Tín hiệu thô`, `Lọc EMA tĩnh` và `1€ Filter`. |
| | **Spurious Count Rate** | Số lần đếm ảo trên 100 rep khi so sánh `Cắt ngưỡng đơn (Simple Threshold)` với `FSM 5 pha có trễ` trong ma trận tổ hợp $2 \times 2$ (`Có/Không 1€` × `Có/Không FSM`). |
| **4. Ảnh hưởng góc quay** *(Mục 4.4)* | **Viewpoint Delta ($\Delta\text{MAE}, \Delta\text{F1}$)** | Độ chênh lệch MAE, Macro-F1 và độ tin cậy điểm mốc trung bình (`mean visibility` của khớp xa camera) giữa cặp video đồng bộ **Góc ngang (90°)** và **Góc chéo (45°)**. |
| **5. Xử lý ngoại lệ & Khuất khớp** *(Mục 4.4)* | **Rejection Rate** | Tỷ lệ % rep/khung hình trả về `"Không thể đánh giá"` (báo cáo kèm độ chính xác trên tập chuẩn để chứng minh hệ thống không lạm dụng từ chối ca khó). |
| | **True Rejection Recall & False-Guess Rate** | Tỷ lệ từ chối đúng và tỷ lệ đoán bừa kết luận Đạt/Lỗi trên tập `20 video` ngoại lệ khuất khớp. |
| **6. Hiệu năng hệ thống** *(Mục 4.4)* | **FPS & Per-frame Latency** | Tốc độ khung hình trung bình (**FPS**) và thời gian xử lý mỗi khung hình (**ms/frame**, tách riêng thời gian suy luận BlazePose và tầng toán học `1€ + FSM`). |

---

### 3.5. Nội dung chốt cho mục `7. SẢN PHẨM DỰ KIẾN` (Diễn đạt ngưỡng tối thiểu an toàn khi bảo vệ)

- ☐ Báo cáo đồ án tốt nghiệp gồm 04 chương theo đúng khung quy chuẩn của Khoa Công nghệ thông tin, Đại học Đại Nam.
- ☐ Mã nguồn hệ thống STREAK.FIT với 01 lõi xử lý Python thống nhất cho 05 bài tập trọng lượng cơ thể phân tầng, máy chủ FastAPI, giao diện web hiển thị và bộ script thực nghiệm tự động, lưu trữ trên GitHub.
- ☐ Ứng dụng web chạy cục bộ hỗ trợ phân tích trực tiếp qua webcam (`WS /ws/live`) và tải video lên để xuất tệp H.264 gắn khung xương cùng kết luận `Đạt` / `Lỗi` / `Không thể đánh giá` theo từng lần lặp.
- ☐ Bộ dữ liệu kiểm chứng có gán nhãn gồm tối thiểu 80 video tự thu thập đa góc quay (90° và 45°; thiết kế chuẩn 88 video) kèm tệp gán nhãn JSON chuẩn hóa và danh sách mã băm SHA-256 của 30 video công khai đối chứng.
- ☐ Bộ kết quả thực nghiệm Chương 4 gồm bảng số liệu đếm rep, ma trận nhầm lẫn phát hiện lỗi, bảng và biểu đồ Ablation `1€ Filter` / `FSM`, đối sánh góc quay 90° vs 45°, tỷ lệ từ chối đánh giá và thông số FPS/độ trễ.
- ☐ Tài liệu hướng dẫn cài đặt, khởi chạy ứng dụng và tái lập toàn bộ các kịch bản thực nghiệm.
- ☐ Bài trình chiếu bảo vệ đồ án và kịch bản chạy thử trực tiếp qua webcam/video.
