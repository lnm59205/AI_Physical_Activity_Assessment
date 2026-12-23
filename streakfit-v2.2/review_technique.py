"""Prepare blinded technique labels and verify two independent reviewers' agreement."""
import argparse
from core_ai.event_scoring import TOLERANCE_SEC
from collections import Counter
import hashlib
import json
from pathlib import Path

from evaluate_research import event_scores, match_events


RUBRIC = {
    "TORSO_LEAN": "Squat: trục vai–hông nghiêng quá 45° so với phương thẳng đứng trên 40% pha hạ/đáy. Chấm ở góc ngang hoặc chéo.",
    "SHALLOW_DEPTH": "Squat hoặc push-up: góc gối hoặc khuỷu nhỏ nhất lớn hơn 98,5°. Dùng góc ảnh quan sát được của khớp tương ứng. Chọn unobservable nếu góc chiếu hoặc che khuất cản trở phép đo.",
    "KNEE_VALGUS": "Squat: khoảng cách hai gối nhỏ hơn 72% khoảng cách hai cổ chân khi góc gối nhỏ hơn 120°, trên 45% pha hạ/đáy. Chấm ở góc chính diện.",
    "HIP_SAG": "Push-up: trục vai–hông–cổ chân võng dưới 145° trên 35% thời gian quan sát ở pha hạ/đáy. Chọn unobservable nếu không quan sát được chuỗi khớp.",
}
STATES = {"present", "absent", "unobservable"}


def expected_codes(exercise, view):
    if exercise == "squat":
        return ("KNEE_VALGUS",) if view == "front" else ("SHALLOW_DEPTH", "TORSO_LEAN")
    if exercise == "pushup":
        return ("SHALLOW_DEPTH",) if view == "front" else ("SHALLOW_DEPTH", "HIP_SAG")
    raise ValueError(f"Unsupported exercise: {exercise}")


def reviewer_packet(manifest):
    """Export reference time windows without model output or technical reference labels."""
    clips = []
    for clip in manifest["clips"]:
        codes = expected_codes(clip["exercise"], clip["view"])
        clips.append({
            "id": clip["id"], "file": clip["file"], "exercise": clip["exercise"], "view": clip["view"],
            "rotate_cw": clip.get("rotate_cw", False),
            "reps": [
                {"ref_time_sec": rep["time_sec"], "labels": dict.fromkeys(codes)}
                for rep in clip["events"]
            ],
        })
    assignment = hashlib.sha256(json.dumps(clips, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    return {"assignment": assignment, "reviewer_id": "", "rubric": RUBRIC, "clips": clips}


def validate(packet, template):
    if packet.get("assignment") != template["assignment"]:
        raise ValueError("Review files must use the same assignment template.")
    if packet.get("rubric") != template["rubric"]:
        raise ValueError("Review file changed the rubric.")
    if not isinstance(packet.get("reviewer_id"), str) or not packet["reviewer_id"].strip():
        raise ValueError("Reviewer ID must be a non-empty pseudonym.")
    observed = packet["clips"]
    expected = template["clips"]
    if len(observed) != len(expected):
        raise ValueError("Review file has missing or extra clips.")
    for labeled, clip in zip(observed, expected):
        for name in ("id", "file", "exercise", "view", "rotate_cw"):
            if labeled[name] != clip[name]:
                raise ValueError(f"Review file changed clip metadata: {clip['id']}")
        if len(labeled["reps"]) != len(clip["reps"]):
            raise ValueError(f"Review file changed the repetition list: {clip['id']}")
        for answer, original in zip(labeled["reps"], clip["reps"]):
            if answer["ref_time_sec"] != original["ref_time_sec"] or answer["labels"].keys() != original["labels"].keys():
                raise ValueError(f"Review file changed a repetition or its rubric: {clip['id']}")
            if any(state not in STATES for state in answer["labels"].values()):
                raise ValueError(f"Missing or unsupported label in {clip['id']}, {answer['ref_time_sec']} s")


def agreement(counts):
    pp, pa, ap, aa = (counts[k] for k in ("present/present", "present/absent", "absent/present", "absent/absent"))
    n = pp + pa + ap + aa
    if not n:
        return {"comparable": 0, "agreement": None, "cohen_kappa": None}
    observed = (pp + aa) / n
    expected = ((pp + pa) * (pp + ap) + (ap + aa) * (pa + aa)) / n**2
    return {
        "comparable": n,
        "agreement": round(observed, 4),
        "cohen_kappa": round((observed - expected) / (1 - expected), 4) if expected < 1 else None,
    }


def assess(template, first, second, result, tolerance):
    validate(first, template)
    validate(second, template)
    if first["reviewer_id"].strip().casefold() == second["reviewer_id"].strip().casefold():
        raise ValueError("Two distinct reviewer IDs are required.")
    outputs = {row["id"]: row for row in result["clips"]}
    groups = {}
    pending = []
    for a, b in zip(first["clips"], second["clips"]):
        row = outputs.get(a["id"])
        if row is None:
            raise ValueError(f"Missing benchmark result for {a['id']}")
        if [rep["time_sec"] for rep in row["reference_events"]] != [rep["ref_time_sec"] for rep in a["reps"]]:
            raise ValueError(f"Benchmark reference events differ from the review assignment for {a['id']}")
        variant = "guarded" if a["exercise"] == "squat" else "elapsed"
        predicted = row["results"][variant]["events"]
        expected = [{"time_sec": rep["ref_time_sec"]} for rep in a["reps"]]
        matches = dict(match_events(expected, predicted, tolerance))
        for i, (rep_a, rep_b) in enumerate(zip(a["reps"], b["reps"])):
            for code, label_a in rep_a["labels"].items():
                label_b = rep_b["labels"][code]
                key = a["exercise"], a["view"], code
                counts, metrics = groups.setdefault(key, (Counter(), Counter()))
                counts[f"{label_a}/{label_b}"] += 1
                if label_a != label_b or label_a == "unobservable":
                    pending.append({
                        "clip_id": a["id"], "time_sec": rep_a["ref_time_sec"], "error": code,
                        "reviewers": [label_a, label_b],
                    })
                    continue
                metrics["consensus_labels"] += 1
                j = matches.get(i)
                if j is not None:
                    metrics["consensus_matched"] += 1
                detection = j is not None and predicted[j]["error_code"] == code
                if label_a == "present":
                    metrics["tp" if detection else "fn"] += 1
                elif detection:
                    metrics["fp"] += 1
    return {
        "assignment": template["assignment"],
        "matching_tolerance_sec": tolerance,
        "scope": "primary reported error on labeled reference repetitions; missing positive reps count as FN; unmatched predictions are scored separately by the detection benchmark",
        "results": [
            {
                "exercise": exercise, "view": view, "error": code,
                "review_pairs": dict(counts), **agreement(counts),
                "consensus_labels": metrics["consensus_labels"], "consensus_matched": metrics["consensus_matched"],
                "primary_error": event_scores(metrics),
            }
            for (exercise, view, code), (counts, metrics) in sorted(groups.items())
        ],
        "requires_adjudication_or_better_view": pending,
    }


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path, result):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--manifest", type=Path, default=Path("datasets_benchmark/research_manifest.json"))
    sub = ap.add_subparsers(dest="command", required=True)
    prepare = sub.add_parser("prepare", help="Generate a blank copy to give each reviewer separately")
    prepare.add_argument("--output", type=Path, required=True)
    score = sub.add_parser("score", help="Measure agreement and score consensus labels")
    score.add_argument("review_a", type=Path)
    score.add_argument("review_b", type=Path)
    score.add_argument("--results", type=Path, default=Path("docs/RESEARCH_RESULTS.json"))
    score.add_argument("--output", type=Path, required=True)
    score.add_argument("--tolerance-sec", type=float, default=TOLERANCE_SEC)
    args = ap.parse_args()
    template = reviewer_packet(read(args.manifest))
    if args.command == "prepare":
        result = template
    else:
        if args.tolerance_sec <= 0:
            ap.error("--tolerance-sec must be positive")
        result = assess(template, read(args.review_a), read(args.review_b), read(args.results), args.tolerance_sec)
    write(args.output, result)
    print(args.output)


if __name__ == "__main__":
    main()
