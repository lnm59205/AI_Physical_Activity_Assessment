# Kiểm chứng lỗi theo rep và tái lập huấn luyện

## Cơ chế hiện tại và phạm vi huấn luyện

Ứng dụng chạy theo chuỗi **video → 33 điểm khớp MediaPipe → lọc nhiễu → phát hiện chu kỳ rep → chấm theo luật → trả kết quả**. Webcam ưu tiên MediaPipe trong trình duyệt. Khi dùng WebSocket dự phòng hoặc tải video lên, máy chủ chạy lõi Python. Hai đường dùng cùng bộ tham số. Người dùng chọn bài tập để lõi nạp bộ đánh giá squat hoặc push-up.

| Bài tập | Đo để tìm chu kỳ | Luật chấm chính |
| --- | --- | --- |
| Squat | Góc hông–gối–cổ chân trên ảnh 2D | Góc gối nhỏ nhất không vượt 98,5° để đạt độ sâu và phải trở lại ít nhất 145° để chốt chu kỳ. Lõi kiểm tra nghiêng thân và chụm gối khi đáp ứng điều kiện quan sát. |
| Push-up | Góc vai–khuỷu–cổ tay trên ảnh 2D | Góc khuỷu nhỏ nhất không vượt 98,5° và phải trở lại ít nhất 142°. Lõi kiểm tra trục vai–hông–chân khi đủ dữ liệu và hủy rep hiện tại khi cổ tay trượt đủ ngưỡng. |

Lõi ghi riêng số rep đạt và số rep sai. Với buổi đã có rep đạt, điểm tổng dùng 65% tỷ lệ rep đạt và 35% chất lượng trung bình của các rep đạt. Chất lượng được tính từ độ sâu, tư thế và đối xứng theo công thức có sẵn. Cảnh báo góc quay hiện áp dụng ở cấp khung hình trong giao diện. Trạng thái bỏ ngỏ cho cả rep là phần cần phát triển riêng.

Mô hình chấm squat theo rep và phương án chọn bộ phát hiện theo góc hiện chạy ở lệnh thử nghiệm. Chọn 2D cho góc ngang và 3D cho góc chính diện hoặc chéo đạt F1 phát hiện 0,9407 trong đối chứng giữ riêng từng người. Đây là phép đo thời điểm phát hiện rep. Random Forest của push-up hiện học nhãn đúng/sai của cả clip.

Hướng huấn luyện tiếp là giữ MediaPipe và bộ phát hiện chu kỳ làm đầu vào, rồi huấn luyện bộ chấm kỹ thuật cho từng rep. Với push-up, ưu tiên nhãn hạ chưa đủ sâu, võng hông và chống gối. Mỗi rep cần mã người tập, góc quay, thời điểm bắt đầu và kết thúc, cùng nhãn có lỗi, không có lỗi hoặc không quan sát được cho từng tiêu chí. Ở vòng giữ riêng người tập, báo đồng thời số rep sai bị cho qua, số rep đúng được công nhận và tỷ lệ rep đủ dữ liệu để chấm. So sánh với lõi luật trên cùng video để định lượng cải thiện.

## Squat theo rep

CFRep cung cấp mốc đầu, cuối và phán quyết đạt/không đạt của trọng tài. Vòng này dùng 233 rep trong 19 clip có mốc hợp lệ, gồm 177 rep đạt và 56 rep không đạt. Mỗi lượt giữ riêng toàn bộ video của một người. Hai mã `m3` và `m32` được đưa về cùng nhóm theo phương án thận trọng. Báo cáo dùng toàn bộ dự đoán ngoài lượt huấn luyện của từng người. [CFRep](https://github.com/lc-leonardo/CFRep)

Trong thử nghiệm chạy tự động, bộ phát hiện đưa ra các cửa sổ rep. Lõi chấm học trên cửa sổ dự đoán của người thuộc tập huấn luyện. Mốc trọng tài được dùng để truyền nhãn huấn luyện và để ghép sự kiện khi chấm kết quả, với dung sai ±0,45 giây. Bảng dưới giữ nguyên bộ phát hiện 3D, có 206/233 rep tham chiếu được ghép mốc, để đo riêng phần chấm kỹ thuật.

| Bộ chấm trên cùng bộ phát hiện 3D | Trùng nhãn trên 233 rep | Rep nhãn đạt được chấm đạt, trên 177 | Rep nhãn sai bị cho qua, trên 56 | Rep nhãn sai được báo lỗi, trên 56 | Rep có kết luận |
| --- | ---: | ---: | ---: | ---: | ---: |
| Luật hiện tại | 156 | 140 | 27 | 16 | 206 |
| Mô hình 2D và 3D tại ngưỡng 0,50 | 162 | 132 | 13 | 30 | 206 |
| Mô hình 2D và 3D với ngưỡng đạt 0,60 | 150 | 120 | 10 | 30 | 191 |

Ở hàng cuối, điểm số từ 0,50 đến dưới 0,60 được bỏ ngỏ. Đổi lại cho việc giảm số rep sai bị cho qua, mô hình cũng chấm đạt ít rep đúng hơn. Mốc chuẩn sẵn có cho kết quả cao hơn, 196/233 trùng nhãn với mô hình 2D và 3D. Chênh lệch với 162/233 ở luồng tự động cho thấy hiệu năng còn phụ thuộc vào việc tìm đúng cửa sổ rep.

Chạy thử bằng `python assess_squat_reps.py --video "video_squat.mp4"` (bản v1 `models/squat_rep_cfrep.json`) hoặc dùng mô hình Kaggle v2 `logistic_with_finish` (14 đặc trưng kèm pha duỗi cuối rep `0,35s`, ngưỡng `[0,55; 0,80]`, đạt `passes_promotion_gate = true` trên 7 người giữ riêng: giảm rep sai lọt từ `27/56` xuống `5/56`, `invalid_f1` tăng từ `0,3048` lên `0,5440`, giữ `135/177` rep đúng):

```bash
python assess_squat_reps.py --view side --model models/squat_rep_v2_kaggle.json --video "video_squat.mp4"
```

Lệnh trả về mốc, điểm, phán quyết của mô hình ML và cả phán quyết/mã lỗi của lõi luật cho mỗi rep được phát hiện. Phán quyết CFRep là nhị phân, nên mô hình ML chấm đạt/không đạt từng rep còn lõi luật sinh cơ học tiếp tục chịu trách nhiệm giải thích tên lỗi cụ thể. Lõi mặc định trong ứng dụng web tiếp tục giữ nguyên cấu hình hiện hành cho tới khi kiểm chứng thêm trên video ngoài CFRep. Chi tiết lượt chạy Kaggle v2 được ghi tại [KAGGLE_CORE_RUN.md](KAGGLE_CORE_RUN.md) và `research_data/kaggle_squat_rep_v2_kaggle/`.

Kiểm thử đường vào bằng một đoạn video CFRep dài 5 giây chạy qua MediaPipe và trả về ba rep có mốc. Các bộ kiểm thử lõi, hồi quy và đối chiếu Python–JavaScript đều đạt.

## Push-up

Huấn luyện thêm một nhóm mô hình cho mỗi bài bằng cách bỏ lần lượt một người khỏi nhóm phát triển. Chế độ kiểm tra độ ổn định chỉ cho kết luận nếu tất cả mô hình con đứng cùng phía ngưỡng 0,50. Đây là phép thử độ nhạy theo người dùng để huấn luyện.

| Chế độ chấm push-up trên Kaggle | Trùng nhãn trên 100 clip | Clip nhãn sai bị chấm đạt, trên 50 | Clip nhãn đúng được chấm đạt, trên 50 | Clip có kết luận |
| --- | ---: | ---: | ---: | ---: |
| Lõi luật | 47 | 42 | 45 | 89 |
| Mô hình đơn | 91 | 4 | 45 | 100 |
| Đồng thuận giữa các mô hình | 84 | 1 | 41 | 88 |

Trên 9 clip push-up của người giữ riêng ở Mendeley, chế độ đồng thuận trùng nhãn 4/9. Trong 5 clip mang nhãn đúng, nó chấm đạt một clip, báo lỗi hai clip và bỏ ngỏ hai clip. Mô hình vẫn ở phạm vi thử nghiệm cấp clip. Có thể tái lập chế độ này bằng cờ `--participant-stability` của `assess_core_form.py`.

Đã đối chiếu hai video gốc `0149` và `0165` với nhãn FitAQA theo khoảng thời gian. Với `0149`, đổi trực tiếp mốc lỗi tay quá rộng sang dòng thời gian của bản QEVD công khai tạo ra khoảng xấp xỉ 100–104 giây. Khung hình ở 100,6 giây đã thấy người tập đứng. Đây là bằng chứng cần khớp chính xác bản cắt và mốc nguồn trước khi truyền nhãn cho từng rep. Các khoảng này chưa được dùng làm nhãn huấn luyện. [Nhãn FitAQA](https://huggingface.co/datasets/Kelly0510/FitAQA) · [Video QEVD công khai](https://huggingface.co/datasets/Voxel51/qualcomm-exercise-video-dataset-benchmark)

## Notebook Colab hoặc Kaggle

Mở [notebook](../notebooks/streakfit_core_reliability.ipynb) và đưa [gói dữ liệu trích đặc trưng](../notebooks/streakfit_core_replay.zip) vào cùng phiên. Các ô của notebook đã được chạy lại từ gói này bằng Python cục bộ. Kết quả tái lập hai báo cáo JSON và xuất hai bảng CSV theo tập kiểm tra, góc quay và mô hình. Gói chứa các đặc trưng số và nhãn nghiên cứu, nên bước huấn luyện lại chạy được trên CPU.

Cloud cung cấp môi trường chạy lại và xuất kết quả. Với cùng gói đầu vào, phép huấn luyện sử dụng cùng tập mẫu. Dữ liệu mới cần được bổ sung cùng nhãn và mốc đáng tin cậy trước khi chạy vòng huấn luyện mới. [Hướng dẫn notebook của Colab](https://research.google.com/colaboratory/faq.html)

- [Kết quả theo từng rep squat](CORE_REP_TRAIN_RESULTS.json)
- [Kết quả từng clip và chế độ kiểm tra độ ổn định](CORE_FORM_TRAIN_RESULTS.json)
- [Bảng chỉ số squat theo góc quay và chế độ chấm](squat_rep_metrics.csv)
- [Bảng chỉ số chấm clip theo nguồn](clip_form_metrics.csv)
