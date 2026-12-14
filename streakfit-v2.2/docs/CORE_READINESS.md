# Kiểm chứng lõi trên video công khai

**Kết luận.** Đã chạy đủ 131 clip. Lõi có thể dùng để trình diễn đếm rep và hướng dẫn góc quay. Bằng chứng hiện tại chưa đủ để dùng lõi chấm kỹ thuật cá nhân qua webcam, đặc biệt với push-up và squat chính diện.

## Điều kiện sử dụng

Lõi chạy trên video có sẵn để kiểm tra đếm rep và phản hồi theo góc quay. Giao diện ẩn điểm kỹ thuật tức thời khi squat ở góc hạn chế đo độ sâu hoặc khi push-up không quan sát đáng tin cậy trục vai–hông–cổ chân. Lỗi kỹ thuật đã quan sát được vẫn có thể hiển thị. Cờ hạn chế thuộc từng khung hình. Số rep và điểm tổng hợp cũ vẫn là đầu ra của bộ luật đang chạy.

Mặc định ứng dụng dùng góc 2D cho squat. Phương án góc gối 3D từ MediaPipe chạy trong đối chứng nghiên cứu. MediaPipe ước lượng tọa độ 3D từ ảnh đơn, vì vậy phép đo 3D tiếp tục phụ thuộc vào góc quay, vùng khuất và sai lệch ước lượng điểm khớp. [Tài liệu MediaPipe](https://developers.google.com/edge/mediapipe/solutions/vision/pose_landmarker)

## Squat

10 clip CFRep chưa dùng ở vòng phát triển, gồm 122 rep có mốc và nhãn của trọng tài. Đơn vị giữ riêng là clip. Năm trong sáu mã người tập của nhóm này đã xuất hiện ở nhóm phát triển. Ba clip CFRep được loại do phân đoạn nhãn nguồn chồng lấn, có ghi ID và lý do trong manifest. [CFRep](https://github.com/lc-leonardo/CFRep)

| Góc quay | Clip | Rep tham chiếu | F1 phát hiện 2D → 3D | MAE đếm mỗi clip 2D → 3D | F1 rep sai 2D → 3D |
| --- | ---: | ---: | ---: | ---: | ---: |
| Tất cả | 10 | 122 | 0,737 → 0,894 | 1,60 → 0,90 | 0,316 → 0,339 |
| Chính diện | 4 | 49 | 0,589 → 0,938 | 0,75 → 0,50 | 0,158 → 0,000 |
| Chéo | 5 | 61 | 0,807 → 0,852 | 2,60 → 1,40 | 0,385 → 0,421 |
| Ngang | 1 | 12 | 1,000 → 0,917 | 0,00 → 0,00 | 0,800 → 0,800 |

Hai phương án nhận cùng khung hình và theo dõi cùng điểm khớp. Rep được ghép một-một với mốc kết thúc của trọng tài trong cửa sổ ±0,45 giây. 3D tăng số rep ghép được từ 84 lên 105 và giảm số mốc phát hiện không ghép được từ 22 xuống 8. Hai số này phụ thuộc cửa sổ thời gian. Ở góc ngang, cả hai cùng đếm 12 trên 12 nhưng 3D có một mốc nằm ngoài cửa sổ. Kết quả một clip ngang chưa đủ để ước lượng hiệu năng cho người tập khác.

Trên cùng 10 clip, F1 phát hiện 2D → 3D là 0,263 → 0,417 với dung sai ±0,25 giây và 0,904 → 0,945 với ±0,75 giây. Tại ±0,45 giây, trung vị độ lệch của các rep ghép được là −0,300 giây ở 2D và −0,263 giây ở 3D. Mốc hoàn thành FSM thường đến sớm hơn mốc kết thúc trong nhãn.

- Clip `squat_front_m3_9_3` minh họa khác biệt giữa đếm và định thời. Bản 2D đếm 11, F1 phát hiện 0,174. Bản 3D đếm 12, F1 0,917. Góc gối chiếu trên ảnh có thể thay đổi ít khi chân gập theo chiều sâu, làm thời điểm FSM chuyển pha lệch. Đây là cơ chế phù hợp với dữ liệu cặp, còn nguyên nhân từng rep cần kiểm tra quỹ đạo khớp.
- Với nhãn kỹ thuật ở góc chính diện, bản 3D không ghép đúng rep sai nào. CFRep cho biết phán quyết rep, chưa cho phép quy một lỗi khớp cụ thể cho từng rep. Kết quả phát hiện tăng chưa đủ để dùng 3D chấm kỹ thuật mặc định.

## Phạm vi phép đo

Đánh giá push-up dùng ba loại bằng chứng. QEVD có mốc rep dùng cho đối chứng phát triển. PushUpBench có các động tác và biến thể gây nhầm để thử độ đặc hiệu. Kaggle có 50 video nhãn đúng và 50 nhãn sai ở cấp clip. Không có bản sao trùng SHA-256 trong 100 video Kaggle. Chưa xác minh ID người tập hoặc mức độ trùng về người, cảnh quay và thiết bị. [QEVD](https://www.qualcomm.com/developer/software/qevd-dataset) · [PushUpBench](https://huggingface.co/datasets/anonymousatom/pushupbench) · [Kaggle Push-up](https://www.kaggle.com/datasets/mohamadashrafsalama/pushup)

Với Kaggle, báo cáo lấy quyết định đa số các rep mà lõi ghi nhận để so với nhãn clip. Clip không có rep ghi nhận hoặc có hai loại quyết định bằng nhau được tính là chưa có kết luận. Báo cáo ghi cả độ phủ và tỷ lệ đúng trên toàn bộ clip có nhãn, để thấy chi phí của việc bỏ sót. Trên PushUpBench, ba bài khác có số push-up chuẩn kỳ vọng bằng 0. Ba biến thể push-up được báo số rep ứng dụng chấp nhận, không có nhãn số rep chuẩn cho từng clip.

## Push-up

| Nhãn Kaggle | Lõi đạt | Lõi báo lỗi | Chưa có kết luận |
| --- | ---: | ---: | ---: |
| Đúng (50 clip) | 45 | 0 | 5 |
| Sai (50 clip) | 42 | 2 | 6 |

Neo cổ tay hiện hành giữ cả 8 rep QEVD có mốc và loại một lần đếm thừa khi chuyển tư thế. Trên Kaggle, neo cổ tay cũ và mới cho cùng kết quả. Phương án thử quan sát thêm trục cơ thể ở pha đẩy lên cũng cho cùng bảng nhầm lẫn. Lõi ra quyết định trên 89/100 clip và trùng nhãn trên 47/100 clip, tương đương 47/89 trong số clip đã chấm. Đánh giá mô tả sự phù hợp với nhãn của Kaggle, vốn thiếu mô tả loại lỗi cho từng clip.

Xem khung hình của các ca bất đồng cho thấy một số clip có hông võng hoặc nhô lên so với trục cơ thể. Clip đúng và sai cũng có cảnh quay và người tập xuất hiện ở cả hai nhóm. Những clip này giúp tìm ca hồi quy và kiểm tra góc quay, còn độ tổng quát cần được đánh giá trên người tập hoặc nguồn quay giữ riêng khi phát triển.

### Thử nghiệm theo dõi gối

Phương án thử dùng góc hông–gối–cổ chân nhỏ hơn 145° liên tục ít nhất 0,24 giây khi quan sát đủ rõ. Góc này đo mức gập gối trên ảnh và không xác nhận được gối có tì sàn. Phương án giảm số rep được chấp nhận trong clip chống đẩy quỳ từ 12 xuống 10, giữ cả 8 rep QEVD và sửa thêm một ca không khớp nhãn Kaggle. Trên Kaggle, số clip trùng nhãn tăng từ 47/100 lên 48/100. Phân tích theo dõi gối dùng chính dữ liệu đã xem để tìm nguyên nhân. Kết quả có tính thăm dò và phương án vẫn chỉ chạy trong thực nghiệm.

| Ca thử PushUpBench | Lõi hiện hành chấp nhận | Thử nghiệm theo dõi gối chấp nhận |
| --- | ---: | ---: |
| Push-up kèm chạm chân | 14 | 14 |
| Box push-up | 0 | 0 |
| Push-up quỳ gối | 12 | 10 |
| Ba bài tập khác | 0 | 0 |

Với clip chạm chân, bộ giải mã đọc được 1.861 khung hình. FFmpeg xác nhận cùng số khung hình trình chiếu. Manifest nguồn công khai được giữ nguyên dù container khai số khung hình cao hơn 28.

## Kiểm thử tích hợp

Chrome nhận video CFRep qua thiết bị webcam giả lập. Ba kiểm tra hiển thị đều đạt. Squat chính diện ẩn xác nhận độ sâu, push-up thiếu quan sát trục cơ thể ẩn xác nhận tư thế, và góc đủ điểm khớp hiện lại điểm. WebGL đạt 23,6 FPS tại 640 × 360 sau khi làm nóng trong một lần chạy trên Intel UHD 610. Độ trễ p95 của bước gửi ảnh vào MediaPipe là 53,18 ms. API tải video trả HTTP 200. [Kết quả Chrome](CORE_BROWSER_VALIDATION.json)

Trong lượt chạy đồng thời với tác vụ tạo cache video, MediaPipe tại trình duyệt vượt giới hạn chờ 10 giây và hệ thống chuyển sang WebSocket. Số đo WebGL ở trên áp dụng cho lượt chạy riêng trên cấu hình đã ghi.

## Tự chấm đề án

| Tiêu chí | Điểm | Căn cứ |
| --- | ---: | --- |
| Tích hợp hệ thống | 2,9/3,0 | Có xử lý trực tiếp và tải video, có đối chiếu hai lõi và kiểm thử trình duyệt. |
| Thiết kế thực nghiệm | 2,4/2,5 | Có đối chứng trên cùng điểm khớp, dữ liệu giữ riêng theo clip, số đo theo góc và độ nhạy theo dung sai thời gian. |
| Đóng góp | 1,2/1,5 | Có quy tắc theo dõi độ dịch cổ tay, tín hiệu cảnh báo thiếu quan sát và kết quả đối chứng 2D với 3D. |
| Độ tin cậy của đầu ra | 2,0/3,0 | Định thời squat còn lệch. Kết quả chấm kỹ thuật phụ thuộc góc và còn nhiều ca push-up bất đồng với nhãn nguồn. |
| **Tổng đề án** | **8,5/10** | Điểm theo tiêu chí tự đặt. |

Đóng góp nghiên cứu có thể bảo vệ là cách đối chứng và định lượng sai số theo góc quay, cùng kết quả rằng theo dõi 3D cải thiện phát hiện rep trên nhóm CFRep giữ riêng nhưng chưa xác thực được kỹ thuật qua camera chính diện. Kết luận này có dữ liệu và có thể tái lập. Mức độ mới so với các công bố trước cần được xác lập trong phần tổng quan tài liệu.

## Tái lập

- [Manifest và trường hợp loại](../datasets_benchmark/validation_manifest.json)
- [Kết quả từng clip và tổng hợp](EXPANDED_CORE_RESULTS.json)
- [Tải nguồn, tái tạo cache và chạy đối chứng](../README.md#tái-lập-đối-chứng-mở-rộng)
