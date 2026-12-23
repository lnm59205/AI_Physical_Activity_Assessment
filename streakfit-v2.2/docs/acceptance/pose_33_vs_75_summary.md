# Push-up · BlazePose 33 và Holistic 75

2026-12-23T15:46:31+07:00 · 57.05 s · Windows AMD64 · Intel64 Family 6 Model 165 Stepping 3, GenuineIntel

Python 3.12.10 · MediaPipe 0.10.21 · OpenCV 4.11.0 · NumPy 1.26.4

Từ frame 0, bước 2, tối đa 80 mẫu/clip. Cùng RGB gốc, đổi thứ tự mỗi mẫu, model_complexity=1, khởi tạo lại mỗi clip.

| Clip | Điểm | Frame | FPS | P50 ms | P95 ms | Cổ tay % | Tay ổn định % | Drift | Cặp | Đếm | Chấm |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Tổng** | 33 | 351 | 18.57 | 46.74 | 71.77 | 24.22 | 19.37 | 0.0114293 | 381 | 3 | 0 |
| **Tổng** | 75 | 351 | 10.11 | 94.84 | 131.95 | 24.22 | 8.26 | 0.0114293 | 381 | 3 | 0 |
| 1 | 33 | 80 | 19.07 | 46.24 | 66.48 | 37.5 | 25.0 | 0.0205207 | 102 | 0 | 0 |
| 1 | 75 | 80 | 10.08 | 95.06 | 122.33 | 37.5 | 6.25 | 0.0205207 | 102 | 0 | 0 |
| 2 | 33 | 80 | 18.12 | 46.64 | 71.67 | 68.75 | 60.0 | 0.0147215 | 122 | 3 | 0 |
| 2 | 75 | 80 | 10.19 | 94.19 | 140.88 | 68.75 | 30.0 | 0.0147215 | 122 | 3 | 0 |
| 3 | 33 | 80 | 18.45 | 46.83 | 78.38 | 0.0 | 0.0 | 0.0026108 | 79 | 0 | 0 |
| 3 | 75 | 80 | 10.05 | 94.81 | 126.15 | 0.0 | 0.0 | 0.0026108 | 79 | 0 | 0 |
| 4 | 33 | 80 | 19.0 | 47.39 | 68.75 | 0.0 | 0.0 | 0.0033227 | 78 | 0 | 0 |
| 4 | 75 | 80 | 10.04 | 96.01 | 126.5 | 0.0 | 0.0 | 0.0033227 | 78 | 0 | 0 |
| 5 | 33 | 31 | 17.72 | 45.96 | 66.41 | 0.0 | 0.0 | — | 0 | 0 | 0 |
| 5 | 75 | 31 | 10.32 | 93.2 | 119.95 | 0.0 | 0.0 | — | 0 | 0 | 0 |

## Clip

1. research_data/visual_review/source/subject_012_push_up_bad_diagonal.mp4 (pushup, 15.000 FPS)
2. research_data/visual_review/source/subject_012_push_up_good_diagonal.mp4 (pushup, 15.000 FPS)
3. research_data/visual_review/source/subject_021_push_up_bad_diagonal.mp4 (pushup, 15.000 FPS)
4. research_data/visual_review/source/subject_021_push_up_good_diagonal.mp4 (pushup, 15.000 FPS)
5. research_data/kaggle_pushup_sources/Correct sequence/Copy of push up 1.mp4 (pushup, 25.000 FPS)

## Cách đọc

- FPS = số mẫu / tổng giây process, gồm mẫu đầu, loại khởi tạo, giải mã và chấm rep. P50/P95 tính trên từng mẫu gộp. Holistic vẫn chạy nhánh mặt, chỉ bỏ kết quả mặt.
- Cổ tay là cả hai điểm pose 15–16 trong ảnh với visibility ≥ 0,5. Drift là trung bình dịch chuyển mỗi cổ tay pose giữa hai mẫu kề cùng clip khi thấy liên tục, chia đường chéo ảnh. Có cả chuyển động thật.
- Tay ổn định yêu cầu thấy cả hai cổ tay và hai bàn tay trong 3 mẫu liên tiếp, tính ở mẫu cuối trên tổng frame. 33 dùng 3 điểm ngón mỗi bên với cùng ngưỡng. 75 yêu cầu mỗi bàn tay có gốc và ≥18/21 điểm trong ảnh. Hai tiêu chí khác nhau, không suy ra độ chính xác.
- StreakFit One Euro + FSM và cổng che khuất dùng 33 điểm thân chung. Chấm gồm rep có verdict khác UNASSESSABLE. Không có nhãn đối chứng.
