# STREAK.FIT — Kế hoạch hoàn thiện và nghiệm thu ĐATN

**Việc đầu tiên là khôi phục một phiên webcam Squat hoàn chỉnh.** Người tập mở `/demo`, chọn bài, bật camera, nhìn thấy khung xương, tập một rep và nhận kết luận có giải thích. Sau đó kiểm tra đủ năm bài và sửa quy trình đánh giá trước khi chỉnh bất kỳ ngưỡng nào.

Kế hoạch này cụ thể hóa [kế hoạch phát triển](dev_plan.md) và [đề cương](de_cuong_plan.md) sau [đợt rà soát hệ thống](danh_gia_he_thong_hien_tai.md). Các đường dẫn mã bên dưới tính từ [streakfit-v2.2](../streakfit-v2.2/). Mọi ô kiểm là công việc dự kiến.

## 1. Lịch thực hiện đề xuất

Ước tính cho một người triển khai chính, tính theo ngày làm việc. Lịch quay phụ thuộc tình nguyện viên, thiết bị và thời gian kiểm tra nhãn. Có thể chuẩn bị nguồn video và đặt lịch quay từ tuần đầu.

| Mốc | Thời lượng dự kiến | Phụ thuộc | Sản phẩm để kiểm tra |
|---|---:|---|---|
| M0. Lưu trạng thái ban đầu | 0,5 ngày | Làm đầu tiên | Bản sao nhãn, cấu hình, kết quả và danh sách tệp mới |
| M1. Khôi phục webcam và thẻ rep | 1–2 ngày | M0 | Phiên demo chạy đủ 5 bài, có kiểm thử giao diện |
| M2. Sửa nhãn và phép đo | 2–3 ngày | M0, có thể làm song song M1 | Dữ liệu tách nguồn, kiểm thử mốc thời gian và báo cáo đối chứng |
| M3. Kiểm soát nhận nhầm và chấm sai | 3–5 ngày | M1 và M2 | Các ca hồi quy và danh sách nguyên nhân bất đồng |
| M4. Quay thử, hiệu chuẩn và thu dữ liệu | 1–2 tuần dự kiến | Quy trình nhãn M2, chạy thử sau M3 | Video đồng bộ, nhãn độc lập và cấu hình đã khóa |
| M5. Nghiệm thu và Chương 4 | 2–3 ngày sau khi đủ nhãn | M4 | Kết quả tái lập, báo cáo giới hạn và kịch bản bảo vệ |

**Phân công.** Phần lập trình gồm M0–M3, công cụ kiểm tra dữ liệu, tự động hóa M5 và tổng hợp kết quả. Minh cùng người tham gia chuẩn bị hai camera, quay thật và xem lại nhãn. Người đánh giá độc lập xem video gốc trước khi xem dự đoán của hệ thống. Nếu chưa thu đủ dữ liệu, vẫn có thể hoàn thành và trình diễn M1–M3.

## 2. M0 — Bảo toàn mã và dữ liệu

- [ ] Ghi mã Git, tệp đã sửa và tệp chưa được theo dõi. Sao lưu riêng manifest, nhãn thủ công, cấu hình, kết quả Chương 4 và [CSV đối chiếu gốc](doi_chieu_squat_cfrep.csv). Không ghi đè khi tái tạo dữ liệu.
- [ ] Chạy bộ kiểm thử ở mục 8 và tái hiện lỗi khởi tạo bằng hai lớp JS thật. Lưu trạng thái trước sửa, bao gồm lỗi 168/176 rep hiệu chuẩn và lỗi `attachMedia`.
- [ ] Chọn một tập video phát triển cố định và lưu mã băm, thời gian xử lý, số rep đạt/lỗi/chưa chấm cùng sự kiện từng rep. Đưa các lần chạy sau vào thư mục riêng.

**Đạt khi** có thể so sánh trước và sau từng thay đổi mà không làm mất nhãn hoặc sửa dữ liệu gốc.

## 3. M1 — Làm cho webcam hoạt động xuyên suốt

- [ ] Sửa `public/core/ws_studio_engine.js`, `public/core/ui_adapter.js` và `public/app.js`. Thống nhất cách gắn video/canvas, lấy thông tin bài tập, đặt lại phiên và xử lý mất kết nối. Khi Python chưa sẵn sàng, hiển thị lỗi rõ ràng và cho kết nối lại. Giữ nguyên thuật toán chấm trong mốc này.
- [ ] Dùng ID bài tập ổn định từ `server/video_processor.py` và WebSocket. Tách tên hiển thị khỏi ID. Sửa lỗi dùng `assessStatus` trước khai báo và bỏ cách quy mọi bài về Squat hoặc Push-up.
- [ ] Dùng thông tin góc và mã lỗi do Python trả về. Đếm riêng đạt, lỗi và chưa chấm. Khi chưa có rep đủ điều kiện, trả `null` và hiển thị “Chưa đủ dữ liệu” thay cho 100%.
- [ ] Kiểm tra tỷ lệ hình khi webcam không xuất đúng 16:9, ảnh phản chiếu, thời điểm vẽ xương và việc xóa xương cũ. Không kéo giãn hình trước khi đo góc. Bỏ kết quả đến muộn từ phiên hoặc bài trước.

| Bài | Dữ liệu cần hiện trên thẻ | Lỗi mục tiêu |
|---|---|---|
| Squat | Độ sâu hông so với gối, góc gối, độ nghiêng thân và tiêu chí quan sát được | Thiếu sâu, nghiêng thân, chụm gối, nhấc gót |
| Push-up | Góc khuỷu nhỏ nhất, độ lệch trục vai–hông–cổ chân | Thiếu sâu, võng hông, nhổng hông |
| Sit-up | Biên độ gập thân và độ dịch chuyển bàn chân | Thiếu biên độ, nhấc chân |
| Pike Push-up | Góc khuỷu và góc hông | Thiếu sâu, mất tư thế chữ V |
| Good Morning | Góc gập hông và góc gối | Thiếu biên độ, khuỵu gối quá mức |

**Đạt khi** kiểm thử trên trình duyệt qua đủ 15 tổ hợp bài × kết luận với dữ liệu kiểm soát, không lỗi JS, không nhân đôi thẻ. Kiểm tra riêng luồng webcam → WebSocket → Python → canvas bằng video phát lại. Đổi bài, reset, tắt/bật, mất mạng và chuyển sang video đều không làm lưu nhầm rep. Từng bài upload xuất được H.264 và tua đúng thời điểm. Ghi riêng kết quả camera vật lý ở M4.

## 4. M2 — Sửa phép đo trước khi tối ưu lõi

- [ ] Trong `datasets_benchmark/build_ground_truth_manifest.py`, đọc theo định nghĩa của từng nguồn. Với CFRep, giữ `time_sec` làm `t_end`, lấy `t_start` từ nhãn gốc khi có. Không tự sinh đỉnh hoặc cộng 0,6 giây. Thời điểm không có dữ liệu phải được đánh dấu thiếu.
- [ ] Tách nhãn nhị phân, nhãn mã lỗi, nhãn chưa được gán và clip đã xác nhận không có rep. Không quy tất cả no-rep về thiếu sâu. Không biến góc trước hoặc không rõ thành 45°. Giữ lại nguồn, nhóm dữ liệu gốc, người tập và mức độ xác minh.
- [ ] Trong `server/annotation_api.py`, chặn xác minh tệp chưa quay, mốc ngoài thời lượng, mã lỗi sai bài và rep chồng thời gian. Tách nhãn máy đề xuất khỏi bản đã kiểm tra. Kiểm tra `S01_squat_90_side` trước khi xử lý hai rep nghi là dữ liệu thử.
- [ ] Tách số rep dự kiến khỏi số đã quan sát. Kiểm thử 176 rep trên thiết kế quay mẫu, kiểm tra tính hợp lệ của nhãn thật riêng. Không thêm 8 rep giả để làm xanh kiểm thử.
- [ ] Trong `run_chapter4_experiments.py`, tách bỏ sót, đếm dư, từ chối chấm và sai kỹ thuật. Ghép một-một ở ±0,5 giây. Công bố số mẫu từng mã lỗi, trả N/A khi không đo được. Nếu thiếu video, xuất báo cáo sơ bộ ghi rõ mẫu thiếu và ngăn xuất bản nghiệm thu.
- [ ] Dùng chung các bước xử lý điểm khớp giữa webcam, video và cache. Lưu mã băm video, mô hình và cấu hình, chế độ làm mượt, khóa đối tượng, FPS và kích thước ảnh. Kiểm tra sai khác qua hai đường trên cùng chuỗi khung hình trước khi làm thí nghiệm loại bỏ thành phần.

**Đạt khi** dùng dự đoán cũ và mốc gốc trên 15 clip CFRep tái lập 156 cặp khớp, 28 bỏ sót, 3 dư, F1 sự kiện 0,910. Đây là phép kiểm tra mã tính điểm. Khi thay đổi lõi, lưu kết quả mới riêng. Không dùng F1 này để kết luận độ chính xác chấm tư thế.

## 5. M3 — Cải thiện độ tin cậy của lõi

| Việc cần làm | Ca kiểm thử bắt buộc | Điều kiện nghiệm thu |
|---|---|---|
| Khóa người tập trong `server/app.py`, `core_ai/pose_detector.py` và `core_ai/engine.py` | Người khác đi ngang, người chính rời khung, hai người đổi chỗ, mất dấu giữa rep | Không nối hai người thành một rep. Sau mất dấu dài phải xác nhận lại. Giữ các rep đã hoàn tất. |
| Kiểm tra tư thế ban đầu trước FSM | Phát lại đoạn Squat 4 giây từng gây 2 rep Sit-up và 2 rep Good Morning. Thử thêm đi lại, cúi nhặt đồ và chuyển tư thế | Không cộng rep ở ca chọn nhầm rõ ràng. Với ca khó phân biệt, yêu cầu kiểm tra tư thế. Giữ ca đối chứng Good Morning thật có lỗi khuỵu gối. |
| Xử lý thiếu quan sát trong `core_ai/occlusion_gate.py` và bộ chấm | Che cổ chân, khuỷu, gối tại đáy hoặc đỉnh, ra biên, khôi phục sau mất dấu | Không kết luận đạt khi thiếu bằng chứng bắt buộc. Ghi lý do. Nếu chưa xác định được chu kỳ thì không tạo rep giả. |
| Chấm nhiều lỗi trên cùng rep | Rep vừa thiếu sâu vừa nghiêng thân, rep có một tiêu chí khuất | Trả danh sách mã lỗi, tiêu chí chưa quan sát và lý do. Chỉ tăng tổng số rep một lần. Chụm gối chỉ xét ở góc chéo đủ quan sát theo đề cương. |

### Điều tra 69 trường hợp Squat bất đồng

1. Lọc `DISAGREE` trong [CSV](doi_chieu_squat_cfrep.csv). Có 67 lần báo thiếu sâu gồm 32 chính diện, 31 ngang và 4 chéo. Hai lần còn lại báo nghiêng thân ở góc chéo.
2. Tạo đoạn xem lại từng rep có mốc thời gian, video gốc, bản gắn xương, khung đáy, độ nhìn thấy và nguồn đo 2D/3D. Bắt đầu với `squat_diag_m1_6_7` ở 5,00 giây và `squat_diag_m4_5_7` ở 2,07 giây.
3. Xem lại cả mẫu đồng thuận, bỏ sót và chưa chấm. Phân loại nguyên nhân theo mốc thời gian, vị trí khớp, góc quay, tiêu chí khác nhau hoặc thiếu bằng chứng. Ghi rõ trường hợp chưa phân xử được.
4. Chỉ sửa ngưỡng bằng dữ liệu hiệu chuẩn. Các clip đã dùng để phân tích lỗi phải được công bố là dữ liệu chẩn đoán nếu chúng ảnh hưởng thiết kế. Báo cả lỗi bỏ lọt và lỗi báo nhầm, kèm tỷ lệ từ chối.

**Đạt khi** có bảng trước/sau theo từng bài, từng góc và từng lỗi có nhãn. Mỗi thay đổi đều có ca kiểm thử tái hiện lỗi cũ và ca đối chứng để bảo vệ hành vi đúng. Không chọn cấu hình chỉ vì từ chối nhiều hơn làm điểm trên số rep còn lại tăng.

## 6. M4 — Quay thử và khóa dữ liệu

- [ ] Chuẩn bị hai máy quay đồng bộ 90° và 45°, 1280×720 ở 30 FPS. Mỗi luồng được phân tích độc lập bằng một camera. Ghi mã người ẩn danh, mã cặp video và mốc đồng bộ. Có sự đồng ý của người tham gia và giữ video gốc riêng tư.
- [ ] Quay thử S01 với 5 bài, mỗi bài 2 góc. Kiểm tra đủ toàn thân, độ bám vai–hông–gối–cổ chân, đồng bộ thời gian, xuất file, gán nhãn và phát lại. Chỉ tính 10 video thử vào hiệu chuẩn khi đúng giao thức cuối cùng.
- [ ] Gán nhãn từ video gốc trước khi mở dự đoán. Kiểm tra chéo các trường hợp mơ hồ và một mẫu của từng bài. Cùng một lần tập quay hai góc là hai quan sát của một rep thực, phải giữ liên kết khi phân tích.

| Nhóm | Kế hoạch | Mục đích |
|---|---:|---|
| S01–S02 | 20 video, 176 lượt rep theo góc quay | Chỉnh ngưỡng, sau đó lưu phiên bản và khóa cấu hình |
| S03–S08 cho hai bài chính, S03–S06 cho ba bài mở rộng | 48 video, 432 lượt rep theo góc quay | Đánh giá trên người ngoài nhóm hiệu chuẩn |
| Ngoại lệ | 20 video | Che khớp, ra biên, chính diện, không tập. Ghi mã người thật đã ẩn danh để kiểm soát trùng người |
| Công khai | 15 Squat và 15 Push-up có nhãn phù hợp | Đối chứng ngoài miền theo nguồn, kiểm tra SHA-256 |

**Rủi ro nguồn công khai.** Trong `validation_manifest.json` hiện có 10 clip CFRep Squat giữ riêng theo clip và 2 clip QEVD Push-up thuộc nhóm phát triển, chỉ một clip có mốc rep. Cần tìm thêm clip hợp lệ từ nguồn đã chốt và kiểm tra độc lập. Nếu không đủ, báo số thực có, giới hạn và sai lệch so với đề cương. Không đưa lại Kaggle hoặc PushUpBench để bù số lượng.

**Đạt khi** đủ thiết kế 88 video tự quay và 30 công khai, chia 20 hiệu chuẩn và 98 kiểm thử, hoặc ghi rõ từng phần còn thiếu so với thiết kế và mức tối thiểu 80 video tự quay. Không tự coi việc đạt tối thiểu là đã đủ 118 video.

## 7. M5 — Đo thực tế, viết Chương 4 và bàn giao

- [ ] **Bảng 4.1–4.2 và Hình 4.1.** Báo MAE, Exact, OBO, Precision/Recall/F1 sự kiện, độ phủ đánh giá, ma trận nhầm lẫn và F1 từng lỗi đủ nhãn. Tách tự quay và công khai.
- [ ] **Bảng 4.3–4.4 và Hình 4.2.** Chạy 5 cấu hình theo kế hoạch trên cùng đầu vào. Đo độ rung, độ trễ và hụt biên độ theo từng rep, số đếm dư trên 100 rep. Giữ cả kết quả mà EMA hoặc tín hiệu thô tốt hơn.
- [ ] **Bảng 4.5–4.6.** So sánh đúng cặp cùng người, bài và rep ở hai góc. Đo tỷ lệ từ chối và đoán sai theo khoảng ngoại lệ đã gán nhãn. Với đoạn không tập, báo số rep giả.
- [ ] **Bảng 4.7.** Đo riêng 640×360 và 720p trên máy bảo vệ. Dùng mã khung hình để đo từ chụp đến vẽ, FPS thực nhận, trung vị và P95, khung bỏ qua, thời gian suy luận và xử lý toán học. Ghi lại trường hợp xương trễ hoặc nhảy người. Không lấy FPS từ cache thay cho camera.
- [ ] **Bàn giao.** Cập nhật README và mô tả demo về một lõi Python, 5 bài, 2 chế độ. Thử cài từ bản sao sạch, bảo đảm có đủ mã mới. Lưu lệnh tái lập, phiên bản, số liệu, giới hạn, video mẫu được phép sử dụng và kịch bản trình diễn mất dấu rồi khóa lại.

## 8. Bộ lệnh kiểm tra hiện có

Chạy từ thư mục mã trong PowerShell. Các kiểm thử giao diện xuyên suốt và các ca chọn nhầm bài ở M1, M3 cần được bổ sung ngoài bộ lệnh này.

```powershell
Set-Location streakfit-v2.2
python -m unittest -v test_stage1_pipeline test_stage2_exercises test_stage3_manifest test_stage4_experiments test_annotation_tool
python test_pipeline.py
python test_pose_target.py
python test_research.py
python test_core_form.py
python test_server_security.py
node --check public/app.js
node --check public/core/ws_studio_engine.js
node test_studio_live.mjs
```

Khi đã sao lưu dữ liệu, chạy đối chứng vào thư mục mới để giữ nguyên kết quả cũ.

```powershell
$runDir = Join-Path $env:TEMP ("streakfit-review-" + [guid]::NewGuid().ToString())
python run_chapter4_experiments.py --out-dir $runDir
```

**Quy tắc chốt kết quả.** Ghi rõ bài kiểm thử đã chạy, môi trường, mức độ phủ và việc còn thiếu. Nếu đã xem kết quả kiểm thử rồi sửa thuật toán, đánh dấu vòng đó là thăm dò và dành dữ liệu độc lập mới cho đánh giá cuối.
