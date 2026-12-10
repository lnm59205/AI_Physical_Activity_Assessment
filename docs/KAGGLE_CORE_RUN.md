# Chạy so sánh lõi trên Kaggle

Cần hai tệp. [Dataset STREAK.FIT](../notebooks/streakfit_kaggle_dataset.zip) · [Notebook so sánh](../notebooks/streakfit_kaggle_model_selection.ipynb)

## Đưa lên Kaggle

1. Mở [New Dataset](https://www.kaggle.com/datasets/new), tải `streakfit_kaggle_dataset.zip`, đặt tên **STREAK.FIT Core** và giữ Dataset ở chế độ **Private**. Kaggle có thể giải nén tệp lúc tải lên. Notebook xử lý được cả thư mục đã giải nén và tệp ZIP. [Hướng dẫn tạo Dataset](https://www.kaggle.com/docs/datasets)
2. Tạo một Kaggle Notebook và nhập tệp `streakfit_kaggle_model_selection.ipynb`. Trong **Input → Add Input**, chọn Dataset vừa tạo. [Hướng dẫn Notebook của Kaggle](https://www.kaggle.com/docs/notebooks)
3. Đặt **Accelerator = None** và chạy **Run All** một lần. Gói đã có đặc trưng số và nhãn, nên phép thử cần CPU và không trích lại khung hình.
4. Tải **`streakfit_kaggle_results.zip`** từ liên kết ở cuối notebook hoặc thư mục Output tại `/kaggle/working/streakfit_kaggle_run/`. Gửi lại đúng tệp ZIP này. Tệp có `summary.json`, bảng chỉ số, lựa chọn theo lượt chia tập và dự đoán chi tiết.

## Notebook kiểm tra gì

| Phần | Dữ liệu | Cách đánh giá |
| --- | --- | --- |
| Phát hiện rep squat | 233 rep CFRep từ 19 clip | So F1 phát hiện của lõi 2D và 3D, theo góc quay. |
| Chấm rep squat | Cùng 233 rep và các cửa sổ do lõi 3D phát hiện | So lõi luật, Logistic Regression, Random Forest và Gradient Boosting. Mỗi lượt ngoài giữ nguyên toàn bộ video của một người. |
| Chấm clip push-up | 42 clip Mendeley và 100 clip Kaggle | Chọn phương án ở nhóm phát triển Mendeley. Kiểm tra trên người Mendeley giữ riêng và trên 100 clip Kaggle. |

Trong nhóm phát triển, notebook thử các ngưỡng chấm đạt từ 0,50 đến 0,70. Nó ưu tiên phương án ít cho ca sai qua trong số các phương án giữ được ít nhất 85% số ca nhãn đúng mà lõi luật chấm đạt trên nhóm phát triển. Bảng `fold_choices.csv` ghi các lượt không đạt mục tiêu này. Mục tiêu dùng để chọn phương án, còn hai tập kiểm tra dùng để đo kết quả sau khi chọn.

- `detection_metrics.csv` đo phát hiện rep đúng thời điểm, theo dung sai ±0,45 giây của CFRep.
- `model_metrics.csv` ghi tỷ lệ trùng nhãn, số ca sai bị cho qua, số ca đúng được nhận và độ phủ. Với squat, bảng có thêm số lần phát hiện không ghép được mốc nhưng vẫn chấm đạt.
- `fold_choices.csv` và `predictions.csv` dùng để truy đến người, góc quay và ca bất đồng. `inner_selected` là phương án chọn bằng dữ liệu phát triển của lượt đó.

Mô hình trong notebook học chấm rep squat hoặc chấm clip push-up từ đặc trưng có sẵn. Kết quả có thể cho thấy bộ chấm nào đáng thử tiếp. Muốn huấn luyện lại phần phát hiện rep, cần chuỗi điểm khớp theo thời gian và nhãn mốc rep. Bộ push-up giữ nhãn ở cấp clip.

## Nguồn và kiểm tra

Gói đính kèm có nguồn, mã người tập của bộ huấn luyện và mã SHA-256 của hai tệp đặc trưng. Giữ lại nguồn khi sử dụng cho phân tích học thuật. [CFRep](https://github.com/lc-leonardo/CFRep) · [Mendeley](https://data.mendeley.com/datasets/kgbb3yn47p/3) · [Kaggle Push-up](https://www.kaggle.com/datasets/mohamadashrafsalama/pushup)

Notebook đã được kiểm tra cục bộ ở chế độ chạy thử trên hai lượt squat. Chế độ này được đánh dấu `smoke_run` trong báo cáo. Lượt đầy đủ dùng bảy nhóm người squat và tạo `streakfit_kaggle_results.zip`.

## Kết quả lượt Kaggle đầy đủ

Đã đọc tệp `results.zip` tải từ Kaggle. Hai mã SHA-256 đầu vào khớp với dataset đã chuẩn bị và báo cáo xác nhận đây là lượt chạy đầy đủ.

| Phép đo | Lõi luật | Ứng viên học |
| --- | ---: | ---: |
| Push-up Kaggle, trùng nhãn | 47/100 | Random Forest 91/100 |
| Push-up Kaggle, clip nhãn sai bị cho qua | 42/50 | Random Forest 3/50 |
| Push-up Mendeley, trùng nhãn trên người giữ riêng | 4/9 | Random Forest 6/9 |
| Squat CFRep trên cùng bộ phát hiện 3D, rep nhãn sai bị cho qua | 27/56 | Logistic Regression 10/56 |
| Squat CFRep trên cùng bộ phát hiện 3D, rep nhãn đúng được chấm đạt | 140/177 | Logistic Regression 124/177 |

Random Forest được chọn cho push-up từ tập phát triển Mendeley. Nhóm người giữ riêng chỉ có 9 clip và nhãn ở cấp clip, nên kết quả này vẫn thuộc phạm vi thử nghiệm. Các lượt squat chọn những mô hình khác nhau trên tập phát triển. Logistic Regression cho ít rep sai qua nhất trong ba mô hình so sánh, đồng thời chấm đạt ít rep đúng hơn lõi luật.

Đối chứng phát hiện squat theo góc dùng cùng 233 rep. Trong từng lượt, mình giữ riêng một người và chọn 2D hoặc 3D theo góc bằng F1 trên người còn lại. Cả bảy lượt cho cùng quy tắc ở các góc được kiểm tra. Góc ngang dùng 2D, góc chính diện và góc chéo dùng 3D.

| Bộ phát hiện | Rep khớp mốc | Mốc thừa | Rep bỏ sót | F1 |
| --- | ---: | ---: | ---: | ---: |
| 2D | 185 | 31 | 48 | 0,8241 |
| 3D | 206 | 16 | 27 | 0,9055 |
| Chọn theo góc đã biết | 214 | 8 | 19 | 0,9407 |

Có thể thử tùy chọn này độc lập bằng `python assess_squat_reps.py --view side --video "video_squat.mp4"`, hoặc dùng `front` và `diagonal`. Người chạy chọn góc đã biết. F1 trong bảng đo phát hiện và định thời rep. Hiệu quả chấm kỹ thuật của cả luồng theo góc cần được kiểm chứng riêng.

## Kết quả lượt Kaggle v2 — Chấm tư thế từng rep Squat

Đã xác minh và giải nén `streakfit_squat_rep_results.zip` tải từ Kaggle (Python 3.13.18, scikit-learn 1.6.1) vào `research_data/kaggle_squat_rep_v2_kaggle/`. Mã SHA-256 đầu vào (`388a4b3f8b43ce168ee653a2db36ac2c5e07f4e0317d7e1042a6c41e19e4bfdf`) khớp 100% với `notebooks/streakfit_squat_rep_dataset_v2.zip`, và mọi chỉ số trong `summary.json` / `metrics_by_view.csv` tái lập khớp hoàn toàn với lượt đối chứng cục bộ.

Vòng v2 dùng bộ phát hiện theo góc đã biết (`image_2d` cho góc `side`, `world_3d` cho `front` và `diagonal`) kết hợp 14 đặc trưng (7 đặc trưng ảnh 2D + 3 đặc trưng không gian 3D + 4 đặc trưng duỗi gối/hông cuối rep trong cửa sổ `0,35s` sau mốc đếm). Kết quả kiểm chứng lồng nhau giữ riêng từng người (`7 subjects LOSO`) đạt **`passes_promotion_gate = true`**:

| Góc quay (số rep) | Phương pháp | Rep đúng đạt | Rep sai bị cho qua | Rep sai báo đúng lỗi | Mốc thừa đạt | Độ phủ | Invalid F1 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Tất cả (233: 177Đ / 56S)** | Lõi luật hiện tại | 142/177 | 27/56 | 16/56 | 4 | 91,85% | 0,3048 |
| **Tất cả (233: 177Đ / 56S)** | **Kaggle v2 Nested CV** | **135/177** | **5/56** | **34/56** | **2** | **87,12%** | **0,5440** |
| Chính diện `front` (74: 58Đ / 16S) | Lõi luật → Kaggle v2 | 55 → 43 | 13 → 3 | 0 → 7 | 3 → 2 | 91,89% → 85,14% | 0,0000 → **0,4118** |
| Góc chéo `diagonal` (75: 45Đ / 30S) | Lõi luật → Kaggle v2 | 40 → 31 | 13 → 1 | 8 → 20 | 1 → 0 | 84,00% → 78,67% | 0,3636 → **0,6452** |
| Góc ngang `side` (84: 74Đ / 10S) | Lõi luật → Kaggle v2 | 47 → 61 | 1 → 1 | 8 → 7 | 0 → 0 | 98,81% → 96,43% | 0,3556 → **0,4828** |

- **Mô hình cuối được chọn trên toàn bộ 7 người**: `logistic_with_finish` với vùng ngưỡng `[0,55; 0,80]` (`< 0,55`: báo lỗi `flagged`, `>= 0,80`: công nhận `accepted`, nằm giữa: bỏ ngỏ `unassessed`). Số ca sai bị lọt giảm **81,5%** (`27/56 → 5/56`) trong khi vẫn giữ **95,1%** lượng rep đúng so với lõi luật (`135/142`).
- **Lưu ý theo người tập**: 5/7 lượt giữ riêng chọn `logistic_with_finish`, 1 lượt (`m1`) chọn `logistic_base_2d`, và riêng lượt `m4` vòng trong chọn `random_forest_with_finish` làm tăng số rep đúng bị báo lỗi (`valid_flagged = 14`), cho thấy mô hình tuyến tính ổn định hơn trên tập nhỏ 7 người.
- **Lưu trữ & chạy thử**: Đã lưu nguyên bản Kaggle tại `models/squat_rep_v2_kaggle.joblib` và xuất bản chạy thuần NumPy (không cần `scikit-learn`) tại `models/squat_rep_v2_kaggle.json` (độ lệch xác suất tối đa `0,000506`, phán quyết khớp 100%). Chạy thử độc lập:
  ```bash
  python assess_squat_reps.py --view side --model models/squat_rep_v2_kaggle.json --video "video_squat.mp4"
  ```
- **Phạm vi triển khai**: Mô hình v2 đã vượt cổng tiêu chí trên CFRep nhưng vẫn giữ ở chế độ thử nghiệm (`experimental`) cho tới khi kiểm chứng thêm trên video thực tế quay độc lập ngoài CFRep trước khi bật mặc định trong luồng webcam trực tiếp.
