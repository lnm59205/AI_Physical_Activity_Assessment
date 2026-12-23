import argparse
from core_ai.event_scoring import TOLERANCE_SEC
import json
import math
import os
import random
import statistics
import subprocess
import time
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np

from core_ai.engine import BiomechanicsEngine
from core_ai.geometry import BIOMECHANICS_CONFIG, calculate_angle_2d
from core_ai.one_euro_filter import LowPassFilter, OneEuroFilter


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
    valid = [a for a in angles if a > 0.0]
    if len(valid) < 3:
        return 0.0
    deltas = [valid[i] - valid[i - 1] for i in range(1, len(valid))]
    return float(statistics.pstdev(deltas))


def _generate_synthetic_sequence(scenario: str, fps: float = 30.0, jitter_px: float = 0.0, seed: int = 42):
    """
    Generate reproducible 33-landmark trajectories (720x1280) with rep-level timestamps & error codes.
    Returns: (frames_list, expected_reps, is_anticheat, exercise, view_angle)
      expected_reps: list of {"time_stamp": float, "result": "PASS"|"FAIL", "error_code": str}
    """
    rng = random.Random(seed)
    frames = []
    expected_reps = []

    def add_noise(lm_dict):
        if jitter_px <= 0.0:
            return {k: dict(v) for k, v in lm_dict.items()}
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
            for _ in range(60):
                frames.append(add_noise({
                    11: {"x": 600, "y": 180, "vis": 0.95}, 12: {"x": 680, "y": 180, "vis": 0.95},
                    23: {"x": 600, "y": 380, "vis": 0.95}, 24: {"x": 680, "y": 380, "vis": 0.95},
                    25: {"x": 740, "y": 390, "vis": 0.95}, 26: {"x": 820, "y": 390, "vis": 0.95},
                    27: {"x": 740, "y": 540, "vis": 0.95}, 28: {"x": 820, "y": 540, "vis": 0.95},
                }))
            return frames, [], True, exercise, view_angle

        stand = {
            11: {"x": 560, "y": 140, "vis": 0.95}, 12: {"x": 720, "y": 140, "vis": 0.95},
            23: {"x": 570, "y": 330, "vis": 0.95}, 24: {"x": 710, "y": 330, "vis": 0.95},
            25: {"x": 570, "y": 480, "vis": 0.95}, 26: {"x": 710, "y": 480, "vis": 0.95},
            27: {"x": 570, "y": 630, "vis": 0.95}, 28: {"x": 710, "y": 630, "vis": 0.95},
        }
        for _ in range(10):
            frames.append(add_noise(stand))

        # Project the far side closer to the near side for non-frontal clips.
        # Previously every "side" squat had frontal shoulder and ankle spans.
        shift = {"90deg_side": 130, "45deg_diagonal": 85, "0deg_frontal": 0}[view_angle]
        for frame in frames:
            for joint in (12, 24, 26, 28):
                frame[joint]["x"] -= shift
        for joint in (12, 24, 26, 28):
            stand[joint]["x"] -= shift
        reps_target = 5 if "clean" in scenario else 3
        err_code = "NONE"
        if "shallow" in scenario:
            err_code = "SHALLOW_DEPTH"
        elif "squat_lean" in scenario:
            err_code = "TORSO_LEAN"
        elif "valgus" in scenario:
            # Frontal 2D alone cannot establish depth or confirm 3D valgus.
            err_code = "DEPTH_UNCERTAIN"
        elif "borderline" in scenario:
            err_code = "SHALLOW_DEPTH"

        for _ in range(reps_target):
            for step in list(range(1, 16)) + list(range(14, -1, -1)):
                t = step / 15.0
                if "shallow" in scenario:
                    hip_y = 330 + 100 * t
                    knee_x_off = 55 * t
                    sh_x_off = 20 * t
                    sh_y = 140 + 70 * t
                    valgus_in = 0.0
                elif "squat_lean" in scenario:
                    hip_y = 330 + 195 * t
                    knee_x_off = 80 * t
                    sh_x_off = 250 * t
                    sh_y = 140 + 230 * t
                    valgus_in = 0.0
                elif "valgus" in scenario:
                    hip_y = 330 + 155 * t
                    knee_x_off = 0.0
                    sh_x_off = 0.0
                    sh_y = 140 + 120 * t
                    valgus_in = 55 * t
                else:  # Keep the original 5 px above-knee trajectory as a boundary case.
                    hip_y = 330 + (155 if "borderline" in scenario else 195) * t
                    knee_x_off = 80 * t
                    sh_x_off = 30 * t
                    sh_y = 140 + 120 * t
                    valgus_in = 0.0

                far_vis = 0.58 if view_angle == "45deg_diagonal" else 0.95
                frame = add_noise({
                    11: {"x": 560 + sh_x_off, "y": sh_y, "vis": 0.95},
                    12: {"x": 720 + sh_x_off, "y": sh_y, "vis": far_vis},
                    23: {"x": 570 - 15 * t, "y": hip_y, "vis": 0.95},
                    24: {"x": 710 - 15 * t, "y": hip_y, "vis": far_vis},
                    25: {"x": 570 + knee_x_off + valgus_in, "y": 480 + 10 * t, "vis": 0.95},
                    26: {"x": 710 + knee_x_off - valgus_in, "y": 480 + 10 * t, "vis": far_vis},
                    27: {"x": 570, "y": 630, "vis": 0.95},
                    28: {"x": 710, "y": 630, "vis": far_vis},
                })
                for joint in (12, 24, 26, 28):
                    frame[joint]["x"] -= shift
                frames.append(frame)
            expected_reps.append({
                "time_stamp": round(1.0 + (len(frames) - 1) / fps, 2),
                "result": "UNASSESSED" if err_code == "DEPTH_UNCERTAIN" else ("PASS" if err_code == "NONE" else "FAIL"),
                "error_code": err_code,
            })
            for _ in range(5):
                frames.append(add_noise(stand))
        return frames, expected_reps, False, exercise, view_angle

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
        return frames, [], True, exercise, view_angle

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
    err_code = "NONE"
    if "shallow" in scenario:
        err_code = "SHALLOW_DEPTH"
    elif "sagging" in scenario:
        err_code = "HIP_SAG"

    for _ in range(reps_target):
        # Realistic physiological push-up cadence (~1.5s/rep at 30 FPS: 22 frames down, 22 frames up)
        for step in list(range(1, 23)) + list(range(21, -1, -1)):
            t = step / 22.0
            if "shallow" in scenario:
                # Geometrically verified shallow depth: min elbow angle ~103.5 deg (> 98.5 deg, < 116 deg)
                sh_y = 420 + 64 * t
                el_x = 405 + 50 * t
                el_y = 520 + 18 * t
                hip_y = 455 + 52 * t
                an_y = 610
            elif "sagging" in scenario:
                sh_y = 420 + 120 * t
                el_x = 405 + 85 * t
                el_y = 520 + 30 * t
                hip_y = 455 + 215 * t
                an_y = 540
            else:  # clean (~44..75 deg elbow angle, straight plank)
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
        expected_reps.append({
            "time_stamp": round(1.0 + (len(frames) - 1) / fps, 2),
            "result": "PASS" if err_code == "NONE" else "FAIL",
            "error_code": err_code,
        })
        for _ in range(5):
            frames.append(add_noise(plank))
    return frames, expected_reps, False, exercise, view_angle


def _evaluate_synthetic_clip(frames, exercise: str, filter_mode: str = "one_euro", fps: float = 30.0, evaluator=None):
    """
    Evaluate synthetic landmark sequence using NORMALIZED [0, 1] filtering (1:1 identical to PoseDetector & JS SDK).
    filter_mode: 'one_euro' | 'ema' | 'none'
    """
    img_shape = (720, 1280, 3)
    h, w = float(img_shape[0]), float(img_shape[1])
    engine = BiomechanicsEngine(exercise_type=exercise, use_filter=False, enable_pose_detector=False)
    if evaluator is not None:
        engine.register_exercise(exercise, evaluator)
        engine.set_exercise(exercise)
    fcfg = BIOMECHANICS_CONFIG["filter"]

    if filter_mode == "one_euro":
        filters = {
            f"{i}_{c}": OneEuroFilter(
                min_cutoff=fcfg["min_cutoff"],
                beta=fcfg["beta"],
                d_cutoff=fcfg["d_cutoff"],
                max_gap_sec=fcfg["max_gap_sec"],
            )
            for i in range(33)
            for c in ("x", "y")
        }
    elif filter_mode == "ema":
        filters = {f"{i}_{c}": LowPassFilter(alpha=0.35) for i in range(33) for c in ("x", "y")}
    else:
        filters = None

    angles = []
    latencies_ms = []
    fsm_transitions = 0
    prev_state = "READY"

    for idx, raw_lm in enumerate(frames):
        ts = 1.0 + (idx / fps)
        t0 = time.perf_counter()
        lm = {}
        for k, v in raw_lm.items():
            nx = float(v["x"]) / w
            ny = float(v["y"]) / h
            vis = float(v.get("vis", 0.95))
            if filter_mode == "one_euro":
                if vis < fcfg["vis_reset_thresh"]:
                    filters[f"{k}_x"].reset()
                    filters[f"{k}_y"].reset()
                else:
                    nx = filters[f"{k}_x"].filter(nx, ts)
                    ny = filters[f"{k}_y"].filter(ny, ts)
            elif filter_mode == "ema":
                if vis < fcfg["vis_reset_thresh"]:
                    filters[f"{k}_x"].reset()
                    filters[f"{k}_y"].reset()
                else:
                    nx = filters[f"{k}_x"].filter(nx)
                    ny = filters[f"{k}_y"].filter(ny)
            lm[k] = {"norm_x": nx, "norm_y": ny, "x": nx * w, "y": ny * h, "vis": vis, "raw_y_px": v["y"]}

        pkt = engine.evaluate_landmarks(lm, img_shape, timestamp=ts, fps=fps)
        latencies_ms.append((time.perf_counter() - t0) * 1000.0)
        angles.append(pkt["primary_angle"])
        if pkt["state"] != prev_state:
            fsm_transitions += 1
            prev_state = pkt["state"]

    summary = engine.get_summary()
    valid_angles = [a for a in angles if a > 0.0]
    return {
        "valid_reps": summary["valid_reps"],
        "invalid_reps": summary["invalid_reps"],
        "total_reps": summary["total_reps"],
        "form_score": summary["form_score"],
        "rep_details": summary["rep_details"],
        "min_angle": round(min(valid_angles), 2) if valid_angles else 180.0,
        "jitter": _compute_angular_jitter(angles),
        "latencies_ms": latencies_ms,
        "fsm_transitions": fsm_transitions,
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
            h, w = frame.shape[:2]
            if max(h, w) > 1280:
                sc = 1280.0 / float(max(h, w))
                tw = int(w * sc) // 2 * 2
                th = int(h * sc) // 2 * 2
                frame = cv2.resize(frame, (tw, th), interpolation=cv2.INTER_AREA)
            ts = frame_idx / fps
            t0 = time.perf_counter()
            pkt = engine.process_bgr_frame(frame, timestamp=ts, draw_skeleton=False)
            latencies_ms.append((time.perf_counter() - t0) * 1000.0)
            if pkt["has_person"] and pkt["primary_angle"] > 0.0:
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
        "form_score": summary["form_score"],
        "rep_details": summary["rep_details"],
        "duration_sec": round(frame_idx / fps, 2),
        "jitter": _compute_angular_jitter(angles),
        "latencies_ms": latencies_ms,
        "fsm_transitions": fsm_transitions,
    }


def _match_reps_by_timestamp(
    expected_reps: List[dict],
    predicted_reps: List[dict],
    tolerance_sec: float = TOLERANCE_SEC,
) -> dict:
    """
    Rep-level bipartite matching by completion timestamp.
    Prevents two-way error cancellation that clip-sum metrics hide.
    Positive class = PASS (valid form), Negative class = FAIL (invalid form).
    """
    pairs = []
    for ei, e in enumerate(expected_reps):
        for pi, p in enumerate(predicted_reps):
            dt = abs(float(p.get("time_stamp", 0.0)) - float(e.get("time_stamp", 0.0)))
            if dt <= tolerance_sec:
                pairs.append((dt, ei, pi))
    pairs.sort(key=lambda x: x[0])

    matched_e = set()
    matched_p = set()
    tp = fp = tn = fn = 0
    err_code_total = 0
    err_code_correct = 0

    for _, ei, pi in pairs:
        if ei in matched_e or pi in matched_p:
            continue
        matched_e.add(ei)
        matched_p.add(pi)
        exp_res = expected_reps[ei]["result"]
        pred_res = predicted_reps[pi]["result"]
        if exp_res == "PASS" and pred_res == "PASS":
            tp += 1
        elif exp_res == "FAIL" and pred_res == "FAIL":
            tn += 1
            err_code_total += 1
            if expected_reps[ei].get("error_code") == predicted_reps[pi].get("error_code"):
                err_code_correct += 1
        elif exp_res == "FAIL" and pred_res == "PASS":
            fp += 1
            err_code_total += 1
        elif exp_res == "PASS" and pred_res == "FAIL":
            fn += 1

    # Unmatched expected reps (missed detections)
    for ei, e in enumerate(expected_reps):
        if ei not in matched_e:
            if e["result"] == "PASS":
                fn += 1
            else:
                err_code_total += 1

    # Unmatched predicted reps (spurious detections)
    for pi, p in enumerate(predicted_reps):
        if pi not in matched_p:
            if p["result"] == "PASS":
                fp += 1

    return {
        "tp": tp, "fp": fp, "tn": tn, "fn": fn,
        "matched_reps": len(matched_e),
        "err_code_correct": err_code_correct,
        "err_code_total": err_code_total,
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


def _run_aspect_ratio_ablation() -> dict:
    """Quantify true 90-degree anatomical angle error with vs without Isotropic Metric Space."""
    results = {}
    for label, (w, h) in [("16:9 (1280x720)", (1280.0, 720.0)), ("9:16 (720x1280)", (720.0, 1280.0))]:
        # True 90-degree angle rotated 45 deg in pixel space: A=(x0+100, y0-100), B=(x0, y0), C=(x0+100, y0+100)
        b_px = (w * 0.5, h * 0.5)
        a_px = (b_px[0] + 100.0, b_px[1] - 100.0)
        c_px = (b_px[0] + 100.0, b_px[1] + 100.0)
        a_n = (a_px[0] / w, a_px[1] / h)
        b_n = (b_px[0] / w, b_px[1] / h)
        c_n = (c_px[0] / w, c_px[1] / h)
        naive_angle = calculate_angle_2d(a_n, b_n, c_n)
        iso_angle = calculate_angle_2d(a_px, b_px, c_px)
        results[label] = {
            "true_angle_deg": 90.0,
            "naive_normalized_deg": round(naive_angle, 2),
            "naive_error_deg": round(abs(naive_angle - 90.0), 2),
            "isotropic_deg": round(iso_angle, 2),
            "isotropic_error_deg": round(abs(iso_angle - 90.0), 4),
        }
    return results


def _run_js_parity_check(scenarios_payload: Dict[str, dict]) -> Optional[dict]:
    """Run identical normalized landmark trajectories through Node.js StreakFitCore (pose_engine.js)."""
    js_runner = r"""
const fs = require('fs');
const vm = require('vm');
const input = JSON.parse(fs.readFileSync(0, 'utf8'));
const sandbox = { window: {}, console, Math, Number, Object, Array, Set, Date, performance: { now: () => 0 } };
sandbox.global = sandbox;
vm.runInNewContext(fs.readFileSync('public/core/pose_engine.js', 'utf8'), sandbox);
const SF = sandbox.StreakFitCore || sandbox.window.StreakFitCore;
const out = {};
for (const [sc, info] of Object.entries(input)) {
  const bank = new SF.LandmarkFilterBank();
  const ev = info.exercise === 'squat' ? new SF.SquatBiomechanicsEvaluator() : new SF.PushupBiomechanicsEvaluator();
  info.frames.forEach((raw, idx) => {
    const ts = 1.0 + idx / 30.0;
    const lm = bank.filterLandmarks(raw, ts, 1280 / 720);
    ev.evaluate(lm, ts, false);
  });
  out[sc] = {
    valid_reps: ev.repsCount,
    invalid_reps: ev.invalidRepsCount,
    form_score: ev.formScore,
    error_codes: ev.repDetails.map(d => d.error_code)
  };
}
process.stdout.write(JSON.stringify(out));
"""
    try:
        proc = subprocess.run(
            ["node", "-e", js_runner],
            input=json.dumps(scenarios_payload),
            text=True,
            capture_output=True,
            timeout=30,
        )
        if proc.returncode != 0:
            return {"available": False, "error": proc.stderr.strip()}
        return {"available": True, "results": json.loads(proc.stdout)}
    except Exception as exc:
        return {"available": False, "error": str(exc)}


def _find_perf_sample_video() -> Optional[str]:
    candidates = [
        "datasets_benchmark/squat/squat_sample_1.mp4",
        "datasets_benchmark/pushup/pushup_sample_1.mp4",
        "datasets_benchmark/squat/squat_side_profile_gym.mp4",
    ]
    for p in candidates:
        if os.path.isfile(p):
            return p
    return None


def run_benchmark(args):
    os.makedirs(args.output_dir, exist_ok=True)
    records = []
    js_payload = {}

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
            clean_frames, expected_reps, is_ac, ex, view = _generate_synthetic_sequence(sc, jitter_px=0.0)
            frames, _, _, _, _ = _generate_synthetic_sequence(sc, jitter_px=2.0, seed=42)
            res_clean = _evaluate_synthetic_clip(clean_frames, ex, filter_mode="none")
            res_on = _evaluate_synthetic_clip(frames, ex, filter_mode="one_euro")
            res_ema = _evaluate_synthetic_clip(frames, ex, filter_mode="ema") if args.ablation else None
            res_off = _evaluate_synthetic_clip(frames, ex, filter_mode="none") if args.ablation else None

            exp_v = sum(1 for r in expected_reps if r["result"] == "PASS")
            exp_inv = sum(1 for r in expected_reps if r["result"] == "FAIL")

            records.append({
                "clip": sc,
                "exercise": ex,
                "view_angle": view,
                "is_anticheat": is_ac,
                "duration_sec": round(len(frames) / 30.0, 2),
                "exp_valid": exp_v,
                "exp_invalid": exp_inv,
                "expected_reps": expected_reps,
                "pred_valid": res_on["valid_reps"],
                "pred_invalid": res_on["invalid_reps"],
                "pred_form_score": res_on["form_score"],
                "pred_rep_details": res_on["rep_details"],
                "pred_error_codes": [d.get("error_code", "NONE") for d in res_on["rep_details"]],
                "clean_min_angle": res_clean["min_angle"],
                "on_min_angle": res_on["min_angle"],
                "ema_min_angle": res_ema["min_angle"] if res_ema else None,
                "jitter_on": res_on["jitter"],
                "jitter_ema": res_ema["jitter"] if res_ema else None,
                "jitter_off": res_off["jitter"] if res_off else None,
                "off_total_reps": res_off["total_reps"] if res_off else None,
                "ema_total_reps": res_ema["total_reps"] if res_ema else None,
                "fsm_on": res_on["fsm_transitions"],
                "fsm_off": res_off["fsm_transitions"] if res_off else None,
                "latencies_ms": res_on["latencies_ms"],
            })

            if args.parity:
                js_payload[sc] = {
                    "exercise": ex,
                    "frames": [
                        {str(k): {"x": v["x"] / 1280.0, "y": v["y"] / 720.0, "vis": v.get("vis", 0.95)} for k, v in fr.items()}
                        for fr in frames
                    ],
                }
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
                "duration_sec": res_on["duration_sec"],
                "exp_valid": int(item["expected_valid_reps"]),
                "exp_invalid": int(item["expected_invalid_reps"]),
                "expected_reps": item.get("rep_annotations"),
                "pred_valid": res_on["valid_reps"],
                "pred_invalid": res_on["invalid_reps"],
                "pred_form_score": res_on["form_score"],
                "pred_rep_details": res_on["rep_details"],
                "pred_error_codes": [d.get("error_code", "NONE") for d in res_on["rep_details"]],
                "jitter_on": res_on["jitter"],
                "jitter_ema": None,
                "jitter_off": res_off["jitter"] if res_off else None,
                "off_total_reps": res_off["total_reps"] if res_off else None,
                "ema_total_reps": None,
                "fsm_on": res_on["fsm_transitions"],
                "fsm_off": res_off["fsm_transitions"] if res_off else None,
                "latencies_ms": res_on["latencies_ms"],
            })

    if not records:
        raise RuntimeError("No benchmark samples were evaluated.")

    # Aggregate metrics (rep-level timestamp matching whenever rep annotations exist)
    abs_errors = []
    total_exp_reps = 0
    total_pred_reps = 0
    tp = fp = tn = fn = 0
    err_code_correct = 0
    err_code_total = 0
    uses_rep_level = all(r.get("expected_reps") is not None for r in records if not r["is_anticheat"])

    ac_clips = 0
    ac_clips_failed = 0
    ac_false_reps = 0
    ac_total_sec = 0.0
    all_latencies = []

    for r in records:
        exp_t = r["exp_valid"] + r["exp_invalid"]
        pred_t = r["pred_valid"] + r["pred_invalid"]
        total_exp_reps += exp_t
        total_pred_reps += pred_t
        abs_errors.append(abs(pred_t - exp_t))

        if r["is_anticheat"]:
            ac_clips += 1
            ac_total_sec += r.get("duration_sec", 0.0)
            ac_false_reps += pred_t
            if pred_t > 0:
                ac_clips_failed += 1
        elif r.get("expected_reps") is not None:
            m = _match_reps_by_timestamp(r["expected_reps"], r["pred_rep_details"])
            tp += m["tp"]
            fp += m["fp"]
            tn += m["tn"]
            fn += m["fn"]
            err_code_correct += m["err_code_correct"]
            err_code_total += m["err_code_total"]
        else:
            tp += min(r["exp_valid"], r["pred_valid"])
            tn += min(r["exp_invalid"], r["pred_invalid"])
            fp += max(0, r["pred_valid"] - r["exp_valid"])
            fn += max(0, r["pred_invalid"] - r["exp_invalid"])

        all_latencies.extend(r["latencies_ms"])

    mae = sum(abs_errors) / len(abs_errors)
    rep_acc = max(0.0, (1.0 - sum(abs_errors) / max(1, total_exp_reps)) * 100.0)
    cls_metrics = _compute_classification_metrics(tp, fp, tn, fn)
    cls_metrics["evaluation_granularity"] = "rep_level_timestamp_matched" if uses_rep_level else "clip_level_aggregate"
    if err_code_total > 0:
        cls_metrics["error_type_accuracy_pct"] = round(err_code_correct / err_code_total * 100.0, 2)

    ac_clip_fpr = (ac_clips_failed / ac_clips * 100.0) if ac_clips > 0 else 0.0
    ac_fp_per_min = (ac_false_reps / (ac_total_sec / 60.0)) if ac_total_sec > 0 else 0.0

    # Ablation summary (Filter comparison + Aspect-Ratio Isotropic comparison)
    ablation_summary = None
    if args.ablation:
        j_on = [r["jitter_on"] for r in records if r["jitter_on"] is not None]
        j_off = [r["jitter_off"] for r in records if r["jitter_off"] is not None]
        j_ema = [r["jitter_ema"] for r in records if r["jitter_ema"] is not None]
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
            "aspect_ratio_ablation": _run_aspect_ratio_ablation(),
        }

        # Stationary jitter reduction & peak-angle error (synthetic)
        stat_recs = [r for r in records if r["clip"] == "squat_anticheat_chair"]
        if stat_recs and stat_recs[0]["jitter_off"]:
            sr = stat_recs[0]
            ablation_summary["stationary_jitter_on"] = round(sr["jitter_on"], 3)
            ablation_summary["stationary_jitter_off"] = round(sr["jitter_off"], 3)
            ablation_summary["stationary_jitter_reduction_pct"] = round(
                (sr["jitter_off"] - sr["jitter_on"]) / sr["jitter_off"] * 100.0, 2
            )
        if j_ema:
            ablation_summary["jitter_with_ema"] = round(sum(j_ema) / len(j_ema), 3)
            peak_err_1e = [
                abs(r["on_min_angle"] - r["clean_min_angle"])
                for r in records if not r["is_anticheat"] and r.get("clean_min_angle") is not None
            ]
            peak_err_ema = [
                abs(r["ema_min_angle"] - r["clean_min_angle"])
                for r in records if not r["is_anticheat"] and r.get("ema_min_angle") is not None
            ]
            if peak_err_1e:
                ablation_summary["peak_angle_mae_one_euro_deg"] = round(statistics.mean(peak_err_1e), 2)
            if peak_err_ema:
                ablation_summary["peak_angle_mae_ema_deg"] = round(statistics.mean(peak_err_ema), 2)

    # Cross-Engine Python vs JS Parity Check
    parity_summary = None
    if args.parity and js_payload:
        js_res = _run_js_parity_check(js_payload)
        if js_res and js_res.get("available"):
            matches = 0
            comparisons = []
            for r in records:
                j = js_res["results"].get(r["clip"], {})
                same = (
                    j.get("valid_reps") == r["pred_valid"]
                    and j.get("invalid_reps") == r["pred_invalid"]
                    and j.get("error_codes") == r["pred_error_codes"]
                )
                if same:
                    matches += 1
                comparisons.append({
                    "clip": r["clip"],
                    "python": f"{r['pred_valid']}/{r['pred_invalid']}",
                    "javascript": f"{j.get('valid_reps')}/{j.get('invalid_reps')}",
                    "python_errors": r["pred_error_codes"],
                    "js_errors": j.get("error_codes"),
                    "match": same,
                })
            parity_summary = {
                "available": True,
                "matched_clips": matches,
                "total_clips": len(records),
                "parity_pct": round(matches / len(records) * 100.0, 2),
                "comparisons": comparisons,
            }
        else:
            parity_summary = js_res

    # Performance benchmark on REAL human video frames (not empty black frames!)
    perf_summary = {
        "pipeline_math_fsm_p50_ms": round(_percentile(all_latencies, 50), 3),
        "pipeline_math_fsm_p95_ms": round(_percentile(all_latencies, 95), 3),
    }
    if args.perf:
        sample_vid = _find_perf_sample_video()
        frames_for_perf = []
        perf_source = "synthetic_blank_fallback_no_human"
        perf_resolution = "640x480"
        if sample_vid:
            cap = cv2.VideoCapture(sample_vid)
            while len(frames_for_perf) < 65:
                ret, frm = cap.read()
                if not ret:
                    break
                h, w = frm.shape[:2]
                if max(h, w) > 1280:
                    sc = 1280.0 / float(max(h, w))
                    frm = cv2.resize(frm, (int(w * sc) // 2 * 2, int(h * sc) // 2 * 2))
                frames_for_perf.append(frm)
            cap.release()
            if frames_for_perf:
                perf_source = sample_vid
                perf_resolution = f"{frames_for_perf[0].shape[1]}x{frames_for_perf[0].shape[0]}"
        if not frames_for_perf:
            frames_for_perf = [np.zeros((480, 640, 3), dtype=np.uint8) for _ in range(20)]

        perf_summary["perf_source"] = perf_source
        perf_summary["perf_resolution"] = perf_resolution
        perf_summary["perf_frames_measured"] = max(1, len(frames_for_perf) - 5)

        for comp in (0, 1):
            eng = BiomechanicsEngine(exercise_type="squat", complexity=comp, use_filter=True)
            lat = []
            try:
                for i, frm in enumerate(frames_for_perf):
                    t0 = time.perf_counter()
                    eng.process_bgr_frame(frm, timestamp=i / 30.0)
                    dt_ms = (time.perf_counter() - t0) * 1000.0
                    if i >= 5:  # skip 5 warmup frames
                        lat.append(dt_ms)
            finally:
                eng.close()
            avg_ms = sum(lat) / len(lat) if lat else 0.0
            perf_summary[f"mediapipe_cpu_c{comp}_fps"] = round(1000.0 / avg_ms if avg_ms > 0 else 0.0, 1)
            perf_summary[f"mediapipe_cpu_c{comp}_p50_ms"] = round(_percentile(lat, 50), 2)
            perf_summary[f"mediapipe_cpu_c{comp}_p95_ms"] = round(_percentile(lat, 95), 2)

    results = {
        "mode": "synthetic" if args.synthetic else "real_video",
        "num_samples": len(records),
        "filter_config": BIOMECHANICS_CONFIG["filter"],
        "rep_counting": {
            "total_expected_reps": total_exp_reps,
            "total_predicted_reps": total_pred_reps,
            "mae": round(mae, 3),
            "accuracy_pct": round(rep_acc, 2),
        },
        "form_classification": cls_metrics,
        "anticheat": {
            "num_clips": ac_clips,
            "clips_with_false_rep": ac_clips_failed,
            "clip_false_positive_rate_pct": round(ac_clip_fpr, 2),
            "false_reps_total": ac_false_reps,
            "false_reps_per_min": round(ac_fp_per_min, 2),
        },
        "parity_python_vs_js": parity_summary,
        "ablation": ablation_summary,
        "performance": perf_summary,
        "per_clip": [
            {k: v for k, v in r.items() if k not in ("latencies_ms", "expected_reps", "pred_rep_details")}
            for r in records
        ],
    }

    suffix = "" if args.synthetic else "_real_video"
    json_out = os.path.join(args.output_dir, f"benchmark_results{suffix}.json")
    with open(json_out, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    md_lines = [
        "# STREAK.FIT Quantitative Benchmark Report",
        "",
        f"- **Mode:** `{results['mode']}` ({results['num_samples']} clips)",
        f"- **1-Euro Filter Config:** `min_cutoff={BIOMECHANICS_CONFIG['filter']['min_cutoff']} Hz`, `beta={BIOMECHANICS_CONFIG['filter']['beta']}`, `d_cutoff={BIOMECHANICS_CONFIG['filter']['d_cutoff']} Hz` (normalized `[0, 1]` scale)",
        f"- **Rep Counting MAE:** `{results['rep_counting']['mae']}` | **Accuracy:** `{results['rep_counting']['accuracy_pct']}%`",
        f"- **Form Classification (`{cls_metrics['evaluation_granularity']}`):** Precision `{cls_metrics['precision']}%` | Recall `{cls_metrics['recall']}%` | F1-Score `{cls_metrics['f1_score']}%` (TP={cls_metrics['tp']}, FP={cls_metrics['fp']}, TN={cls_metrics['tn']}, FN={cls_metrics['fn']})",
    ]
    if "error_type_accuracy_pct" in cls_metrics:
        md_lines.append(f"- **Failure Error-Code Exact Accuracy:** `{cls_metrics['error_type_accuracy_pct']}%`")
    md_lines.append(
        f"- **Anti-Cheat:** Clip FPR `{results['anticheat']['clip_false_positive_rate_pct']}%` ({ac_clips_failed}/{ac_clips} clips) | False Reps `{ac_false_reps}` (`{results['anticheat']['false_reps_per_min']}` reps/min)"
    )

    md_lines.extend([
        "",
        "## Per-Sample Results",
        "",
        "| Sample | Exercise | View | Expected (V/I) | Predicted (V/I) | Form Score | Error Codes |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :--- |",
    ])
    for r in records:
        errs = ", ".join(sorted(set(c for c in r["pred_error_codes"] if c != "NONE"))) or "-"
        md_lines.append(
            f"| `{r['clip']}` | {r['exercise']} | {r['view_angle']} | {r['exp_valid']}/{r['exp_invalid']} | {r['pred_valid']}/{r['pred_invalid']} | {r['pred_form_score']}% | `{errs}` |"
        )

    if parity_summary and parity_summary.get("available"):
        md_lines.extend([
            "",
            f"## Cross-Engine Parity: Python vs JavaScript (`{parity_summary['matched_clips']}/{parity_summary['total_clips']}` = `{parity_summary['parity_pct']}%`)",
            "",
            "| Scenario | Python (V/I) | JavaScript (V/I) | Match |",
            "| :--- | :---: | :---: | :---: |",
        ])
        for c in parity_summary["comparisons"]:
            md_lines.append(
                f"| `{c['clip']}` | {c['python']} | {c['javascript']} | {'PASS' if c['match'] else 'DIFF'} |"
            )

    if ablation_summary:
        md_lines.extend([
            "",
            "## Ablation Study: Adaptive 1-Euro Filter vs Static EMA vs No Filter",
            "",
            "| Metric | 1-Euro Filter (ON) | Static EMA (α=0.35) | Without Filter |",
            "| :--- | :---: | :---: | :---: |",
            f"| Mean Angular Jitter (deg/frame) | {ablation_summary['jitter_with_filter']} | {ablation_summary.get('jitter_with_ema', 'N/A')} | {ablation_summary['jitter_without_filter']} |",
            f"| Stationary Jitter Reduction | -{ablation_summary.get('stationary_jitter_reduction_pct', ablation_summary['jitter_reduction_pct'])}% | - | baseline |",
            f"| Peak Depth Angle MAE vs Ground Truth | {ablation_summary.get('peak_angle_mae_one_euro_deg', 'N/A')}° | {ablation_summary.get('peak_angle_mae_ema_deg', 'N/A')}° | - |",
            f"| Rep Counting MAE | {ablation_summary['mae_with_filter']} | - | {ablation_summary['mae_without_filter']} |",
            "",
            "### Aspect-Ratio Distortion Ablation (True 90° Joint Angle)",
            "",
            "| Frame Aspect Ratio | Naive Normalized `[0,1]` Angle | Naive Error | Isotropic Metric Space | Isotropic Error |",
            "| :--- | :---: | :---: | :---: | :---: |",
        ])
        for aspect_label, row in ablation_summary["aspect_ratio_ablation"].items():
            md_lines.append(
                f"| {aspect_label} | {row['naive_normalized_deg']}° | ±{row['naive_error_deg']}° | {row['isotropic_deg']}° | {row['isotropic_error_deg']}° |"
            )

    if args.perf:
        pipeline_label = "Core Math + FSM only (Python)" if args.synthetic else "Clip Frame Processing (MediaPipe + FSM)"
        md_lines.extend([
            "",
            "## Performance & Latency Benchmark",
            "",
            f"- **Measurement Source:** `{perf_summary['perf_source']}` ({perf_summary['perf_resolution']}, {perf_summary['perf_frames_measured']} active frames after 5-frame warmup)",
            "",
            "| Runtime Mode | Mean FPS | Latency p50 (ms) | Latency p95 (ms) |",
            "| :--- | :---: | :---: | :---: |",
            f"| {pipeline_label} | - | {perf_summary['pipeline_math_fsm_p50_ms']} | {perf_summary['pipeline_math_fsm_p95_ms']} |",
            f"| Python CPU MediaPipe (`complexity=0`) | {perf_summary.get('mediapipe_cpu_c0_fps', 'N/A')} | {perf_summary.get('mediapipe_cpu_c0_p50_ms', 'N/A')} | {perf_summary.get('mediapipe_cpu_c0_p95_ms', 'N/A')} |",
            f"| Python CPU MediaPipe (`complexity=1`) | {perf_summary.get('mediapipe_cpu_c1_fps', 'N/A')} | {perf_summary.get('mediapipe_cpu_c1_p50_ms', 'N/A')} | {perf_summary.get('mediapipe_cpu_c1_p95_ms', 'N/A')} |",
            "| Browser Edge WebGL GPU (`pose_engine.js`) | *Call `engine.getPerformanceReport()` on demo machine* | *Measured in browser* | *Measured in browser* |",
        ])

    md_out = os.path.join(args.output_dir, f"BENCHMARK_REPORT{suffix}.md")
    with open(md_out, "w", encoding="utf-8") as f:
        f.write("\n".join(md_lines) + "\n")

    print(f"[OK] Saved {json_out} and {md_out}")
    print(
        f"     Accuracy={results['rep_counting']['accuracy_pct']}% | "
        f"F1={cls_metrics['f1_score']}% ({cls_metrics['evaluation_granularity']}) | "
        f"AntiCheat Clip FPR={results['anticheat']['clip_false_positive_rate_pct']}%"
    )
    if parity_summary and parity_summary.get("available"):
        print(f"     Python vs JS Parity: {parity_summary['matched_clips']}/{parity_summary['total_clips']} ({parity_summary['parity_pct']}%)")
    if ablation_summary:
        print(
            f"     Ablation Jitter: {ablation_summary['jitter_without_filter']} -> {ablation_summary['jitter_with_filter']} deg/frame "
            f"(-{ablation_summary['jitter_reduction_pct']}%)"
        )


def main():
    parser = argparse.ArgumentParser(description="STREAK.FIT Quantitative Benchmark & Ablation Evaluator")
    parser.add_argument("--ground-truth", default="datasets_benchmark/ground_truth.json")
    parser.add_argument("--output-dir", default="docs")
    parser.add_argument("--ablation", action="store_true", help="Run 1-Euro vs EMA vs No-Filter & Isotropic ablation study")
    parser.add_argument("--perf", action="store_true", help="Run FPS and latency benchmark on real video frames")
    parser.add_argument("--parity", action="store_true", help="Run cross-engine Python vs JavaScript parity check via Node.js")
    parser.add_argument("--synthetic", action="store_true", help="Run on reproducible synthetic trajectories")
    args = parser.parse_args()
    run_benchmark(args)


if __name__ == "__main__":
    main()
