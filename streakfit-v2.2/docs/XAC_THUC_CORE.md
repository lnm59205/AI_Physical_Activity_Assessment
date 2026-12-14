# Xác thực lõi STREAK.FIT và cải tiến neo cổ tay

**Mốc đối chiếu** [STREAK.FIT v2.2 trên GitHub](https://github.com/lnm59205/AI_Physical_Activity_Assessment/commit/ca194a6f40c7fe033ed96014806ab9e4929aa0c3). Bản thử nghiệm trong workspace bổ sung kiểm soát chuyển tay ở góc chính diện và quy trình gán nhãn từng lỗi.

## Kiểm chứng cải tiến

Trên clip QEVD 0019, động tác chuyển từ chống cẳng tay sang chống tay từng được cộng một lần push-up. Cổ tay bên trái đi xa khoảng một bề rộng vai trong chu kỳ này. Ngưỡng cũ tính độ trôi theo kích thước khung hình và bỏ qua một dịch chuyển lớn tương đối so với người tập.

Cải tiến ghi bề rộng vai chiếu trên ảnh tại lúc bắt đầu hạ. Nếu cổ tay dịch quá 30% khoảng đó liên tục từ 0,10 giây, core hủy chu kỳ và yêu cầu giữ tay cố định. Cơ chế dùng đơn vị thời gian và bỏ qua những đoạn mất dấu dài hơn 0,12 giây. Đây là tham số thực nghiệm của hệ thống.

| Đoạn QEVD | Tham chiếu | Neo cũ | Neo mới |
| --- | ---: | ---: | ---: |
| 0009, push-up chính diện | 8 lần | 8 | 8 |
| 0019, chuyển khỏi plank cẳng tay | 0 lần | 1 | 0 |

Hai cấu hình dùng cùng luồng video và điểm khớp, cùng chế độ tính thời gian võng lưng. Clip 0019 là ca đã dùng để phân tích nguyên nhân, vì vậy kết quả là bằng chứng hồi quy cho lỗi đã biết. Đối chiếu thêm trên điểm khớp đã lưu của bốn clip QEVD cho thấy Python và JavaScript khớp số lần và mã lỗi của bản mới. Trong đối chiếu đó, điểm mốc mũi không được lưu. Kiểm thử hồi quy vẫn có một lần chống đẩy quỳ gối được chấm hợp lệ ở clip 0154. [Kết quả bật/tắt neo mới](WRIST_GUARD_RESULTS.json), [kết quả chạy lại hai lõi trên điểm khớp](WRIST_REPLAY_PARITY.json)

```bash
python evaluate_research.py --wrist-ablation --clip qevd_0009_pushup --clip qevd_0019_pushup --output docs/WRIST_GUARD_RESULTS.json
python test_research.py
python test_pipeline.py
python test_parity_py_js.py
```

## Chấm kỹ thuật độc lập

`review_technique.py` tạo phiếu gồm mốc thời gian và rubric nhưng ẩn nhãn kỹ thuật tham chiếu và kết quả của core. Tốt nhất dùng người tập ngoài tập dùng để chỉnh ngưỡng. Cung cấp một bản phiếu cho mỗi người chấm, dùng mã người chấm khác nhau, và điền mỗi lỗi là `present`, `absent` hoặc `unobservable`. Các góc độ trong rubric mô tả phép đo của STREAK.FIT trên ảnh; độ chính xác giải phẫu cần tham chiếu riêng.

```bash
python review_technique.py prepare --output datasets_benchmark/annotation_work/technique_review_template.json
python review_technique.py score review_a.json review_b.json --results docs/RESEARCH_RESULTS.json --output docs/TECHNIQUE_REVIEW_RESULTS.json
```

Có thể chọn tập độc lập bằng cách dùng cùng tùy chọn `--manifest` trước lệnh con `prepare` hoặc `score`. Khi chạy benchmark, truyền cùng tệp manifest để giữ nhất quán khung thời gian. Phiếu dùng mốc kết thúc tham chiếu có sẵn và dùng để chấm từng loại lỗi. Khả năng tự phát hiện lần lặp tiếp tục được chấm bằng benchmark theo thời gian.

Kết quả xuất mức đồng thuận và Cohen’s kappa theo lỗi và góc quay. F1 so mã lỗi chính của core với các nhãn đồng thuận trên lần lặp tham chiếu. Các nhãn bất đồng và không quan sát được xuất riêng để thảo luận hoặc đổi góc. Số lần dự đoán thừa nằm trong phần đánh giá phát hiện lần lặp của benchmark. Chưa có phiếu đã chấm của hai người, nên chưa có F1 chấm kỹ thuật theo quy trình này.

## Điểm hiện tại và mốc nâng điểm

Bản v2.2 trên GitHub là **8,5/10**. Bản thử nghiệm trong workspace là **8,6/10** theo cùng thang. Điểm thực nghiệm tăng từ 25 lên 26 trên 35 nhờ đối chiếu trực tiếp với một ca dương tính giả đã tái hiện. Mốc **9,0–9,2/10** phụ thuộc kết quả gán nhãn độc lập và hiệu quả thực tế trên người, góc quay mới. Đây là mục tiêu theo thang đánh giá của dự án, còn điểm chính thức thuộc hội đồng.
