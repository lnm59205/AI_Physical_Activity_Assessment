# STREAK.FIT v2.2 — Báo cáo thực nghiệm và kiểm chứng hệ thống

**Mã nền** [`f75ac1c`](https://github.com/lnm59205/AI_Physical_Activity_Assessment/commit/f75ac1c43f5dc38aba8a525b4d9f12d205f59a2e).

**Phạm vi** Đếm và đánh giá squat, push-up với một camera. Số liệu nghiên cứu được lưu cùng lệnh tái lập.

## Phương pháp

- **Đối chứng squat.** Ba cấu hình dùng chung một lần trích xuất MediaPipe, cùng kích thước ảnh và nội suy `INTER_AREA`, bộ lọc 1€ và máy trạng thái. `legacy` chọn hoặc lấy trung bình trái–phải theo độ hiển thị với ngưỡng cứng. `softmax` thay bằng trọng số liên tục. `guarded` thêm xử lý xung không liên tục và giới hạn tốc độ góc. Phép so sánh thứ ba đo tác động gộp của hai lớp bảo vệ.
- **Đối chứng push-up.** Giữ nguyên góc ngưỡng **145°** và tỷ lệ lỗi **35%**. Cách mới ước tính thời gian dưới ngưỡng bằng nội suy tuyến tính qua hai mẫu liên tiếp. Khoảng mất điểm khớp hoặc cách mẫu trên **0,12 s** không được nối qua. Kiểm tra cùng chuỗi chuyển động tại 24, 30 và 60 FPS với 20 seed nhiễu mô phỏng.
- **Dữ liệu video thật.** Tập CFRep có nhãn từng lần lặp của giám khảo theo tiêu chí functional fitness. Tập con được chọn theo góc quay và người trước khi chạy mô hình. Hai clip có nhãn nguồn chồng khung hình được loại trước khi xem kết quả. Các đoạn QEVD được gán mốc kết thúc từ hình ảnh lấy mẫu mỗi 0,3 s, có một lượt gán nhãn. Phản hồi trong QEVD dùng để chọn đoạn. Chỉ đánh giá phát hiện lần lặp trên QEVD vì chưa có nhãn kỹ thuật đáng tin cậy cho từng lần. [CFRep và giao thức gán nhãn](https://github.com/lc-leonardo/CFRep), [bộ dữ liệu Qualcomm QEVD](https://www.qualcomm.com/developer/software/qevd-dataset)
- **Ghép sự kiện.** Ghép một-một theo thứ tự thời gian với dung sai **±0,45 s**. Thuật toán ưu tiên số cặp ghép nhiều nhất rồi mới tối thiểu hóa chênh lệch thời điểm. Báo cáo tách F1 phát hiện chu kỳ và F1 của lớp sai kỹ thuật. MAE đo sai số số lượng theo clip. Cờ hạn chế góc quay báo tại khung hình quan sát được và có thể hiện hướng dẫn trong giao diện.

## Kết quả trên video thật

Đã tải **20 video nguồn** và chạy **15 đoạn kiểm thử**. Trong đó có 9 clip CFRep với 111 lần lặp có nhãn, cùng 6 đoạn từ 5 phiên QEVD với 27 mốc kết thúc được gán từ hình ảnh. Hai clip CFRep bị loại là `squat_side_m2_9_3` và `squat_diag_w4_10_3`. Các lỗi nhãn nguồn được ghi trong danh sách thử.

| Dữ liệu và góc quay | Clip | Lần tham chiếu | Lần dự đoán | MAE | F1 phát hiện theo thời điểm |
| --- | ---: | ---: | ---: | ---: | ---: |
| CFRep squat ngang | 6 | 72 | 71 | 0,167 | 99,30% |
| CFRep squat chéo | 1 | 14 | 14 | 0,000 | 100,00% |
| CFRep squat chính diện | 2 | 25 | 25 | 0,000 | 64,00% |
| **CFRep squat tổng hợp** | **9** | **111** | **110** | **0,111** | **91,40%** |
| QEVD squat chính diện | 4 | 19 | 9 | 2,500 | 50,00% |
| QEVD push-up chính diện, gồm một đoạn âm tính | 2 | 8 | 9 | 0,500 | 94,12% |

**Cả ba cấu hình hợp nhất cho cùng MAE và F1 đếm trên sáu clip squat ngang.** Ở dung sai đã chọn, mỗi cấu hình ghép được 71/72 lần, bỏ sót một lần và không có lần thừa. Mẫu này chưa cho thấy Softmax hoặc bộ bảo vệ xung làm tăng độ chính xác đếm. Các mẫu có chồng chi nặng đã được mô tả từ trước cần được đánh giá tiếp với cùng điều kiện và nhãn từng lần lặp.

**Kết quả chấm kỹ thuật cần đọc theo bộ tiêu chí.** Trên CFRep, F1 của lớp *sai kỹ thuật* là **33,33%** (10 TP, 37 FP và 3 FN). Ví dụ, clip `squat_side_m1_12_0` có 12 lần được giám khảo tính hợp lệ theo quy tắc độ sâu và duỗi ở cuối, còn STREAK.FIT gắn `TORSO_LEAN` cho 8 lần theo luật riêng về góc thân. Độ phù hợp với nhãn giám khảo và khả năng phát hiện lỗi theo bộ tiêu chí STREAK.FIT cần được đánh giá bằng hai bộ nhãn tương ứng.

## Giải thích sai số

- **Squat chính diện hạ nông.** Ở đoạn `qevd_0013_squat`, người gán nhãn thấy 5 chu kỳ. Góc gối 2D nhỏ nhất hệ thống ghi là **171,5°**, trong khi vào pha hạ yêu cầu dưới **138°**. Hệ thống trả 0 lần. Cờ góc hạn chế xuất hiện ở **258/261 khung hình**. Đây là bằng chứng để hướng dẫn đổi góc khi chấm độ sâu.
- **Đếm đủ nhưng lệch mốc thời gian.** `squat_front_w4_12_0` có **12/12** lần theo tổng số. Mốc đầu do hệ thống xuất ở **1,50 s**, còn mốc nguồn là **2,00 s**. F1 ghép sự kiện trên hai clip chính diện CFRep thay đổi từ **12%** ở ±0,25 s lên **64%** ở ±0,45 s và **100%** ở ±0,75 s. Quy tắc ghép chính vẫn dùng ±0,45 s. Cần thống nhất cách xác định điểm cuối chu kỳ trước khi so thời gian giữa hệ thống và nguồn.
- **Đếm nhầm khi chuyển khỏi plank cẳng tay.** Clip âm tính `qevd_0019_pushup` phát sinh một lần hợp lệ ở **73,13 s**. Xem khung hình cho thấy người tập đang chuyển từ chống cẳng tay sang chống tay. Máy trạng thái vẫn ghi góc khuỷu tối thiểu **46,6°** và nhận chuyển động đó như một lần đẩy lên. Đây là một ca dương tính giả còn tồn tại.

## So sánh cách chấm võng lưng theo FPS

| FPS | Bỏ sót khi đếm khung hình | Bỏ sót khi tính theo thời gian |
| --- | ---: | ---: |
| 24 | 17/40 | 0/40 |
| 30 | 2/40 | 0/40 |
| 60 | 1/40 | 0/40 |

Hai cách không cảnh báo nhầm trên các mẫu chuẩn trong phép thử này. Kết quả trên các seed của hai kịch bản mô phỏng cho thấy lợi ích của cách tính theo thời gian. Hai đoạn QEVD có kết quả đếm giống nhau giữa hai cấu hình và chưa có nhãn võng lưng từng lần để kiểm chứng lợi ích đó trên video thật.

![Biểu đồ kết quả và đường góc của một ca bỏ sót](RESEARCH_FIGURE.png)

## Kiểm chứng trình duyệt và tải video

Qua Chrome headless, Intel UHD Graphics 610, tín hiệu đầu vào là video thật đưa qua thiết bị webcam giả lập ở **640×360, 30 FPS**. Thời gian khởi động là **9,91 s**. Sau khởi động, trong cửa sổ đo **12,07 s**, MediaPipe WebGL xử lý trung bình **26,2 FPS**, với **300 mẫu gần nhất**, p50 **36,1 ms** và p95 **39,8 ms**. Độ trễ được đo cho lời gọi MediaPipe trong trình duyệt. Trong cùng kiểm thử, API tải đoạn video 4 giây trả **HTTP 200** và xuất video phân tích. [Nhật ký kiểm thử](BROWSER_SMOKE_RESULTS.json)

Trước phép đo cuối, hai lần chạy không thu được đủ mẫu WebGL ổn định. Watchdog đã được tách khỏi lời gọi suy luận đang chờ, luồng WebSocket giữ tối đa một khung đang chờ phản hồi và khung JPEG giữ tỷ lệ gốc. Lần chạy cuối xác nhận đường WebGL và xử lý tải video hoạt động trong cấu hình mô tả. Chưa có phép đo camera vật lý trên thiết bị khác để suy rộng hiệu năng.

## Chấm lại theo thang đánh giá kỹ thuật

| Tiêu chí | Điểm v2.1 | Điểm v2.2 |
| --- | ---: | ---: |
| Đúng đề tài và phạm vi | 14/15 | 14/15 |
| Thiết kế và triển khai | 23/25 | 24/25 |
| Độ hoàn thiện hệ thống | 12/15 | 13/15 |
| Phương pháp và độ tin cậy | 21/35 | 25/35 |
| Báo cáo và tái lập | 8/10 | 9/10 |
| **Tổng** | **78/100** | **85/100** |

Điểm tăng nhờ đối chứng trên video độc lập, nhãn theo lần lặp, truy vết lỗi và kiểm chứng trên trình duyệt. Phần thực nghiệm còn bị giới hạn bởi chênh lệch tiêu chí kỹ thuật, số mẫu theo góc và độ chính xác trên video chính diện. Đây là thang đánh giá nội bộ đã dùng cho v2.1.

## Tái lập

```bash
python datasets_benchmark/fetch_research_data.py
python datasets_benchmark/build_research_manifest.py
python evaluate_research.py
python evaluate_sampling_rate.py
python render_research_figures.py
python test_pipeline.py
python test_parity_py_js.py
python test_research.py
```

Danh sách tải cố định bằng SHA-256 và kích thước. Tệp nhãn CFRep được ghim theo commit nguồn. Video nằm trong `research_data/` và có thể tải lại qua công cụ tái lập. Dữ liệu từng lần lặp, sai số đếm và đường góc theo thời gian nằm trong kết quả JSON.
