# STREAK.FIT · Tổng quan nghiên cứu và đề xuất thực nghiệm

**Lê Ngọc Minh** · Đồ án tốt nghiệp · GVHD **TS. Lê Trung Hiếu**  
Bản chuẩn bị ngày 21/12/2026 cho buổi review tuần 28/12/2026 · Hạn hoàn thành 08/03/2027

**Tóm tắt.** STREAK.FIT hướng tới người tự tập ở nhà cần biết số lần thực hiện, lỗi quan sát được và thời điểm cần xem lại. Trên tập chẩn đoán Squat, F1 phát hiện sự kiện đạt 90,00% nhưng chỉ 44/113 lần được chấm có kết luận trùng với nhãn CFRep. Hai phép đo trả lời hai câu hỏi khác nhau. Đồ án đề xuất giữ nguyên bộ đếm, so sánh luật với hai bộ phân loại lỗi và kiểm tra khả năng từ chối khi thiếu bằng chứng. Dữ liệu theo thời gian của một hoặc hai người và dữ liệu hai góc của sáu người mới phục vụ hai phép kiểm tra riêng. Kết quả hiện có ở mục 5. Các thực nghiệm ở mục 6–7 đang được đề xuất.

**Từ khóa** · Ước lượng tư thế, đếm lần lặp, đánh giá kỹ thuật, học có giám sát, video đơn mắt.

## 1. Bài toán thực tế và nhu cầu người tự tập

### 1.1. Từ một hiệp tập tới một quyết định

Một người quay hiệp chống đẩy bằng điện thoại. Khi xem lại, họ muốn biết đã hoàn thành bao nhiêu lần, lần nào hạ chưa đủ sâu và có cần đổi vị trí máy hay không. Một con số tổng không chỉ ra lần cần sửa. Một nhãn chung cho cả video còn có thể che mất lỗi chỉ xuất hiện cuối hiệp. Đây là tình huống thiết kế, chưa phải kết quả khảo sát người dùng.

Đơn vị phản hồi được chọn là **một lần lặp (rep)**. Mỗi rep có mốc bắt đầu, điểm đổi chiều và kết thúc. Khi quan sát đủ rõ, hệ thống trả Đạt hoặc Lỗi kèm danh sách dấu hiệu. Nếu khuỷu bị khuất ở đáy, hệ thống có thể vẫn xác định được chu kỳ nhưng cần trả Không thể đánh giá cho phần kỹ thuật. Người tập có thể tua tới mốc này và chỉnh lại góc máy.

### 1.2. Triển khai online và offline/local

| Tiêu chí | Dịch vụ online xử lý từ xa | Ứng dụng web cục bộ |
|---|---|---|
| Dữ liệu | Cần truyền ảnh hoặc đặc trưng tới dịch vụ | Có thể giữ video trên máy cá nhân |
| Độ trễ | Gồm truyền mạng, hàng đợi và suy luận | Phụ thuộc giải mã, CPU/GPU, trình duyệt và suy luận cục bộ |
| Vận hành | Cập nhật tập trung, cần máy chủ | Cần cài môi trường, trọng số, tài nguyên tĩnh và kiểm tra từng máy |
| Khi mất mạng | Phụ thuộc chức năng còn trên thiết bị | Có thể hoạt động nếu mọi phụ thuộc cần thiết đã có tại chỗ |

Chọn FastAPI + Python trên máy cá nhân. Điện thoại ghi tệp, trình duyệt mở tệp qua dịch vụ cục bộ. Webcam là luồng trực tiếp cần đo riêng. Tiêu chí sản phẩm gồm xem lại rep, lưu lịch 30 ngày và mở lịch sử sau khi ngắt mạng. Phản hồi chỉ mô tả dấu hiệu nhìn thấy trong video.

<div style="page-break-after: always"></div>

## 2. Tám công trình và nguồn nghiên cứu cốt lõi

Khảo sát có định hướng theo ba tầng nhiệm vụ, từ tọa độ tới đếm và từ đếm tới đánh giá lỗi. Danh mục gồm công trình khoa học và một kho dữ liệu có tài liệu gốc. Dấu **★** chỉ năm nguồn Minh cần đọc sâu trong tuần này, gồm **1, 5, 6, 7, 8**. Phần dưới tóm lược nội dung đã đối chiếu, không xác nhận đã tái lập kết quả của tác giả.

### 2.1. Ước lượng tư thế và đếm chuyển động

**[1] ★ Bazarevsky và cộng sự (2020).** [BlazePose: On-device Real-time Body Pose Tracking](https://arxiv.org/abs/2006.10204), arXiv:2006.10204. Mô hình hướng đến theo dõi một người trên thiết bị, kết hợp bản đồ nhiệt và hồi quy tọa độ trong quá trình học. Ở bước suy luận, 33 điểm đầu ra tạo chuỗi vị trí để tính góc và quỹ đạo. [Bài gốc, mục 2.4 và phần đánh giá](https://arxiv.org/pdf/2006.10204) mô tả ảnh huấn luyện, mô phỏng che khuất và đánh giá định vị trên hai bộ AR và Yoga.

Đối với Push-up, chất lượng góc khuỷu phụ thuộc đồng thời vào ba điểm. Độ chính xác định vị trung bình có thể che sai số ở cổ tay tại pha thấp nhất. Khi đọc sâu, cần ghi cách chuẩn hóa khoảng cách trong PCK, các mốc thực sự được chấm và điều kiện đo FPS. Không lấy tốc độ thiết bị trong bài làm tốc độ của ứng dụng.

**[2] Jiang, Xie và Li (2024).** [RTMW: Real-Time Multi-Person 2D and 3D Whole-body Pose Estimation](https://arxiv.org/abs/2407.08634), arXiv:2407.08634. Nhóm nghiên cứu hợp nhất dữ liệu điểm mốc từ nhiều nguồn, căn chỉnh nhãn, bổ sung tháp đặc trưng và mã hóa phân cấp cho RTMPose, rồi dùng chưng cất hai giai đoạn. Mục tiêu là xử lý những bộ phận có tỷ lệ ảnh rất khác nhau. Cần phân biệt họ mô hình này với quy ước 133 điểm của COCO-WholeBody. Đối với đồ án, lợi ích cần kiểm chứng nằm ở quan sát bàn tay khi chống đỡ.

**[3] Dwibedi và cộng sự (CVPR 2020).** [Counting Out Time: Class Agnostic Video Repetition Counting in the Wild](https://openaccess.thecvf.com/content_CVPR_2020/papers/Dwibedi_Counting_Out_Time_Class_Agnostic_Video_Repetition_Counting_in_the_CVPR_2020_paper.pdf). [RepNet](https://research.google/blog/repnet-counting-repetitions-in-videos/) tổng hợp chuỗi lặp từ đoạn video, học quan hệ tự tương đồng giữa các thời điểm, dự đoán tính tuần hoàn và độ dài chu kỳ. Tác giả giới thiệu Countix. Một chu kỳ có thể được đếm dù kỹ thuật kém. Vì vậy cần giữ đầu ra đếm độc lập với phán quyết kỹ thuật.

**[4] Hu và cộng sự (CVPR 2022).** [TransRAC: Encoding Multi-Scale Temporal Correlation With Transformers for Repetitive Action Counting](https://openaccess.thecvf.com/content/CVPR2022/papers/Hu_TransRAC_Encoding_Multi-Scale_Temporal_Correlation_With_Transformers_for_Repetitive_Action_CVPR_2022_paper.pdf). RepCount có biên từng chu kỳ. TransRAC dùng tương quan thời gian ở nhiều thang và Transformer để ước lượng mật độ lặp. Với hiệp có đoạn nghỉ, nhãn biên giúp tìm nơi hệ thống đếm dư hoặc bỏ sót. Đồ án kế thừa cách ghi biên và phân tích gián đoạn dù vẫn dùng FSM.

<div style="page-break-after: always"></div>

### 2.2. Phản hồi kỹ thuật, nhãn tham chiếu và học trên dữ liệu bảng

**[5] ★ Chen và Yang (2020).** [Pose Trainer: Correcting Exercise Posture using Pose Estimation](https://arxiv.org/abs/2006.11718), arXiv:2006.11718. Tác giả tự quay hơn 100 video đúng/sai ở bốn bài, dùng OpenPose, đặc trưng hình học và một hướng học dựa trên chuỗi. [Phần phương pháp và kết quả](https://arxiv.org/pdf/2006.11718) mô tả việc đánh giá luật trên các video thu được, còn bộ phân loại học dùng phân chia huấn luyện và kiểm thử theo bài.

Điểm đáng học là liên kết đặc trưng với lời khuyên cụ thể. Điểm cần kiểm soát là khác biệt tập đánh giá. Nếu hai bộ phân loại nhìn thấy những rep khác nhau, chênh lệch điểm có thể đến từ độ khó của mẫu. STREAK.FIT sẽ lưu cùng danh sách rep đầu vào và so sánh trên đúng danh sách đó.

**[6] ★ Parmar, Gharat và Rhodin (ECCV 2022).** [Domain Knowledge-Informed Self-Supervised Representations for Workout Form Assessment](https://arxiv.org/abs/2202.14019), arXiv:2202.14019. Công trình giới thiệu **Fitness-AQA**, gồm BackSquat, BarbellRow và OverheadPress. Tác giả khai thác tính lặp để học biểu diễn từ dữ liệu chưa gán nhãn, sau đó tinh chỉnh cho nhận diện lỗi. [Mô tả bộ dữ liệu trong bài](https://arxiv.org/pdf/2202.14019) nêu hai huấn luyện viên gán nhãn và mẫu được xử lý thành từng lần thực hiện.

Đặc trưng có ích cho đồ án là nhãn lỗi cụ thể trong bối cảnh góc quay, trang phục và che khuất thay đổi. BackSquat có tải và Squat tay không có tiêu chí khác nhau. Minh cần ghi riêng phần thí nghiệm Fitness-AQA và phần Waseda Squat trước khi trích kết quả.

**[7] ★ Kho dữ liệu [lc-leonardo/CFRep](https://github.com/lc-leonardo/CFRep).** README mô tả 64 video của 8 người ở ba góc, gồm Squat, Deadlift và Double-unders. Người chấm có chứng nhận ghi từng rep hợp lệ hoặc không hợp lệ theo chuẩn thi đấu. Với Air Squat, độ sâu và duỗi hết ở đỉnh ảnh hưởng phán quyết. Nhãn nhị phân không chỉ đích danh lỗi. Do đó không thể suy ra mọi rep không hợp lệ đều là lỗi thiếu sâu. Tập con v2.2 ở mục 5 chỉ gồm 15 video Squat.

**[8] ★ Ke và cộng sự (NeurIPS 2017).** [LightGBM: A Highly Efficient Gradient Boosting Decision Tree](https://proceedings.neurips.cc/paper/2017/hash/6449f44a102fde848669bdd9eb6b76fa-Abstract.html). Bài báo đề xuất lấy mẫu dựa trên độ lớn gradient (GOSS) và gom đặc trưng loại trừ nhau (EFB) để tăng hiệu quả học cây. Với mỗi rep là một hàng, cây có thể biểu diễn quan hệ giữa độ gập khuỷu, độ nghiêng thân và thời gian ở đáy. Cần giới hạn độ phức tạp để tránh ghi nhớ các buổi của Minh. Hiệu quả tính toán trên bảng lớn trong bài chưa chứng minh lợi thế trên tập A nhỏ.

**Phiếu đọc sâu.** Với từng nguồn có dấu ★, ghi phiên bản, trang hoặc mục, cách lấy mẫu, đơn vị nhãn, cách giữ người ngoài tập học, công thức độ đo và một giới hạn chuyển giao. Với [7] ghi phiên bản kho và tệp nhãn thay cho số trang.

<div style="page-break-after: always"></div>

## 3. Ba nguồn Hugging Face và điều kiện sử dụng

Mục đích khảo sát là nhận diện loại bằng chứng từng nguồn có thể cung cấp. Một thẻ dữ liệu mô tả tập gốc, còn danh sách tệp trong dự án xác định phạm vi thực sự đã chạy. Không chuyển quy mô công bố thành quy mô thực nghiệm của Minh.

### 3.1. QEVD-FIT-COACH-Benchmark

[Voxel51/qualcomm-exercise-video-dataset-benchmark](https://huggingface.co/datasets/Voxel51/qualcomm-exercise-video-dataset-benchmark) mô tả 74 phiên video, mỗi phiên có một người thực hiện nhiều bài. Sự kiện trong thời gian gồm chuyển bài, đếm, khích lệ và nhận xét động tác. Tên split hiển thị trên Hub không quyết định vai trò train/test trong đồ án.

Một câu chuyển sang Push-up giúp tìm đoạn ứng viên. Thời điểm người hướng dẫn nói có thể khác lúc khuỷu duỗi xong. Cần xem lại hình, ghi biên từng rep và kiểm tra độc lập. [Báo cáo v2.2](../streakfit-v2.2/docs/BAO_CAO_THUC_NGHIEM_V22.md) cũng phân biệt phản hồi dùng tìm đoạn với mốc gán từ ảnh. Đoạn đã dùng tìm lỗi chỉ còn vai trò chẩn đoán. Đối chiếu điều kiện từ [nguồn Qualcomm](https://www.qualcomm.com/developer/software/qevd-dataset) trước khi sử dụng lại video.

### 3.2. PushUpBench

[anonymousatom/pushupbench](https://huggingface.co/datasets/anonymousatom/pushupbench) khảo sát năng lực đếm của mô hình thị giác–ngôn ngữ trên nhiều động tác. Trường `count` có thể chứa nhiều giá trị chấp nhận được. Các cờ `fuzzy_action` và `complex_action` mô tả biên mơ hồ và động tác phức hợp. Vì vậy không tự chọn phần tử đầu làm số đếm duy nhất.

Ứng dụng phù hợp là rà soát biến thể, nhầm lẫn bài và trường hợp khó xác định biên. Khi dùng danh sách số đếm, công bố quy tắc đối chiếu với cả tập giá trị hợp lệ. Chỉ tính F1 sự kiện nếu đã có mốc thời gian riêng. Dòng dữ liệu có tên động tác cũng chưa đủ chứng minh nhãn kỹ thuật từng rep.

### 3.3. FitAQA

[Kelly0510/FitAQA](https://huggingface.co/datasets/Kelly0510/FitAQA) đi kèm [FitAQA, Zheng và cộng sự (2026)](https://arxiv.org/abs/2608.08736). Bộ đánh giá dành cho mô hình đa phương thức gồm câu hỏi về quan sát, phán xét và định vị khoảng thời gian xảy ra lỗi. Thẻ dữ liệu mô tả các nguồn gồm QEVD, EgoExo-Fitness, Kinetics-700 và UCF101. Bản phát hành này chứa chú thích và chỉ dẫn xử lý, không kèm video nguồn.

| Điểm phân biệt | Fitness-AQA [6], 2022 | FitAQA, 2026 |
|---|---|---|
| Câu hỏi | Có thể học biểu diễn phát hiện lỗi với ít nhãn chuyên gia không? | Mô hình đa phương thức nhận ra, phán xét và định vị lỗi đến đâu? |
| Bằng chứng | Mẫu bài tập có tải, lỗi do chuyên gia gán | Câu hỏi, phương án, đáp án hoặc khoảng lỗi |
| Kế thừa | Cách tổ chức nhãn lỗi theo bài | Cách tách quan sát khỏi phán xét, mô tả khoảng lỗi |

**Kiểm tra chồng lặp.** Đối chiếu nguồn, phiên, đoạn thời gian và mã băm khi có. FitAQA có thể dùng lại nội dung QEVD. Hai bản cắt khác mã băm vẫn có thể chứa cùng một lần tập. Không tính chúng như hai kiểm thử độc lập.

<div style="page-break-after: always"></div>

## 4. So sánh đa chiều

### 4.1. Ba trục GVHD yêu cầu

Bảng 1 và 2 là hai phần của cùng ma trận, nối bằng mã nguồn ở mục 2–3. Cột kết quả nêu sản phẩm đầu ra đã xác minh. Không xếp hạng mô hình có nhiệm vụ khác nhau bằng một điểm số chung.

| Nguồn | Cách lấy dữ liệu | Mô hình và phân tích | Kết quả đầu ra |
|---|---|---|---|
| 1 · BlazePose | Ảnh người có mốc, tăng cường che khuất | Phát hiện, theo dõi, ước lượng điểm | 33 mốc cho một người |
| 2 · RTMW | Hợp nhất nguồn keypoint, căn chỉnh nhãn | RTMPose, đặc trưng đa tỷ lệ, chưng cất | Tư thế toàn thân 2D/3D tùy cấu hình |
| 3 · RepNet | Tạo chuỗi lặp từ video, đánh giá trên video thật | Ma trận tự tương đồng theo thời gian | Chu kỳ, tính tuần hoàn, tổng lần |
| 4 · TransRAC | RepCount, ghi biên từng chu kỳ | Tương quan đa thang, Transformer | Mật độ theo thời gian và số lần |
| 5 · Pose Trainer | Tự quay bốn bài với kỹ thuật khác nhau | OpenPose, luật hình học, phân loại chuỗi | Phán quyết và hướng dẫn |
| 6 · Fitness-AQA | Video phòng tập, mẫu có và chưa có nhãn | Tự giám sát, tinh chỉnh nhận diện lỗi | Lỗi kỹ thuật theo bài |
| 7 · CFRep | Quay ba hướng, giám khảo gán nhãn | Áp tiêu chí thi đấu, cung cấp dữ liệu đối chiếu | Rep hợp lệ hoặc không hợp lệ |
| 8 · LightGBM | Nhiều bảng dữ liệu công khai | Cây tăng cường, GOSS và EFB | Mô hình dự đoán và chi phí học |
| HF1 · QEVD | Phiên liên tục nhiều bài | Tra sự kiện phản hồi theo thời gian | Đoạn ứng viên cần kiểm tra |
| HF2 · PushUpBench | Clip nhiều loại vận động | Đánh giá bộ đếm bằng số chấp nhận được | Số đếm, cờ mơ hồ hoặc phức hợp |
| HF3 · FitAQA | Tập hợp chú thích từ nhiều nguồn | Đánh giá hỏi đáp và định vị thời gian | Đáp án, khoảng lỗi |

**Cách sử dụng ma trận.** Một lần chống đẩy hạ nông vẫn có thể tạo ra chu kỳ rõ ràng. [3] và [4] gợi ý cách kiểm tra số lần. [1] và [2] cung cấp thông tin hình học. [5] và [6] đặt câu hỏi về chất lượng động tác. [7] cho thấy quyết định còn phụ thuộc bộ tiêu chí. [8] cung cấp một loại bộ phân loại để kiểm tra khi có nhãn thích hợp.

**Đơn vị độc lập.** Hai góc quay đồng thời cung cấp hai quan sát của cùng động tác. Hai mươi rep liên tiếp từ cùng người cũng không đại diện cho hai mươi người. Bởi vậy, đối với câu hỏi tổng quát hóa, số người và cách giữ họ ngoài tập học quan trọng hơn tổng số khung hình.

<div style="page-break-after: always"></div>

### 4.2. Nhãn, kiểm chứng và khả năng chuyển giao

Các cột được tách theo mã để thuận tiện khi in. Ký hiệu **†** tại từng ô có nghĩa **[Cần bổ sung sau khi đọc chi tiết bài gốc]**. “Không áp dụng” dành cho đại lượng không thuộc nhiệm vụ. Không suy ra số người duy nhất từ số ảnh hoặc số clip.

| Mã | Đơn vị nhãn | Số người | Cách chia tập | Độ đo hoặc đối chiếu |
|---|---|---|---|---|
| 1 | Mốc trên ảnh | † | Huấn luyện riêng, đánh giá AR/Yoga | PCK@0,2, FPS |
| 2 | Mốc theo người | † | Nhiều nguồn học, đánh giá COCO-WholeBody, chi tiết † | mAP định vị |
| 3 | Chu kỳ, số lần/video | † | Chuỗi tổng hợp, đánh giá QUVA và Countix | MAE chuẩn hóa, lỗi OBO |
| 4 | Biên từng lần | † | RepCount A train/test, thêm B và UCFRep | MAE chuẩn hóa, OBO trong ±1 |
| 5 | Video đúng/sai | † | Luật trên video thu được, ML chia theo bài | F1 phân loại trong thí nghiệm ML |
| 6 | Lỗi trên một lần | † | Chưa nhãn để học, có nhãn để tinh chỉnh, tách người † | [Cần bổ sung sau khi đọc chi tiết bài gốc] |
| 7 | Nhị phân/rep | 8 | Bản chia theo người của nguồn † | Có thể tính precision, recall, F1 |
| 8 | Hàng dữ liệu | Không áp dụng chung | Theo bộ dữ liệu † | Tốc độ học và chất lượng dự đoán theo tác vụ |
| HF1 | Sự kiện/phiên | 1 mỗi phiên, tổng † | Bản benchmark, dùng chẩn đoán | Đối chiếu mốc sau kiểm tra tay |
| HF2 | Danh sách số/clip | † | Giữ riêng theo nguồn, chia người † | So số đếm với tập đáp án |
| HF3 | Câu hỏi hoặc khoảng | † | Hai cấu hình test trên Hub | Accuracy, F1, IoU thời gian theo tác vụ |

| Mã | Hạn chế khi áp dụng | Khả năng kế thừa cho STREAK.FIT |
|---|---|---|
| 1 | Mất điểm khi khuất | Kiểm tra mốc bắt buộc trước khi chấm |
| 2 | Nhiều mốc ngoài vùng cần xét | Khảo sát tỷ lệ kích thước bàn tay trong ảnh |
| 3 | Tính tuần hoàn không quyết định kỹ thuật | Tách đếm khỏi đánh giá lỗi |
| 4 | Mật độ thiếu giải thích hình học | Ghi biên, kiểm tra hiệp đứt quãng |
| 5 | Hai hướng có giao thức đánh giá khác nhau | Dùng cùng tập kiểm thử và cùng rep |
| 6 | Động tác có tải khác bài tay không | Nhãn theo loại lỗi và kiểm tra độc lập |
| 7 | Một bit không chỉ ra nguyên nhân | Rà bất đồng theo tiêu chí cụ thể |
| 8 | Dễ khớp đặc điểm riêng của buổi nhỏ | So với logistic, kiểm thử trên người mới |
| HF1–3 | Phản hồi, số đếm và đáp án khác nhãn lỗi từng rep | Lần lượt tìm đoạn, thử đếm và thiết kế mô tả lỗi |

Lưu ý khi đọc [3] và [4] là cần kiểm tra chiều tốt của OBO. RepNet báo tỷ lệ ngoài khoảng cho phép, còn công thức (2) của TransRAC đếm tỷ lệ trong khoảng. MAE chuẩn hóa trong hai bài cũng khác MAE tính bằng rep/video ở mục 7.

<div style="page-break-after: always"></div>

### 4.3. So sánh số mốc và ý nghĩa đối với chi trên

| Bộ mốc | Cấu thành | Câu hỏi có thể khảo sát |
|---|---|---|
| BlazePose 33 | [33 mốc pose](https://ai.google.dev/edge/mediapipe/solutions/vision/pose_landmarker), gồm vai, khuỷu, cổ tay | Góc khuỷu thay đổi thế nào, cổ tay có trôi so với vị trí đầu không? |
| Holistic 75 sau chọn lọc | [Holistic](https://ai.google.dev/edge/mediapipe/solutions/vision/holistic_landmarker) giữ 33 pose + 2 × [21 mốc tay](https://developers.google.com/mediapipe/solutions/vision/hand_landmarker), bỏ lưới mặt | Chi tiết bàn tay có cải thiện độ ổn định của vị trí chống tay không? |
| COCO-WholeBody 133, RTMW [2] | [17 cơ thể + 6 bàn chân + 68 mặt + 42 tay](https://github.com/jin-s13/COCO-WholeBody) | Có cần mô hình toàn thân chi tiết trong phiên bản tương lai không? |
| Khoảng 80–88 | [Cần GVHD xác nhận tên mô hình hoặc sơ đồ] | Đếm vị trí đầu ra hay khớp giải phẫu, gồm những bộ phận nào? |

Ví dụ, khuỷu gập được mô tả nhờ ba điểm vai–khuỷu–cổ tay. Thêm đầu ngón không làm tăng số khuỷu được đo. Cách đếm 75 vẫn giữ các điểm đầu trong pose và có vùng cổ tay trùng lặp. Bỏ kết quả mặt sau suy luận cũng chưa chứng minh mô hình chạy nhanh hơn.

## 5. Khoảng trống nghiên cứu và chẩn đoán v2.2

Trong phạm vi các nguồn đã khảo sát, còn thiếu bằng chứng cho tổ hợp cụ thể của STREAK.FIT gồm video tại nhà, phân đoạn tự động, chấm đa nhãn có quyền từ chối, kiểm tra trên người mới và đo chi phí cục bộ. Đây là khoảng trống cần kiểm chứng trong đồ án, chưa đủ cơ sở khẳng định tính mới trên toàn bộ lĩnh vực.

### 5.1. Ba mẫu số của Squat

[Bảng 4.1 v2.2](../streakfit-v2.2/docs/acceptance/chapter4_csv/table_4_1.csv) và [biên bản bàn giao](ban_giao.md) ghi nhận 15 video CFRep với 184 rep tham chiếu. Dùng phép ghép một–một trong ±0,5 giây.

| Câu hỏi | Bằng chứng | Cách đọc |
|---|---|---|
| Có tìm đúng lúc kết thúc không? | TP 153, FP 3, FN 31. F1 = 306/340 = **90,00%** | MAE 1,8667 rep/video. Chưa đo đúng/sai kỹ thuật |
| Đã ghép đúng thì chấm được bao nhiêu? | 153 − 40 = 113. Độ phủ **73,86%** | Có 40 rep hệ thống từ chối |
| Trong phần đã chấm, bao nhiêu kết luận trùng nguồn? | **44/113 = 38,94%** sau làm tròn | 69 bất đồng cần phân xử theo tiêu chí |

Ví dụ, hệ thống có thể cảnh báo nghiêng thân ở một rep đạt chuẩn thi đấu. Cần xem video và đối chiếu phạm vi tiêu chí trước khi coi bất đồng là nhãn sai hoặc lỗi mô hình. [CSV mốc trước](doi_chieu_squat_cfrep.csv) ghi 42/111. Không dùng các dòng đó để diễn giải nguyên nhân của từng bất đồng ở lượt 44/113.

<div style="page-break-after: always"></div>

### 5.2. Điểm nghẽn của Push-up, camera và lịch tập

Trên **một đoạn QEVD Push-up** từ giây 83 đến 100,3, [bảng đối chứng](../streakfit-v2.2/docs/acceptance/chapter4_csv/table_4_4.csv) ghi cả năm cấu hình đều sót **8/8**. [Thử nghiệm neo cổ tay khác](../streakfit-v2.2/docs/XAC_THUC_CORE.md) ghi nhận giữ được tám rep. Cần đối chiếu định danh tệp, khoảng cắt, hướng xoay, cách tái dùng mốc, tần số lấy mẫu và diễn tiến FSM. Khi chưa tách được chu kỳ, bộ phân loại ở cuối quy trình không có rep để sửa.

[Nhật ký camera giả](../streakfit-v2.2/docs/webcam360slow.json) trên Chrome, 640 × 360, phát nửa tốc độ, ghi **5,3 FPS**, bỏ 142 khung, độ trễ trung vị 143 ms và P95 246,6 ms. Trung vị `inference_ms` là **113,71 ms**, `math_ms` là **1,03 ms**. Cần ưu tiên đo suy luận, hàng đợi và truyền khung hình. Các trung vị thành phần không cộng trực tiếp thành trung vị toàn hệ thống. Kết quả này chưa đại diện cho webcam thật.

Trong [server/app.py](../streakfit-v2.2/server/app.py#L144), `/api/plans/select`, `/api/plans/select-day`, `/api/end-workout` và `/api/user/workout-history` trả HTTP 410. Cần kiểm tra lại toàn bộ luồng lịch trước khi dùng nó như bằng chứng sản phẩm.

## 6. Phương pháp đề xuất

### 6.1. Kiến trúc và phép so sánh ba nhánh

Máy cá nhân chạy FastAPI và Python, dùng chung lõi cho tệp và webcam. Từ chuỗi mốc, bộ lọc giảm dao động, FSM xác định pha và trả ranh giới. Bộ kiểm tra quan sát xác định rep hoặc lỗi nào có thể chấm. Ở bước cuối, so sánh ba nhánh trên **cùng phiên bản mốc, FSM, rep, quy tắc từ chối và tập test**.

| Nhánh | Đầu vào và cách học | Vai trò |
|---|---|---|
| Rule-based | Luật hình học hiện có, lưu phiên bản ngưỡng | Mốc đối chứng |
| Logistic Regression | Đặc trưng rep chuẩn hóa trên train, một mô hình cho mỗi lỗi | Kiểm tra quan hệ tuyến tính trên log-odds |
| LightGBM | Cùng đặc trưng, giới hạn lá và độ sâu, chọn trên validation | Kiểm tra tương tác phi tuyến |

[train_core_form.py](../streakfit-v2.2/train_core_form.py) và [train_squat_reps.py](../streakfit-v2.2/train_squat_reps.py) là điểm xuất phát. Chọn 2–3 lỗi có cả mẫu dương và âm qua nhiều ngày, chẳng hạn thiếu sâu ở hai bài và võng hông. Công bố bảng số mẫu trước khi chọn. Giữ luật cho lỗi hiếm, hoãn BiLSTM/ST-GCN. Các nhánh có cùng F1 đếm theo thiết kế. Chênh lệch cần tìm nằm ở phân loại lỗi và chi phí xử lý.

<div style="page-break-after: always"></div>

### 6.2. Phân tích đa khớp và thử nghiệm 33/75

Dùng vai 11–12, khuỷu 13–14 và cổ tay 15–16 ở hai bên. Với vai S, khuỷu E và cổ tay W cùng bên, góc khuỷu là góc giữa hai vectơ E→S và E→W. Quy đổi tọa độ về cùng đơn vị hai trục trước khi tính. Nếu đoạn quá ngắn hoặc mốc bị mất, đánh dấu thiếu. Không thay giá trị thiếu bằng góc 0° vì sẽ tạo ra tín hiệu gập sâu giả.

Trong từng pha, trích góc nhỏ nhất, biên độ gập–duỗi, thời lượng, độ lệch vai so với cổ tay, độ trôi điểm neo theo kích thước cơ thể và góc vai–hông–cổ chân. [pushup.py](../streakfit-v2.2/exercises/pushup.py#L139) đã có cơ chế neo và kiểm tra trôi cổ tay. Cần tách chuyển tay sang tư thế mới khỏi một lần chống đẩy. Góc hông tạo chữ V có ý nghĩa khác nhau giữa Pike Push-up và Push-up thường.

**Thăm dò trên khoảng 10 clip phát triển riêng.** Dự kiến 5 Push-up và 5 Pike Push-up, gồm đoạn tay rõ và tay khuất. Chạy từng clip hai lần theo hai cấu hình trên cùng máy, độ phân giải và chuỗi khung. Đo tỷ lệ khung có tay cần quan sát, độ dao động điểm neo khi tay đứng yên, số rep được chấm, bất đồng với nhãn người, FPS và P95. So từng cặp clip, ghi cả lỗi tải mô hình hoặc mất tay. Nếu không thấy lợi ích thực tế, giữ 33. Khác biệt giữa hai bộ suy luận cũng có thể ảnh hưởng kết quả. Không diễn giải đây là kiểm định riêng số điểm hoặc là bằng chứng trên người mới.

### 6.3. Dữ liệu A/B và lộ trình

| Tập | Kế hoạch ghi hình | Câu hỏi được phép trả lời |
|---|---|---|
| A · S01 | S01 dùng 1 điện thoại cho cả hai bài, góc 90° ở buổi lẻ và 45° ở buổi chẵn. Tuần 1–2, buổi 1–6 dùng cho Train. Tuần 3, buổi 7–8 dùng cho Validation. Tuần 4, buổi 9–12 dành cho Temporal Test khóa kín. | Kết quả có ổn định trên các buổi sau của cùng người không? |
| B · S02–S07 | 6 người độc lập × 2 bài × 2 góc đồng bộ = 24 clip, thêm 8 ngoại lệ. Giữ kín toàn bộ | Kết quả ở từng người mới ra sao, đổi góc trên cùng động tác ảnh hưởng thế nào? |

Trong 30 ngày, người đi làm tập linh hoạt 2–3 buổi/tuần, tổng 10–12 buổi, xen ngày nghỉ phục hồi ít nhất 48 giờ giữa hai buổi. Mỗi buổi 10–15 phút, quay một clip Squat và một clip Push-up, 5–8 rep/bài. Tuần 4 gồm cả hai ngày cuối của chu kỳ. Nếu tập đủ 12 buổi, bố trí buổi 12 vào ngày 29 hoặc 30, vẫn cách buổi trước ít nhất 48 giờ. Nếu dừng ở buổi 10 hoặc 11, chỉ tính các buổi đã quay. Ghi cả buổi thiếu. Lịch này chưa đo tác dụng sức khỏe của giáo án.

Dataset A dự kiến 20–24 clip cho S01 hoặc 40–48 clip nếu có thêm một người đồng hành cùng lịch 30 ngày. Cộng 32 clip khóa kín của Dataset B, tổng tự quay tương ứng là 52–56 clip hoặc 72–80 clip. Tách riêng dữ liệu thăm dò và công khai. So với [thiết kế 88 video](de_cuong_plan.md#L89), số video bài tập theo cặp giảm từ 68 xuống 24, ngoại lệ từ 20 xuống 8. Phải xin phê duyệt thay đổi này. Chi tiết thực hành ở [sổ tay thu thập](quy_trinh_thu_thap_du_lieu.md).

<div style="page-break-after: always"></div>

## 7. Thực nghiệm Chương 4 và tiến độ đến 08/03/2027

### 7.1. Câu hỏi và tiêu chí báo cáo

| Câu hỏi | Thiết kế kiểm tra | Bảng cần xuất |
|---|---|---|
| Hệ thống có đếm đúng cả lúc và số lần? | Ghép một–một theo thời điểm kết thúc, sai lệch tối đa 0,5 giây | 4.1 · TP/FP/FN, precision, recall, F1, MAE và số video |
| Học máy giúp lỗi nào? | Giữ nguyên rep, đánh giá đa nhãn từng lỗi đủ mẫu, tách A và B | 4.2 · Bảng nhầm lẫn, F1 từng lỗi, macro-F1, số dương, độ phủ và bỏ sót |
| Tác dụng của lọc và phân pha? | Đối chứng riêng bật/tắt One Euro và FSM so với ngưỡng đơn, thêm EMA nếu đủ thời gian | 4.3–4.4 · Dao động, suy giảm biên độ, dư/sót và F1 |
| Góc quay có ảnh hưởng? | Ghép cùng người, bài, hiệp và rep ở 90°/45° | 4.5 · Số cặp, sai khác theo người, MAE, độ phủ và F1 trên lỗi chung quan sát được |
| Có biết từ chối? | Chấm theo khoảng bị khuất, tách khoảng không tập | 4.6 · Từ chối đúng, đoán khi thiếu căn cứ và rep giả |
| Dùng được trên máy bảo vệ? | Webcam thật 360p/720p, cùng máy và thời lượng, đo sau khởi động | 4.7 · FPS, trung vị, P95, khung bỏ và thời gian từng bước |

**Quy tắc tính.** F1 sự kiện = 2TP/(2TP + FP + FN). MAE là trung bình trị tuyệt đối chênh lệch số rep theo video. Độ phủ là số rep chấm được chia số rep ghép đúng. Đồng thuận nhị phân là số kết luận trùng nhãn trên phần chấm được có nhãn tương ứng. Với lỗi đa nhãn, coi mỗi lỗi là một bài toán nhị phân. Báo số dương bị mất do bỏ sót hoặc từ chối bên cạnh F1 có điều kiện. Tính macro-F1 trên cùng tập lỗi có thể đánh giá giữa các nhánh và công bố danh sách loại trừ. Mẫu số bằng 0 ghi N/A.

**Kiểm soát sai lệch.** Chỉ dùng train để học phép chuẩn hóa và tham số. Chọn mô hình, ngưỡng và danh sách lỗi bằng dữ liệu phát triển, khóa trước test. Kiểm tra chéo ít nhất 20% rep, lưu nhãn trước phân xử. Hai góc cùng một rep luôn cùng tập. Báo riêng từng người B và trung bình không trọng số theo người kèm khoảng biến thiên. Với sáu người, diễn giải ở mức mô tả. Luôn công bố số người đóng góp vào từng độ đo.

### 7.2. Mốc triển khai

| Khoảng thời gian | Sản phẩm |
|---|---|
| 21/12/2026–03/01/2027 | Đọc sâu, review GVHD, khóa giao thức và thử thiết bị sau tuần nghiên cứu |
| 04–24/01 | A buổi 1–8, rà QEVD, thử 33/75, huấn luyện, chọn và khóa cấu hình |
| 25/01–07/02 | A từ buổi 9 đến hết 02/02, quay B, phân xử và khóa nhãn |
| 08–21/02 | Chạy kiểm thử, đo camera, thử ngoại tuyến, lập bảng |
| 22/02–07/03 | Hoàn chỉnh luận văn, rà dẫn chứng, đóng gói và diễn tập |
| 08/03 | Kiểm tra và nộp. Xem [lịch từng tuần](ke_hoach_datn_2026_2027.md) |

<div style="page-break-after: always"></div>

## 8. Nội dung xin ý kiến GVHD và câu trả lời mẫu

### 8.1. Bốn quyết định cần ghi sau buổi review

| Câu hỏi xin ý kiến TS. Lê Trung Hiếu | Đề xuất của Minh và hệ quả nếu thay đổi |
|---|---|
| 1. Có chấp thuận quy mô A + B thay cho thiết kế 88 video không? | Ưu tiên chiều thời gian và hai bài chính. Nếu vẫn phải đủ cặp đa góc cho cả năm bài, cần điều chỉnh lịch người quay trước D01 |
| 2. “Audition đa khớp xương” trong ghi chú ngày 16/12 có nghĩa chính xác là gì? | Xin thầy mô tả một đầu vào và đầu ra mong muốn. Hiện em dự kiến đánh giá phối hợp vai, khuỷu, cổ tay theo từng pha |
| 3. Tên hoặc sơ đồ mô hình khoảng 80–88 mốc thầy nhắc là gì? | Xác nhận cách đếm và bộ phận được biểu diễn trước khi bổ sung so sánh |
| 4. Mức mô hình ML kỳ vọng đến đâu? | Đề nghị so luật, logistic và LightGBM cho 2–3 lỗi đủ dữ liệu. Nếu cần học chuỗi, phải rà lại số người, số lỗi và thời gian |

### 8.2. Cách trình bày khi trao đổi

**Nếu thầy hỏi người tập nhận được gì**

> Thưa thầy, sau một hiệp, người tập xem được số lần, thời điểm từng lần và chỗ cần xem lại. Nếu tay bị khuất, ứng dụng sẽ giải thích phần nào chưa chấm được và gợi ý chỉnh máy. Em chọn xử lý tại nhà để video có thể ở lại trên thiết bị cá nhân.

**Nếu thầy hỏi dùng mã nguồn mở thì em đóng góp gì**

> Thưa thầy, em kế thừa MediaPipe để xác định vị trí cơ thể. Từ các vị trí này, em xây cách ghi nhãn từng lần tập, phân tích chuyển động qua nhiều khớp và kiểm tra lúc nào hệ thống nên từ chối. Em sẽ giữ nguyên bộ đếm rồi so sánh ba cách phát hiện lỗi trên người chưa tham gia huấn luyện. Em sẽ trình bày cả kết quả nếu luật tốt hơn mô hình học.

**Nếu thầy hỏi tại sao không chọn ngay bộ có nhiều mốc nhất**

> Thưa thầy, chỉ cần vai, khuỷu và cổ tay là em đã đo được góc khuỷu. Bổ sung hai bàn tay giúp em kiểm tra điểm chống tay, còn 68 trong 133 mốc của COCO-WholeBody nằm trên mặt. Em muốn đo xem các điểm bổ sung giúp chấm thêm được bao nhiêu lần và làm tăng độ trễ bao nhiêu. Em xin thầy tên bộ khoảng 80–88 mốc để đối chiếu chính xác.

**Nếu thầy hỏi dữ liệu 30 ngày có ngăn học vẹt không**

> Thưa thầy, dữ liệu của em vẫn có thể làm mô hình quen người và bối cảnh. Em dành các buổi từ buổi 9 trở đi để kiểm tra khả năng áp dụng về sau và giữ riêng sáu người để kiểm tra khả năng áp dụng cho người khác. Em sẽ báo cáo riêng hai kết quả, cả những người hệ thống chấm kém.

**Tài liệu mang theo.** [Ghi chú gốc](../TÌm%20hiểu%20xem%20hiện%20tại%20người%20ta%20đang.txt), [bảng thực nghiệm lưu trong dự án](../streakfit-v2.2/docs/acceptance/CHAPTER4_TABLES.md), phiếu đọc năm nguồn ưu tiên và bảng thay đổi quy mô ở mục 6 của kế hoạch điều hành. Các liên kết học thuật nằm tại từng mục 2–4 để đối chiếu trực tiếp.
