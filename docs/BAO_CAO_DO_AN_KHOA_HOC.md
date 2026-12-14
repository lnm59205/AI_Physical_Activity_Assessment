# BÁO CÁO ĐỒ ÁN TỐT NGHIỆP

**ĐẠI HỌC ĐẠI NAM**  
**KHOA CÔNG NGHỆ THÔNG TIN**

---

**TÊN ĐỀ TÀI:** NGHIÊN CỨU VÀ XÂY DỰNG HỆ THỐNG PHÂN TÍCH, ĐÁNH GIÁ HOẠT ĐỘNG THỂ CHẤT THỜI GIAN THỰC BẰNG THỊ GIÁC MÁY TÍNH VÀ SINH CƠ HỌC (STREAK.FIT)

- **Tên đề tài tiếng Anh:** *Research and Development of a Real-Time Physical Activity Analysis and Assessment System Using Computer Vision and Biomechanics (STREAK.FIT)*
- **Ngành đào tạo:** Công nghệ thông tin
- **Sinh viên thực hiện:** Lê Ngọc Minh – Lớp CNTT 17-02 (MSV: 1771020471)
- **Giảng viên hướng dẫn:** Thầy Lê Trung Hiếu
- **Địa điểm – Năm:** HÀ NỘI – 2026

---

## TÓM TẮT

Tự tập luyện thể chất tại nhà mà không có huấn luyện viên quan sát rất dễ dẫn đến sai kỹ thuật ở các bài tập nền tảng, làm giảm hiệu quả tập và tăng nguy cơ chấn thương khớp gối hoặc cột sống thắt lưng. Các thiết bị đeo tay chỉ đo được nhịp tim và gia tốc cục bộ chứ không quan sát được tư thế toàn thân, còn các mô hình học sâu phân loại cả đoạn video khó chỉ rõ người tập sai ở khớp nào và dễ giảm độ chính xác khi thay đổi góc quay hay người tập mới.

Báo cáo này trình bày quá trình thiết kế, cài đặt và đánh giá định lượng hệ thống STREAK.FIT phục vụ phân tích và đánh giá sinh cơ học không gắn mốc cho hai bài tập Squat và Push-up theo thời gian thực. Hệ thống chạy song song trên trình duyệt bằng WebGL và máy chủ Python FastAPI từ cùng một tệp cấu hình ngưỡng. Trên nền 33 điểm mốc giải phẫu của MediaPipe BlazePose, đề tài xây dựng tầng tính toán gồm: quy đổi sang không gian tọa độ đẳng hướng để khử méo tỷ lệ khung hình (±31,28° về 0,00°), bộ lọc thích nghi vận tốc 1€ Filter hiệu chuẩn cho miền tọa độ chuẩn hóa [0, 1] có tự đặt lại khi mất dấu khớp, hợp nhất góc hai bên mượt theo hàm Softmax kèm giới hạn vận tốc góc 450°/s, lọc khung xương nhiễu và khóa thân người mục tiêu, tự chuyển đổi phép đo 2D và 3D theo góc quay, máy trạng thái hữu hạn 5 pha có trễ theo chuẩn NSCA, IPF và ACSM, kiểm soát chuyển động giả nhiều lớp kèm neo cổ tay theo tỷ lệ bề rộng vai, đánh giá lỗi võng hông theo thời gian thực bất biến với tốc độ khung hình (24, 30 và 60 FPS) và tách riêng trạng thái chưa đủ dữ liệu quan sát cho từng lần lặp.

Thực nghiệm trên 12 kịch bản mô phỏng có kiểm soát và 131 đoạn video người thật từ các bộ dữ liệu công khai (CFRep, Qualcomm QEVD-FIT-COACH, PushUpBench, Kaggle Push-up và Mendeley v3) cho thấy hệ thống đạt F1 = 100% trên tập mô phỏng và đồng nhất 100% giữa Python với JavaScript (12/12 kịch bản mô phỏng, 17/17 lượt chạy QEVD và 3/3 đối chứng qua API tải video). Trên nhóm giữ riêng của CFRep, chế độ 3D giúp tăng F1 phát hiện lần lặp Squat từ 0,737 lên 0,894 (riêng góc chính diện từ 0,589 lên 0,938). Trên nhóm video không phải bài tập, tỷ lệ báo động giả đạt 0,0% (0/8 lượt chạy). Trên video phòng tập có người qua lại, cơ chế khóa thân người giữ ổn định 421/423 khung hình. Khi đo thực tế trên trình duyệt Chrome WebGL với đồ họa tích hợp Intel UHD Graphics 610 ở độ phân giải 640 × 360, hệ thống đạt 23,6–26,2 FPS. Báo cáo cũng phân tích rõ những giới hạn còn tồn tại ở góc chính diện 2D, độ lệch mốc thời gian và tiêu chí gán nhãn giữa các bộ dữ liệu.

**Từ khóa:** Ước lượng tư thế người, MediaPipe BlazePose, Đánh giá sinh cơ học, Bộ lọc 1€, Máy trạng thái hữu hạn, Kiểm soát chuyển động giả.

---

## ABSTRACT

Unsupervised home physical training frequently leads to improper technique in foundational bodyweight exercises, reducing training effectiveness and increasing the risk of knee and lumbar spine injuries. Wearable sensors only capture localized metrics such as heart rate or wrist acceleration, while black-box video-level classifiers lack per-movement explainability and degrade under domain shift.

This thesis presents the design, implementation, and quantitative evaluation of STREAK.FIT, a real-time markerless biomechanical assessment system for Squat and Push-up built on a dual-engine architecture (in-browser WebGL and Python FastAPI) sharing a single threshold configuration. Built upon the 33 anatomical landmarks from MediaPipe BlazePose, the core engine combines an isotropic metric coordinate mapping (reducing ±31.28° aspect-ratio distortion to 0.00°), a [0, 1]-calibrated 1€ Filter with occlusion reset, smooth Softmax bilateral fusion with a 450°/s angular slew-rate guard, target torso locking with ghost-skeleton filtering, view-adaptive 2D/3D depth measurement, an NSCA/IPF/ACSM 5-state hysteresis finite state machine, multi-layer anti-cheat gating with a shoulder-scaled wrist drift guard, frame-rate-invariant time-based hip-sag scoring (24, 30, and 60 FPS), and rep-level unassessed-state reporting under occlusion.

Evaluations across 12 synthetic scenarios and 131 public real-human clips (CFRep, Qualcomm QEVD-FIT-COACH, PushUpBench, Kaggle Push-up, and Mendeley v3) achieve 100% synthetic F1, 100% Python–JavaScript parity (12/12 synthetic, 17/17 QEVD, and 3/3 upload API runs), an increase in held-out CFRep Squat detection F1 from 0.737 (2D) to 0.894 (3D) (0.589 to 0.938 in front views), 0.0% false positive rate (0/8) on non-exercise clips, 421/423 locked frames in crowded gym footage, and 23.6–26.2 FPS on Chrome headless WebGL (Intel UHD Graphics 610 at 640 × 360). Limitations regarding front-view technical grading, timing offset, and cross-dataset annotation criteria are discussed transparently.

**Keywords:** Human Pose Estimation, MediaPipe BlazePose, Biomechanical Assessment, One-Euro Filter, Finite State Machine, Anti-Cheat Kinematics.

---

## DANH MỤC CÁC CHỮ VIẾT TẮT

| Chữ viết tắt | Tiếng Anh | Nghĩa tiếng Việt |
| :--- | :--- | :--- |
| ACL | Anterior Cruciate Ligament | Dây chằng chéo trước khớp gối |
| ACSM | American College of Sports Medicine | Hiệp hội Y học Thể thao Hoa Kỳ |
| API | Application Programming Interface | Giao diện lập trình ứng dụng |
| CPU | Central Processing Unit | Bộ xử lý trung tâm |
| FPS | Frames Per Second | Số khung hình trên giây |
| FPR | False Positive Rate | Tỷ lệ báo động giả |
| FSM | Finite State Machine | Máy trạng thái hữu hạn |
| GPU | Graphics Processing Unit | Bộ xử lý đồ họa |
| HUD | Heads-Up Display | Lớp phủ hiển thị thông số trên hình ảnh |
| IPF | International Powerlifting Federation | Liên đoàn Cử tạ Sức mạnh Quốc tế |
| MAE | Mean Absolute Error | Sai số tuyệt đối trung bình |
| MET | Metabolic Equivalent of Task | Đương lượng chuyển hóa năng lượng |
| NSCA | National Strength and Conditioning Association | Hiệp hội Sức mạnh và Điều hòa Thể lực Hoa Kỳ |
| OTP | One-Time Password | Mật khẩu xác thực dùng một lần |
| RGB | Red – Green – Blue | Hệ màu ba kênh Đỏ – Lục – Lam |
| SDK | Software Development Kit | Bộ công cụ phát triển phần mềm |
| SRS | Software Requirements Specification | Đặc tả yêu cầu phần mềm |
| WebGL | Web Graphics Library | Thư viện tăng tốc đồ họa trên trình duyệt web |

---

## DANH MỤC BẢNG BIỂU

- **Bảng 2.1.** So sánh các phương pháp ước lượng tư thế và đánh giá bài tập thể chất tiêu biểu
- **Bảng 3.1.** Lược đồ các bảng dữ liệu chính trong cơ sở dữ liệu SQLite
- **Bảng 3.2.** Ngưỡng sinh cơ học và ràng buộc kiểm soát chuyển động giả cho bài tập Squat
- **Bảng 3.3.** Ngưỡng sinh cơ học và ràng buộc kiểm soát chuyển động giả cho bài tập Push-up
- **Bảng 4.1.** Kết quả thực nghiệm so sánh khi bật và tắt từng thành phần thuật toán
- **Bảng 4.2.** Kết quả đánh giá bài tập Squat trên tập giữ riêng CFRep theo góc quay
- **Bảng 4.3.** Đối chứng trước và sau khi hiệu chuẩn ba nhóm ngưỡng sinh cơ học trên video thật
- **Bảng 4.4.** Kết quả đo tốc độ khung hình và độ trễ xử lý trên CPU Python và Chrome WebGL
- **Bảng 5.1.** Đối chiếu kết quả đạt được với các tiêu chí đề ra trong đề cương

## DANH MỤC HÌNH VẼ

- **Hình 3.1.** Kiến trúc tổng thể hệ thống STREAK.FIT với hai động cơ và cấu trúc tách lớp giao diện
- **Hình 3.2.** Sơ đồ chuyển trạng thái 5 pha có trễ cho một chu kỳ bài tập
- **Hình 4.1.** Biểu đồ kết quả đối chứng thực nghiệm và quỹ đạo góc khớp ở góc quay chính diện

---

## CHƯƠNG 1. GIỚI THIỆU ĐỀ TÀI

### 1.1. Bối cảnh thực tiễn và lý do chọn đề tài
Hình thức tự tập luyện thể chất tại nhà bằng trọng lượng cơ thể ngày càng phổ biến nhờ tính linh hoạt và tiết kiệm chi phí. Tuy nhiên, khi không có huấn luyện viên quan sát trực tiếp, người tự tập rất dễ lặp lại các lỗi kỹ thuật ở hai bài tập nền tảng là Squat và Push-up. Với Squat, các lỗi hay gặp là hạ hông chưa đủ sâu, đổ lưng về phía trước quá mức làm tăng lực cắt lên vùng thắt lưng L4–L5 [1] hoặc chụm hai đầu gối vào trong gây áp lực lên dây chằng chéo trước ACL [2]. Với Push-up, người tập thường không hạ đủ góc khuỷu tay hoặc bị võng hông khiến lưng dưới chịu tải bất lợi [3].

Các giải pháp hỗ trợ hiện nay vẫn còn khoảng trống rõ rệt. Thuê huấn luyện viên cá nhân có chi phí cao với đa số người dùng phổ thông. Các ứng dụng tập luyện di động chủ yếu dừng ở việc phát video mẫu một chiều chứ chưa tự quan sát và góp ý theo từng động tác. Các thiết bị đeo tay như đồng hồ thông minh chỉ đo được nhịp tim hoặc gia tốc cổ tay nên không thể đánh giá đồng thời góc gối, góc khuỷu tay và độ thẳng của thân người.

Khi triển khai bài toán đánh giá vận động từ một camera phổ thông (webcam máy tính hoặc điện thoại gắn trên giá đỡ) ngoài thực tế, hệ thống phải giải quyết đồng thời năm khó khăn kỹ thuật chính:
1. Biến dạng hình học do tỷ lệ khung hình: khung hình ngang 16:9, 4:3 và khung hình dọc 9:16 làm co giãn hệ tọa độ ảnh chuẩn hóa [0, 1], khiến góc khớp bị sai lệch lớn nếu tính trực tiếp.
2. Mâu thuẫn giữa khử nhiễu rung và độ trễ tín hiệu: tọa độ khớp từ mạng gọn nhẹ bị rung khi người tập đứng yên hoặc giữ Plank, nhưng bộ lọc làm mượt tĩnh lại kéo phẳng biên độ đỉnh và gây trễ khi hạ hoặc đẩy nhanh.
3. Tự che khuất, biến dạng theo góc quay và người đi ngang: ở góc ngang hoặc chéo, chi ở xa bị thân người che khuất dễ gây nhảy góc bất thường; ở góc chính diện 0°, chuyển động gập gối diễn ra theo chiều sâu nên đo góc 2D không còn tin cậy; trong phòng tập đông người, khung xương dễ nhảy sang người đi ngang.
4. Các cử động giả trước ống kính: ngồi ghế gập tay, đứng vẫy tay hoặc chuyển từ tư thế chống cẳng tay sang chống tay có thể tạo biến thiên góc khớp giống bài tập nếu thiếu ràng buộc tư thế và neo vị trí cổ tay.
5. Tính giải thích, lệch miền dữ liệu và tốc độ khung hình: các mô hình học sâu hộp đen phân loại cả đoạn video khó giải thích lỗi chi tiết ở từng cử động và giảm mạnh độ chính xác khi đổi người tập hoặc góc quay; đồng thời cách đếm lỗi theo số lượng khung hình không thống nhất giữa camera 24, 30 và 60 FPS.

Vì các lý do trên, đề tài lựa chọn kết hợp mô hình ước lượng 33 điểm mốc giải phẫu MediaPipe BlazePose [4] với tầng xử lý tín hiệu và đánh giá sinh cơ học tường minh theo thời gian thực.

### 1.2. Mục tiêu đề tài

#### 1.2.1. Mục tiêu tổng quát
Nghiên cứu, thiết kế và xây dựng hệ thống STREAK.FIT có khả năng phân tích, đếm số lần lặp lại và đánh giá kỹ thuật từng cử động theo thời gian thực cho hai bài tập Squat và Push-up bằng camera thông thường, đồng thời kiểm chứng định lượng độ chính xác và giới hạn theo góc quay trên các bộ dữ liệu người thật công khai.

#### 1.2.2. Mục tiêu cụ thể
- Hệ thống hóa cơ sở lý thuyết về ước lượng tư thế người không gắn mốc, lọc tín hiệu động học theo vận tốc 1€ Filter, máy trạng thái hữu hạn có trễ và các tiêu chuẩn sinh cơ học NSCA, IPF, ACSM, MET.
- Thiết kế và cài đặt lõi phân tích sinh cơ học thời gian thực chạy đồng nhất trên cả trình duyệt WebGL và máy chủ Python từ cùng một tệp cấu hình ngưỡng, tích hợp quy đổi không gian đẳng hướng, bộ lọc 1€ Filter có tự đặt lại khi mất dấu khớp, hợp nhất góc hai bên mượt kèm chặn xung góc, khóa thân người mục tiêu, tự chuyển đổi 2D/3D theo góc quay, máy trạng thái 5 pha, kiểm soát chuyển động giả nhiều lớp, chấm lỗi võng hông theo thời gian thực bất biến FPS và phân tách trạng thái chưa đủ dữ liệu quan sát.
- Xây dựng ứng dụng web hoàn chỉnh theo hướng tách rời phần lõi AI khỏi giao diện, hỗ trợ tập trực tiếp qua webcam, tải video lên để xuất tệp H.264 gắn thông số kỹ thuật và chi tiết từng lần lặp, nhắc lỗi bằng giọng nói tiếng Việt, lưu lịch sử tập và quản trị hệ thống.
- Thiết lập bộ kiểm thử tự động và quy trình thực nghiệm tái lập để đánh giá hiệu quả từng mô-đun, kiểm chứng sự đồng nhất giữa Python và JavaScript, đo tốc độ khung hình thực tế và phân tích trung thực các sai số.

### 1.3. Đối tượng nghiên cứu và phạm vi đề tài
Đối tượng nghiên cứu là luồng hình ảnh màu từ camera đơn, chuỗi 33 điểm mốc giải phẫu 2D và 3D theo thời gian, các góc động học khớp xương, thuật toán lọc tín hiệu, máy trạng thái sinh cơ học và phương pháp đánh giá định lượng theo từng lần lặp. Đối tượng sử dụng gồm người tự tập luyện tại nhà hoặc phòng tập, quản trị viên hệ thống và giảng viên hoặc người nghiên cứu cần đối chứng số liệu theo góc quay.

Đề tài tập trung chuyên sâu vào bài toán theo dõi một người tập chính trong khung hình cho hai bài tập Squat và Push-up, có cơ chế khóa đối tượng hạn chế nhiễu khi có người đi ngang. Dữ liệu kiểm chứng gồm 12 kịch bản mô phỏng và 131 đoạn video người thật công khai từ CFRep, Qualcomm QEVD-FIT-COACH, PushUpBench, Kaggle Push-up và Mendeley v3, cùng một số video đa góc quay thực tế.

Đề tài chưa xử lý chấm điểm đồng thời nhiều người tập cùng lúc, chưa theo dõi dụng cụ tạ rời, chưa xây dựng ứng dụng di động riêng cho iOS và Android và không nhằm thay thế đánh giá y khoa chuyên sâu. Chế độ tập đồng bộ theo nhịp nhạc tương tác và việc tổ chức gán nhãn đồng thuận quy mô lớn bởi hai chuyên gia độc lập được đề xuất ở hướng phát triển tại Chương 5.

### 1.4. Phương pháp thực hiện
Đề tài được triển khai theo năm bước: khảo sát công trình liên quan, phân tích yêu cầu bài toán, thiết kế kiến trúc và thuật toán, cài đặt ứng dụng kèm tổ chức thực nghiệm tái lập, và kiểm thử – phân tích sai số. Thay vì huấn luyện lại mạng dò điểm khớp từ đầu, hệ thống kế thừa trọng số đã huấn luyện của MediaPipe BlazePose [4] và tập trung nghiên cứu toàn bộ tầng biến đổi hình học, lọc tín hiệu, máy trạng thái sinh cơ học và kiểm soát chất lượng quan sát phía trên.

### 1.5. Bố cục báo cáo
Báo cáo gồm năm chương theo đúng bố cục đề cương của Khoa Công nghệ thông tin, Đại học Đại Nam:
- **Chương 1. Giới thiệu đề tài:** Trình bày bối cảnh, lý do chọn đề tài, mục tiêu, đối tượng, phạm vi, phương pháp thực hiện và bố cục báo cáo.
- **Chương 2. Cơ sở lý thuyết và các công trình liên quan:** Tổng quan các nghiên cứu trước đây và hệ thống hóa nền tảng toán học, xử lý tín hiệu, máy trạng thái và các tiêu chuẩn sinh cơ học.
- **Chương 3. Phân tích và thiết kế giải pháp:** Trình bày phân tích yêu cầu, kiến trúc tổng thể tách lớp giao diện, thiết kế cơ sở dữ liệu, giao tiếp API và chi tiết thuật toán lõi.
- **Chương 4. Xây dựng, thực nghiệm và triển khai:** Mô tả cài đặt các phân hệ, tổ chức dữ liệu công khai tái lập, kết quả kiểm thử đồng nhất, thực nghiệm so sánh từng thành phần, đánh giá trên video thật và đo hiệu năng.
- **Chương 5. Đánh giá kết quả và kết luận:** Đối chiếu kết quả với tiêu chí đề cương, phân tích lỗi và hạn chế, đề xuất hướng phát triển và kết luận chung.

---

## CHƯƠNG 2. CƠ SỞ LÝ THUYẾT VÀ CÁC CÔNG TRÌNH LIÊN QUAN

### 2.1. Tổng quan các công trình nghiên cứu liên quan
Các hướng tiếp cận tiêu biểu cho bài toán ước lượng tư thế người và đánh giá bài tập thể chất từ ảnh đơn được tổng hợp trong **Bảng 2.1**.

**Bảng 2.1.** So sánh các phương pháp ước lượng tư thế và đánh giá bài tập thể chất tiêu biểu

| Nhóm phương pháp | Công trình tiêu biểu | Cách tiếp cận và đóng góp chính | Hạn chế khi áp dụng thực tế |
| :--- | :--- | :--- | :--- |
| Ước lượng tư thế đa người từ dưới lên | OpenPose (Cao et al., 2017) [7] | Dùng trường ái lực bộ phận để ghép các khớp cơ thể trên ảnh 2D, đặt nền móng cho ước lượng khung xương không gắn mốc. | Tốn nhiều tài nguyên tính toán, cần GPU rời mạnh, khó chạy mượt trực tiếp trên trình duyệt phổ thông. |
| Ước lượng tư thế một người từ trên xuống | MediaPipe BlazePose (Bazarevsky et al., 2020) [4] | Kiến trúc hai bước dò tìm và theo dõi trích xuất 33 điểm mốc giải phẫu 2D và 3D với chi phí tính toán thấp trên thiết bị biên và WebGL. | Chỉ trả ra tọa độ điểm mốc thô; chưa khử méo tỷ lệ khung hình, chưa lọc nhiễu theo miền chuẩn hóa và chưa có logic chấm điểm bài tập. |
| Đánh giá bài tập bằng hình học ngoại tuyến | Pose Trainer (Chen & Yang, 2020) [8] | Chuẩn hóa khung xương theo chiều dài thân người và kết hợp quy tắc hình học với gióng hàng thời gian động DTW. | Chạy ngoại tuyến sau khi cắt sẵn từng đoạn video; chưa xử lý luồng camera liên tục, che khuất và chuyển động giả theo thời gian thực. |
| Học sâu chuỗi thời gian | RepNet (Dwibedi et al., 2020) [9] | Đếm chu kỳ lặp lại dựa trên ma trận tự tương đồng theo thời gian, không phụ thuộc loại bài tập. | Là mô hình hộp đen nên đếm được số lần lặp nhưng không giải thích được sai lệch giải phẫu ở từng khớp để nhắc người tập sửa ngay. |
| Sinh cơ học vận động thể thao | Escamilla (2001) [1]; NSCA [2]; ACSM [3] | Định lượng góc gập gối, góc nghiêng thân, lực cắt cột sống thắt lưng và độ thẳng trục thân cho Squat và Push-up. | Các ngưỡng giải phẫu cần được chuyển đổi phù hợp sang hệ quy chiếu camera đơn có kiểm soát nhiễu và góc quay. |

Từ so sánh trên, việc kết hợp MediaPipe BlazePose để trích xuất khung xương với một động cơ sinh cơ học tường minh đặt phía trên đáp ứng tốt yêu cầu chạy trực tiếp trên trình duyệt, giải thích rõ lỗi tới từng độ góc và bảo vệ quyền riêng tư hình ảnh của người tập.

### 2.2. Mô hình 33 điểm mốc giải phẫu MediaPipe BlazePose
Tại mỗi khung hình RGB đầu vào ở thời điểm $t$, MediaPipe BlazePose xuất hai dạng tọa độ bổ trợ cho nhau [4, 10]:
- Tọa độ ảnh chuẩn hóa 2D: $\mathcal{L}(t) = \{(x_i, y_i, z_i, v_i)\}_{i=0}^{32}$, với $(x_i, y_i) \in [0, 1]^2$ chuẩn hóa theo chiều rộng $W$ và chiều cao $H$ của ảnh, $z_i$ là độ sâu tương đối so với tâm hông, và $v_i \in [0, 1]$ là độ tin cậy quan sát của khớp thứ $i$.
- Tọa độ thế giới 3D: $\mathcal{W}(t) = \{(X_i, Y_i, Z_i, v_i)\}_{i=0}^{32}$ tính theo đơn vị mét lấy trung điểm hai hông làm gốc. Vì được ước lượng từ ảnh đơn, tọa độ 3D giúp giảm sai lệch khi gập khớp theo chiều sâu ở góc chính diện nhưng vẫn phụ thuộc chất lượng ảnh và vùng che khuất.

Hệ thống sử dụng 17 khớp vận động trọng tâm gồm: mũi (0), vai trái và phải (11, 12), khuỷu tay (13, 14), cổ tay (15, 16), hông (23, 24), đầu gối (25, 26), cổ chân (27, 28), gót chân (29, 30) và mũi bàn chân (31, 32).

### 2.3. Không gian tọa độ đẳng hướng và hệ phương trình động học khớp
Khi tính góc trực tiếp trên tọa độ ảnh chuẩn hóa $(x_i, y_i) \in [0, 1]^2$, trục ngang bị kéo giãn hoặc co lại theo tỷ lệ $W/H$. Xét một góc vuông giải phẫu $90^\circ$ đặt nghiêng $45^\circ$: trên khung hình 16:9 ($W/H = 1,7778$), góc đo trực tiếp bị sai thành $121,28^\circ$; trên khung hình dọc 9:16 ($W/H = 0,5625$), góc bị co thành $58,72^\circ$, tương ứng mức sai lệch ±31,28°. Để giữ nguyên hình học Euclid trên mọi thiết bị ghi hình, tọa độ điểm mốc được quy đổi sang không gian đẳng hướng theo công thức (2.1):

$$m_{x,i} = x_i \cdot \frac{W}{H}, \qquad m_{y,i} = y_i \tag{2.1}$$

Trong đó $(m_{x,i}, m_{y,i})$ là tọa độ đẳng hướng của khớp thứ $i$; $W$ và $H$ là chiều rộng và chiều cao khung hình tính theo điểm ảnh.

Trên không gian đẳng hướng (hoặc không gian 3D thế giới tương ứng), ba đại lượng động học cơ bản được xác định như sau:
1. Góc trong giải phẫu tại khớp bản lề $B$ nối hai đoạn xương $BA$ và $BC$: đặt $\vec{u} = A - B$ và $\vec{v} = C - B$, góc $\theta_{ABC} \in [0^\circ, 180^\circ]$ tính theo công thức (2.2):

$$\theta_{ABC} = \arccos\!\left(\operatorname{clip}\!\left(\frac{\vec{u} \cdot \vec{v}}{\|\vec{u}\|_2 \cdot \|\vec{v}\|_2},\, -1,\, 1\right)\right) \times \frac{180^\circ}{\pi} \tag{2.2}$$

   Theo quy ước thống nhất, $\theta_{ABC} = 180^\circ$ khi khớp duỗi thẳng hoàn toàn và $\theta_{ABC} = 90^\circ$ khi khớp gập vuông góc.
2. Góc nghiêng trục thân so với phương thẳng đứng: gọi $S$ là trung điểm hai vai và $H_p$ là trung điểm hai hông trong không gian đẳng hướng, góc nghiêng $\varphi_{\text{torso}} \in [0^\circ, 90^\circ]$ tính theo công thức (2.3):

$$\varphi_{\text{torso}} = \arctan\!\left(\frac{|m_{x,H_p} - m_{x,S}|}{|m_{y,H_p} - m_{y,S}|}\right) \times \frac{180^\circ}{\pi} \tag{2.3}$$

   Giá trị $\varphi_{\text{torso}} \approx 0^\circ$ khi người tập đứng thẳng và tiến tới $90^\circ$ khi nằm ngang song song với mặt sàn.
3. Tỷ số nhân trắc học bất biến khoảng cách: chia độ chênh cao giữa hông và đầu gối cho chiều dài thân người $L_{\text{torso}} = \|S - H_p\|_2$ theo công thức (2.4), giúp ngưỡng nhận diện tư thế đứng không phụ thuộc vào khoảng cách từ người tập tới camera:

$$R_{\text{thigh/torso}} = \frac{m_{y,\text{knee}} - m_{y,\text{hip}}}{L_{\text{torso}}} \tag{2.4}$$

### 2.4. Bộ lọc thông thấp thích nghi vận tốc 1€ Filter
Bộ lọc 1€ Filter do Casiez và cộng sự đề xuất năm 2012 [11] là bộ lọc thông thấp bậc một có tần số cắt tự động điều chỉnh theo tốc độ thay đổi của tín hiệu. Với chuỗi mẫu $\{x_k\}$ lấy tại các mốc thời gian $\{t_k\}$ có khoảng cách $\Delta t_k = t_k - t_{k-1} > 0$, giá trị sau lọc $\hat{x}_k$ được tính theo các công thức (2.5) và (2.6):

$$\hat{x}_k = \alpha_k x_k + (1 - \alpha_k)\hat{x}_{k-1}, \qquad \alpha_k = \frac{1}{1 + \dfrac{1}{2\pi f_c(k)\Delta t_k}} \tag{2.5}$$

$$f_c(k) = f_{c,\min} + \beta \cdot |\dot{\hat{x}}_k| \tag{2.6}$$

Trong đó $f_{c,\min}$ (Hz) là tần số cắt tối thiểu giúp khử rung khi khớp đứng yên; $\beta$ là hệ số tốc độ mở rộng tần số cắt khi khớp di chuyển nhanh để giảm độ trễ pha; và $\dot{\hat{x}}_k$ là vận tốc đã được làm mượt bằng bộ lọc thông thấp bậc một có tần số cắt cố định $f_{c,d}$ (Hz).

### 2.5. Máy trạng thái hữu hạn có trễ
Một chu kỳ bài tập diễn ra tuần tự qua năm giai đoạn: chờ ổn định, sẵn sàng, hạ người, đạt đáy và đẩy lên khóa khớp. Nếu dùng một ngưỡng cắt đơn, nhiễu nhỏ quanh điểm biên sẽ gây nhảy trạng thái liên tục và đếm lặp sai. Máy trạng thái hữu hạn 5 pha có dải trễ tách riêng ngưỡng vào pha hạ với ngưỡng hoàn thành chu kỳ, đồng thời yêu cầu mức đảo chiều góc tối thiểu trước khi chuyển pha. Nhờ đó, mỗi lần tập chỉ được chốt điểm đúng một lần sau khi hoàn tất.

### 2.6. Các tiêu chuẩn sinh cơ học thể thao tham chiếu
- Chuẩn Squat theo NSCA và IPF [1, 2]: độ sâu đạt chuẩn khi mặt trên đùi song song với sàn, tương ứng góc gối khoảng $\le 95^\circ$; góc đổ thân người nên giữ quanh mức $\le 45^\circ$ để hạn chế lực cắt lên thắt lưng; hai đầu gối không sập vào trong so với trục cổ chân.
- Chuẩn Push-up theo ACSM [3]: góc khuỷu tay tại đáy hạ đạt khoảng $\le 95^\circ$; thân người giữ thành một đường thẳng từ vai qua hông tới cổ chân để tránh võng lưng hoặc nhô mông.
- Ước lượng năng lượng tiêu hao theo hệ số MET của Ainsworth và cộng sự [12]:

$$E_{\text{kcal/phút}} = \frac{\text{MET} \times 3,5 \times m}{200} \tag{2.7}$$

Trong đó $m$ là khối lượng cơ thể (kg). Với thể trọng tham chiếu 70 kg và nhịp trung bình 3,0–3,2 s mỗi lần lặp, mức năng lượng chuẩn hóa là 0,35 kcal/lần cho Squat ($\text{MET} = 5,5$) và 0,42 kcal/lần cho Push-up ($\text{MET} = 8,0$).

---

## CHƯƠNG 3. PHÂN TÍCH VÀ THIẾT KẾ GIẢI PHÁP

### 3.1. Phân tích yêu cầu hệ thống
Hệ thống phục vụ hai nhóm người dùng là Người tập và Quản trị viên, với các yêu cầu trọng tâm sau:
- Yêu cầu chức năng:
  1. Phân tích trực tiếp qua webcam: nhận diện 33 điểm mốc 2D/3D, lọc nhiễu, khóa đúng người tập chính, vẽ khung xương cùng cung góc khớp lên màn hình, đếm và phân loại từng lần lặp theo ba trạng thái (đạt chuẩn, phạm lỗi kèm lý do, chưa đủ dữ liệu quan sát) và nhắc lỗi bằng giọng nói tiếng Việt.
  2. Phân tích video tải lên: nhận tệp video định dạng `.mp4`, `.mov`, `.webm`, chạy cùng lõi sinh cơ học, xuất video H.264 gắn lớp phủ thông số và hiển thị thẻ chi tiết từng lần lặp cho phép nhấp tua đến đúng thời điểm lỗi.
  3. Quản lý người dùng và rèn luyện: đăng ký tài khoản xác thực mã OTP qua email, lưu lịch sử buổi tập, tính điểm kỹ thuật, calo tiêu hao, 7 bậc hạng ELO, chuỗi ngày tập liên tục, gợi ý giáo án tập luyện và trang quản trị sự kiện.
- Yêu cầu phi chức năng:
  1. Hiệu năng và quyền riêng tư: phần tính toán góc và máy trạng thái xử lý dưới 1 ms mỗi khung hình; ưu tiên suy luận WebGL ngay trên trình duyệt để không phải gửi hình ảnh webcam lên máy chủ, kèm cơ chế tự chuyển dự phòng qua WebSocket khi thiếu WebGL.
  2. Tính đồng nhất và dễ mở rộng: kết quả giữa lõi Python và JavaScript trùng khớp 100%; tách rời phần lõi AI khỏi mã HTML/CSS của giao diện; cho phép thêm bài tập mới thông qua lớp cơ sở mà không sửa lõi.
  3. Bảo mật: băm mật khẩu bằng PBKDF2-HMAC-SHA256 kèm chuỗi muối ngẫu nhiên 16 byte, xác thực phiên bằng Bearer token, chống truy cập đường dẫn tệp trái phép và kiểm tra định dạng tệp tải lên.

### 3.2. Kiến trúc tổng thể và thiết kế tách lớp giao diện
Hệ thống sử dụng kiến trúc hai động cơ chạy song song trên trình duyệt và máy chủ Python, dùng chung một tệp cấu hình ngưỡng duy nhất và tách biệt phần lõi AI khỏi giao diện hiển thị như trong **Hình 3.1**.

```mermaid
flowchart TD
    subgraph Client["Trình duyệt máy khách (Xử lý trực tiếp, giữ riêng tư hình ảnh)"]
        CAM["Luồng Webcam / Camera ngoài"] --> MP_JS["MediaPipe BlazePose WebGL (2D & 3D)"]
        MP_JS --> LOCK_JS["Lọc khung xương nhiễu & Khóa thân người"]
        LOCK_JS --> CORE_JS["Lõi JavaScript - 1€ Filter + Đẳng hướng + FSM 5 pha"]
        CORE_JS -->|"Gói dữ liệu trạng thái"| ADAPTER["Cầu nối giao diện tự động khớp"]
        ADAPTER --> UI["Giao diện /demo & Phòng phân tích (HUD + Âm thanh)"]
    end

    subgraph Config["Cấu hình dùng chung"]
        CFG["Tệp đặc tả ngưỡng sinh cơ học (JSON)"]
    end

    subgraph Server["Máy chủ FastAPI Python (Xử lý video, Lưu trữ & AI Coach)"]
        VID_IN["Tải lên Video (.mp4/.mov/.webm)"] --> VP["Mô-đun xử lý video ngoại tuyến"]
        WS_FALLBACK["Kênh WebSocket nhị phân dự phòng (/ws/live)"] --> ENGINE_PY
        VP --> ENGINE_PY["Lõi Python BiomechanicsEngine"]
        ENGINE_PY --> H264["Xuất Video H.264 gắn HUD & Thẻ 6 chỉ số từng lần lặp"]
        UI <-->|"REST API"| API["Máy chủ định tuyến FastAPI"]
        API <--> DB[("Cơ sở dữ liệu SQLite")]
        API <--> LLM["Mô-đun gợi ý giáo án (Groq LLM / Nội bộ)"]
    end

    CFG -.->|"Đồng bộ 1:1"| CORE_JS
    CFG -.->|"Nạp trực tiếp"| ENGINE_PY
    CORE_JS -.->|"Chuyển dự phòng khi thiếu WebGL"| WS_FALLBACK
```

*Hình 3.1. Kiến trúc tổng thể hệ thống STREAK.FIT với hai động cơ và cấu trúc tách lớp giao diện*

Phần giao diện được tách thành ba tầng độc lập gồm: tầng lõi xử lý (không chứa mã định danh hay lớp CSS cố định, tự đọc chế độ hiển thị `object-fit` của khung video để căn khớp từng điểm ảnh lên `<canvas>` và đo trực tiếp FPS, độ trễ p50/p95), tầng cầu nối tự khớp phần tử giao diện qua thuộc tính khai báo chuẩn hóa, và tầng giao diện hiển thị gồm trang `/demo` gọn sạch cho webcam cùng không gian phân tích đầy đủ.

### 3.3. Thiết kế cơ sở dữ liệu và giao tiếp API
Cơ sở dữ liệu SQLite gồm năm bảng chính như trình bày tại **Bảng 3.1**.

**Bảng 3.1.** Lược đồ các bảng dữ liệu chính trong cơ sở dữ liệu SQLite

| Tên bảng | Khóa và ràng buộc | Thông tin lưu trữ chính |
| :--- | :--- | :--- |
| `users` | Khóa chính `id`; duy nhất `email` | Thông tin tài khoản, mật khẩu băm PBKDF2-SHA256, vai trò, trạng thái xác thực, tuổi, chiều cao, cân nặng, giới tính, điểm ELO, bậc hạng, chuỗi ngày tập và giáo án gợi ý. |
| `otp_codes` | Khóa chính `id` | Địa chỉ email, mã xác thực 6 chữ số, loại tác vụ, thời điểm tạo, thời hạn sử dụng và trạng thái đã dùng. |
| `workouts` | Khóa chính `id`; khóa ngoại `user_id → users(id)` | Bài tập, số lần đạt chuẩn, số lần lỗi, điểm kỹ thuật, calo tiêu hao và thời điểm hoàn thành. |
| `events` | Khóa chính `id` | Tên sự kiện, mô tả, bài tập áp dụng, mục tiêu số lần, điểm kỹ thuật tối thiểu, phần thưởng ELO/XP và thời gian hiệu lực. |
| `user_events` | Khóa chính `id`; duy nhất `(user_id, event_id)` | Tiến độ số lần lặp, điểm kỹ thuật và trạng thái hoàn thành sự kiện của từng người dùng. |

Giao tiếp giữa máy khách và máy chủ dùng REST API cho xác thực, đồng bộ kết quả tập, bảng xếp hạng, tải video và quản trị. Khi trình duyệt không có WebGL, hệ thống tự chuyển sang kênh WebSocket nhị phân `/ws/live` có giới hạn tối đa một khung hình đang chờ phản hồi để tránh nghẽn hàng đợi.

### 3.4. Thiết kế chi tiết các thuật toán lõi sinh cơ học

#### 3.4.1. Hiệu chuẩn bộ lọc 1€ Filter và cơ chế tự đặt lại khi mất dấu khớp
Vì tọa độ chuẩn hóa của MediaPipe nằm trong đoạn [0, 1], tốc độ di chuyển thực tế của khớp khi tập chỉ vào khoảng 0,3–0,8 đơn vị/giây. Nếu đặt hệ số $\beta = 0,04$ như thang tọa độ điểm ảnh, thành phần thích nghi vận tốc gần như bằng không và làm phẳng đỉnh góc ở pha hạ nhanh. Qua thử nghiệm định lượng, bộ tham số thống nhất cho cả Python và JavaScript được chọn là $f_{c,\min} = 1,35\text{ Hz}$, $\beta = 6,0$ và $f_{c,d} = 1,0\text{ Hz}$. Nếu độ tin cậy khớp tụt xuống dưới 0,15 hoặc khoảng gián đoạn giữa hai khung hình vượt quá 0,35 s, bộ lọc tự đặt lại trạng thái để tránh kéo vệt tọa độ cũ khi khớp hiện lại.

#### 3.4.2. Hợp nhất góc hai bên mượt theo Softmax và giới hạn vận tốc góc
Để ưu tiên chi gần ống kính hơn ở góc chéo mà không gây nhảy bậc ở góc quay ngang 90°, góc khớp đại diện được tính bằng trọng số Softmax liên tục theo công thức (3.1):

$$w_L = \frac{1}{1 + e^{-k(v_L - v_R)}}, \qquad \theta_{\text{fused}} = w_L \theta_L + (1 - w_L)\theta_R \tag{3.1}$$

Trong đó $k = 12,0$; $v_L, v_R$ và $\theta_L, \theta_R$ lần lượt là độ tin cậy quan sát và góc khớp bên trái và bên phải. Nếu một bên lệch đột ngột từ 25° trở lên so với bên kia kèm bước nhảy khung hình từ 30° trở lên, trọng số của bên nhiễu giảm theo hệ số 0,10. Tiếp đó, bộ giới hạn vận tốc góc ở mức tối đa 450°/s (áp dụng khi $\Delta t \le 0,12\text{ s}$) giúp chặn các xung hoán đổi khớp Trái/Phải trong 1–2 khung hình.

#### 3.4.3. Lọc khung xương nhiễu và khóa thân người mục tiêu
Khi quay trong phòng tập có người đi ngang hoặc lúc chưa có người vào khung, mô hình ước lượng một người có thể xuất hiện khung xương ảo hoặc nhảy sang người khác. Hệ thống dùng hai lớp kiểm soát đồng bộ trên cả Python và JavaScript: lớp lọc khung xương nhiễu chỉ chấp nhận khung xương khi nhóm vai – hông đủ rõ nét và có kích thước thân chiếu hợp lệ (tối thiểu 0,012 để hỗ trợ chống đẩy góc chính diện), và lớp khóa thân người mục tiêu giữ ổn định tâm thân người tập, từ chối bước nhảy sang người đi ngang nhưng vẫn cho phép người dùng bấm chọn lại người tập mà không mất số lần đã hoàn tất.

#### 3.4.4. Tự chuyển đổi phép đo 2D và 3D theo góc quay
Dựa trên tỷ lệ giữa bề rộng vai chiếu và chiều dài thân người, lõi phân tích tự ước lượng góc quan sát tương đối. Ở góc quay ngang, hệ thống ưu tiên góc gối 2D đẳng hướng để đạt độ sắc nét và định thời ổn định. Ở góc quay chính diện hoặc góc chéo, hệ thống tự chuyển sang góc gối tính từ tọa độ thế giới 3D nhằm giảm sai số do gập khớp theo chiều sâu, đồng thời gắn cờ hạn chế quan sát lên khung hình khi góc quay chưa đủ tin cậy để chấm sâu kỹ thuật.

#### 3.4.5. Máy trạng thái 5 pha và bộ ngưỡng sinh cơ học
Tiến trình chuyển trạng thái cho mỗi chu kỳ tập được mô tả tại **Hình 3.2**, cùng đặc tả ngưỡng cho từng bài tập trong **Bảng 3.2** và **Bảng 3.3**.

```mermaid
stateDiagram-v2
    direction LR
    [*] --> IDLE
    IDLE --> READY : "Xác lập tư thế gốc (Đứng thẳng / Plank chuẩn)"
    READY --> DOWN : "Bắt đầu hạ (Góc < 138° Squat / < 126° Push-up)"
    DOWN --> BOTTOM : "Đạt vùng độ sâu chuẩn (≤ 98,5° 2D / ≤ 90,0° 3D)"
    DOWN --> UP : "Đảo chiều sớm (> min_θ + 12°) -> Lỗi độ sâu nông"
    BOTTOM --> UP : "Đảo chiều đẩy lên (> min_θ + 10°)"
    UP --> READY : "Khóa khớp (≥ 145° Squat / ≥ 142° Push-up) -> Chấm điểm"
```

*Hình 3.2. Sơ đồ chuyển trạng thái 5 pha có trễ cho một chu kỳ bài tập*

**Bảng 3.2.** Ngưỡng sinh cơ học và ràng buộc kiểm soát chuyển động giả cho bài tập Squat

| Hạng mục kiểm soát | Điều kiện trong thuật toán | Ý nghĩa giải phẫu và kiểm soát nhiễu |
| :--- | :--- | :--- |
| Tư thế đứng gốc | $\theta_{\text{knee}} \ge 152^\circ \land \varphi_{\text{torso}} \le 35^\circ \land R_{\text{thigh/torso}} \ge 0,45$ | Bắt buộc người tập đứng thẳng trước khi đếm, loại bỏ hành vi ngồi ghế ($R_{\text{thigh/torso}} \le 0,42$). |
| Chặn nằm sấp khi tập Squat | Hủy chu kỳ nếu $\varphi_{\text{torso}} > 72^\circ$ | Tránh nhận nhầm động tác nằm xuống sàn chuẩn bị Plank thành một lần Squat lỗi. |
| Độ sâu hợp lệ tại đáy | 2D đẳng hướng: $15,0^\circ \le \min(\theta_{\text{knee}}) \le 98,5^\circ$ (mục tiêu 95,0°); 3D thế giới: $\le 90,0^\circ$ (mục tiêu 85,0°) | Bảo đảm đùi đạt phương ngang theo chuẩn NSCA và IPF có hiệu chỉnh riêng cho 2D và 3D. |
| Khóa khớp và lọc nhún nhẹ | $\theta_{\text{knee}} \ge 145^\circ \land \Delta t_{\text{rep}} \ge 0,35\text{ s} \land \min(\theta_{\text{knee}}) < 128^\circ$ | Đảm bảo duỗi đủ biên độ và loại dao động nhún nhẹ không phải Squat. |
| Độ nghiêng thân người hai mức | 45,0°–52,0°: nhắc nhẹ; > 52,0° quá 40% pha hạ: gắn lỗi `TORSO_LEAN` | Chấp nhận khác biệt tỷ lệ cơ thể nhưng vẫn kiểm soát quá tải vùng thắt lưng. |
| Chụm đầu gối vào trong | Góc chính diện: khoảng cách 2 gối < 0,72 × khoảng cách 2 cổ chân quá 45% pha hạ khi $\theta_{\text{knee}} < 120^\circ$ | Cảnh báo sập khớp gối vào trong gây nguy cơ chấn thương dây chằng ACL. |

**Bảng 3.3.** Ngưỡng sinh cơ học và ràng buộc kiểm soát chuyển động giả cho bài tập Push-up

| Hạng mục kiểm soát | Điều kiện trong thuật toán | Ý nghĩa giải phẫu và kiểm soát nhiễu |
| :--- | :--- | :--- |
| Chặn ngồi hoặc đứng vẫy tay | Góc ngang: hủy nếu $\varphi_{\text{torso}} < 36^\circ$; góc chính diện: hủy nếu cổ tay cao hơn vai hoặc thân dựng đứng | Loại bỏ các động tác ngồi ghế làm việc hoặc đứng gập tay trước webcam. |
| Neo cổ tay cố định trên sàn | Độ trôi tổng quát $\le 0,18$; góc chính diện: hủy nếu cổ tay dịch quá 30% bề rộng vai liên tục từ 0,10 s (bỏ qua khoảng gián đoạn > 0,12 s) | Yêu cầu bàn tay tỳ cố định trên sàn, ngăn báo động giả khi chuyển từ chống cẳng tay sang chống tay. |
| Độ sâu khuỷu tay tại đáy | $38,0^\circ \le \min(\theta_{\text{elbow}}) \le 98,5^\circ$ (mục tiêu 95,0°) | Bám khuyến nghị ACSM về biên độ hạ ngực và loại bỏ góc gập ảo dưới 38°. |
| Trục thẳng cơ thể bất biến FPS | $\theta_{\text{Vai–Hông–Cổ chân}} < 150,0^\circ$ vượt quá 25% thời lượng pha hạ (tính theo thời gian nội suy tuyến tính, bỏ qua khoảng mất dấu > 0,12 s) | Phát hiện lỗi võng hông nhất quán giữa camera 24, 30 và 60 FPS. |
| Khóa tay và lọc đứng dậy cuối hiệp | $\theta_{\text{elbow}} \ge 142^\circ \land \Delta t_{\text{rep}} \ge 0,48\text{ s} \land \min(\theta_{\text{elbow}}) < 116^\circ$ | Loại trừ động tác thu chân đứng dậy nhanh sau khi kết thúc hiệp tập. |

#### 3.4.6. Tách riêng trạng thái chưa đủ dữ liệu quan sát cho từng lần lặp
Khi đặt camera ở không gian hẹp, cổ chân của người tập chống đẩy thường bị cắt khỏi khung hình hoặc bị che khuất. Nếu độ phủ thời gian quan sát được đầy đủ chuỗi Vai – Hông – Cổ chân thấp hơn 60% và không có lỗi kỹ thuật rõ ràng ở các khớp còn lại, hệ thống không ép gán thành Đạt hay Lỗi mà chuyển lần lặp đó sang trạng thái chưa đủ dữ liệu quan sát (`unassessed`, mã `OCCLUSION`) kèm hướng dẫn điều chỉnh góc máy.

#### 3.4.7. Tính điểm kỹ thuật từng lần lặp và điểm tổng phiên
Chất lượng mỗi lần lặp hợp lệ $Q_{\text{rep}} \in [0, 100]$ là tổng có trọng số của điểm độ sâu ($S_{\text{depth}}$), điểm giữ trục thân/plank ($S_{\text{posture}}$) và điểm đối xứng hai bên ($S_{\text{sym}} = \max(0,\, 100 - 1,8|\theta_L - \theta_R|)$) theo các công thức (3.2) và (3.3):

$$Q_{\text{squat}} = 0,50\,S_{\text{depth}} + 0,35\,S_{\text{spine}} + 0,15\,S_{\text{sym}} \tag{3.2}$$

$$Q_{\text{pushup}} = 0,55\,S_{\text{depth}} + 0,30\,S_{\text{plank}} + 0,15\,S_{\text{sym}} \tag{3.3}$$

Điểm kỹ thuật tổng phiên tập kết hợp tỷ lệ lần tập đạt chuẩn trong các lần đã chấm được với chất lượng trung bình của các lần đạt theo công thức (3.4):

$$\text{Form Score} = 0,65 \times \left(\frac{N_{\text{valid}}}{N_{\text{valid}} + N_{\text{invalid}}} \times 100\right) + 0,35 \times \left(\frac{1}{N_{\text{valid}}} \sum_{k=1}^{N_{\text{valid}}} Q_{\text{rep}}^{(k)}\right) \tag{3.4}$$

---

## CHƯƠNG 4. XÂY DỰNG, THỰC NGHIỆM VÀ TRIỂN KHAI

### 4.1. Hiện thực hóa các phân hệ phần mềm
Toàn bộ hệ thống được tổ chức theo cấu trúc mô-đun và khởi chạy cục bộ bằng một lệnh duy nhất (`python run_server.py`):
- Nhóm lõi Python (`core_ai/`, `exercises/`): cài đặt nhận diện 33 điểm mốc 2D/3D kèm khóa thân người (`pose_detector.py`), tính góc đẳng hướng và 3D (`geometry.py`), bộ lọc 1€ Filter (`one_euro_filter.py`), lớp điều phối (`engine.py`), lớp bài tập cơ sở và hai bộ đánh giá Squat, Push-up (`base_exercise.py`, `squat.py`, `pushup.py`), đọc tham số từ `core_ai/biomechanics_config.json`.
- Nhóm SDK trình duyệt (`public/core/`): cài đặt tương đương 1:1 lõi sinh cơ học chạy bằng WebGL (`pose_engine.js`) có hỗ trợ ưu tiên tốc độ lấy mẫu 60 FPS và dự phòng WebSocket, đi cùng cầu nối giao diện độc lập (`ui_adapter.js`).
- Máy chủ ứng dụng và giao diện web (`server/`, `public/`): cung cấp trang `/demo` gọn sạch tập trung vào webcam (tách riêng 3 bộ đếm Đạt, Lỗi kèm lý do, Chưa đủ dữ liệu; vẽ cung góc khớp trực tiếp; nút chọn lại người tập khi mất dấu), phòng phân tích video tải lên xuất tệp H.264 gắn lớp phủ HUD tương thích cả video ngang và dọc kèm thẻ 6 chỉ số cho từng lần lặp (nhấp tua thẳng đến mốc lỗi), cùng các phân hệ xác thực OTP, lưu lịch sử SQLite, xếp hạng 7 bậc ELO, gợi ý giáo án và trang quản trị.

### 4.2. Thiết kế thực nghiệm và bộ dữ liệu kiểm chứng tái lập
Mọi nguồn video công khai được quản lý qua danh sách tải cố định kích thước tệp và mã băm SHA-256, lưu tách biệt ngoài thư mục ứng dụng. Khi đối chứng giữa các cấu hình thuật toán, mọi cấu hình nhận cùng một chuỗi điểm mốc đã trích xuất và cùng mốc thời gian để loại trừ sai lệch ngẫu nhiên do giải mã ảnh.

Dữ liệu thực nghiệm gồm hai tầng:
1. Tập mô phỏng có kiểm soát gồm 12 kịch bản quỹ đạo giải phẫu chuẩn, lỗi kỹ thuật, che khuất cổ chân và chuyển động giả kèm nhiễu đo Gaussian ($\sigma = 2,0\text{ px}$), chấm bằng phép ghép một-một theo mốc thời gian (±1,5 s).
2. Tập video người thật công khai gồm 131 đoạn video:
   - CFRep [5]: tập video CrossFit có mốc thời gian kết thúc và nhãn đúng/sai từng lần lặp của trọng tài theo góc ngang, chéo và chính diện, gồm 9 đoạn phát triển (111 lần lặp) và 10 đoạn giữ riêng (122 lần lặp); các đoạn có lỗi nhãn nguồn chồng khung hình được loại trước khi chạy và ghi rõ trong danh sách dữ liệu. Phép ghép sự kiện dùng cửa sổ ±0,45 s.
   - Qualcomm QEVD-FIT-COACH [6]: 13 phân đoạn người thật (10 người tập khác nhau, 17 lượt chạy) gồm bài tập chuẩn, bài tập sai kỹ thuật và 4 đoạn không phải bài tập (Jumping Jacks, vẫy tay, plank tĩnh, đứng nghỉ).
   - PushUpBench: 3 biến thể chống đẩy dễ gây nhầm (chống đẩy quỳ gối, chống đẩy trên bục, chống đẩy kèm chạm chân) và 3 bài tập khác để thử độ đặc hiệu.
   - Kaggle Push-up: 100 đoạn video (50 nhãn đúng và 50 nhãn sai ở cấp độ cả video, không trùng mã băm SHA-256).
   - Mendeley v3 và tập đa góc quay thực tế: 12 đoạn video độc lập (50 lần lặp) dùng kiểm chứng ngoài miền cùng 7 video thực tế quay ngang 90°, chéo 45° và dọc 9:16.

### 4.3. Kết quả kiểm thử đồng nhất hai động cơ và thực nghiệm so sánh từng thành phần
Trên 12 kịch bản mô phỏng ghép mốc thời gian, hệ thống đạt MAE = 0,0, Precision = 100,0%, Recall = 100,0%, F1 = 100,0% (TP = 20, FP = 0, TN = 13, FN = 0) và nhận diện đúng 100,0% mã lỗi kỹ thuật.

Kiểm chứng tính đồng nhất giữa hai môi trường thực thi cho kết quả trùng khớp 100% ở cả ba mức: đối chiếu lõi Python và JavaScript qua Node.js đạt 12/12 kịch bản mô phỏng (kể cả ca che khuất cổ chân trả trạng thái `unassessed`), đối chiếu trên 13 video người thật QEVD đạt 17/17 lượt chạy, và đối chiếu giữa lõi Python dòng lệnh với API tải video đạt 3/3 video trùng khớp chi tiết từng lần lặp.

Hiệu quả định lượng của từng cải tiến thuật toán khi bật và tắt được tổng hợp trong **Bảng 4.1**.

**Bảng 4.1.** Kết quả thực nghiệm so sánh khi bật và tắt từng thành phần thuật toán

| Thành phần đối chứng | Cấu hình cơ sở | Cấu hình đề xuất | Kết quả cải thiện định lượng |
| :--- | :--- | :--- | :--- |
| Quy đổi không gian tọa độ | Tính góc trực tiếp trên miền chuẩn hóa [0, 1] (16:9 và 9:16) | Không gian đẳng hướng theo công thức (2.1) | Giảm sai số góc vuông nghiêng 45° từ ±31,28° xuống 0,00°. |
| Bộ lọc tín hiệu động học | Không lọc / lọc EMA tĩnh ($\alpha = 0,35$) | 1€ Filter ($f_{c,\min}=1,35\text{ Hz}, \beta=6,0$) | Giảm 83,35% nhiễu rung tĩnh; giảm 33% sai số đỉnh góc so với EMA (6,83° so với 10,24°); giảm 42,5% rung góc trên đoạn Plank thật QEVD-0019. |
| Đánh giá võng hông theo FPS | Tỷ lệ theo số khung hình | Tỷ lệ theo thời gian nội suy tuyến tính | Số ca bỏ sót trên 40 phép thử mỗi mức 24 / 30 / 60 FPS giảm từ 17/40, 2/40, 1/40 xuống 0/40, 0/40, 0/40. |
| Neo cổ tay chống chuyển tư thế | Độ trôi tính theo kích thước khung hình | Dịch > 30% bề rộng vai liên tục ≥ 0,10 s | Đoạn chống đẩy chính diện QEVD-0009 giữ nguyên 8/8 lần lặp; đoạn chuyển từ chống cẳng tay QEVD-0019 giảm đếm nhầm từ 1 về 0. |
| Khóa thân người mục tiêu | Không khóa đối tượng khi có người qua lại | Lọc khung xương nhiễu kết hợp khóa thân người | Trên video phòng tập đông người (423 khung hình): giữ khóa chính xác 421/423 khung, chặn 2 lần nhảy sang người đi ngang, đếm chuẩn 14 đạt / 0 lỗi. |

![Biểu đồ kết quả đối chứng thực nghiệm và quỹ đạo góc khớp ở góc quay chính diện](RESEARCH_FIGURE.png)

*Hình 4.1. Biểu đồ kết quả đối chứng thực nghiệm và quỹ đạo góc khớp ở góc quay chính diện*

### 4.4. Kết quả thực nghiệm trên bộ dữ liệu người thật công khai

#### 4.4.1. Đánh giá Squat theo góc quay và so sánh phép đo 2D với 3D
Kết quả đối chứng giữa phép đo góc gối 2D đẳng hướng và 3D thế giới trên 10 đoạn video giữ riêng thuộc tập CFRep (122 lần lặp, cửa sổ ghép ±0,45 s) được trình bày trong **Bảng 4.2**.

**Bảng 4.2.** Kết quả đánh giá bài tập Squat trên tập giữ riêng CFRep theo góc quay

| Góc quay (tập giữ riêng CFRep) | Số đoạn video | Số lần tham chiếu | F1 phát hiện (2D → 3D) | MAE đếm mỗi đoạn (2D → 3D) | F1 lớp sai kỹ thuật (2D → 3D) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Tổng hợp tất cả góc quay | 10 | 122 | 0,737 → **0,894** | 1,60 → **0,90** | 0,316 → 0,339 |
| Chính diện (0°) | 4 | 49 | 0,589 → **0,938** | 0,75 → **0,50** | 0,158 → 0,000 |
| Chéo (45°) | 5 | 61 | 0,807 → **0,852** | 2,60 → **1,40** | 0,385 → 0,421 |
| Ngang (90°) | 1 | 12 | **1,000** → 0,917 | 0,00 → 0,00 | 0,800 → 0,800 |

Trên 9 đoạn phát triển CFRep (111 lần lặp), góc ngang đạt F1 = 99,30% (MAE = 0,167) và góc chéo đạt F1 = 100,00% (MAE = 0,000). Khi thay đổi cửa sổ thời gian trên 10 đoạn giữ riêng, F1 phát hiện (2D → 3D) tăng từ 0,263 → 0,417 ở ±0,25 s lên 0,737 → 0,894 ở ±0,45 s và đạt 0,904 → 0,945 ở ±0,75 s. Trung vị lệch thời điểm kết thúc là −0,300 s (2D) và −0,263 s (3D) do máy trạng thái chốt lần lặp ngay khi khớp gối duỗi qua ngưỡng khóa khớp, sớm hơn thời điểm dừng nghỉ trong nhãn trọng tài. Kết quả này củng cố thiết kế tự chọn không gian đo: ưu tiên 2D ở góc ngang và chuyển sang 3D ở góc chính diện hoặc chéo để tăng độ tin cậy đếm chu kỳ, nhưng chưa dùng 3D làm căn cứ duy nhất khẳng định kỹ thuật ở góc chính diện.

#### 4.4.2. Đánh giá trên QEVD-FIT-COACH, PushUpBench và Kaggle Push-up
- Trên QEVD-FIT-COACH (17 lượt chạy): nhóm bài tập chuẩn đếm ổn định 29 lần hợp lệ trên 4 người tập (10/0, 6/0, 5/0, 8/0; điểm kỹ thuật 97,7%–99,6%). Nhóm đối kháng không phải bài tập đạt 0,0% tỷ lệ báo động giả (0/8 lượt chạy). Khi bật neo cổ tay theo bề rộng vai, lỗi đếm nhầm ở đoạn chuyển từ chống cẳng tay (`qevd_0019`) giảm từ 1 xuống 0.
- Trên PushUpBench: hệ thống đạt 0 lần đếm nhầm trên cả ba bài tập khác và trên biến thể chống đẩy bục; biến thể chống đẩy quỳ gối vẫn còn bị chấp nhận và được phân tích ở Chương 5.
- Trên Kaggle Push-up (100 đoạn video nhãn cấp cả video): lõi đưa ra kết luận trên 89/100 đoạn, khớp 45/50 đoạn nhãn đúng (0 báo lỗi nhầm, 5 chưa đủ kết luận), nhưng chỉ gắn lỗi 2/50 đoạn nhãn sai do tập nhãn nguồn không mô tả chi tiết loại lỗi cho từng đoạn.

#### 4.4.3. Hiệu chuẩn ba nhóm ngưỡng sinh cơ học trên video thật
Kết quả trước và sau hiệu chuẩn ba nhóm ngưỡng trọng yếu được tổng hợp ở **Bảng 4.3**.

**Bảng 4.3.** Đối chứng trước và sau khi hiệu chuẩn ba nhóm ngưỡng sinh cơ học trên video thật

| Nhóm ngưỡng hiệu chuẩn | Cấu hình trước hiệu chuẩn | Cấu hình sau hiệu chuẩn | Kết quả đối chứng trên video thực tế |
| :--- | :--- | :--- | :--- |
| Võng hông khi chống đẩy (`HIP_SAG`) | < 145,0° quá 35% | **< 150,0° quá 25%** | Video chống đẩy sai kỹ thuật: từ 1 đạt / 7 lỗi về **0 đạt / 8 lỗi**; video chống đẩy chuẩn giữ nguyên **20/0** (99,2%). |
| Độ nghiêng thân khi Squat (`TORSO_LEAN`) | Cắt cứng > 45,0° | **45°–52° nhắc nhẹ; > 52° lỗi** | Đoạn CFRep góc ngang 12 lần hợp lệ theo trọng tài: từ 4 đạt / 8 lỗi lên **12 đạt / 0 lỗi** (95,1%). |
| Độ sâu Squat không gian 3D | Dùng chung 98,5° của 2D | **≤ 90,0°** (mục tiêu 85,0°) | Đoạn góc chéo chuẩn giữ **12/0** (97,4%); đoạn góc chéo hỗn hợp (5 đạt / 7 sai) cải thiện từ 1/7 lên **5/3** (khớp 5 lần đạt). |

#### 4.4.4. Đối chứng khả năng tổng quát hóa ngoài miền giữa lõi sinh cơ học và mô hình học máy
Để so sánh khách quan hướng luật sinh cơ học với hướng học máy phân loại đặc trưng, đề tài thử nghiệm mô hình hồi quy logistic và rừng ngẫu nhiên huấn luyện theo phương pháp tách từng người tập trên 233 lần lặp CFRep (7 người tập). Trong cùng miền dữ liệu CFRep, mô hình học máy giảm 81,5% số lần sai bị nhận nhầm (từ 27/56 xuống 5/56). Tuy nhiên, khi kiểm tra ngoài miền trên 12 đoạn video độc lập thuộc tập Mendeley v3 (50 lần lặp gồm 22 lần đạt và 28 lần sai), cả hai mô hình học máy đều bị suy giảm mạnh do thay đổi góc quay và đặc điểm người tập, chỉ nhận được 0/22 lần đạt. Trong cùng điều kiện, lõi sinh cơ học thời gian thực vẫn giữ được 18/22 lần đạt và phát hiện 11/28 lần sai. Kết quả này cho thấy việc giữ lõi sinh cơ học tường minh làm động cơ vận hành chính là lựa chọn phù hợp hơn cho bài toán đánh giá thời gian thực trên camera phổ thông.

### 4.5. Đo hiệu năng thời gian thực và kết quả kiểm thử tự động
Tốc độ khung hình và độ trễ xử lý được đo trực tiếp trên khung hình có người tập thật (bỏ qua các khung hình khởi động) ở cả môi trường CPU Python và trình duyệt Chrome WebGL (**Bảng 4.4**).

**Bảng 4.4.** Kết quả đo tốc độ khung hình và độ trễ xử lý trên CPU Python và Chrome WebGL

| Môi trường thực thi | Điều kiện đo kiểm | Tốc độ trung bình (FPS) | Độ trễ trung vị p50 (ms) | Độ trễ bách phân vị p95 (ms) |
| :--- | :--- | :---: | :---: | :---: |
| Riêng tầng toán học, lọc 1€ và FSM (Python) | 60 khung hình người thật (608 × 1080) | – | **0,118** | **0,241** |
| Python CPU tích hợp MediaPipe (`complexity = 0`) | 60 khung hình người thật (608 × 1080) | **35,6 – 40,4** | 23,78 – 27,81 | 33,95 – 39,03 |
| Python CPU tích hợp MediaPipe (`complexity = 1`) | 60 khung hình người thật (608 × 1080) | **16,2 – 30,5** | 32,34 – 54,66 | 44,17 – 104,36 |
| Trình duyệt Chrome Headless WebGL GPU | Webcam giả lập video thật (640 × 360, 30 FPS, Intel UHD Graphics 610) | **23,6 – 26,2** | **36,1** | **39,8 – 53,18** |

Trong cùng lần kiểm tra tích hợp trình duyệt, cả ba kịch bản hiển thị giao diện (ẩn xác nhận độ sâu ở góc chính diện hạn chế, ẩn xác nhận tư thế khi thiếu trục vai – hông – cổ chân và hiện lại khi đủ điểm mốc) đều hoạt động đúng, đồng thời chức năng tải video trả kết quả hợp lệ và xuất tệp H.264 phát bình thường trên trình duyệt.

Toàn bộ sáu bộ kiểm thử tự động đều đạt 100%, gồm kiểm thử đường ống lõi (11/11), đối chiếu Python – JavaScript (12/12), khóa thân người mục tiêu (4/4), đánh giá form cơ bản (3/3), kiểm thử thuật toán nghiên cứu và nội suy thời gian (15/15), cùng bộ kiểm thử bảo mật máy chủ dùng cơ sở dữ liệu cô lập và dịch vụ gửi thư giả lập.

---

## CHƯƠNG 5. ĐÁNH GIÁ KẾT QUẢ VÀ KẾT LUẬN

### 5.1. Đánh giá kết quả đạt được và các đóng góp chính
Mức độ hoàn thành của sản phẩm so với các tiêu chí đã đặt ra trong đề cương được tổng hợp ở **Bảng 5.1**.

**Bảng 5.1.** Đối chiếu kết quả đạt được với các tiêu chí đề ra trong đề cương

| Tiêu chí đánh giá | Yêu cầu trong đề cương | Kết quả thực nghiệm đạt được | Đánh giá |
| :--- | :--- | :--- | :---: |
| Độ chính xác trên tập mô phỏng ghép mốc thời gian | Đếm đúng và nhận diện đúng toàn bộ mã lỗi | F1 = 100%, MAE = 0,0 (TP = 20, FP = 0, TN = 13, FN = 0), đúng 100% mã lỗi | Đạt |
| Phát hiện lần lặp trên video thật (CFRep) | F1 ≥ 0,85 ở góc phù hợp hoặc có hỗ trợ 3D | Tập giữ riêng 3D đạt F1 = 0,894 (chính diện 0,938); tập phát triển góc ngang 99,30%, chéo 100,0% | Đạt |
| Tỷ lệ báo động giả trên nhóm không phải bài tập | 0% | 0,0% (0/8 lượt chạy QEVD); đoạn chuyển tư thế plank giảm từ 1 về 0 | Đạt |
| Tính đồng nhất hai môi trường Python – JavaScript | Trùng khớp 100% | 12/12 kịch bản mô phỏng, 17/17 lượt chạy QEVD, 3/3 đối chứng API tải video | Đạt |
| Hiệu quả định lượng của các cải tiến thuật toán | Khử méo góc, giảm rung tĩnh rõ rệt, bất biến FPS, khóa đối tượng | Sai số góc ±31,28° → 0,00°; giảm 83,35% rung tĩnh; 0/40 bỏ sót ở 24/30/60 FPS; khóa 421/423 khung | Đạt |
| Hiệu năng thực tế và an toàn hệ thống | Lõi < 1 ms, WebGL ≥ 20 FPS, đạt kiểm thử bảo mật | Lõi 0,118 ms (p50); Chrome WebGL 23,6–26,2 FPS; 6/6 bộ kiểm thử đạt 100% | Đạt |

Tổng hợp từ kết quả xây dựng và thực nghiệm, đồ án có bốn đóng góp chính:
1. Chuẩn hóa chuỗi xử lý hình học và tín hiệu sinh cơ học thích nghi gồm không gian tọa độ đẳng hướng, bộ lọc 1€ Filter hiệu chuẩn cho miền [0, 1], hợp nhất góc hai bên mượt Softmax kèm giới hạn vận tốc góc 450°/s, khóa thân người mục tiêu và tự chuyển đổi phép đo 2D/3D theo góc quay.
2. Xây dựng động cơ đánh giá sinh cơ học tường minh theo chuẩn NSCA, IPF, ACSM với chấm lỗi võng hông bất biến FPS, neo cổ tay theo tỷ lệ bề rộng vai và trạng thái tách biệt cho các lần lặp thiếu dữ liệu quan sát.
3. Thiết kế kiến trúc hai động cơ đồng nhất 100% giữa trình duyệt và máy chủ Python từ cùng một tệp cấu hình, đồng thời tách rời lõi AI khỏi mã giao diện.
4. Xây dựng khung thực nghiệm tái lập cố định mã băm dữ liệu trên 131 đoạn video công khai kèm so sánh bật/tắt từng thành phần và kiểm chứng ngoài miền.

### 5.2. Phân tích lỗi và hạn chế của đề tài
Thực nghiệm trên dữ liệu thực tế cũng cho thấy bốn giới hạn cần tiếp tục khắc phục:
1. Chấm lỗi kỹ thuật ở góc chính diện 0°: tuy tọa độ 3D giúp tăng mạnh F1 phát hiện lần lặp Squat chính diện từ 0,589 lên 0,938, độ chính xác ước lượng chiều sâu từ ảnh đơn vẫn chưa đủ để phân loại đúng các lần lặp sai kỹ thuật ở góc này (F1 lớp sai bằng 0,000 trên 4 đoạn giữ riêng chính diện). Do đó, người dùng vẫn được khuyến nghị đặt máy ở góc chéo 45° hoặc góc ngang 90° khi muốn chấm sâu kỹ thuật.
2. Độ lệch thời điểm kết thúc và khác biệt tiêu chí gán nhãn: máy trạng thái chốt lần lặp sớm hơn trung vị 0,263–0,300 s so với mốc dừng nghỉ của trọng tài CFRep. Trên bộ Kaggle Push-up, nhãn nguồn gán ở cấp cả video và không ghi rõ loại lỗi nên mức trùng khớp với bộ luật sinh cơ học còn thấp.
3. Biến thể chống đẩy quỳ gối: thử nghiệm theo dõi góc gập gối nhỏ hơn 145° kéo dài 0,24 s mới giảm số lần chấp nhận trên đoạn chống đẩy quỳ từ 12 xuống 10, vì ảnh đơn 2D chưa xác nhận chắc chắn đầu gối có chạm sàn hay không.
4. Phụ thuộc cấu hình đồ họa và thiếu dữ liệu chấm đồng thuận hai người: tốc độ 23,6–26,2 FPS đo được trên đồ họa tích hợp Intel UHD Graphics 610 (tốc độ 60 FPS cần GPU mạnh hơn và camera vật lý hỗ trợ 60 FPS). Ngoài ra, công cụ tạo phiếu đánh giá độc lập đã sẵn sàng nhưng chưa tổ chức đủ hai người chấm thực tế để đo chỉ số đồng thuận Cohen's kappa trên tập dữ liệu mới.

### 5.3. Hướng phát triển tiếp theo
Từ kết quả và hạn chế đã phân tích, hệ thống có thể mở rộng theo bốn hướng:
1. Bổ sung thêm các bài tập phổ biến như Lunge, Plank tính thời gian giữ trục, Deadlift và Overhead Press bằng cách kế thừa lớp bài tập cơ sở mà không cần sửa lõi hay giao diện.
2. Phát triển chế độ tập đồng bộ theo nhịp nhạc, tận dụng trực tiếp mốc thời gian chuyển pha của máy trạng thái 5 pha để hướng dẫn tốc độ hạ, giữ đáy và đẩy lên theo tiết tấu âm nhạc, giúp kiểm soát thời gian chịu tải của cơ và tăng hứng thú tập luyện.
3. Thu thập thêm video người tập mới bằng webcam hoặc điện thoại gắn giá đỡ cố định và tổ chức chấm mù độc lập bởi hai người đánh giá qua công cụ có sẵn của hệ thống để tính chỉ số đồng thuận Cohen's kappa cho từng lỗi kỹ thuật.
4. Kết hợp hồ sơ thể trạng người dùng để tự động điều chỉnh ngưỡng góc an toàn phù hợp cho người cao tuổi hoặc người đang phục hồi chức năng khớp gối.

### 5.4. Kết luận
Đồ án đã hoàn thành đầy đủ các mục tiêu đặt ra từ tìm hiểu cơ sở lý thuyết, phân tích thiết kế hệ thống đến lập trình ứng dụng và thực nghiệm định lượng. Hệ thống STREAK.FIT cho thấy tính khả thi của hướng kết hợp nhận diện khung xương gọn nhẹ với động cơ sinh cơ học tường minh để đếm lần lặp, nhắc lỗi kỹ thuật và chặn chuyển động giả theo thời gian thực ngay trên camera phổ thông. Các kết quả tái lập trên tập mô phỏng và 131 đoạn video người thật công khai, cùng phần phân tích thẳng thắn các hạn chế về góc quay và thiết bị, là cơ sở thực tế để tiếp tục hoàn thiện và mở rộng hệ thống trong thời gian tới.

---

## TÀI LIỆU THAM KHẢO

[1] R. F. Escamilla, “Knee biomechanics of the dynamic squat exercise,” *Medicine & Science in Sports & Exercise*, vol. 33, no. 1, pp. 127–141, Jan. 2001.

[2] G. G. Haff and N. T. Triplett, Eds., *Essentials of Strength Training and Conditioning*, 4th ed. Champaign, IL, USA: National Strength and Conditioning Association (NSCA), Human Kinetics, 2016.

[3] G. Liguori and American College of Sports Medicine (ACSM), *ACSM's Guidelines for Exercise Testing and Prescription*, 11th ed. Philadelphia, PA, USA: Wolters Kluwer, 2021.

[4] V. Bazarevsky, I. Grishchenko, K. Raveendran, T. Zhu, F. Zhang, and M. Grundmann, “BlazePose: On-device Real-time Body Pose Tracking,” in *CVPR Workshop on Computer Vision for Augmented and Virtual Reality*, Seattle, WA, USA, 2020, arXiv:2006.10204.

[5] L. C. Leonardo *et al.*, “CFRep: CrossFit Repetition Counting and Form Assessment Dataset,” https://github.com/lc-leonardo/CFRep (truy cập tháng 12/2026).

[6] Qualcomm AI Research, “QEVD-FIT-COACH: Qualcomm Exercise Video Dataset Benchmark for Real-Time Fitness Coaching,” https://www.qualcomm.com/developer/software/qevd-dataset (truy cập tháng 12/2026).

[7] Z. Cao, T. Simon, S.-E. Wei, and Y. Sheikh, “Realtime Multi-Person 2D Pose Estimation using Part Affinity Fields,” in *Proc. IEEE Conference on Computer Vision and Pattern Recognition (CVPR)*, Honolulu, HI, USA, 2017, pp. 7291–7299.

[8] S. Chen and R. R. Yang, “Pose Trainer: Correcting Exercise Posture using Pose Estimation,” Technical Report, Department of Computer Science, Stanford University, arXiv:2006.11718, 2020.

[9] D. Dwibedi, Y. Aytar, J. Tompson, P. Sermanet, and A. Zisserman, “Counting Out Time: Class Agnostic Video Repetition Counting in the Wild,” in *Proc. IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR)*, 2020, pp. 10387–10396.

[10] Google AI Edge, “MediaPipe Pose Landmarker Documentation,” https://developers.google.com/edge/mediapipe/solutions/vision/pose_landmarker (truy cập tháng 12/2026).

[11] G. Casiez, N. Roussel, and D. Vogel, “1€ Filter: A Simple Speed-based Low-pass Filter for Noisy Input in Interactive Systems,” in *Proc. ACM SIGCHI Conference on Human Factors in Computing Systems (CHI)*, Austin, TX, USA, 2012, pp. 2527–2530.

[12] B. E. Ainsworth *et al.*, “2011 Compendium of Physical Activities: A Second Update of Codes and MET Values,” *Medicine & Science in Sports & Exercise*, vol. 43, no. 8, pp. 1575–1581, Aug. 2011.
