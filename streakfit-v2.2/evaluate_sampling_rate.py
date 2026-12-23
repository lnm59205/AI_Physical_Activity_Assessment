"""Compare identical simulated push-up trajectories across camera sampling rates."""
import argparse
from core_ai.event_scoring import TOLERANCE_SEC
import json
import math
from pathlib import Path

from evaluate_benchmark import _evaluate_synthetic_clip, _generate_synthetic_sequence
from evaluate_research import event_scores, summarize
from exercises.pushup import PushupEvaluator


def resample(frames, rate, source_rate=30):
    for i in range(math.floor((len(frames) - 1) * rate / source_rate) + 1):
        index = i * source_rate / rate
        left = int(index)
        right = min(left + 1, len(frames) - 1)
        weight = index - left
        yield {
            joint: {
                "x": point["x"] + weight * (frames[right][joint]["x"] - point["x"]),
                "y": point["y"] + weight * (frames[right][joint]["y"] - point["y"]),
                "vis": point["vis"],
            }
            for joint, point in frames[left].items()
        }


def compare(seeds):
    results = []
    for fps in (24, 30, 60):
        for mode in ("frames", "elapsed"):
            counts = dict(tp=0, fp=0, fn=0)
            for seed in range(seeds):
                for scenario in ("pushup_clean_side", "pushup_sagging"):
                    frames, labels, _, _, _ = _generate_synthetic_sequence(scenario, jitter_px=2.0, seed=seed)
                    result = _evaluate_synthetic_clip(
                        list(resample(frames, fps)), "pushup", fps=fps, evaluator=PushupEvaluator(posture_mode=mode)
                    )
                    expected = [{"time_sec": rep["time_stamp"], "valid": rep["result"] == "PASS"} for rep in labels]
                    predicted = [
                        {"time_sec": rep["time_stamp"], "valid": rep["result"] == "PASS"}
                        for rep in result["rep_details"]
                    ]
                    metrics = summarize(expected, predicted, TOLERANCE_SEC)
                    for key in counts:
                        counts[key] += metrics["invalid_form"][key]
            results.append({"fps": fps, "mode": mode, "seeds": seeds, **event_scores(counts)})
    return results


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seeds", type=int, default=20)
    ap.add_argument("--output", type=Path, default=Path("docs/SAMPLING_RATE_RESULTS.json"))
    args = ap.parse_args()
    if args.seeds < 1:
        ap.error("--seeds must be positive")
    result = compare(args.seeds)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    for row in result:
        print(row)
