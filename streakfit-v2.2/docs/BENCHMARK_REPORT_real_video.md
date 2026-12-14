# STREAK.FIT Quantitative Benchmark Report

- **Mode:** `real_video` (7 clips)
- **1-Euro Filter Config:** `min_cutoff=1.35 Hz`, `beta=6.0`, `d_cutoff=1.0 Hz` (normalized `[0, 1]` scale)
- **Rep Counting MAE:** `0.857` | **Accuracy:** `84.21%`
- **Form Classification (`clip_level_aggregate`):** Precision `92.5%` | Recall `92.5%` | F1-Score `92.5%` (TP=37, FP=3, TN=1, FN=3)
- **Anti-Cheat:** Clip FPR `0.0%` (0/0 clips) | False Reps `0` (`0.0` reps/min)

## Per-Sample Results

| Sample | Exercise | View | Expected (V/I) | Predicted (V/I) | Form Score | Error Codes |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `squat/squat_sample_1.mp4` | squat | 90deg_side | 2/0 | 2/0 | 97.3% | `-` |
| `squat/squat_diagonal_multi_reps.mp4` | squat | 45deg_diagonal | 4/0 | 5/0 | 98.2% | `-` |
| `squat/squat_side_profile_gym.mp4` | squat | 90deg_side | 3/0 | 5/1 | 84.7% | `SHALLOW_DEPTH` |
| `squat/squat_side_10reps_endurance.mp4` | squat | 90deg_side | 9/1 | 9/3 | 80.1% | `SHALLOW_DEPTH, TORSO_LEAN` |
| `pushup/pushup_sample_1.mp4` | pushup | 90deg_side | 5/0 | 5/0 | 98.0% | `-` |
| `pushup/pushup_diagonal_gym_view.mp4` | pushup | 45deg_diagonal | 4/0 | 4/0 | 99.7% | `-` |
| `pushup/pushup_side_10reps_endurance.mp4` | pushup | 90deg_side | 10/0 | 10/0 | 99.7% | `-` |

## Performance & Latency Benchmark

- **Measurement Source:** `datasets_benchmark/squat/squat_sample_1.mp4` (608x1080, 60 active frames after 5-frame warmup)

| Runtime Mode | Mean FPS | Latency p50 (ms) | Latency p95 (ms) |
| :--- | :---: | :---: | :---: |
| Core Math + FSM only (Python) | - | 32.62 | 46.146 |
| Python CPU MediaPipe (`complexity=0`) | 40.4 | 23.78 | 33.95 |
| Python CPU MediaPipe (`complexity=1`) | 30.5 | 32.34 | 44.17 |
| Browser Edge WebGL GPU (`pose_engine.js`) | *Call `engine.getPerformanceReport()` on demo machine* | *Measured in browser* | *Measured in browser* |
