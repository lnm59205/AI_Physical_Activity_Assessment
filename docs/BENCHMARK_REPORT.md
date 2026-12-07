# STREAK.FIT Quantitative Benchmark Report

- **Mode:** `synthetic` (11 clips)
- **1-Euro Filter Config:** `min_cutoff=1.35 Hz`, `beta=6.0`, `d_cutoff=1.0 Hz` (normalized `[0, 1]` scale)
- **Rep Counting MAE:** `0.0` | **Accuracy:** `100.0%`
- **Form Classification (`rep_level_timestamp_matched`):** Precision `100.0%` | Recall `100.0%` | F1-Score `100.0%` (TP=20, FP=0, TN=13, FN=0)
- **Failure Error-Code Exact Accuracy:** `100.0%`
- **Anti-Cheat:** Clip FPR `0.0%` (0/2 clips) | False Reps `0` (`0.0` reps/min)

## Per-Sample Results

| Sample | Exercise | View | Expected (V/I) | Predicted (V/I) | Form Score | Error Codes |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `squat_clean_side` | squat | 90deg_side | 5/0 | 5/0 | 99.9% | `-` |
| `squat_clean_diag` | squat | 45deg_diagonal | 5/0 | 5/0 | 99.8% | `-` |
| `squat_shallow` | squat | 90deg_side | 0/3 | 0/3 | 0.0% | `SHALLOW_DEPTH` |
| `squat_lean` | squat | 90deg_side | 0/3 | 0/3 | 0.0% | `TORSO_LEAN` |
| `squat_valgus` | squat | 0deg_frontal | 0/3 | 0/3 | 0.0% | `KNEE_VALGUS` |
| `squat_anticheat_chair` | squat | 90deg_side | 0/0 | 0/0 | 100.0% | `-` |
| `pushup_clean_side` | pushup | 90deg_side | 5/0 | 5/0 | 99.8% | `-` |
| `pushup_clean_diag` | pushup | 45deg_diagonal | 5/0 | 5/0 | 99.6% | `-` |
| `pushup_shallow` | pushup | 90deg_side | 0/2 | 0/2 | 0.0% | `SHALLOW_DEPTH` |
| `pushup_sagging` | pushup | 90deg_side | 0/2 | 0/2 | 0.0% | `HIP_SAG` |
| `pushup_anticheat_handwave` | pushup | 90deg_side | 0/0 | 0/0 | 100.0% | `-` |

## Cross-Engine Parity: Python vs JavaScript (`11/11` = `100.0%`)

| Scenario | Python (V/I) | JavaScript (V/I) | Match |
| :--- | :---: | :---: | :---: |
| `squat_clean_side` | 5/0 | 5/0 | PASS |
| `squat_clean_diag` | 5/0 | 5/0 | PASS |
| `squat_shallow` | 0/3 | 0/3 | PASS |
| `squat_lean` | 0/3 | 0/3 | PASS |
| `squat_valgus` | 0/3 | 0/3 | PASS |
| `squat_anticheat_chair` | 0/0 | 0/0 | PASS |
| `pushup_clean_side` | 5/0 | 5/0 | PASS |
| `pushup_clean_diag` | 5/0 | 5/0 | PASS |
| `pushup_shallow` | 0/2 | 0/2 | PASS |
| `pushup_sagging` | 0/2 | 0/2 | PASS |
| `pushup_anticheat_handwave` | 0/0 | 0/0 | PASS |

## Ablation Study: Adaptive 1-Euro Filter vs Static EMA vs No Filter

| Metric | 1-Euro Filter (ON) | Static EMA (α=0.35) | Without Filter |
| :--- | :---: | :---: | :---: |
| Mean Angular Jitter (deg/frame) | 5.072 | 4.718 | 6.054 |
| Stationary Jitter Reduction | -83.35% | - | baseline |
| Peak Depth Angle MAE vs Ground Truth | 6.83° | 10.24° | - |
| Rep Counting MAE | 0.0 | - | 0.0 |

### Aspect-Ratio Distortion Ablation (True 90° Joint Angle)

| Frame Aspect Ratio | Naive Normalized `[0,1]` Angle | Naive Error | Isotropic Metric Space | Isotropic Error |
| :--- | :---: | :---: | :---: | :---: |
| 16:9 (1280x720) | 121.28° | ±31.28° | 90.0° | 0.0° |
| 9:16 (720x1280) | 58.72° | ±31.28° | 90.0° | 0.0° |

## Performance & Latency Benchmark

- **Measurement Source:** `datasets_benchmark/squat/squat_sample_1.mp4` (608x1080, 60 active frames after 5-frame warmup)

| Runtime Mode | Mean FPS | Latency p50 (ms) | Latency p95 (ms) |
| :--- | :---: | :---: | :---: |
| Core Math + FSM only (Python) | - | 0.58 | 1.393 |
| Python CPU MediaPipe (`complexity=0`) | 14.1 | 67.38 | 101.42 |
| Python CPU MediaPipe (`complexity=1`) | 10.8 | 87.55 | 115.08 |
| Browser Edge WebGL GPU (`pose_engine.js`) | *Call `engine.getPerformanceReport()` on demo machine* | *Measured in browser* | *Measured in browser* |
