# STREAK.FIT Quantitative Benchmark Report

- **Mode:** `synthetic` (11 clips)
- **Rep Counting MAE:** `0.0` | **Accuracy:** `100.0%`
- **Form Classification:** Precision `90.91%` | Recall `100.0%` | F1-Score `95.24%` (TP=20, FP=2, TN=11, FN=0)
- **Anti-Cheat False Positive Rate:** `0.0%`

## Per-Sample Results

| Sample | Exercise | View | Expected (V/I) | Predicted (V/I) |
| :--- | :---: | :---: | :---: | :---: |
| `squat_clean_side` | squat | 90deg_side | 5/0 | 5/0 |
| `squat_clean_diag` | squat | 45deg_diagonal | 5/0 | 5/0 |
| `squat_shallow` | squat | 90deg_side | 0/3 | 0/3 |
| `squat_lean` | squat | 90deg_side | 0/3 | 0/3 |
| `squat_valgus` | squat | 0deg_frontal | 0/3 | 0/3 |
| `squat_anticheat_chair` | squat | 90deg_side | 0/0 | 0/0 |
| `pushup_clean_side` | pushup | 90deg_side | 5/0 | 5/0 |
| `pushup_clean_diag` | pushup | 45deg_diagonal | 5/0 | 5/0 |
| `pushup_shallow` | pushup | 90deg_side | 0/2 | 2/0 |
| `pushup_sagging` | pushup | 90deg_side | 0/2 | 0/2 |
| `pushup_anticheat_handwave` | pushup | 90deg_side | 0/0 | 0/0 |

## Ablation Study: 1-Euro Filter (ON vs OFF)

| Metric | With 1-Euro Filter | Without Filter | Improvement |
| :--- | :---: | :---: | :---: |
| Angular Jitter (deg/frame) | 6.304 | 6.872 | -8.26% |
| Rep Counting MAE | 0.0 | 0.0 | - |

## Performance & Latency Benchmark

| Runtime Mode | Mean FPS | Latency p50 (ms) | Latency p95 (ms) |
| :--- | :---: | :---: | :---: |
| Python CPU (`complexity=0`) | 30.2 | 22.22 | 72.67 |
| Python CPU (`complexity=1`) | 21.3 | 38.61 | 97.72 |
| Browser Edge WebGL GPU (`pose_engine.js`) | *Measured in browser* | *Measured in browser* | *Measured in browser* |
