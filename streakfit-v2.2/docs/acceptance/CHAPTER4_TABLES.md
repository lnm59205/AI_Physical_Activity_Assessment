# Chương 4 · Kết quả sơ bộ, chưa nghiệm thu

4.1 · Sai số đếm và sự kiện. 4.2 · Mã lỗi. 4.3 · Bộ lọc. 4.4 · Đối chứng. 4.5 · Cặp góc. 4.6 · Ngoại lệ. 4.7 · Camera.

Đã xử lý 16 video. Danh sách loại trừ ở chapter4_csv/excluded.csv.
CFRep và QEVD dùng chẩn đoán. Tỷ lệ từ 0 đến 1. F1 sự kiện ghép một–một ±0,5 s.
Đồng thuận nhị phân chỉ xét cặp chấm được. N/A là thiếu dữ liệu. Bảng 4.7 cần camera vật lý.

## Bảng 4.1

| source | exercise | videos | MAE | exact | OBO | tp | fp | fn | precision | recall | f1 | refused | coverage | binary_n | agreement | false_alarm | missed_fault |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| CFRep | squat | 15 | 1.8667 | 0.6 | 0.6667 | 153 | 3 | 31 | 0.9808 | 0.8315 | 0.9 | 40 | 0.7386 | 113 | 0.3894 | 69 | 0 |
| QEVD | pushup | 1 | 0.0 | 1.0 | 1.0 | 8 | 0 | 0 | 1.0 | 1.0 | 1.0 | 8 | 0.0 | 0 | N/A | N/A | N/A |

## Bảng 4.2

| source | exercise | fault | support | observed | missing_positive | tp | fp | fn | precision | recall | f1 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| CFRep | squat | shallow_squat | 0 | 0 | 0 | 0 | 0 | 0 | N/A | N/A | N/A |
| CFRep | squat | forward_lean | 0 | 0 | 0 | 0 | 0 | 0 | N/A | N/A | N/A |
| CFRep | squat | knee_valgus | 0 | 0 | 0 | 0 | 0 | 0 | N/A | N/A | N/A |
| CFRep | squat | heel_rise | 0 | 0 | 0 | 0 | 0 | 0 | N/A | N/A | N/A |
| QEVD | pushup | shallow_pushup | 0 | 0 | 0 | 0 | 0 | 0 | N/A | N/A | N/A |
| QEVD | pushup | hip_sag | 0 | 0 | 0 | 0 | 0 | 0 | N/A | N/A | N/A |
| QEVD | pushup | hip_pike | 0 | 0 | 0 | 0 | 0 | 0 | N/A | N/A | N/A |
| self_collected_dual_cam | squat | shallow_squat | 0 | 0 | 0 | 0 | 0 | 0 | N/A | N/A | N/A |
| self_collected_dual_cam | squat | forward_lean | 0 | 0 | 0 | 0 | 0 | 0 | N/A | N/A | N/A |
| self_collected_dual_cam | squat | knee_valgus | 0 | 0 | 0 | 0 | 0 | 0 | N/A | N/A | N/A |
| self_collected_dual_cam | squat | heel_rise | 0 | 0 | 0 | 0 | 0 | 0 | N/A | N/A | N/A |
| self_collected_dual_cam | pushup | shallow_pushup | 0 | 0 | 0 | 0 | 0 | 0 | N/A | N/A | N/A |
| self_collected_dual_cam | pushup | hip_sag | 0 | 0 | 0 | 0 | 0 | 0 | N/A | N/A | N/A |
| self_collected_dual_cam | pushup | hip_pike | 0 | 0 | 0 | 0 | 0 | 0 | N/A | N/A | N/A |
| self_collected_dual_cam | situp | incomplete_rom | 0 | 0 | 0 | 0 | 0 | 0 | N/A | N/A | N/A |
| self_collected_dual_cam | situp | foot_lift | 0 | 0 | 0 | 0 | 0 | 0 | N/A | N/A | N/A |
| self_collected_dual_cam | pike_pushup | shallow_pike_pushup | 0 | 0 | 0 | 0 | 0 | 0 | N/A | N/A | N/A |
| self_collected_dual_cam | pike_pushup | collapsed_hip_angle | 0 | 0 | 0 | 0 | 0 | 0 | N/A | N/A | N/A |
| self_collected_dual_cam | good_morning | incomplete_hip_hinge | 0 | 0 | 0 | 0 | 0 | 0 | N/A | N/A | N/A |
| self_collected_dual_cam | good_morning | excessive_knee_flexion | 0 | 0 | 0 | 0 | 0 | 0 | N/A | N/A | N/A |

## Bảng 4.3

| source | exercise | mode | n | delta_jitter_pct | jitter | lag_ms | attenuation_deg |
| --- | --- | --- | --- | --- | --- | --- | --- |
| CFRep | squat | none | 143 | 0.0 | 3.2724 | 0.0 | 0.0 |
| CFRep | squat | ema | 143 | -10.1 | 2.9418 | 14.6853 | 1.5 |
| CFRep | squat | one_euro | 143 | -9.18 | 2.9721 | 6.993 | 0.8098 |
| QEVD | pushup | none | 0 | N/A | N/A | N/A | N/A |
| QEVD | pushup | ema | 0 | N/A | N/A | N/A | N/A |
| QEVD | pushup | one_euro | 0 | N/A | N/A | N/A | N/A |

## Bảng 4.4

| source | exercise | config | MAE | exact | events_f1 | missed | extra | extra_per_100 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| CFRep | squat | 1. None + Simple Threshold | 34.1333 | 0.2 | 0.4159 | 1 | 513 | 278.8043 |
| CFRep | squat | 2. 1€ + Simple Threshold | 37.8 | 0.2 | 0.3914 | 1 | 568 | 308.6957 |
| CFRep | squat | 3. None + FSM 5 pha | 1.8 | 0.6 | 0.9032 | 30 | 3 | 1.6304 |
| CFRep | squat | 4. EMA tĩnh + FSM 5 pha | 1.8 | 0.6 | 0.9032 | 30 | 3 | 1.6304 |
| CFRep | squat | 5. 1€ + FSM 5 pha (Đề xuất) | 1.8667 | 0.6 | 0.9 | 31 | 3 | 1.6304 |
| QEVD | pushup | 1. None + Simple Threshold | 0.0 | 1.0 | 1.0 | 0 | 0 | 0.0 |
| QEVD | pushup | 2. 1€ + Simple Threshold | 0.0 | 1.0 | 1.0 | 0 | 0 | 0.0 |
| QEVD | pushup | 3. None + FSM 5 pha | 0.0 | 1.0 | 1.0 | 0 | 0 | 0.0 |
| QEVD | pushup | 4. EMA tĩnh + FSM 5 pha | 0.0 | 1.0 | 1.0 | 0 | 0 | 0.0 |
| QEVD | pushup | 5. 1€ + FSM 5 pha (Đề xuất) | 0.0 | 1.0 | 1.0 | 0 | 0 | 0.0 |

## Bảng 4.5

_N/A · Chưa có dữ liệu phù hợp._

## Bảng 4.6

_N/A · Chưa có dữ liệu phù hợp._

## Bảng 4.7

_N/A · Chưa có dữ liệu phù hợp._
