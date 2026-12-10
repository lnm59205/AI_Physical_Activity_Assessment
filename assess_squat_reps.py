"""Run the experimental CFRep squat rep assessor on a local video or pose cache."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from core_ai.form_features import angle, form_score
from train_squat_reps import FEATURES, MODES, detect, rep_verdict

FINISH_FEATURES = ("finish_knee_2d_deg", "finish_hip_2d_deg", "finish_knee_3d_deg", "finish_hip_3d_deg")
EXPECTED_V2_FEATURES = (*FEATURES["image_and_world"], *FINISH_FEATURES)


def tail_angles(trace, end, next_start, lookahead_sec=0.35):
    """Measure knee/hip extension right after the rep counter fires."""
    landmarks, shapes, times = trace
    interval = (times >= end - 0.01) & (times <= min(end + lookahead_sec, next_start))
    tail = landmarks[interval]
    if len(tail) < 3:
        return [None] * len(FINISH_FEATURES)
    image = tail[:, :, :2] * shapes[interval, None, ::-1]
    world = tail[:, :, 3:6]
    confidence = tail[:, :, 2]
    world_confidence = np.minimum(confidence, tail[:, :, 6])

    def upper_quantile(points, visibility, left, right):
        angles = np.column_stack([angle(*(points[:, joint] for joint in side)) for side in (left, right)])
        scores = np.column_stack([visibility[:, side].min(axis=1) for side in (left, right)])
        scores[~np.isfinite(angles) | ~np.isfinite(scores)] = -1.0
        side = scores.argmax(axis=1)
        frame = np.arange(len(tail))
        good = scores[frame, side] >= 0.55
        return float(np.quantile(angles[frame, side][good], 0.85)) if good.sum() >= 3 else None

    chains = (((23, 25, 27), (24, 26, 28)), ((11, 23, 25), (12, 24, 26)))
    return [
        upper_quantile(points, visibility, *pair)
        for points, visibility in ((image, confidence), (world, world_confidence))
        for pair in chains
    ]


def score_v2(values, model):
    """Score one 14-feature rep vector with a schema_version=2 logistic bundle."""
    if values is None:
        return None
    raw = np.array([np.nan if v is None else float(v) for v in values], dtype=float)
    medians = np.asarray(model["medians"], dtype=float)
    missing = ~np.isfinite(raw)
    filled = np.where(missing, medians, raw)
    indicator_cols = model.get("missing_indicator_cols") or []
    if indicator_cols:
        indicators = np.array([1.0 if missing[col] else 0.0 for col in indicator_cols], dtype=float)
        filled = np.concatenate([filled, indicators])
    mean = np.asarray(model["mean"], dtype=float)
    scale = np.asarray(model["scale"], dtype=float)
    scale = np.where(scale == 0.0, 1.0, scale)
    weights = np.asarray(model["weights"], dtype=float)
    z = (filled - mean) / scale
    logit = float(np.dot(z, weights) + float(model["bias"]))
    return float(1.0 / (1.0 + np.exp(-np.clip(logit, -50.0, 50.0))))


def assess(cache, detector, head, model):
    schema = model.get("schema_version")
    with np.load(cache, allow_pickle=False) as data:
        trace = tuple(data[key] for key in ("landmarks", "shapes", "times"))
    candidates = detect(trace, (detector,))[detector]
    reps = []

    if schema == 1:
        classifier = model["models"][detector][head]
        if tuple(classifier["feature_names"]) != FEATURES[head]:
            raise ValueError("Model feature names do not match this evaluator")
        for index, candidate in enumerate(candidates, 1):
            score = form_score(candidate["features"][head], classifier)
            verdict = rep_verdict(score)
            reps.append({
                "rep": index, "start_sec": round(candidate["start_sec"], 3), "end_sec": round(candidate["time_sec"], 3),
                "decision": {True: "accepted", False: "flagged", None: "unassessed"}[verdict],
                "score": round(score, 5) if score is not None else None,
                "rules_decision": "accepted" if candidate["rules"] else "flagged",
                "error_code": candidate["error_code"],
            })
        return {"scope": "experimental squat rep validity (CFRep)", "detector": detector, "head": head, "reps": reps}

    if schema == 2:
        if tuple(model["feature_names"]) != EXPECTED_V2_FEATURES:
            raise ValueError("Model v2 feature names do not match this evaluator")
        base_len = len(FEATURES["image_2d"])
        world_len = len(FEATURES["image_and_world"]) - base_len
        lookahead = float(model.get("finish_lookahead_sec", 0.35))
        flag_below = float(model["thresholds"]["flag_below"])
        accept_at = float(model["thresholds"]["accept_at"])
        for index, candidate in enumerate(candidates, 1):
            image = candidate["features"]["image_2d"]
            image_world = candidate["features"]["image_and_world"]
            next_start = candidates[index]["start_sec"] if index < len(candidates) else np.inf
            if image is None:
                score = None
            else:
                world_part = image_world[base_len:].tolist() if image_world is not None else [None] * world_len
                finish = tail_angles(trace, candidate["time_sec"], next_start, lookahead)
                score = score_v2([*image.tolist(), *world_part, *finish], model)
            if score is None:
                decision = "unassessed"
            elif score >= accept_at:
                decision = "accepted"
            elif score < flag_below:
                decision = "flagged"
            else:
                decision = "unassessed"
            reps.append({
                "rep": index, "start_sec": round(candidate["start_sec"], 3), "end_sec": round(candidate["time_sec"], 3),
                "decision": decision,
                "score": round(score, 5) if score is not None else None,
                "rules_decision": "accepted" if candidate["rules"] else "flagged",
                "error_code": candidate["error_code"],
            })
        return {
            "scope": model.get("scope", "experimental squat rep validity (CFRep Kaggle v2)"),
            "model_name": model.get("model_name", "logistic_with_finish"),
            "detector": detector,
            "thresholds": {"flag_below": flag_below, "accept_at": accept_at},
            "reps": reps,
        }

    raise ValueError(f"Unsupported squat rep model schema: {schema}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    camera_detectors = {"side": "image_2d", "front": "world_3d", "diagonal": "world_3d"}
    detector_options = parser.add_mutually_exclusive_group()
    detector_options.add_argument("--detector", choices=MODES)
    detector_options.add_argument("--view", choices=camera_detectors, help="Use the detector validated for this camera angle")
    parser.add_argument("--head", choices=FEATURES, default="image_and_world")
    parser.add_argument("--model", type=Path, default=Path("models/squat_rep_cfrep.json"))
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--video", type=Path)
    group.add_argument("--cache", type=Path)
    args = parser.parse_args()
    detector = args.detector or camera_detectors.get(args.view, "world_3d")
    model = json.loads(args.model.read_text(encoding="utf-8"))
    if args.video:
        from cache_validation_poses import extract

        video = args.video.resolve()
        with TemporaryDirectory(prefix="streakfit-squat-") as scratch:
            folder = Path(scratch)
            extract(({"id": "input", "file": video.name}, video.parent, folder, 32, 1280))
            result = assess(folder / "input.npz", detector, args.head, model)
    else:
        result = assess(args.cache, detector, args.head, model)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
