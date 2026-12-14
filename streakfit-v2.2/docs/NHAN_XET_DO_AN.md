# Nhận xét đồ án tốt nghiệp STREAK.FIT

**Ngày đánh giá** 07/12/2026  
**Phiên bản được đánh giá** [`fdeb875`](https://github.com/lnm59205/AI_Physical_Activity_Assessment/commit/fdeb8758be956665e5767835c8e13082cbc41771)  
**Điểm đề xuất** **6,8/10** theo thang đánh giá kỹ thuật và thực nghiệm ở cuối tài liệu.

## 1. Hướng đề tài và mức độ phù hợp

STREAK.FIT phù hợp với đề án tốt nghiệp ngành Công nghệ thông tin theo hướng **ứng dụng thị giác máy tính để đánh giá kỹ thuật tập luyện qua camera đơn**. Trong phạm vi hiện tại, hệ thống đếm số lần lặp và phát hiện một số lỗi kỹ thuật của **squat** và **push-up**.

MediaPipe BlazePose cung cấp các điểm mốc cơ thể. Phần triển khai của đồ án gồm lọc tín hiệu, tính góc khớp, theo dõi các pha của động tác bằng máy trạng thái, áp dụng ngưỡng kỹ thuật và phản hồi cho người tập. Dashboard, xếp hạng và AI Coach hỗ trợ trải nghiệm sử dụng. [Báo cáo đồ án](https://github.com/lnm59205/AI_Physical_Activity_Assessment/blob/fdeb8758be956665e5767835c8e13082cbc41771/docs/BAO_CAO_DO_AN_KHOA_HOC.md), [bài báo BlazePose](https://arxiv.org/abs/2006.10204)

Cách diễn đạt sát với phạm vi khi bảo vệ là **«Xây dựng và đánh giá hệ thống đếm số lần lặp và phát hiện lỗi kỹ thuật squat, push-up theo thời gian thực bằng thị giác máy tính»**. Nếu giữ tên đề tài hiện tại, nên nêu rõ hai bài tập trong phần mục tiêu và giới hạn nghiên cứu.

## 2. Tình trạng hệ thống

**Lõi Python hoạt động trên các tình huống đã kiểm thử.** Cả 10 kiểm thử lõi đều đạt khi chạy lại. Benchmark Python tái lập sai số tuyệt đối trung bình **0 lần lặp mỗi kịch bản**, với tổng số lần lặp đúng ở cả 11 kịch bản mô phỏng. Các chuỗi điểm khớp được tạo sẵn, nên phép thử này kiểm tra thuật toán xử lý điểm khớp. Độ chính xác của toàn bộ luồng từ hình ảnh camera vẫn cần được đo trên video người tập. [Kiểm thử lõi](https://github.com/lnm59205/AI_Physical_Activity_Assessment/blob/fdeb8758be956665e5767835c8e13082cbc41771/test_pipeline.py), [báo cáo benchmark](https://github.com/lnm59205/AI_Physical_Activity_Assessment/blob/fdeb8758be956665e5767835c8e13082cbc41771/docs/BENCHMARK_REPORT.md)

**Hai lõi xử lý cho kết quả khác nhau ở 3/11 kịch bản.** Phép đối chiếu đưa cùng chuỗi điểm khớp mô phỏng vào lõi Python và JavaScript, sử dụng bộ lọc của từng lõi. Kết quả dưới đây là số lần lặp **hợp lệ / sai kỹ thuật**. Khác biệt đáng chú ý nhất là JavaScript chấp nhận cả hai lần push-up võng lưng trong tình huống mô phỏng này. [Lõi squat Python](https://github.com/lnm59205/AI_Physical_Activity_Assessment/blob/fdeb8758be956665e5767835c8e13082cbc41771/exercises/squat.py), [lõi push-up Python](https://github.com/lnm59205/AI_Physical_Activity_Assessment/blob/fdeb8758be956665e5767835c8e13082cbc41771/exercises/pushup.py), [lõi JavaScript](https://github.com/lnm59205/AI_Physical_Activity_Assessment/blob/fdeb8758be956665e5767835c8e13082cbc41771/public/core/pose_engine.js)

| Kịch bản mô phỏng | Python | JavaScript |
| --- | ---: | ---: |
| Squat hạ nông | 0 / 3 | 0 / 0 |
| Squat chụm gối | 0 / 3 | 0 / 0 |
| Push-up võng lưng | 0 / 2 | 2 / 0 |

**Luồng demo còn thiếu bằng chứng kiểm chứng đầu-cuối.** Cả 11 video mẫu mà API liệt kê đều vắng trong bản làm việc dùng để đánh giá. Gọi trực tiếp hàm phân tích cho mẫu đầu tiên trả về mã 404. Kiểm thử backend qua HTTP bị kẹt ở bước khởi tạo kết nối loopback trong môi trường đánh giá, vì vậy webcam, tải video và phân tích video đầu-cuối chưa được xác nhận trong lần kiểm tra này. [API video mẫu](https://github.com/lnm59205/AI_Physical_Activity_Assessment/blob/fdeb8758be956665e5767835c8e13082cbc41771/server/app.py#L637), [mẫu khai báo nhãn](https://github.com/lnm59205/AI_Physical_Activity_Assessment/blob/fdeb8758be956665e5767835c8e13082cbc41771/datasets_benchmark/ground_truth.example.json)

## 3. Độ tin cậy của kết quả thực nghiệm

- **Chỉ số đếm và chỉ số kỹ thuật trả lời hai câu hỏi khác nhau.** Benchmark báo cáo F1 **95,24%** bằng cách so tổng số lần hợp lệ và sai trong từng clip. Nếu một lần hợp lệ và một lần sai bị chấm nhầm theo hai chiều, tổng theo clip vẫn có thể khớp. Cần ghép lần lặp dự đoán với nhãn theo thời điểm trước khi tính Precision, Recall và F1 theo từng lần lặp. [Cách tính chỉ số](https://github.com/lnm59205/AI_Physical_Activity_Assessment/blob/fdeb8758be956665e5767835c8e13082cbc41771/evaluate_benchmark.py#L367)
- **Nhãn mô phỏng cần được kiểm tra bằng chính hình học của dữ liệu.** Chuỗi gắn nhãn «push-up hạ nông» có góc khuỷu nhỏ nhất khoảng **73,5°** trước khi thêm nhiễu, đạt ngưỡng độ sâu tối đa **98,5°** trong mã. Hai lần lặp được chấm hợp lệ trong mẫu này cho thấy nhãn mâu thuẫn với ngưỡng độ sâu của hệ thống. [Mã tạo benchmark](https://github.com/lnm59205/AI_Physical_Activity_Assessment/blob/fdeb8758be956665e5767835c8e13082cbc41771/evaluate_benchmark.py#L155), [ngưỡng trong lõi Python](https://github.com/lnm59205/AI_Physical_Activity_Assessment/blob/fdeb8758be956665e5767835c8e13082cbc41771/exercises/pushup.py#L330)
- **Hiệu chỉnh tỷ lệ ảnh đưa tọa độ về cùng thang đo trên mặt phẳng ảnh.** Góc 2D vẫn có thể thay đổi theo hướng đặt camera. Cần đối chiếu với nhãn tham chiếu ở từng góc quay trước khi kết luận về độ ổn định của phép đo. [Hình học trong mã](https://github.com/lnm59205/AI_Physical_Activity_Assessment/blob/fdeb8758be956665e5767835c8e13082cbc41771/core_ai/geometry.py), [hệ tọa độ MediaPipe](https://developers.google.com/edge/mediapipe/solutions/vision/pose_landmarker#task-output)
- **Mục tiêu 60 FPS và độ trễ khoảng 16 ms cần số đo trình duyệt.** Bảng hiệu năng trong repo còn trống ở hàng WebGL. Các số đo CPU dùng khung hình thử, vì vậy chỉ nên diễn giải theo điều kiện đo đó. [Báo cáo benchmark](https://github.com/lnm59205/AI_Physical_Activity_Assessment/blob/fdeb8758be956665e5767835c8e13082cbc41771/docs/BENCHMARK_REPORT.md), [mã đo hiệu năng](https://github.com/lnm59205/AI_Physical_Activity_Assessment/blob/fdeb8758be956665e5767835c8e13082cbc41771/evaluate_benchmark.py#L418)

## 4. Điểm đánh giá

| Tiêu chí | Điểm | Căn cứ |
| --- | ---: | --- |
| Đúng đề tài và phạm vi | 14/15 | Bài toán phù hợp ngành CNTT, với hai bài tập cụ thể có thể kiểm thử. |
| Thiết kế và triển khai kỹ thuật | 20/25 | Có bộ lọc, máy trạng thái và luật có thể giải thích. Kết quả Python và JavaScript còn lệch. |
| Độ hoàn thiện của hệ thống | 12/15 | Có các luồng webcam và tải video trong mã. Lõi Python vượt qua kiểm thử, còn thiếu video để tái hiện luồng demo có sẵn. |
| Phương pháp thực nghiệm và độ tin cậy | 15/35 | Tái lập được benchmark mô phỏng. Nhãn, cách tính F1 và bằng chứng trên người tập thật còn hạn chế. |
| Báo cáo và khả năng tái lập | 7/10 | Có đặc tả, kịch bản và lệnh chạy. Một số kết luận về hiệu năng và độ chính xác cần giới hạn theo số liệu hiện có. |
| **Tổng** | **68/100** | **6,8/10** |

Thang điểm ưu tiên bằng chứng thực nghiệm vì đầu ra chính của đồ án là đánh giá kỹ thuật tập luyện. Điểm này được tính theo tiêu chí đề xuất trong tài liệu và chưa đối chiếu với thang chấm chính thức của trường.

## 5. Ưu tiên trước khi bảo vệ

1. **Đồng nhất cách chấm giữa Python và JavaScript.** Dùng cùng các kịch bản hồi quy để kiểm tra cả số lần lặp, trạng thái hợp lệ và loại lỗi. Ưu tiên ba kịch bản đang cho kết quả khác nhau.
2. **Đánh giá trên video thật có nhãn từng lần lặp.** Thu video của nhiều người ở các góc quay đã công bố. Ghi thời điểm, nhãn hợp lệ và loại lỗi cho từng lần lặp. Báo cáo sai số đếm và Precision/Recall/F1 theo bài tập và góc máy, kèm số mẫu.
3. **Đo trên máy sẽ dùng để bảo vệ.** Xác nhận luồng webcam và video mẫu, ghi cấu hình máy, độ phân giải, FPS xử lý thực tế và độ trễ p50/p95. Đồng bộ các kết luận trong báo cáo với điều kiện đo.
