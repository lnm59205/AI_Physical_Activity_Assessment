# STREAK.FIT — Đối chiếu mã nguồn với kế hoạch ĐATN

**Kết luận.** Hệ thống đã đi đúng hướng kiến trúc. Hai điểm chặn nghiệm thu là lỗi khởi tạo webcam và cách dựng nhãn kiểm thử. Có thể giữ lõi Python để tiếp tục phát triển. Chưa nên nộp các chỉ số Chương 4 hiện tại như kết quả cuối cùng.

Đánh giá dựa trên [kế hoạch kỹ thuật](dev_plan.md) và [kế hoạch đề cương](de_cuong_plan.md). Đã kiểm tra bản làm việc cục bộ trên nền Git `0a777da`, gồm cả các tệp sửa và tệp chưa được Git theo dõi trong `streakfit-v2.2/`. Không xác nhận bản GitHub đã chứa các tệp này. Đường dẫn mã dưới đây tính từ thư mục này.

## 1. Mức đáp ứng theo kế hoạch

Điểm do người rà soát phân bổ theo sản phẩm và bằng chứng nghiệm thu. Đây là thang tham khảo, không phải điểm chính thức của hội đồng hay tỷ lệ nhận diện đúng.

| Hạng mục | Điểm | Đã kiểm tra | Điều kiện để đạt trọn mục |
|---|---:|---|---|
| Kiến trúc và tinh gọn | 1,7/2 | Webcam phía máy chủ và upload gọi BiomechanicsEngine. API liệt kê 5 bài. Các route phụ được kiểm thử trả 410. Có dọn tệp và bỏ khởi tạo admin mặc định. | Thống nhất tiền xử lý giữa demo và phép đo. Bỏ đường dự phòng về bộ chấm JS cũ trong demo. Sửa README, mô tả tại `public/index.html:2130` và hướng dẫn khởi chạy đang nói 2 bài hoặc 2 lõi. |
| Lõi, đếm rep và giải thích | 1,8/2,5 | Có 5 bài, quy tắc tương ứng 13 lỗi mục tiêu, 3 bộ lọc, 2 bộ đếm, kiểm tra khuất khớp và 3 kết luận. Ba bài mới vượt qua kiểm thử điểm khớp giả lập. | Xác thực trên người thật, kiểm tra tư thế đầu vào, khóa lại đúng người, lưu nhiều lỗi cùng rep, tách tiêu chí không quan sát được. |
| Tích hợp webcam và video | 0,9/2 | API nhận khung hình và xuất H.264 ở 5 chế độ. Khởi tạo giao diện webcam gặp lỗi. Thẻ kết quả chỉ có 2 mẫu. | Chạy được từ trình duyệt qua camera đến thẻ kết quả cho cả 5 bài. Đo độ trễ hiển thị và kiểm tra độ bám của khung xương khi cử động. |
| Thu thập và nhãn | 0,5/1,5 | Có công cụ gán nhãn, sơ đồ chia 20/98, xác thực được mã băm của 30 tệp công khai. | Quay và kiểm tra độc lập dữ liệu, sửa chọn nguồn và trường thời gian, khóa tập hiệu chuẩn theo người. |
| Đánh giá định lượng | 1,1/2 | Chạy lại được 7 bảng từ 30 cache và kiểm thử tạo hình. Các bảng 4.1–4.6 tái lập được. | Sửa phép đo, đánh giá đúng mẫu, đối sánh từng cặp góc, đo thời gian thực, lưu thông tin cấu hình. |
| **Tổng** | **6,0/10** | **Mức sẵn sàng nghiệm thu toàn bộ kế hoạch.** | **Không suy ra độ chính xác của mô hình từ điểm này.** |

## 2. Lỗi cần sửa trước khi trình diễn

| Mức | Bằng chứng | Ảnh hưởng và cách xử lý |
|---|---|---|
| P0 | `public/app.js:3622–3709,4617–4619`, `public/core/ui_adapter.js:103,143,391–392`, `public/core/ws_studio_engine.js` | Khởi tạo hai lớp thực trong Node với DOM tối thiểu gây `TypeError: this.engine.attachMedia is not a function`. Client còn thiếu `getActiveEvaluator` và `getTargetReps`. Chuyển adapter sang nhận thông tin bài từ Python, bổ sung liên kết video/canvas và giá trị mặc định cho các trường hiển thị. Kiểm thử mở /demo, bật camera, nhận khung đầu tiên, đổi bài, reset, ngắt kết nối, khởi động lại. |
| P0 | `public/app.js:4254–4273`, `server/video_processor.py` | Thẻ ép bài mới về Squat hoặc Push-up. Pike Push-up có thể đọc `assessStatus` trước khi khai báo khi thiếu `posture_assessed`. API trả tên hiển thị đã chuyển chữ thường ở `exercise_type`. Trả ID chuẩn riêng biệt, dùng `min_primary_angle` và góc phụ phù hợp cho 3 bài mới. Kiểm thử 3 trạng thái trên từng bài. |
| P1 | `server/app.py:478`, `core_ai/pose_detector.py:151–162`, `core_ai/engine.py` | WebSocket đặt `require_target_relock=False`. Sau khoảng mất dấu 1 giây khóa có thể đặt lại, cho phép chọn người khác. Có ngắt chu kỳ đang tập. Bổ sung chế độ xác nhận lại sau mất dấu dài và kiểm thử người thứ hai đi vào thay thế. |
| P1 | `exercises/configurable_exercise.py` | Khi gửi cùng đoạn Squat 4 giây cho Sit-up và Good Morning, mỗi chế độ báo 2 rep lỗi. Đây là thử nghiệm chọn sai bài. Cần điều kiện tư thế bắt đầu và chuyển động phù hợp, trả “Kiểm tra bài đã chọn” trước khi đếm. Không cần mở rộng sang tự phân loại 5 bài để đáp ứng kế hoạch. |
| P1 | `exercises/base_exercise.py:get_summary` | Khi chưa có rep chấm được, `accuracy_percentage` mặc định 100. Trả null và hiển thị “Chưa đủ dữ liệu”, kèm số đã chấm trên tổng số. Tách tỷ lệ rep đạt của người tập khỏi độ chính xác thuật toán. |
| P1 | `core_ai/occlusion_gate.py`, `exercises/squat.py:377–409`, `run_chapter4_experiments.py:125–140` | Cổng chung kiểm tra độ nhìn thấy và biên ảnh. Squat còn xét chụm gối ở góc chính diện, trong khi đề cương giới hạn ở góc chéo đủ quan sát. Hợp nhất quy ước góc, ghi trạng thái từng tiêu chí. Xuất danh sách lỗi thay cho chỉ một mã chính khi đánh giá đa nhãn. |

## 3. Đối chứng lại 15 video Squat CFRep

Trong `build_validation_manifest.py:41`, nguồn CFRep đã dùng khung kết thúc chia FPS. Trong `datasets_benchmark/build_ground_truth_manifest.py:50–58`, mã đọc thời gian này thành đỉnh và cộng 0,6 giây để tạo mốc kết thúc. Cửa sổ ghép của báo cáo chỉ ±0,5 giây. Ví dụ rep đầu của `squat_diag_m1_6_7` có mốc gốc 2,00 giây, dự đoán 1,80 giây, mốc chuyển đổi 2,60 giây. Sai lệch tăng từ 0,20 lên 0,80 giây.

Giữ nguyên chuỗi điểm khớp, cấu hình 1€ + FSM, kết quả dự đoán và thuật toán ghép một-một. Thay duy nhất mốc so sánh bằng mốc kết thúc gốc của CFRep.

| Tập và mốc | Video | MAE rep/video | Đếm đúng tuyệt đối | Precision | Recall | F1 sự kiện |
|---|---:|---:|---:|---:|---:|---:|
| Theo bảng 4.1 hiện tại | 15 | 1,667 | 60% | 0,170 | 0,147 | 0,157 |
| Theo mốc gốc CFRep | 15 | 1,667 | 60% | 0,981 | 0,848 | 0,910 |
| Chỉ nhóm held_out_clips, mốc gốc | 10 | 1,500 | 50% | 0,972 | 0,853 | 0,908 |

Trên 15 video, có 184 rep nguồn và 159 sự kiện hệ thống. Ghép được 156, bỏ sót 28, dư 3. Năm clip thuộc nhóm phát triển cũ. Mười clip còn lại được giữ riêng theo clip, chưa độc lập hoàn toàn theo người. Số liệu trên chỉ dùng chẩn đoán.

| Nhãn nguồn trong 156 cặp | Hệ thống đạt | Hệ thống báo lỗi | Hệ thống chưa chấm |
|---|---:|---:|---:|
| Rep đạt | 12 | 69 | 40 |
| No-rep | 0 | 30 | 5 |

Có 111/156 cặp được hệ thống chấm dứt khoát. Trong số đó 42/111 cùng nhãn nhị phân với nguồn. Trong 69 bất đồng, hệ thống báo thiếu sâu 67 lần và nghiêng thân 2 lần. Cần xem lại ví dụ thiếu sâu ở giây 5,00 của `squat_diag_m1_6_7` và nghiêng thân ở giây 2,07 của `squat_diag_m4_5_7`. Nhãn nhị phân CFRep không xác định lỗi giải phẫu cụ thể. Khác biệt tiêu chí giữa hai bên có thể ảnh hưởng độ đồng thuận. Không tự sửa ngưỡng dựa trên tập kiểm thử.

Xem [CSV đối chiếu từng rep](doi_chieu_squat_cfrep.csv). Lọc `DISAGREE` để xem bất đồng, `MISSED` để xem bỏ sót, `EXTRA` để xem đếm dư và `UNASSESSABLE` để xem các cặp bị từ chối. Mốc tính theo giây từ đầu tệp. Mã lỗi là dự đoán của hệ thống.

## 4. Vì sao chưa thể nghiệm thu Chương 4

| Vấn đề kiểm chứng | Cần thay đổi trước khi công bố |
|---|---|
| Có 118 mục nhưng 88 mục tự quay đều đang chờ ghi hình, thiếu tệp tại đường dẫn khai báo. Chỉ 30/98 mục test có cache. Mục `S01_squat_90_side` vừa chờ quay vừa đánh dấu đã xác minh, có 2 rep trùng dữ liệu mẫu của test. | Tách số dự kiến khỏi số quan sát, không coi mốc sinh tự động là nhãn thật. Sao lưu trước khi tạo lại manifest. Công cụ gán nhãn phải kiểm tra tệp, thời lượng và người xác minh. Yêu cầu tối thiểu của đề cương là 80 video tự quay, thiết kế đầy đủ là 88. |
| 30/30 SHA-256 khớp. Nguồn gồm 15 CFRep, 2 QEVD, 7 KagglePushup và 6 PushUpBench. Có 7 clip mang nhãn development trong danh sách cũ. | Chọn nguồn theo kế hoạch. Tách clip phát triển, bài khác, clip không có nhãn rep và clip âm tính được xác nhận. Không coi mã băm là bằng chứng về nhãn. |
| 14/15 video nhóm Push-up có danh sách sự kiện trống. Toàn bộ 8 mốc nằm trên một clip, 33 dự đoán đều nằm trên các clip danh sách trống. | Không dùng F1 = 0 để kết luận khả năng chống đẩy. Xác nhận clip nào thực sự 0 rep, bổ sung nhãn thời gian từng rep cho các clip còn lại hoặc loại khỏi phép đo. |
| Bảng 4.2 gán mọi nhãn sai thành thiếu sâu. Các lỗi không có mẫu vẫn hiện 0. Mã báo cáo gộp rep bỏ sót vào “Không thể đánh giá”. | Chỉ dùng mã lỗi được người chấm xác nhận. Báo số mẫu, N/A cho lớp không đo được, tính Macro-F1 trên tiêu chí đủ nhãn. Phân biệt bỏ sót, từ chối, đếm dư và lỗi kỹ thuật. |
| Bảng 4.3–4.4 dùng cache tắt làm mượt MediaPipe và khóa mục tiêu tại `cache_landmarks.py:37`. Luồng thực bật làm mượt và khóa mục tiêu. | Dùng chung tiền xử lý, lưu phiên bản cấu hình, kiểm tra chênh lệch bằng cùng video qua cả hai đường. Đánh giá độ trễ đỉnh theo rep thay vì một cực tiểu toàn video. Chưa có căn cứ khẳng định cấu hình đề xuất luôn tốt nhất. |
| Bảng 4.5 gộp 3 video ngang với 27 video gắn chéo, kể cả góc trước và góc không rõ. Bảng 4.6 có 0 video ngoại lệ. Một khung bị từ chối cũng đủ làm video được tính từ chối đúng dù vẫn có rep được chấm. | Chỉ đối sánh cùng người, cùng bài, cùng lần thực hiện và hai góc đồng bộ. Đo ngoại lệ theo khoảng đã gán nhãn, tách tình huống không tập khỏi khuất khớp. Khi thiếu mẫu phải để N/A. |
| Bảng 4.7 gộp 360p, 720p, 1080p. Bản lưu 13,5 FPS, lần chạy lại 13,3 FPS trên 28.521 khung. | Tách theo độ phân giải. Đo từ lúc chụp đến khi vẽ, tốc độ khung hình thực nhận, độ trễ trung vị và P95. Các số từ cache chỉ phản ánh ước tính xử lý, chưa đo webcam. |

## 5. Kiểm thử đã thực hiện và thứ tự nghiệm thu

- Chạy `python -m unittest -v test_stage1_pipeline test_stage2_exercises test_stage3_manifest test_stage4_experiments test_annotation_tool`. Đạt 16/17. Lỗi duy nhất ở `test_stage3_manifest.py:26`, tổng số rep hiệu chuẩn khai báo 168 so với 176. Không bù 8 rep bằng nhãn giả.
- Các script `test_pipeline.py`, `test_pose_target.py`, `test_research.py`, `test_core_form.py`, `test_server_security.py` chạy thành công. Kiểm tra cú pháp JS qua được nhưng ghép hai lớp JS phát sinh lỗi khi chạy.
- Dùng FastAPI TestClient gửi một khung JPEG qua WebSocket ở mỗi chế độ, nhận 19 điểm hiển thị mỗi lần. Dùng 4 giây đầu clip `squat_diag_m1_6_7` lấy mẫu về 640×360, 10 FPS cho 5 lần upload. Cả 5 trả HTTP 200 và H.264 40 khung. Squat trả 2 rep chưa chấm do hai chân cho độ sâu 3D trái nhau. Chưa đo webcam vật lý và chưa xác thực 5 bài trên 5 video đúng động tác.
- Chạy lại `run_chapter4_experiments.py` với đầu ra tạm, mất khoảng 361 giây trong phiên này. JSON chỉ khác bảng hiệu năng. Việc tái lập xác nhận tính nhất quán của phép tính hiện có, chưa kiểm chứng tính đúng của nhãn.

**Thứ tự ưu tiên.** Khôi phục demo và kiểm thử xuyên suốt trước. Tiếp theo sửa giao thức nhãn, xem lại các rep bất đồng và quay thử một cặp góc cho mỗi bài. Sau khi xác minh quy trình, thu đủ tập hiệu chuẩn, khóa cấu hình, đánh giá trên người độc lập rồi mới chốt Chương 4. Lưu đủ các tệp mã mới vào Git và thử tái lập từ bản sao sạch.
