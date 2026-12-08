"""Paired, timestamp-level exercise benchmark for annotated real video."""
import argparse
from collections import Counter
from functools import lru_cache
import json
from pathlib import Path
import platform
import statistics
import time

import cv2
import mediapipe

from core_ai.engine import BiomechanicsEngine
from exercises.pushup import PushupEvaluator
from exercises.squat import SquatEvaluator


def match_events(expected, predicted, tolerance):
    """Maximize one-to-one chronological matches, then minimize timing error."""
    @lru_cache(None)
    def align(i, j):
        if i == len(expected) or j == len(predicted):
            return 0, 0.0, ()
        options = [align(i + 1, j), align(i, j + 1)]
        delta = abs(expected[i]["time_sec"] - predicted[j]["time_sec"])
        if delta <= tolerance:
            count, cost, pairs = align(i + 1, j + 1)
            options.append((count + 1, cost + delta, ((i, j),) + pairs))
        return max(options, key=lambda result: (result[0], -result[1]))

    return align(0, 0)[2]


def event_scores(totals):
    tp, fp, fn = (totals.get(key, 0) for key in ("tp", "fp", "fn"))
    return {
        "tp": tp, "fp": fp, "fn": fn,
        "precision": round(tp / (tp + fp), 4) if tp + fp else None,
        "recall": round(tp / (tp + fn), 4) if tp + fn else None,
        "f1": round(2 * tp / (2 * tp + fp + fn), 4) if tp + fp + fn else None,
    }


def summarize(expected, predicted, tolerance):
    pairs = match_events(expected, predicted, tolerance)
    matched_ref = {i: j for i, j in pairs}
    matched_predictions = {j: i for i, j in pairs}
    errors = Counter()
    scored = 0
    for i, reference in enumerate(expected):
        if reference.get("valid") is None:
            continue
        scored += 1
        j = matched_ref.get(i)
        if j is None:
            if not reference["valid"]:
                errors["fn"] += 1
        elif not reference["valid"] and not predicted[j]["valid"]:
            errors["tp"] += 1
        elif reference["valid"] and not predicted[j]["valid"]:
            errors["fp"] += 1
        elif not reference["valid"] and predicted[j]["valid"]:
            errors["fn"] += 1

    if expected and all(rep.get("valid") is not None for rep in expected):
        errors["fp"] += sum(not rep["valid"] for j, rep in enumerate(predicted) if j not in matched_predictions)

    return {
        "expected_count": len(expected),
        "predicted_count": len(predicted),
        "absolute_count_error": abs(len(expected) - len(predicted)),
        "detection": event_scores({"tp": len(pairs), "fp": len(predicted) - len(pairs), "fn": len(expected) - len(pairs)}),
        "invalid_form": event_scores(errors),
        "labeled_form_count": scored,
        "matched_pairs": [{"reference": i, "prediction": j} for i, j in pairs],
        "missed_times_sec": [rep["time_sec"] for i, rep in enumerate(expected) if i not in matched_ref],
        "extra_times_sec": [rep["time_sec"] for j, rep in enumerate(predicted) if j not in matched_predictions],
    }


def variants_for(exercise):
    if exercise == "squat":
        return {mode: SquatEvaluator(fusion_mode=mode) for mode in ("legacy", "softmax", "guarded")}
    if exercise == "pushup":
        return {mode: PushupEvaluator(posture_mode=mode) for mode in ("frames", "elapsed")}
    raise ValueError(f"Unsupported exercise: {exercise}")


def analyze_clip(clip, source_root, tolerance):
    path = source_root / clip["file"]
    if not path.is_file():
        raise FileNotFoundError(path)
    cap = cv2.VideoCapture(str(path))
    fps = cap.get(cv2.CAP_PROP_FPS)
    if not cap.isOpened() or not 0 < fps <= 120:
        cap.release()
        raise ValueError(f"Cannot get frame rate for {path}")
    start = round(clip.get("start_sec", 0.0) * fps)
    end = round(clip["end_sec"] * fps) if "end_sec" in clip else int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if not 0 <= start < end:
        cap.release()
        raise ValueError(f"Invalid segment bounds for {path}: {start}, {end}")
    cap.set(cv2.CAP_PROP_POS_FRAMES, start)
    engine = BiomechanicsEngine(exercise_type=clip["exercise"])
    variants = variants_for(clip["exercise"])
    trace = []
    timings_ms = []
    try:
        for frame_idx in range(start, end):
            ok, frame = cap.read()
            if not ok:
                if frame_idx + 1 < end:
                    raise ValueError(f"Read stopped at frame {frame_idx} in {path}")
                break
            source_sec = frame_idx / fps
            timestamp = 1.0 + (frame_idx - start) / fps
            if clip.get("rotate_cw"):
                frame = cv2.rotate(frame, cv2.ROTATE_90_CLOCKWISE)
            h, w = frame.shape[:2]
            if max(h, w) > 1280:
                scale = 1280 / max(h, w)
                frame = cv2.resize(frame, (round(w * scale), round(h * scale)), interpolation=cv2.INTER_AREA)
            before = time.perf_counter()
            engine.detector.process_frame(frame)
            landmarks = engine.detector.get_landmarks(frame.shape, timestamp)
            if frame_idx >= start + 5:
                timings_ms.append((time.perf_counter() - before) * 1000)
            angles = {}
            for name, evaluator in variants.items():
                evaluator.evaluate(landmarks, frame.shape, timestamp)
                packet = evaluator.to_telemetry_dict(bool(landmarks))
                angles[name] = packet["primary_angle"] if landmarks and packet["primary_angle"] > 0 else None
            active = variants["guarded"] if "guarded" in variants else variants["elapsed"]
            trace.append({
                "time_sec": round(source_sec, 3),
                "visible": bool(landmarks),
                "depth_view_limited": bool(getattr(active, "depth_view_limited", False)),
                "angles": angles,
            })
    finally:
        engine.close()
        cap.release()
    if not trace:
        raise ValueError(f"No frames decoded from {path}")
    results = {}
    for name, evaluator in variants.items():
        predicted = [
            {
                "time_sec": round(rep["time_stamp"] - 1.0 + start / fps, 3),
                "valid": rep["result"] == "PASS",
                "error_code": rep["error_code"],
                **{key: rep[key] for key in ("min_knee_angle", "min_elbow_angle", "min_body_angle", "posture_error_ratio") if key in rep},
            }
            for rep in evaluator.rep_details
        ]
        results[name] = {**summarize(clip["events"], predicted, tolerance), "events": predicted}
    return {
        "id": clip["id"], "exercise": clip["exercise"], "view": clip["view"], "source": clip["source"],
        "participant": clip.get("participant"),
        "source_fps": fps, "frame_count": len(trace), "preprocessed_resolution": f"{frame.shape[1]}x{frame.shape[0]}",
        "frames_with_pose": sum(item["visible"] for item in trace),
        "frames_with_limited_view": sum(item["depth_view_limited"] for item in trace),
        "pose_cpu_p50_ms": round(statistics.median(timings_ms), 2) if timings_ms else None,
        "pose_cpu_p95_ms": round(statistics.quantiles(timings_ms, n=20, method="inclusive")[18], 2) if len(timings_ms) > 1 else None,
        "reference_events": clip["events"], "results": results, "trace": trace,
    }


def aggregate(results):
    groups = {}
    for clip in results:
        for variant, r in clip["results"].items():
            for view in (clip["view"], "all"):
                group = groups.setdefault((clip["source"], clip["exercise"], view, variant), [])
                group.append(r)
    return [
        {
            "source": key[0], "exercise": key[1], "view": key[2], "variant": key[3], "clips": len(items),
            "expected": sum(item["expected_count"] for item in items),
            "predicted": sum(item["predicted_count"] for item in items),
            "mae": round(statistics.mean(item["absolute_count_error"] for item in items), 3),
            "form_labels": sum(item["labeled_form_count"] for item in items),
            **{metric: event_scores({k: sum(item[metric][k] for item in items) for k in ("tp", "fp", "fn")})
               for metric in ("detection", "invalid_form")},
        }
        for key, items in sorted(groups.items())
    ]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--manifest", type=Path, default=Path("datasets_benchmark/research_manifest.json"))
    ap.add_argument("--output", type=Path, default=Path("docs/RESEARCH_RESULTS.json"))
    ap.add_argument("--tolerance-sec", type=float, default=0.45)
    ap.add_argument("--clip", action="append", help="Optional clip ID. May be supplied several times.")
    args = ap.parse_args()
    if args.tolerance_sec <= 0:
        ap.error("--tolerance-sec must be positive")
    clips = json.loads(args.manifest.read_text(encoding="utf-8"))["clips"]
    selected = set(args.clip or (clip["id"] for clip in clips))
    if not selected or selected - {clip["id"] for clip in clips}:
        ap.error("No clips or unknown --clip IDs")
    selected_clips = [clip for clip in clips if clip["id"] in selected]
    for clip in selected_clips:
        if not (args.manifest.parent / clip["file"]).is_file():
            ap.error(f"Missing video: {args.manifest.parent / clip['file']}")
        events = clip["events"]
        if any(b["time_sec"] <= a["time_sec"] for a, b in zip(events, events[1:])):
            ap.error(f"{clip['id']}: timestamp order must be strictly increasing")
    results = []
    for clip in selected_clips:
        row = analyze_clip(clip, args.manifest.parent, args.tolerance_sec)
        results.append(row)
        print(row["id"], len(row["reference_events"]), {name: (r["predicted_count"], r["detection"]["f1"]) for name, r in row["results"].items()}, flush=True)
    payload = {
        "environment": {"python": platform.python_version(), "opencv": cv2.__version__, "mediapipe": mediapipe.__version__, "os": platform.platform()},
        "matching_tolerance_sec": args.tolerance_sec, "aggregate": aggregate(results), "clips": results,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Saved {args.output}")


if __name__ == "__main__":
    main()
