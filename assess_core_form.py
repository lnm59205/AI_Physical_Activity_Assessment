"""Run experimental form scoring on a side-view video or a pose cache."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from cache_validation_poses import extract
from core_ai.form_features import FEATURE_NAMES, form_score, form_verdict, stable_form_verdict, summarize_form
from datasets_benchmark.prepare_core_form_manifest import centered_window


def assess(cache, exercise, model, margin=0.15, stability=False):
    if list(FEATURE_NAMES[exercise]) != model["feature_names"]:
        raise ValueError("Model feature names do not match this evaluator")
    with np.load(cache, allow_pickle=False) as data:
        features = summarize_form(exercise, data["landmarks"], data["shapes"], data["times"])
    score = form_score(features, model)
    bounds = None
    if stability:
        decision, low, high = stable_form_verdict(features, model["participant_stability_models"])
        bounds = [round(low, 5), round(high, 5)] if low is not None else None
    else:
        decision = form_verdict(score, margin=margin)
    reason = None
    if score is None:
        reason = "insufficient_observable_motion"
    elif decision is None:
        reason = "training_subject_sensitivity" if stability else "score_near_decision_boundary"
    return {
        "exercise": exercise, "scope": "experimental side-view clip classification",
        "verdict": {True: "good", False: "bad", None: "unassessed"}[decision],
        "unassessed_reason": reason,
        "abstention_margin": margin if not stability else None,
        "participant_stability_bounds": bounds,
        "score": round(score, 5) if score is not None else None,
        "features": dict(zip(model["feature_names"], features.tolist())) if features is not None else None,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exercise", required=True, choices=FEATURE_NAMES)
    parser.add_argument("--model", type=Path, default=Path("models/core_form_mendeley_v3.json"))
    parser.add_argument("--margin", type=float, default=0.15, help="Score margin around 0.5 for abstaining")
    parser.add_argument("--participant-stability", action="store_true", help="Abstain when leave-one-subject models disagree")
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--video", type=Path)
    inputs.add_argument("--cache", type=Path)
    args = parser.parse_args()
    if not 0 <= args.margin < 0.5:
        parser.error("--margin must be in [0, 0.5)")
    payload = json.loads(args.model.read_text(encoding="utf-8"))
    if payload["schema_version"] != 1:
        parser.error("Unsupported form model schema")
    model = payload["exercises"][args.exercise]
    if args.video:
        video = args.video.resolve()
        clip = {"id": "input", "file": video.name, **centered_window(video, payload["window_max_sec"])}
        with TemporaryDirectory(prefix="streakfit-form-") as scratch:
            folder = Path(scratch)
            extract((clip, video.parent, folder, 16, 640))
            result = assess(folder / "input.npz", args.exercise, model, args.margin, args.participant_stability)
    else:
        result = assess(args.cache, args.exercise, model, args.margin, args.participant_stability)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
