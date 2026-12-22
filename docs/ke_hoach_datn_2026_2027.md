# STREAK.FIT · Kế hoạch điều hành đồ án tốt nghiệp 2026–2027

**Sinh viên** Lê Ngọc Minh · **GVHD** TS. Lê Trung Hiếu · **Thời gian** 21/12/2026 – 08/03/2027

Đây là kế hoạch làm việc từ 21/12. Thiết kế A + B, phân bổ bài và lịch quay là **đề xuất chờ GVHD xác nhận**. Các số liệu v2.2 là mốc đối chiếu từ hồ sơ đã lưu. Xem [bản review tuần tới](review_nghien_cuu_2026.md) và [sổ tay quay, gán nhãn](quy_trinh_thu_thap_du_lieu.md). Giữ nguyên các tài liệu lịch sử để truy xuất quyết định.

## 1. Ý kiến GVHD và việc phải mang đến buổi review

[Ghi chú ngày 16/12/2026](../TÌm%20hiểu%20xem%20hiện%20tại%20người%20ta%20đang.txt) ghi nhanh các yêu cầu sau. Hai bổ sung trong bàn giao ngày 21/12 được tách riêng ở cuối bảng.

| Nội dung | Cách Minh thực hiện | Bằng chứng đưa thầy xem |
|---|---|---|
| Tìm hiểu cách người ta đang sử dụng, phân tích các bài báo quốc tế, tham khảo Hugging Face | Đọc theo ba nhiệm vụ ước lượng tư thế, đếm và đánh giá chất lượng | 8 nguồn cốt lõi, 3 thẻ dữ liệu, 5 nguồn ưu tiên đọc sâu |
| Mỗi dự án lấy dữ liệu thế nào, phân tích bằng mô hình nào, cho ra gì | Ghi cả đơn vị nhãn, số người, cách chia tập, thước đo, hạn chế | Ma trận ở mục 4 bản review, đánh dấu thông tin còn thiếu |
| Phát triển “audition đa khớp xương”, có cả khớp tay | Giữ nguyên cụm ghi nhanh để hỏi lại. Trước mắt khảo sát phối hợp vai, khuỷu, cổ tay | Sơ đồ mốc, ví dụ Push-up và phép thử 33/75 |
| Tự xây lộ trình 30 ngày, làm rõ mục đích, ích lợi, kết quả và nơi triển khai | Thiết kế buổi ngắn, theo dõi tiến độ và xem lại rep trên máy cá nhân | Lịch bốn tuần và quyết định triển khai cục bộ |
| Tự thu dữ liệu của bản thân hoặc người khác suốt 30 ngày, gán đúng/sai để học, tránh học vẹt | Chia A theo thứ tự buổi, giữ riêng B theo người. Ghi mã lỗi và trạng thái thiếu bằng chứng | Giao thức quay, nhãn độc lập, quy tắc khóa tập. Ba mươi ngày của một người vẫn có thể gây quá khớp |
| Đọc báo trước rồi review tuần sau | Tuần 21–27/12 chỉ nghiên cứu, chuẩn bị tài liệu, không sửa Python/JS | Danh sách câu hỏi, trang/bảng đã đối chiếu, các ô chưa kiểm chứng |
| Bổ sung về thiết bị | Dùng camera điện thoại sẵn có, mượn máy thứ hai khi quay B. Không cần mua camera đấu nối | Sơ đồ hai góc và cách vỗ tay đồng bộ |
| Bổ sung về số khớp, mã nguồn mở và đóng góp | Phân biệt điểm ảnh ước lượng, khớp giải phẫu, bộ mốc và mô hình | Bảng mục 4 và lời đáp mục 9 |

## 2. Bài toán và quyết định triển khai

**Dùng để làm gì?** Người tự tập Squat hoặc Push-up ở nhà đặt điện thoại cố định, chọn bài, quay một hiệp rồi mở tệp trên máy cá nhân. Khi dùng webcam có thể xem phản hồi trực tiếp. Một **rep** là một chu kỳ động tác. Người tập cần biết rep nào được đếm, lúc nào có dấu hiệu sai và khi nào cần đổi góc quay.

**Có ích gì?** Người tập có thể tua tới lần hạ chưa đủ sâu, so sánh các buổi cùng bài và nhận ra đoạn bị che khuất. Nếu không thấy khuỷu, hệ thống giải thích cần đưa tay vào khung hình. Một cảnh báo hình học không đủ để kết luận chấn thương hay hiệu quả điều trị.

**Nhận được gì?** Mục tiêu sản phẩm là lịch 30 ngày, số rep theo buổi, thẻ thời gian Đạt/Lỗi/Không thể đánh giá, mã lỗi quan sát được, gợi ý xem lại và lịch sử cá nhân. Hiển thị cả số rep được chấm trên tổng đã đếm để tránh hiểu sai tỷ lệ đạt.

**Chọn Local FastAPI + Python, hướng tới ứng dụng web hoạt động ngoại tuyến (Offline-capable Web App).** Trình duyệt trên máy cá nhân → FastAPI trên cùng máy → ước lượng tư thế → lọc → máy trạng thái hữu hạn (FSM) → phân tích rep → giao diện và nhật ký cục bộ. Dùng điện thoại để quay tệp, chưa giả định truyền trực tiếp từ điện thoại. Giữ một lõi Python cho webcam và video. Không viết lại hệ thống trên Cloud hoặc WASM trong kỳ này.

Triển khai online thuận tiện cho cập nhật tập trung nhưng phải giải quyết truyền video trong nhà, chi phí máy chủ và độ trễ mạng. Cục bộ giảm nhu cầu chuyển video ra ngoài, đổi lại phụ thuộc tốc độ máy và bước cài đặt. Đóng gói trọng số, thư viện, phông và tài nguyên giao diện cần thiết. Chỉ mở máy chủ trên loopback, kiểm soát thư mục video và thời hạn lưu. Nghiệm thu bằng khởi động lại khi ngắt mạng, quay hoặc mở tệp, xem thẻ, lưu và mở lại buổi. Chưa tuyên bố v2.2 đã đạt yêu cầu này.

## 3. Mốc xuất phát kiểm chứng được của streakfit-v2.2

Đối chiếu [bảng 4.1](../streakfit-v2.2/docs/acceptance/chapter4_csv/table_4_1.csv), [bàn giao](ban_giao.md) và [bảng 4.4](../streakfit-v2.2/docs/acceptance/chapter4_csv/table_4_4.csv). Các phép đo dưới đây thuộc những lượt chạy đã lưu, chưa chạy lại trong tuần nghiên cứu.

| Dấu vết | Kết quả và cách hiểu | Quyết định |
|---|---|---|
| CFRep Squat, 15 video, 184 rep, ghép một–một ±0,5 giây | 153 đúng, 3 dư, 31 sót. F1 sự kiện **90,00%**, MAE 1,8667 rep/video | Đánh giá riêng đếm và chấm kỹ thuật |
| Trong 153 rep ghép đúng | 40 từ chối, 113 được chấm. Độ phủ **113/153 = 73,86%** | Kiểm tra góc, chất lượng mốc, ngưỡng từ chối |
| Trong 113 rep chấm được | Đồng thuận với nhãn nhị phân CFRep **44/113 ≈ 38,94%**. Có 69 bất đồng | Đối chiếu tiêu chí thi đấu và lỗi ứng dụng trước khi chỉnh luật. [CSV lịch sử](doi_chieu_squat_cfrep.csv) thuộc mốc 42/111 |
| QEVD Push-up, đoạn 83–100,3 giây | 0 phát hiện đúng, **sót 8/8 rep**. [Thử nghiệm neo cổ tay](../streakfit-v2.2/docs/XAC_THUC_CORE.md) từng giữ 8 rep | Kiểm tra tệp, khoảng cắt, xoay ảnh, cache, tốc độ lấy mẫu, khớp và chuyển pha từng lượt. Chưa quy lỗi cho một thành phần |
| [webcam360slow.json](../streakfit-v2.2/docs/webcam360slow.json), Chrome camera giả 640 × 360, phát nửa tốc độ | **5,3 FPS**, trung vị tổng 143 ms, P95 246,6 ms. Trung vị `inference_ms` **113,71 ms**, `math_ms` **1,03 ms**, bỏ 142 khung | Đo lại webcam thật. Ưu tiên kiểm tra suy luận và hàng đợi, chưa có cơ sở tối ưu hình học trước |

[server/app.py](../streakfit-v2.2/server/app.py#L144) đăng ký ba POST `/api/end-workout`, `/api/plans/select`, `/api/plans/select-day` và GET `/api/user/workout-history` qua hàm trả **HTTP 410**. Phải kiểm thử chọn lịch → chọn ngày → kết thúc → mở lại lịch sử sau khi khôi phục chức năng tối thiểu. Trong thời gian chờ dùng nhật ký nghiên cứu cục bộ, không phụ thuộc giao diện.

Mã có thể kế thừa gồm [train_core_form.py](../streakfit-v2.2/train_core_form.py) với bộ phân loại logistic, [train_squat_reps.py](../streakfit-v2.2/train_squat_reps.py) với đặc trưng từng rep, [pushup.py](../streakfit-v2.2/exercises/pushup.py#L139) với neo và trôi cổ tay (`wrist_anchor`, `wrist_drift`). [annotation_api.py](../streakfit-v2.2/server/annotation_api.py#L195) kiểm tra `sync_sec` và [run_chapter4_experiments.py](../streakfit-v2.2/run_chapter4_experiments.py#L264) trừ mốc khi ghép cặp. Cần thống nhất dung sai sự kiện ±0,5 giây vì script huấn luyện Squat riêng đang đặt 0,45 giây.

## 4. Hiểu đúng số mốc và phần Minh thực hiện

Hãy tưởng tượng mỗi khung hình là một bức ảnh có các chấm đánh dấu. Nối vai với khuỷu, rồi nối khuỷu với cổ tay, ta đo được độ gập ở khuỷu. Thêm các chấm trên ngón tay có thể giúp xem bàn tay đặt ra sao. Nếu tay nằm ngoài ảnh, tăng số chấm vẫn không làm tay hiện lại. Mũi, đầu ngón và gót là những ví dụ vì sao **một điểm mốc không tương đương một khớp xương**.

| Cấu hình | Cách đếm | Ý nghĩa và quyết định |
|---|---|---|
| [BlazePose](https://arxiv.org/abs/2006.10204) qua [MediaPipe mã nguồn mở](https://github.com/google-ai-edge/mediapipe) | 33 mốc tư thế gồm cả vài điểm đầu, bàn tay, bàn chân | Có hai vai 11–12, khuỷu 13–14, cổ tay 15–16. Đủ để bắt đầu phân tích chuỗi chi trên |
| [MediaPipe Holistic](https://ai.google.dev/edge/mediapipe/solutions/vision/holistic_landmarker) | Giữ 33 mốc pose + 21 mỗi [bàn tay](https://developers.google.com/mediapipe/solutions/vision/hand_landmarker) = **75** vị trí đầu ra. Bỏ riêng lưới mặt | Vẫn có điểm đầu trong pose và vùng cổ tay trùng giữa hai bộ. Đây là cách chọn đầu ra, chưa chắc tiết kiệm suy luận mặt |
| [RTMW](https://arxiv.org/abs/2407.08634) theo [COCO-WholeBody](https://github.com/jin-s13/COCO-WholeBody) | 17 cơ thể + 6 chân + 68 mặt + 42 tay = **133** | RTMW là họ mô hình, COCO-WholeBody quy định sơ đồ nhãn. Để ở mức khảo sát |
| Khoảng 80–88 thầy từng nhắc | Chưa có tên hoặc sơ đồ xác nhận | Xin tên, bài báo hoặc ảnh minh họa. Không làm tròn 75 thành 80, không mặc định là RTMW |

**Kế thừa** gồm mô hình tư thế, mã MediaPipe, thuật toán lọc, Logistic Regression, LightGBM, dữ liệu công khai và mã v2.2 đã tồn tại. **Đóng góp nghiên cứu dự kiến của Minh** gồm giao thức A/B và bộ nhãn có kiểm tra chéo, đặc trưng đa khớp theo pha, cơ chế từ chối có giải thích, so sánh có đối chứng trên người mới và đánh đổi độ phủ với sai số. Phần tích hợp là ứng dụng cục bộ và lịch 30 ngày. Chỉ ghi nhận đóng góp đã có dữ liệu, mã hoặc kết quả tái lập khi nộp.

## 5. Phương pháp Hybrid ML và thử nghiệm chi trên

Câu hỏi chính là liệu học từ đặc trưng hình học có giúp phát hiện lỗi ở người mới khi giữ nguyên bộ đếm. Ba nhánh dùng chung video, phiên bản pose, lọc, FSM, kiểm tra khả năng quan sát, ranh giới rep do hệ thống phát hiện và tập kiểm thử. Nhãn thủ công chỉ dùng cho học và đối chiếu. Khóa dự đoán trước khi so kết quả.

| Nhánh | Quyết định ở rep đủ bằng chứng | Điều phải giữ cố định |
|---|---|---|
| 1. Rule-based | Luật hình học hiện tại, ghi phiên bản và ngưỡng | Mốc so sánh cho từng lỗi |
| 2. Logistic Regression | Một bộ phân loại nhị phân có điều chuẩn cho mỗi lỗi đủ mẫu | Chuẩn hóa từ train, chọn ngưỡng trên validation |
| 3. LightGBM | Cây tăng cường học tương tác giữa biên độ, thời gian và trạng thái thân | Cùng đặc trưng với nhánh 2, giới hạn độ phức tạp, chọn trên validation |

Ưu tiên 2–3 lỗi như Squat thiếu sâu, Push-up thiếu sâu, võng hông nếu có cả dương và âm qua nhiều buổi train và có thể kiểm tra trên validation. Lập bảng số mẫu theo ngày trước khi chọn. Không đủ thì giữ luật ở cả ba nhánh, ghi rõ lỗi nào có học. Không ép người tập tạo lỗi. Tạm hoãn BiLSTM/ST-GCN. Báo F1 từng lỗi, macro-F1 trên cùng danh sách lỗi, độ phủ, số người, số mẫu và chi phí. Chọn phương án triển khai trên validation, chấp nhận giữ luật nếu ML không có lợi.

**Đa khớp.** Với Push-up và Pike Push-up, theo dõi góc vai–khuỷu–cổ tay, độ trôi cổ tay chuẩn hóa, vị trí vai so với tay và góc thân theo pha hạ, đáy, đẩy. Tách tư thế chữ V của Pike khỏi lỗi nhổng hông Push-up. Thiếu mốc thiết yếu kéo dài thì từ chối chấm kèm lý do.

**Thử nhỏ.** Dùng khoảng 10 clip phát triển ngoài tập kín (dự kiến 5 Push-up, 5 Pike Push-up), chạy cùng máy, cùng khung hình cho 33 và 75. Ghi tỷ lệ thấy tay cần thiết, độ ổn định điểm neo, số rep chấm được, bất đồng với người chấm, FPS và P95. Đối chiếu riêng trường hợp tay khuất. Nếu chi phí cao hoặc không tăng thông tin hữu ích thì giữ 33. Đây là khảo sát hai cấu hình, chưa cô lập tác dụng số điểm nếu bộ ước lượng cũng thay đổi.

## 6. Lộ trình 30 ngày và hai tập bổ trợ

Dự kiến 04/01/2027 – 02/02/2027. Trong 30 ngày, người đi làm tập linh hoạt 2–3 buổi/tuần, tổng 10–12 buổi, xen ngày nghỉ phục hồi ít nhất 48 giờ giữa hai buổi. Mỗi buổi 10–15 phút, quay một clip Squat và một clip Push-up, 5–8 rep/bài. S01 dùng 1 điện thoại cho cả hai bài, góc 90° ở buổi lẻ và 45° ở buổi chẵn. Ghi số rep, mức hoàn thành và lý do từ chối đánh giá.

| Chặng | Mục tiêu | Phân bổ dữ liệu |
|---|---|---|
| Tuần 1–2 · Buổi 1–6 | Làm quen vị trí máy và ổn định nhịp | Train · 12 clip/người |
| Tuần 3 · Buổi 7–8 | Kiểm soát pha hạ và đẩy | Validation · 4 clip/người để chọn cấu hình |
| Tuần 4 · Buổi 9–12 | Duy trì kỹ thuật, lặp điều kiện ban đầu | Temporal Test khóa kín · 4–8 clip/người |

Tuần 4 gồm cả hai ngày cuối của chu kỳ. Nếu tập đủ 12 buổi, bố trí buổi 12 vào ngày 29 hoặc 30, vẫn cách buổi trước ít nhất 48 giờ. Nếu dừng ở buổi 10 hoặc 11, chỉ tính các buổi đã quay.

Dataset A dự kiến 20–24 clip cho S01 hoặc 40–48 clip nếu có thêm một người đồng hành cùng lịch 30 ngày. Cộng 32 clip khóa kín của Dataset B, tổng tự quay tương ứng là 52–56 clip hoặc 72–80 clip.

**B** gồm S02–S07 độc lập, 6 người × 2 bài × 2 góc đồng bộ 90°/45° = 24 clip của 12 hiệp, cộng 8 clip ngoại lệ. Báo riêng từng người, ghép hai góc theo cùng lần tập. B không tham gia học, chọn đặc trưng, chỉnh luật hoặc thử Holistic.

### Thay đổi cần GVHD phê duyệt

Đối chiếu [đề cương làm việc](de_cuong_plan.md#L89) và [kế hoạch trước](ke_hoach_hoan_thien.md#L84).

| Tiêu chí | Thiết kế 88 video | Phương án A + B |
|---|---|---|
| Độ rộng | 8 người ở hai bài chính, 6 người ở ba bài mở rộng | 1–2 người theo thời gian và 6 người mới, tập trung hai bài chính |
| Video bài tập | 32 nòng cốt + 36 mở rộng, đều theo cặp | 20–24 hoặc 40–48 đơn góc + 24 hai góc. Sit-up, Pike Push-up, Good Morning chỉ mở rộng |
| Ngoại lệ | 20 | 8, giảm khả năng kết luận theo kịch bản |
| Chia tập tự quay | 20 hiệu chuẩn, 48 kiểm thử bài tập, 20 ngoại lệ | A dự kiến 12/4/4–8 clip mỗi người, B 32 kiểm thử kín |
| Tổng | 88 tự quay, 30 công khai theo kế hoạch cũ | **52–56 hoặc 72–80 clip chính** tự quay. Tách 10 clip thăm dò và nguồn công khai, không cộng trùng |
| Ý nghĩa | So góc cho 5 bài, thiết kế cũ đặt tối thiểu 80 video tự thu đa góc | Thêm kiểm tra theo thời gian, giảm số cặp. Không tự nhận đáp ứng điều kiện đa góc cũ |

Nếu thầy giữ yêu cầu cũ, lập lại phân bổ người, bài, số cặp và ngày quay trước D01. Không đổi nhãn các video một máy thành cặp đồng bộ. Không tính 30 tệp công khai là 30 mẫu kiểm thử độc lập khi chưa rà soát nhãn và lịch sử sử dụng.

## 7. Tiến độ và điều kiện kết thúc từng tuần

| Tuần | Công việc | Kết quả phải kiểm tra |
|---|---|---|
| 21–27/12/2026 | Đọc sâu 1, 5, 6, 7, 8, rà 3 thẻ Hugging Face, đối chiếu mã và số liệu | Ba tài liệu, danh sách điểm chưa rõ. Không sửa Python/JS |
| 28/12–03/01/2027 | Review với thầy, ghi quyết định, thử điện thoại, chốt nhãn và cập nhật công cụ sau tuần nghiên cứu | Hai tệp thử đồng bộ, một tệp A đi hết quy trình, kiểm tra chia tập và quyền truy cập |
| 04–10/01 | A buổi 1–3, rà QEVD, đối chiếu cấu hình và thời gian. Soạn Chương 1 | Nhật ký tuần, bảng nguyên nhân đã loại trừ, danh sách rep cần phân xử |
| 11–17/01 | A buổi 4–6, chốt Train, thử 33/75 trên clip phát triển, hoàn thiện đặc trưng và lịch tối thiểu | Bảng chi phí, quyết định bộ mốc, kiểm thử lưu và mở lại ngày tập |
| 18–24/01 | A buổi 7–8, so ba nhánh và chọn ngưỡng trên Validation | Khóa phiên bản mô hình, danh sách lỗi, quy tắc đánh giá và tệp cấu hình trước khi xem test |
| 25–31/01 | A từ buổi 9, khóa kín, thu các cặp B sau đồng ý, gán nhãn độc lập | Kho kín, đối chiếu đầu/cuối từng cặp, không xem điểm mô hình để chỉnh |
| 01–07/02 | A kết thúc trước hoặc trong ngày 02/02 (buổi 12 nếu có), hoàn tất B và ngoại lệ, dành thời gian dự phòng lịch Tết | Kiểm kê thực thu, kiểm tra chéo ≥20%, phân xử, khóa nhãn và mã băm |
| 08–14/02 | Chạy cấu hình khóa trên A và B, lập bảng từng người, so góc và ngoại lệ | Bảng đếm, đa nhãn, độ phủ, kiểm tra mẫu số. Ghi N/A khi thiếu |
| 15–21/02 | Đo webcam thật 360p/720p, thử ngắt mạng, đối chứng bộ lọc/FSM nếu đủ dữ liệu | FPS, trung vị, P95, khung bỏ, kết quả kiểm thử ứng dụng. Hoàn thiện Chương 2–3 |
| 22–28/02 | Viết Chương 4–5, phân tích sai số và giới hạn, gửi bản cho GVHD theo lịch đã thống nhất | Truy được từng bảng tới tập, cấu hình, nhãn và lần chạy |
| 01–07/03 | Rà phản hồi, đóng gói, chạy máy sạch, diễn tập demo trực tiếp và video dự phòng | Bản nộp, slide, hướng dẫn tái lập, không kèm dữ liệu riêng chưa cấp phép |
| 08/03/2027 | Kiểm tra lần cuối và nộp theo quy định | Đúng phiên bản, mở được tệp, lưu xác nhận nộp |

## 8. Phạm vi và phương án dự phòng

| Mức | Cam kết hoặc điều kiện kích hoạt |
|---|---|
| Bắt buộc theo phương án xin duyệt | Hai bài chính, lịch 30 ngày tối thiểu, lõi cục bộ, A/B có nhãn độc lập, kiểm tra đa khớp, thử 33/75, đối chứng ba nhánh ở lỗi đủ mẫu, báo cáo đếm, chấm, từ chối, góc và tốc độ |
| Mở rộng | Đánh giá sâu ba bài phụ, kiểm tra đóng góp từng đặc trưng, tăng số người hoặc ngoại lệ khi còn thời gian. RTMW chỉ tổng quan |
| Thiếu nhãn hoặc người | Công bố quy mô thực, thu hẹp tuyên bố, xin thầy xác nhận phần thiếu. Không chuyển B sang học. Nếu không có lỗi đủ mẫu, trình bày giới hạn và kết quả luật |
| Máy chậm hoặc giao diện chưa kịp | Giảm độ phân giải có đo lại, ưu tiên phân tích tệp và lịch cục bộ tối giản. Phân biệt demo phát lại với webcam thật |
| Phát hiện lỗi sau mở test | Giữ kết quả gốc, ghi sự cố và phiên bản sửa. Đánh dấu phân tích sau sửa là thăm dò nếu dùng lại test |

## 9. Bốn nội dung xin chốt tuần sau

1. Thầy có đồng ý đổi 88 video sang A 20–24 hoặc 40–48 và B 24 + 8, giảm số cặp và chuyển ba bài phụ sang mở rộng không?
2. “Audition đa khớp xương” trong ghi chú cần hiểu là phân tích phối hợp nhiều khớp, đánh giá theo chuỗi động tác hay một nhiệm vụ khác? Đầu ra thầy muốn xem là gì?
3. Thầy có thể cho em tên mô hình, bài báo hoặc sơ đồ khoảng 80–88 mốc để em đối chiếu đúng không?
4. Mức ML kỳ vọng là so luật với Logistic Regression và LightGBM cho 2–3 lỗi đủ nhãn, hay thầy yêu cầu thêm mô hình học chuỗi? Tiêu chí nào quyết định mức đạt?

**Lời đáp gợi ý khi thầy hỏi vì sao dùng mã nguồn mở**

> Thưa thầy, em dùng MediaPipe để lấy tọa độ. Chẳng hạn ba chấm vai, khuỷu và cổ tay đã cho em góc gập tay ở từng thời điểm. Em phải xác định khi nào một lần chống đẩy kết thúc, khi nào có đủ bằng chứng chấm và lỗi nào người tập có thể xem lại. F1 đếm Squat là 90% nhưng chỉ 44 trong 113 lần chấm trùng nhãn CFRep. Em muốn kiểm tra nguyên nhân và so luật với hai mô hình học trên cùng những lần tập của người mới.

**Lời đáp gợi ý về số khớp và thiết bị**

> Thưa thầy, em sẽ quay bằng điện thoại sẵn có. Với Holistic, em giữ 33 điểm tư thế và thêm 21 điểm mỗi bàn tay, tổng là 75 đầu ra khi bỏ lưới mặt. Bộ 133 có tới 68 điểm mặt nên chỉ nhìn tổng số sẽ khó biết bộ nào hữu ích hơn cho chống đẩy. Em xin thầy tên bộ khoảng 80–88 điểm để kiểm tra đúng. Trước mắt em sẽ đo xem thêm bàn tay có giúp chấm được nhiều lần hơn mà vẫn theo kịp camera hay không.
