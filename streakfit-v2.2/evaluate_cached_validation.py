"""Compare core variants on the exact same cached landmark stream."""
import argparse
from core_ai.event_scoring import TOLERANCE_SEC
from importlib.metadata import version
import json
from pathlib import Path
import platform
import statistics

import numpy as np

from evaluate_research import event_scores, match_events, summarize
from exercises.pushup import PushupEvaluator
from exercises.squat import SquatEvaluator


def keypoints(row, height, width):
    points = {}
    finite = np.isfinite(row)
    for i in np.flatnonzero(finite[:, :3].all(axis=1)):
        x, y, vis, wx, wy, wz, wvis = row[i]
        entry = {"norm_x": float(x), "norm_y": float(y), "x": float(x) * width, "y": float(y) * height, "vis": float(vis)}
        if finite[i, 3:].all():
            entry["world"] = (float(wx), float(wy), float(wz))
            entry["world_vis"] = float(wvis)
        points[i] = entry
    return points or None


def clip_form_decision(valid, invalid):
    return valid > invalid if valid != invalid else None


def evaluate_clip(clip, cached, tolerance):
    name = clip["exercise"]
    if name == "squat":
        modes = {"image_2d": SquatEvaluator(), "world_3d": SquatEvaluator(depth_mode="world_3d")}
    elif name == "pushup":
        modes = {
            "legacy_wrist": PushupEvaluator(scaled_wrist_guard=False),
            "scaled_wrist": PushupEvaluator(),
            "observe_ascent": PushupEvaluator(observe_ascent=True),
            "knee_extension": PushupEvaluator(knee_extension_guard=True),
        }
    else:
        raise ValueError(f"Unsupported exercise {name}")
    visible_count, world_frames = 0, 0
    measured = dict.fromkeys(modes, 0)
    limited = dict.fromkeys(modes, 0)
    with np.load(cached, allow_pickle=False) as data:
        times = data["times"]
        shapes = data["shapes"]
        for ts, (h, w), frame in zip(times, shapes, data["landmarks"]):
            raw = keypoints(frame, h, w)
            visible_count += raw is not None
            for mode, ev in modes.items():
                ev.evaluate(raw, (h, w, 3), 1.0 + ts - times[0])
                if raw and ev.current_primary_angle > 0:
                    measured[mode] += 1
                    limited[mode] += ev.depth_view_limited if name == "squat" else ev.form_view_limited
            if name == "squat":
                world_frames += modes["world_3d"].depth_source == "world_3d"
        start = float(times[0])
        end = float(times[-1])
        frame_count = len(times)
        missing_tail_frames = int(data["missing_tail_frames"].item()) if "missing_tail_frames" in data else 0
    modes_results = {}
    for mode, ev in modes.items():
        predicted = [
            {"time_sec": round(rep["time_stamp"] + start - 1, 3), "valid": rep["result"] == "PASS",
             "error_code": rep["error_code"]}
            for rep in ev.rep_details
        ]
        if "events" in clip:
            metrics = summarize(clip["events"], predicted, tolerance)
        else:
            expected = clip.get("expected_count")
            metrics = {"expected_count": expected, "predicted_count": len(predicted),
                       "absolute_count_error": abs(len(predicted) - expected) if expected is not None else None}
        modes_results[mode] = {
            **metrics, "valid_count": ev.reps_count, "invalid_count": ev.invalid_reps, "events": predicted,
            "measured_frames": measured[mode], "view_limited_frames": limited[mode],
        }
        if "expected_form_correct" in clip:
            modes_results[mode].update(
                expected_form_correct=clip["expected_form_correct"],
                predicted_form_correct=clip_form_decision(ev.reps_count, ev.invalid_reps),
            )
    return {
        **{k: clip[k] for k in ("id", "exercise", "source", "view", "split", "protocol_case", "participant") if k in clip},
        "frame_count": frame_count, "visible_frames": visible_count, "world_frames": world_frames,
        "first_sample_sec": round(start, 4), "last_sample_sec": round(end, 4),
        "missing_tail_frames": missing_tail_frames,
        "results": modes_results,
    }


def summarize_groups(results):
    keys = {}
    for clip in results:
        for name, row in clip["results"].items():
            for view in {clip["view"], "all"}:
                group = (clip["source"], clip["exercise"], clip["split"], view, name)
                keys.setdefault(group, []).append(row)
    overview = []
    for key, rows in sorted(keys.items()):
        assessed = [r for r in rows if r["expected_count"] is not None]
        item = {
            **dict(zip(("source", "exercise", "split", "view", "variant"), key)),
            "clips": len(rows), "assessed_clips": len(assessed),
            "expected": sum(r["expected_count"] for r in assessed) if assessed else None,
            "predicted": sum(r["predicted_count"] for r in assessed) if assessed else None,
            "valid_count_total": sum(r["valid_count"] for r in rows),
            "measured_frames": sum(r["measured_frames"] for r in rows),
            "view_limited_frames": sum(r["view_limited_frames"] for r in rows),
            "mae": round(statistics.mean(r["absolute_count_error"] for r in assessed), 3) if assessed else None,
        }
        if all("detection" in row for row in assessed) and assessed:
            for metric in ("detection", "invalid_form"):
                item[metric] = event_scores({k: sum(r[metric][k] for r in assessed) for k in ("tp", "fp", "fn")})
        labeled = [r for r in rows if "expected_form_correct" in r]
        if labeled:
            form = {}
            for name, actual in (("correct", True), ("incorrect", False)):
                form[name] = {
                    label: sum(r["expected_form_correct"] is actual and r["predicted_form_correct"] is predicted for r in labeled)
                    for label, predicted in (("correct", True), ("incorrect", False), ("unassessed", None))
                }
            decided = len(labeled) - sum(row["unassessed"] for row in form.values())
            correct = form["correct"]["correct"] + form["incorrect"]["incorrect"]
            item["clip_form"] = {
                "labeled": len(labeled), "decided": decided, "coverage": round(decided / len(labeled), 4),
                "accuracy_decided": round(correct / decided, 4) if decided else None,
                "accuracy_all_labeled": round(correct / len(labeled), 4), "confusion": form,
            }
        overview.append(item)
    return overview


def timing_sensitivity(references, results, tolerance):
    held_out = [r for r in results if r["split"] == "held_out_clips" and r["exercise"] == "squat"]
    overview = []
    groups = {"all": held_out}
    for view in sorted({r["view"] for r in held_out}):
        groups[view] = [r for r in held_out if r["view"] == view]
    for window in sorted({0.25, tolerance, 0.75}):
        for view, rows in groups.items():
            if not rows:
                continue
            result = {"tolerance_sec": window, "view": view}
            for mode in ("image_2d", "world_3d"):
                counts = {"tp": 0, "fp": 0, "fn": 0}
                offsets = []
                for row in rows:
                    expected = references[row["id"]]
                    predicted = row["results"][mode]["events"]
                    pairs = match_events(expected, predicted, window)
                    counts["tp"] += len(pairs)
                    counts["fp"] += len(predicted) - len(pairs)
                    counts["fn"] += len(expected) - len(pairs)
                    offsets.extend(predicted[j]["time_sec"] - expected[i]["time_sec"] for i, j in pairs)
                result[mode] = {
                    **event_scores(counts),
                    "median_signed_offset_sec": round(statistics.median(offsets), 3) if offsets else None,
                }
            overview.append(result)
    return overview


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=Path("datasets_benchmark/validation_manifest.json"))
    parser.add_argument("--cache", type=Path, default=Path("research_data/pose_cache"))
    parser.add_argument("--output", type=Path, default=Path("docs/EXPANDED_CORE_RESULTS.json"))
    parser.add_argument("--tolerance-sec", type=float, default=TOLERANCE_SEC)
    parser.add_argument("--clip", action="append")
    parser.add_argument("--allow-partial", action="store_true")
    args = parser.parse_args()
    if args.tolerance_sec <= 0:
        parser.error("--tolerance-sec must be positive")
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    selected = [c for c in manifest["clips"] if not args.clip or c["id"] in args.clip]
    missing = [c["id"] for c in selected if not (args.cache / f"{c['id']}.npz").is_file()]
    if missing and not args.allow_partial:
        parser.error(f"Missing landmark caches: {', '.join(missing)}")
    available = [c for c in selected if c["id"] not in missing]
    if not available or (args.clip and len(selected) != len(set(args.clip))):
        parser.error("No clips selected or unknown ID")
    results = []
    for clip in available:
        row = evaluate_clip(clip, args.cache / f"{clip['id']}.npz", args.tolerance_sec)
        results.append(row)
        print(row["id"], {k: (v["predicted_count"], v.get("detection", {}).get("f1")) for k, v in row["results"].items()})
    report = {
        "environment": {
            "python": platform.python_version(),
            "opencv": version("opencv-python"),
            "mediapipe": version("mediapipe"),
            "os": platform.platform(),
        },
        "matching_tolerance_sec": args.tolerance_sec,
        "missing_caches": missing,
        "aggregate": summarize_groups(results),
        "squat_holdout_timing_sensitivity": timing_sensitivity(
            {c["id"]: c["events"] for c in available if "events" in c}, results, args.tolerance_sec,
        ),
        "clips": results,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(args.output)


if __name__ == "__main__":
    main()
