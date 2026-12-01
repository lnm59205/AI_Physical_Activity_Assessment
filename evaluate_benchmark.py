import argparse
import json
import math
import os
import random
import statistics
import time
from typing import Dict, List, Optional

import cv2
import numpy as np

from core_ai.engine import BiomechanicsEngine
from core_ai.one_euro_filter import OneEuroFilter


def _percentile(values: List[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = (len(ordered) - 1) * (pct / 100.0)
    lo = math.floor(idx)
    hi = math.ceil(idx)
    if lo == hi:
        return ordered[lo]
    return ordered[lo] + (ordered[hi] - ordered[lo]) * (idx - lo)


def _compute_angular_jitter(angles: List[float]) -> float:
    """Standard deviation of frame-to-frame angle deltas (deg/frame)."""
    if len(angles) < 3:
        return 0.0
    deltas = [angles[i] - angles[i - 1] for i in range(1, len(angles))]
    return float(statistics.pstdev(deltas))


def _generate_synthetic_sequence(scenario: str, fps: float = 30.0, jitter_px: float = 0.0, seed: int = 42):
    """
    Generate reproducible 33-landmark trajectories (720x1280) for benchmark & ablation study.
    Returns: (frames_list, expected_valid, expected_invalid, is_anticheat, exercise, view_angle)
    """
    rng = random.Random(seed)
    frames = []

    def add_noise(lm_dict):
        if jitter_px <= 0.0:
            return lm_dict
        noisy = {}
        for k, v in lm_dict.items():
            noisy[k] = {
                "x": v["x"] + rng.gauss(0.0, jitter_px),
                "y": v["y"] + rng.gauss(0.0, jitter_px),
                "vis": v.get("vis", 0.95),
            }
        return noisy

    if scenario.startswith("squat"):
        exercise = "squat"
        view_angle = "0deg_frontal" if "valgus" in scenario else ("45deg_diagonal" if "diag" in scenario else "90deg_side")
        if scenario == "squat_anticheat_chair":
            for i in range(60):
                frames.append(add_noise({
                    11: {"x": 600, "y": 180, "vis": 0.95}, 12: {"x": 680, "y": 180, "vis": 0.95},
                    23: {"x": 600, "y": 380, "vis": 0.95}, 24: {"x": 680, "y": 380, "vis": 0.95},
                    25: {"x": 740, "y": 390, "vis": 0.95}, 26: {"x": 820, "y": 390, "vis": 0.95},
                    27: {"x": 740, "y": 540, "vis": 0.95}, 28: {"x": 820, "y": 540, "vis": 0.95},
                }))
            return frames, 0, 0, True, exercise, view_angle

        # Standing baseline (10 frames)
        stand = {
            11: {"x": 560, "y": 140, "vis": 0.95}, 12: {"x": 720, "y": 140, "vis": 0.95},
            23: {"x": 570, "y": 330, "vis": 0.95}, 24: {"x": 710, "y": 330, "vis": 0.95},
            25: {"x": 570, "y": 480, "vis": 0.95}, 26: {"x": 710, "y": 480, "vis": 0.95},
            27: {"x": 570, "y": 630, "vis": 0.95}, 28: {"x": 710, "y": 630, "vis": 0.95},
        }
        for _ in range(10):
            frames.append(add_noise(stand))

        reps_target = 5 if "clean" in scenario else 3
        exp_valid = reps_target if "clean" in scenario else 0
        exp_invalid = 0 if "clean" in scenario else reps_target

        for _ in range(reps_target):
            # 15 frames down, 15 frames up
            for step in list(range(1, 16)) + list(range(14, -1, -1)):
                t = step / 15.0
                if "shallow" in scenario:
                    hip_y = 330 + 100 * t
                    knee_x_off = 55 * t
                    sh_x_off = 20 * t
                    sh_y = 140 + 70 * t
                    valgus_in = 0.0
                elif "squat_lean" in scenario:
                    hip_y = 330 + 155 * t
                    knee_x_off = 80 * t
                    sh_x_off = 250 * t
                    sh_y = 140 + 190 * t
                    valgus_in = 0.0
                elif "valgus" in scenario:
                    hip_y = 330 + 155 * t
                    knee_x_off = 0.0
                    sh_x_off = 0.0
                    sh_y = 140 + 120 * t
                    valgus_in = 55 * t
                else:  # clean (~82 deg knee angle, ~12 deg torso lean)
                    hip_y = 330 + 155 * t
                    knee_x_off = 80 * t
                    sh_x_off = 30 * t
                    sh_y = 140 + 120 * t
                    valgus_in = 0.0

                far_vis = 0.58 if view_angle == "45deg_diagonal" else 0.95
                frames.append(add_noise({
                    11: {"x": 560 + sh_x_off, "y": sh_y, "vis": 0.95},
                    12: {"x": 720 + sh_x_off, "y": sh_y, "vis": far_vis},
                    23: {"x": 570 - 15 * t, "y": hip_y, "vis": 0.95},
                    24: {"x": 710 - 15 * t, "y": hip_y, "vis": far_vis},
                    25: {"x": 570 + knee_x_off + valgus_in, "y": 480 + 10 * t, "vis": 0.95},
                    26: {"x": 710 + knee_x_off - valgus_in, "y": 480 + 10 * t, "vis": far_vis},
                    27: {"x": 570, "y": 630, "vis": 0.95},
                    28: {"x": 710, "y": 630, "vis": far_vis},
                }))
            for _ in range(5):
                frames.append(add_noise(stand))
        return frames, exp_valid, exp_invalid, False, exercise, view_angle

    # Push-up scenarios
    exercise = "pushup"
    view_angle = "45deg_diagonal" if "diag" in scenario else "90deg_side"
    if scenario == "pushup_anticheat_handwave":
        for i in range(60):
            wy = 170 + 60 * math.sin(i * 0.3)
            frames.append(add_noise({
                0: {"x": 640, "y": 150, "vis": 0.95},
                11: {"x": 580, "y": 240, "vis": 0.95}, 12: {"x": 700, "y": 240, "vis": 0.95},
                13: {"x": 520, "y": 240, "vis": 0.95}, 14: {"x": 760, "y": 240, "vis": 0.95},
                15: {"x": 500, "y": wy, "vis": 0.95}, 16: {"x": 780, "y": wy, "vis": 0.95},
                23: {"x": 590, "y": 420, "vis": 0.95}, 24: {"x": 690, "y": 420, "vis": 0.95},
                27: {"x": 590, "y": 620, "vis": 0.95}, 28: {"x": 690, "y": 620, "vis": 0.95},
            }))
        return frames, 0, 0, True, exercise, view_angle

    plank = {
        0: {"x": 300, "y": 400, "vis": 0.95},
        11: {"x": 400, "y": 420, "vis": 0.95}, 12: {"x": 400, "y": 420, "vis": 0.95},
        13: {"x": 405, "y": 520, "vis": 0.95}, 14: {"x": 405, "y": 520, "vis": 0.95},
        15: {"x": 400, "y": 620, "vis": 0.95}, 16: {"x": 400, "y": 620, "vis": 0.95},
        23: {"x": 720, "y": 455, "vis": 0.95}, 24: {"x": 720, "y": 455, "vis": 0.95},
        27: {"x": 1040, "y": 610, "vis": 0.95}, 28: {"x": 1040, "y": 610, "vis": 0.95},
    }
    for _ in range(10):
        frames.append(add_noise(plank))

    reps_target = 5 if "clean" in scenario else 2
    exp_valid = reps_target if "clean" in scenario else 0
    exp_invalid = 0 if "clean" in scenario else reps_target

    for _ in range(reps_target):
        for step in list(range(1, 16)) + list(range(14, -1, -1)):
            t = step / 15.0
            if "shallow" in scenario:
                sh_y = 420 + 90 * t
                el_x = 405 + 65 * t
                el_y = 520 + 25 * t
                hip_y = 455 + 75 * t
                an_y = 610
            elif "sagging" in scenario:
                sh_y = 420 + 120 * t
                el_x = 405 + 85 * t
                el_y = 520 + 30 * t
                hip_y = 455 + 215 * t
                an_y = 540
            else:  # clean (~75 deg elbow angle)
                sh_y = 420 + 120 * t
                el_x = 405 + 85 * t
                el_y = 520 + 30 * t
                hip_y = 455 + 95 * t
                an_y = 610

            far_vis = 0.45 if view_angle == "45deg_diagonal" else 0.95
            frames.append(add_noise({
                0: {"x": 300, "y": sh_y - 20, "vis": 0.95},
                11: {"x": 400, "y": sh_y, "vis": 0.95}, 12: {"x": 400, "y": sh_y, "vis": far_vis},
                13: {"x": el_x, "y": el_y, "vis": 0.95}, 14: {"x": el_x, "y": el_y, "vis": far_vis},
                15: {"x": 400, "y": 620, "vis": 0.95}, 16: {"x": 400, "y": 620, "vis": far_vis},
                23: {"x": 720, "y": hip_y, "vis": 0.95}, 24: {"x": 720, "y": hip_y, "vis": far_vis},
                27: {"x": 1040, "y": an_y, "vis": 0.95}, 28: {"x": 1040, "y": an_y, "vis": far_vis},
            }))
        for _ in range(5):
            frames.append(add_noise(plank))
    return frames, exp_valid, exp_invalid, False, exercise, view_angle


def _evaluate_synthetic_clip(frames, exercise: str, use_filter: bool, fps: float = 30.0):
    engine = BiomechanicsEngine(exercise_type=exercise, use_filter=use_filter, enable_pose_detector=False)
    filters = {f"{i}_{c}": OneEuroFilter(min_cutoff=1.35, beta=0.04) for i in range(33) for c in ("x", "y")}
    img_shape = (720, 1280, 3)

    angles = []
    latencies_ms = []
    false_fsm_transitions = 0
    prev_state = "READY"

    for idx, raw_lm in enumerate(frames):
        ts = 1.0 + (idx / fps)
        t0 = time.perf_counter()
        if use_filter:
            lm = {}
            for k, v in raw_lm.items():
                lm[k] = {
                    "x": filters[f"{k}_x"].filter(v["x"], ts),
                    "y": filters[f"{k}_y"].filter(v["y"], ts),
                    "vis": v.get("vis", 0.95),
                }
        else:
            lm = raw_lm
        pkt = engine.evaluate_landmarks(lm, img_shape, timestamp=ts, fps=fps)
        latencies_ms.append((time.perf_counter() - t0) * 1000.0)
        angles.append(pkt["primary_angle"])
        if pkt["state"] != prev_state:
            false_fsm_transitions += 1
            prev_state = pkt["state"]

    summary = engine.get_summary()
    return {
        "valid_reps": summary["valid_reps"],
        "invalid_reps": summary["invalid_reps"],
        "total_reps": summary["total_reps"],
        "jitter": _compute_angular_jitter(angles),
        "latencies_ms": latencies_ms,
        "fsm_transitions": false_fsm_transitions,
    }


def _evaluate_video_clip(video_path: str, exercise: str, use_filter: bool, complexity: int = 1):
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise FileNotFoundError(f"Cannot open video: {video_path}")
    fps = cap.get(cv2.CAP_PROP_FPS)
    if fps <= 0 or fps > 120:
        fps = 30.0

    engine = BiomechanicsEngine(exercise_type=exercise, complexity=complexity, use_filter=use_filter)
    angles = []
    latencies_ms = []
    fsm_transitions = 0
    prev_state = "READY"
    frame_idx = 0

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            ts = frame_idx / fps
            t0 = time.perf_counter()
            pkt = engine.process_bgr_frame(frame, timestamp=ts, draw_skeleton=False)
            latencies_ms.append((time.perf_counter() - t0) * 1000.0)
            if pkt["has_person"]:
                angles.append(pkt["primary_angle"])
            if pkt["state"] != prev_state:
                fsm_transitions += 1
                prev_state = pkt["state"]
            frame_idx += 1
    finally:
        cap.release()
        engine.close()

    summary = engine.get_summary()
    return {
        "valid_reps": summary["valid_reps"],
        "invalid_reps": summary["invalid_reps"],
        "total_reps": summary["total_reps"],
        "jitter": _compute_angular_jitter(angles),
        "latencies_ms": latencies_ms,
        "fsm_transitions": fsm_transitions,
    }


def _compute_classification_metrics(tp: int, fp: int, tn: int, fn: int) -> dict:
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
    return {
        "tp": tp, "fp": fp, "tn": tn, "fn": fn,
        "precision": round(precision * 100, 2),
        "recall": round(recall * 100, 2),
        "f1_score": round(f1 * 100, 2),
    }


def run_benchmark(args):
    os.makedirs(args.output_dir, exist_ok=True)
    records = []

    if args.synthetic:
        scenarios = [
            "squat_clean_side",
            "squat_clean_diag",
            "squat_shallow",
            "squat_lean",
            "squat_valgus",
            "squat_anticheat_chair",
            "pushup_clean_side",
            "pushup_clean_diag",
            "pushup_shallow",
            "pushup_sagging",
            "pushup_anticheat_handwave",
        ]
        for sc in scenarios:
            frames, exp_v, exp_inv, is_ac, ex, view = _generate_synthetic_sequence(sc, jitter_px=2.0)
            res_on = _evaluate_synthetic_clip(frames, ex, use_filter=True)
            res_off = _evaluate_synthetic_clip(frames, ex, use_filter=False) if args.ablation else None
            records.append({
                "clip": sc,
                "exercise": ex,
                "view_angle": view,
                "is_anticheat": is_ac,
                "exp_valid": exp_v,
                "exp_invalid": exp_inv,
                "pred_valid": res_on["valid_reps"],
                "pred_invalid": res_on["invalid_reps"],
                "jitter_on": res_on["jitter"],
                "jitter_off": res_off["jitter"] if res_off else None,
                "off_total_reps": res_off["total_reps"] if res_off else None,
                "fsm_on": res_on["fsm_transitions"],
                "fsm_off": res_off["fsm_transitions"] if res_off else None,
                "latencies_ms": res_on["latencies_ms"],
            })
    else:
        if not os.path.exists(args.ground_truth):
            raise FileNotFoundError(
                f"Ground truth file not found: {args.ground_truth}. "
                "Copy datasets_benchmark/ground_truth.example.json or run with --synthetic."
            )
        with open(args.ground_truth, "r", encoding="utf-8") as f:
            gt = json.load(f)
        base_dir = os.path.dirname(os.path.abspath(args.ground_truth))
        for item in gt.get("samples", []):
            vpath = os.path.join(base_dir, item["rel_path"].replace("/", os.sep))
            if not os.path.exists(vpath):
                print(f"[SKIP] Missing video file: {vpath}")
                continue
            res_on = _evaluate_video_clip(vpath, item["exercise"], use_filter=True, complexity=1)
            res_off = _evaluate_video_clip(vpath, item["exercise"], use_filter=False, complexity=1) if args.ablation else None
            records.append({
                "clip": item["rel_path"],
                "exercise": item["exercise"],
                "view_angle": item.get("view_angle", "unknown"),
                "is_anticheat": bool(item.get("is_anticheat_clip", False)),
                "exp_valid": int(item["expected_valid_reps"]),
                "exp_invalid": int(item["expected_invalid_reps"]),
                "pred_valid": res_on["valid_reps"],
                "pred_invalid": res_on["invalid_reps"],
                "jitter_on": res_on["jitter"],
                "jitter_off": res_off["jitter"] if res_off else None,
                "off_total_reps": res_off["total_reps"] if res_off else None,
                "fsm_on": res_on["fsm_transitions"],
                "fsm_off": res_off["fsm_transitions"] if res_off else None,
                "latencies_ms": res_on["latencies_ms"],
            })

    if not records:
        raise RuntimeError("No benchmark samples were evaluated.")

    # Aggregate metrics
    abs_errors = []
    total_exp_reps = 0
    total_pred_reps = 0
    tp = fp = tn = fn = 0
    ac_clips = 0
    ac_false_positives = 0
    all_latencies = []

    for r in records:
        exp_t = r["exp_valid"] + r["exp_invalid"]
        pred_t = r["pred_valid"] + r["pred_invalid"]
        total_exp_reps += exp_t
        total_pred_reps += pred_t
        abs_errors.append(abs(pred_t - exp_t))

        if r["is_anticheat"]:
            ac_clips += 1
            ac_false_positives += pred_t
        else:
            tp += min(r["exp_valid"], r["pred_valid"])
            tn += min(r["exp_invalid"], r["pred_invalid"])
            fp += max(0, r["pred_valid"] - r["exp_valid"])
            fn += max(0, r["pred_invalid"] - r["exp_invalid"])

        all_latencies.extend(r["latencies_ms"])

    mae = sum(abs_errors) / len(abs_errors)
    rep_acc = max(0.0, (1.0 - sum(abs_errors) / max(1, total_exp_reps)) * 100.0)
    cls_metrics = _compute_classification_metrics(tp, fp, tn, fn)
    ac_fpr = (ac_false_positives / max(1, ac_clips)) * 100.0

    # Ablation summary
    ablation_summary = None
    if args.ablation:
        j_on = [r["jitter_on"] for r in records if r["jitter_on"] is not None]
        j_off = [r["jitter_off"] for r in records if r["jitter_off"] is not None]
        mae_off_list = [
            abs((r["off_total_reps"] or 0) - (r["exp_valid"] + r["exp_invalid"]))
            for r in records
        ]
        mean_j_on = sum(j_on) / len(j_on) if j_on else 0.0
        mean_j_off = sum(j_off) / len(j_off) if j_off else 0.0
        reduction = ((mean_j_off - mean_j_on) / mean_j_off * 100.0) if mean_j_off > 0 else 0.0
        ablation_summary = {
            "jitter_with_filter": round(mean_j_on, 3),
            "jitter_without_filter": round(mean_j_off, 3),
            "jitter_reduction_pct": round(reduction, 2),
            "mae_with_filter": round(mae, 3),
            "mae_without_filter": round(sum(mae_off_list) / len(mae_off_list), 3),
        }

    # Performance benchmark (CPU MediaPipe complexity 0 vs 1 on 480x640 test frame if --perf)
    perf_summary = {
        "pipeline_latency_p50_ms": round(_percentile(all_latencies, 50), 3),
        "pipeline_latency_p95_ms": round(_percentile(all_latencies, 95), 3),
    }
    if args.perf:
        dummy_frame = np.zeros((480, 640, 3), dtype=np.uint8)
        for comp in (0, 1):
            eng = BiomechanicsEngine(exercise_type="squat", complexity=comp, use_filter=True)
            lat = []
            try:
                for i in range(15):
                    t0 = time.perf_counter()
                    eng.process_bgr_frame(dummy_frame, timestamp=i / 30.0)
                    lat.append((time.perf_counter() - t0) * 1000.0)
            finally:
                eng.close()
            avg_ms = sum(lat) / len(lat)
            perf_summary[f"mediapipe_cpu_c{comp}_fps"] = round(1000.0 / avg_ms if avg_ms > 0 else 0.0, 1)
            perf_summary[f"mediapipe_cpu_c{comp}_p50_ms"] = round(_percentile(lat, 50), 2)
            perf_summary[f"mediapipe_cpu_c{comp}_p95_ms"] = round(_percentile(lat, 95), 2)

    results = {
        "mode": "synthetic" if args.synthetic else "real_video",
        "num_samples": len(records),
        "rep_counting": {
            "total_expected_reps": total_exp_reps,
            "total_predicted_reps": total_pred_reps,
            "mae": round(mae, 3),
            "accuracy_pct": round(rep_acc, 2),
        },
        "form_classification": cls_metrics,
        "anticheat_false_positive_rate_pct": round(ac_fpr, 2),
        "ablation_one_euro_filter": ablation_summary,
        "performance": perf_summary,
        "per_clip": [
            {k: v for k, v in r.items() if k != "latencies_ms"}
            for r in records
        ],
    }

    json_out = os.path.join(args.output_dir, "benchmark_results.json")
    with open(json_out, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    md_lines = [
        "# STREAK.FIT Quantitative Benchmark Report",
        "",
        f"- **Mode:** `{results['mode']}` ({results['num_samples']} clips)",
        f"- **Rep Counting MAE:** `{results['rep_counting']['mae']}` | **Accuracy:** `{results['rep_counting']['accuracy_pct']}%`",
        f"- **Form Classification:** Precision `{cls_metrics['precision']}%` | Recall `{cls_metrics['recall']}%` | F1-Score `{cls_metrics['f1_score']}%` (TP={cls_metrics['tp']}, FP={cls_metrics['fp']}, TN={cls_metrics['tn']}, FN={cls_metrics['fn']})",
        f"- **Anti-Cheat False Positive Rate:** `{results['anticheat_false_positive_rate_pct']}%`",
        "",
        "## Per-Sample Results",
        "",
        "| Sample | Exercise | View | Expected (V/I) | Predicted (V/I) |",
        "| :--- | :---: | :---: | :---: | :---: |",
    ]
    for r in records:
        md_lines.append(
            f"| `{r['clip']}` | {r['exercise']} | {r['view_angle']} | {r['exp_valid']}/{r['exp_invalid']} | {r['pred_valid']}/{r['pred_invalid']} |"
        )

    if ablation_summary:
        md_lines.extend([
            "",
            "## Ablation Study: 1-Euro Filter (ON vs OFF)",
            "",
            "| Metric | With 1-Euro Filter | Without Filter | Improvement |",
            "| :--- | :---: | :---: | :---: |",
            f"| Angular Jitter (deg/frame) | {ablation_summary['jitter_with_filter']} | {ablation_summary['jitter_without_filter']} | -{ablation_summary['jitter_reduction_pct']}% |",
            f"| Rep Counting MAE | {ablation_summary['mae_with_filter']} | {ablation_summary['mae_without_filter']} | - |",
        ])

    if args.perf:
        md_lines.extend([
            "",
            "## Performance & Latency Benchmark",
            "",
            "| Runtime Mode | Mean FPS | Latency p50 (ms) | Latency p95 (ms) |",
            "| :--- | :---: | :---: | :---: |",
            f"| Python CPU (`complexity=0`) | {perf_summary.get('mediapipe_cpu_c0_fps', 'N/A')} | {perf_summary.get('mediapipe_cpu_c0_p50_ms', 'N/A')} | {perf_summary.get('mediapipe_cpu_c0_p95_ms', 'N/A')} |",
            f"| Python CPU (`complexity=1`) | {perf_summary.get('mediapipe_cpu_c1_fps', 'N/A')} | {perf_summary.get('mediapipe_cpu_c1_p50_ms', 'N/A')} | {perf_summary.get('mediapipe_cpu_c1_p95_ms', 'N/A')} |",
            "| Browser Edge WebGL GPU (`pose_engine.js`) | *Measured in browser* | *Measured in browser* | *Measured in browser* |",
        ])

    md_out = os.path.join(args.output_dir, "BENCHMARK_REPORT.md")
    with open(md_out, "w", encoding="utf-8") as f:
        f.write("\n".join(md_lines) + "\n")

    print(f"[OK] Saved {json_out} and {md_out}")
    print(f"     Accuracy={results['rep_counting']['accuracy_pct']}% | F1={cls_metrics['f1_score']}% | AntiCheat FPR={results['anticheat_false_positive_rate_pct']}%")
    if ablation_summary:
        print(f"     Ablation Jitter: {ablation_summary['jitter_without_filter']} -> {ablation_summary['jitter_with_filter']} deg/frame (-{ablation_summary['jitter_reduction_pct']}%)")


def main():
    parser = argparse.ArgumentParser(description="STREAK.FIT Quantitative Benchmark & Ablation Evaluator")
    parser.add_argument("--ground-truth", default="datasets_benchmark/ground_truth.json")
    parser.add_argument("--output-dir", default="docs")
    parser.add_argument("--ablation", action="store_true", help="Run 1-Euro Filter ON vs OFF ablation study")
    parser.add_argument("--perf", action="store_true", help="Run FPS and latency benchmark")
    parser.add_argument("--synthetic", action="store_true", help="Run on reproducible synthetic trajectories")
    args = parser.parse_args()
    run_benchmark(args)


if __name__ == "__main__":
    main()
