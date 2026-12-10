"""Train squat pass/fail over CFRep intervals and test without supplying rep boundaries."""
import argparse
from collections import Counter
import json
from pathlib import Path

import numpy as np

from core_ai.event_scoring import event_scores, match_events
from core_ai.form_features import FEATURE_NAMES, angle, form_score, form_verdict, summarize_form
from exercises.squat import SquatEvaluator
from train_core_form import train, write_json


FEATURES = {
    "image_2d": FEATURE_NAMES["squat"],
    "image_and_world": (*FEATURE_NAMES["squat"], "world_knee_bottom", "world_knee_extension", "world_knee_range"),
}
MODES = ("image_2d", "world_3d")
TOLERANCE_SEC = 0.45
PRE_DESCENT_SEC = 0.25


def rep_features(landmarks, shapes, times):
    image = summarize_form("squat", landmarks, shapes, times, min_frames=6, min_duration=0.32)
    result = {"image_2d": image, "image_and_world": None}
    if image is None:
        return result
    chains = []
    for joints in ((23, 25, 27), (24, 26, 28)):
        points = landmarks[:, joints, :]
        observable = np.isfinite(points[:, :, 3:]).all(axis=(1, 2))
        visibility = np.minimum(points[:, :, 2], points[:, :, 6]).min(axis=1)
        xyz = points[:, :, 3:6]
        chains.append((np.where(observable, visibility, -1), angle(xyz[:, 0], xyz[:, 1], xyz[:, 2])))
    (lv, la), (rv, ra) = chains
    world = np.where(lv >= rv, la, ra)
    valid = (np.maximum(lv, rv) >= 0.45) & np.isfinite(world)
    if valid.sum() >= max(6, 0.35 * len(landmarks)):
        deep, top = np.quantile(world[valid], (0.15, 0.85))
        result["image_and_world"] = np.r_[image, deep, top, top - deep]
    return result


def interval_features(trace, start, end):
    landmarks, shapes, times = trace
    indices = slice(np.searchsorted(times, start, side="left"), np.searchsorted(times, end, side="right"))
    return rep_features(landmarks[indices], shapes[indices], times[indices])


def ground_truth(clip, video):
    import cv2

    label, = sorted(video.parent.glob(f"{video.stem}_*.json"))
    annotations = json.loads(label.read_text(encoding="utf-8"))["annotations"]
    cap = cv2.VideoCapture(str(video))
    fps = cap.get(cv2.CAP_PROP_FPS)
    cap.release()
    if fps <= 0:
        raise ValueError(f"Cannot read source FPS for {video.name}")
    reps = [
        {"id": i, "start_sec": row["start"] / fps, "time_sec": row["end"] / fps, "valid": row["label"] == "rep"}
        for i, row in enumerate((r for r in annotations if r["label"] in {"rep", "no-rep"}), 1)
    ]
    if [(round(r["time_sec"], 4), r["valid"]) for r in reps] != [(r["time_sec"], r["valid"]) for r in clip["events"]]:
        raise ValueError(f"Source labels no longer match manifest for {clip['id']}")
    return reps


def detect(trace, modes=MODES):
    from evaluate_cached_validation import keypoints

    landmarks, shapes, times = trace
    evaluators = {mode: SquatEvaluator(depth_mode=mode) for mode in modes}
    for row, (h, w), ts in zip(landmarks, shapes, times):
        raw = keypoints(row, h, w)
        for evaluator in evaluators.values():
            evaluator.evaluate(raw, (h, w, 3), ts - times[0] + 1.0)
    result = {}
    for mode, ev in evaluators.items():
        result[mode] = []
        previous_end = times[0]
        for rep in ev.rep_details:
            end = rep["time_stamp"] - 1.0 + times[0]
            start = max(previous_end, end - rep["duration_sec"] - PRE_DESCENT_SEC)
            previous_end = end
            result[mode].append({
                "start_sec": float(start), "time_sec": float(end),
                "rules": rep["result"] == "PASS", "error_code": rep["error_code"],
                "features": interval_features(trace, start, end),
            })
    return result


def read_clip(clip, manifest, cache):
    source = manifest.parent / clip["file"]
    expected = ground_truth(clip, source)
    with np.load(cache / f"{clip['id']}.npz", allow_pickle=False) as data:
        trace = tuple(data[key] for key in ("landmarks", "shapes", "times"))
    for rep in expected:
        rep["features"] = interval_features(trace, rep["start_sec"], rep["time_sec"])
    # Merge the second-session identifier conservatively to prevent subject leakage.
    participant = {"m32": "m3"}.get(clip["participant"], clip["participant"])
    return {"id": clip["id"], "participant": participant, "view": clip["view"], "expected": expected, "detected": detect(trace)}


def tagged_intervals(clip, detector):
    expected = clip["expected"]
    if detector == "reference_intervals":
        yield from ((rep, rep) for rep in expected)
        return
    predicted = clip["detected"][detector]
    for i, j in match_events(expected, predicted, TOLERANCE_SEC):
        yield expected[i], predicted[j]


def fitted(clips, detector, features):
    return train([
        {"features": measured["features"][features], "expected_form_correct": reference["valid"]}
        for clip in clips for reference, measured in tagged_intervals(clip, detector)
    ])


def collect_scores(clip, models):
    rows = []
    for detector, detected in {"reference_intervals": clip["expected"], **clip["detected"]}.items():
        pairs = match_events(clip["expected"], detected, TOLERANCE_SEC)
        match = dict(pairs)
        unmatched_predictions = set(range(len(detected))) - set(match.values())
        heads = [("rules", None, 0.0, 0.5)] if detector != "reference_intervals" else []
        for name in models[detector]:
            heads.extend(((name, name, 0.0, 0.5), (name + "_margin", name, 0.15, 0.5),
                          (name + "_guarded_accept", name, 0.0, 0.60)))
        for name, model, margin, accept_threshold in heads:
            def decision(pred):
                if model is None:
                    return pred["rules"]
                score = form_score(pred["features"][model], models[detector][model])
                return rep_verdict(score, margin, accept_threshold)

            each = []
            for i, ref in enumerate(clip["expected"]):
                j = match.get(i)
                each.append({"ref_id": ref["id"], "label": ref["valid"], "matched": j is not None,
                             "prediction": decision(detected[j]) if j is not None else None})
            rows.append({
                "id": clip["id"], "participant": clip["participant"], "view": clip["view"],
                "detector": detector, "head": name, "matched": len(pairs), "detected": len(detected),
                "extra_accepted": sum(decision(detected[j]) is True for j in unmatched_predictions),
                "reps": each,
            })
    return rows


def rep_verdict(score, margin=0.0, accept_threshold=0.60):
    decision = form_verdict(score, margin)
    return None if decision is True and score < accept_threshold else decision


def summarize(rows):
    out = []
    for detector, head in sorted({(r["detector"], r["head"]) for r in rows}):
        for view in ["all", *sorted({r["view"] for r in rows})]:
            group = [r for r in rows if (r["detector"], r["head"]) == (detector, head)
                     and (view == "all" or r["view"] == view)]
            reps = [rep for row in group for rep in row["reps"]]
            counts = Counter((r["label"], r["prediction"]) for r in reps)
            good, bad = sum(r["label"] for r in reps), sum(not r["label"] for r in reps)
            outcomes = sum(r["prediction"] is not None for r in reps)
            matched = sum(row["matched"] for row in group)
            detected = sum(row["detected"] for row in group)
            out.append({
                "detector": detector, "head": head, "view": view, "reference_reps": len(reps),
                "detection": event_scores({"tp": matched, "fp": detected - matched, "fn": len(reps) - matched}),
                "decisions": outcomes,
                "match_label": counts[True, True] + counts[False, False],
                "valid_accepted": counts[True, True], "valid_references": good,
                "invalid_accepted": counts[False, True], "invalid_flagged": counts[False, False],
                "invalid_references": bad, "extra_accepted": sum(row["extra_accepted"] for row in group),
            })
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=Path("datasets_benchmark/validation_manifest.json"))
    parser.add_argument("--cache", type=Path, default=Path("research_data/pose_cache"))
    parser.add_argument("--report", type=Path, default=Path("docs/CORE_REP_TRAIN_RESULTS.json"))
    parser.add_argument("--model", type=Path, default=Path("models/squat_rep_cfrep.json"))
    parser.add_argument("--feature-input", type=Path, help="Train from precomputed rep features")
    parser.add_argument("--feature-output", type=Path, help="Save squat features without video")
    args = parser.parse_args()
    if args.feature_input:
        payload = json.loads(args.feature_input.read_text(encoding="utf-8"))
        revision, clips = payload["cfrep_revision"], payload["clips"]
    else:
        meta = json.loads(args.manifest.read_text(encoding="utf-8"))
        revision = meta["cfrep_revision"]
        sources = [c for c in meta["clips"] if c["source"] == "CFRep" and c["exercise"] == "squat"]
        clips = []
        for clip in sources:
            clips.append(read_clip(clip, args.manifest, args.cache))
            print(clip["id"], len(clips[-1]["expected"]), flush=True)
    if args.feature_output:
        write_json(args.feature_output, {"cfrep_revision": revision, "clips": clips})
    groups = sorted({c["participant"] for c in clips})
    detectors = ("reference_intervals", *MODES)
    results = []
    for group in groups:
        dev = [c for c in clips if c["participant"] != group]
        test = [c for c in clips if c["participant"] == group]
        models = {detector: {name: fitted(dev, detector, name) for name in FEATURES} for detector in detectors}
        for clip in test:
            results.extend(collect_scores(clip, models))
    totals = summarize(results)
    write_json(args.report, {"cfrep_revision": revision, "held_out_subject_groups": groups, "tolerance_sec": TOLERANCE_SEC,
                             "pre_descent_context_sec": PRE_DESCENT_SEC,
                             "aggregates": totals, "out_of_fold": results})
    write_json(args.model, {"schema_version": 1, "scope": "experimental squat rep validity (CFRep)",
                            "cfrep_revision": revision, "models": {
                                detector: {name: {**fitted(clips, detector, name), "feature_names": list(keys)}
                                           for name, keys in FEATURES.items()} for detector in detectors
                            }})
    for row in totals:
        if row["view"] == "all":
            print(row["detector"], row["head"], row["match_label"], row["reference_reps"], row["invalid_accepted"], row["invalid_references"])


if __name__ == "__main__":
    main()
