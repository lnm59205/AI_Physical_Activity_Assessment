# Huấn luyện lõi chấm kỹ thuật bằng video công khai

## Phạm vi

Lõi huấn luyện và chấm độc lập bằng dòng lệnh. Đầu vào là video nhìn ngang hoặc cache điểm khớp. Bộ đếm rep hiện tại tiếp tục dùng để đối chứng. Mô hình học trả về một kết luận cho đoạn video và có thể bỏ ngỏ khi góc quay hay điểm số chưa đủ rõ. Đây là một thử nghiệm với nhãn đúng/sai ở cấp clip.

## Dữ liệu

Mendeley Multi-View Fitness, bản 3, có video push-up sàn và squat không tạ, mã người tập, góc quay và nhãn `good`/`bad`. Nhãn nguồn đã được xem xét thủ công ở cấp video. Trang công bố chưa cung cấp lý do sai cho từng rep hoặc mức đồng thuận giữa những người chấm. Chỉ dùng nhóm video góc ngang cho vòng này. [Bộ dữ liệu CC BY 4.0](https://data.mendeley.com/datasets/kgbb3yn47p/3)

Kho gốc chứa ba cách tổ chức cùng dữ liệu. Chương trình chỉ trích video mục tiêu từ bản theo mã người tập. Trong 98 mục, 14 mục thuộc nhóm trùng theo SHA-256, gồm 6 mục thuộc ba cặp có hai nhãn trái nhau. Loại toàn bộ các mục trùng để tránh đưa cùng video vào nhiều nhóm. Còn 84 clip với 25 mã người tập, mỗi clip lấy đoạn giữa dài tối đa 12 giây. Video ngắn hơn dùng toàn bộ. Video nguồn và cache lưu trong `research_data/`.

REHAB24-6 có nhãn và mốc từng rep, nhưng push-up trong bộ này dùng tay chống lên bàn. FitAQA có các nhãn lỗi chi tiết, còn dữ liệu phát hành gồm nhãn và tham chiếu, video cần lấy từ nhà cung cấp gốc. Hai bộ phù hợp cho các đối chứng khác sau khi xác định phạm vi bài tập và các video có thể tái lập. [REHAB24-6](https://zenodo.org/records/13305826) · [FitAQA](https://huggingface.co/datasets/Kelly0510/FitAQA)

## Đối chứng

- Giữ riêng khoảng một phần tư mã người tập theo thứ tự băm cố định. Toàn bộ clip của mỗi mã nằm cùng phía. Trong nhóm phát triển, lần lượt bỏ một người ra để so bộ đặc trưng độ sâu, trục cơ thể và bộ kết hợp. Chọn theo tỷ lệ trùng nhãn cân bằng giữa hai lớp, ưu tiên ít cho qua clip sai khi hòa điểm. Kết quả nhóm phát triển dùng để chọn phương án. Kết quả trên người giữ riêng là phép đo sau chọn.
- Trên Mendeley, hai bộ chấm nhận cùng cache điểm khớp với tối đa 16 khung hình/giây và cạnh dài tối đa 640 px. Lõi cũ dùng đa số rep ghi nhận trong đoạn. Mô hình mới dùng hồi quy logistic có điều chuẩn L2 từ góc khớp, độ lệch trục hông và biên độ. Chuẩn hóa đặc trưng chỉ dùng dữ liệu của lượt huấn luyện. Trên Kaggle, hai bộ cùng nhận cache của vòng kiểm chứng trước.
- So sánh độ phủ, tỷ lệ trùng nhãn, tỷ lệ clip mang nhãn sai được chấm đạt, và ma trận nhầm lẫn. So thêm một ngưỡng bỏ ngỏ trong vùng điểm từ 0,35 đến 0,65. Đây là vùng điểm thực nghiệm.
- Kaggle push-up là đối chứng ngoài nguồn đã được xem trong vòng phân tích lỗi trước. Các nhãn Kaggle giữ nguyên và không được dùng để khớp trọng số hoặc chọn phương án. Phép thử kiểm tra khả năng chuyển sang bộ video khác có tiêu chí nhãn riêng.

## Kết quả

Sáu mã người tập giữ riêng tạo ra 9 clip push-up và 10 clip squat sau khi loại trùng. Nhóm phát triển có 33 clip push-up và 32 clip squat. Trình trích đặc trưng nhận đủ dữ liệu ở 32/33 clip push-up và 32/32 clip squat trong nhóm này. Đối chứng bỏ một người mỗi lượt chọn nhóm đặc trưng trục cơ thể cho cả hai bài.

| Tập đối chứng | Lõi luật trùng nhãn | Mô hình trùng nhãn tại ngưỡng 0,50 | Clip nhãn sai mà lõi luật → mô hình chấm đạt |
| --- | ---: | ---: | ---: |
| Mendeley push-up, người giữ riêng | 4/9 | 4/9 | 2/4 → 1/4 |
| Mendeley squat, người giữ riêng | 4/10 | 5/10 | 4/5 → 1/5 |
| Kaggle push-up, ngoài nguồn | 47/100 | 91/100 | 42/50 → 4/50 |

Trên Kaggle, cả hai chấm đạt 45/50 clip mang nhãn đúng. Có 41 clip đúng được cả hai chấp nhận. Mô hình nhận thêm 4 clip mà lõi luật bỏ ngỏ và báo lỗi 4 clip mà lõi luật chấp nhận. Với 50 clip nhãn sai, lõi luật báo lỗi 2 và bỏ ngỏ 6, còn mô hình báo lỗi 46. Mô hình đưa ra quyết định trên cả 100 clip ở ngưỡng 0,50.

Trên Mendeley giữ riêng, mô hình push-up báo lỗi 3/4 clip mang nhãn sai và chỉ chấm đạt 1/5 clip mang nhãn đúng. Mô hình squat cũng chỉ chấm đạt 1/5 clip mang nhãn đúng. Nhóm giữ riêng nhỏ, còn nhãn toàn video có thể mô tả lỗi xảy ra ngoài đoạn giữa đã lấy. Các số đo hiện tại chưa đủ để đưa mô hình vào luồng chấm mặc định.

Chế độ bỏ ngỏ mặc định của dòng lệnh dùng biên 0,15 quanh ngưỡng 0,50. Trên Kaggle, chế độ này cho quyết định trên 45/100 clip, trùng nhãn 44/100 và chưa chấm đạt clip nào trong nhóm nhãn sai. Độ phủ thấp là chi phí của chế độ thận trọng. Để tái lập cột mô hình trong bảng, dùng `--margin 0`.

Chạy dòng lệnh trực tiếp trên hai video push-up của mã người tập giữ riêng `subject_012` cho điểm 0,68188 ở clip nhãn đúng và 0,21976 ở clip nhãn sai. Cả hai điểm khớp với kết quả từ cache. Các kiểm thử hồi quy lõi và đối chiếu Python–JavaScript hiện có đều đạt.

## Tái lập

```powershell
python -m pip install -r requirements-training.txt
python datasets_benchmark/fetch_core_form_data.py --view side --workers 6
python datasets_benchmark/prepare_core_form_manifest.py
python cache_validation_poses.py --manifest research_data/core_training/mendeley_windows.json --cache research_data/core_training/pose_window --workers 3 --fps-limit 16 --max-edge 640
python train_core_form.py
python assess_core_form.py --exercise pushup --video duong-dan-clip-goc-ngang.mp4
```

Dùng `python train_core_form.py --skip-external` để chỉ chạy đối chứng Mendeley. Đối chứng Kaggle dùng cache từ [kiểm chứng mở rộng](../README.md#tái-lập-đối-chứng-mở-rộng). [Mô hình học](../models/core_form_mendeley_v3.json) · [Kết quả theo clip](CORE_FORM_TRAIN_RESULTS.json)
