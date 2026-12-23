"""Create development and held-out clip manifests for the expanded validation."""
import argparse
import json
from pathlib import Path
import re

import cv2

from datasets_benchmark.build_ground_truth_manifest import AB_PRESET, build_manifest, validate_manifest


PUSHUP_CHALLENGES = {
    "push up toe tap": "footwork variant",
    "box push-ups": "box push-up variant",
    "push up (on knees)": "knee-supported variant",
    "reverse lunges challenge": "different exercise",
    "c-curl twist": "different exercise",
    "donkey kick + cross": "different exercise",
}


def cfrep_clip(video, data_root, prior_ids):
    label, = sorted(video.parent.glob(f"{video.stem}_*.json"))
    payload = json.loads(label.read_text(encoding="utf-8"))
    cap = cv2.VideoCapture(str(video))
    fps = cap.get(cv2.CAP_PROP_FPS)
    cap.release()
    if fps <= 0:
        raise ValueError(f"Cannot read FPS of {video.name}")
    segments = [r for r in payload["annotations"] if r["label"] in {"rep", "no-rep"}]
    binary = "".join("1" if r["label"] == "rep" else "0" for r in segments)
    if binary != payload["binary_label"]:
        raise ValueError(f"Binary labels disagree with annotations in {label.name}")
    if any(r["start"] > r["end"] for r in segments) or any(
        later["start"] <= before["end"] for before, later in zip(segments, segments[1:])
    ):
        return None
    view, participant = video.stem.split("_")[1:3]
    return {
        "id": video.stem, "exercise": "squat", "file": f"../{data_root.name}/cfrep_sources/{video.name}",
        "source": "CFRep", "view": {"diag": "diagonal"}.get(view, view),
        "participant": participant, "split": "development" if video.stem in prior_ids else "held_out_clips",
        "events": [{"time_sec": round(r["end"] / fps, 4), "valid": r["label"] == "rep"} for r in segments],
    }


def build(project_root, *, preset=None, sessions=12):
    if preset is not None:
        manifest = build_manifest(preset=preset, sessions=sessions)
        ok, errors = validate_manifest(manifest)
        if not ok:
            raise ValueError(errors)
        return manifest
    datasets = project_root / "datasets_benchmark"
    prior = json.loads((datasets / "research_manifest.json").read_text(encoding="utf-8"))
    prior_ids = {clip["id"] for clip in prior["clips"]}
    data_root = project_root / "research_data"
    clips, exclusions = [], []
    for video in sorted((data_root / "cfrep_sources").glob("squat_*.mp4")):
        clip = cfrep_clip(video, data_root, prior_ids)
        if clip is None:
            exclusions.append({"id": video.stem, "reason": "overlapping source annotation intervals"})
        else:
            clips.append(clip)
    clips.extend({**clip, "split": "development"} for clip in prior["clips"] if clip["source"] == "QEVD")
    for keyword, category in PUSHUP_CHALLENGES.items():
        video, = sorted((data_root / "pushupbench_sources").glob(f"*{keyword}*.mp4"))
        clips.append({
            "id": "pushupbench_" + re.sub(r"[^a-z0-9]+", "_", keyword).strip("_"),
            "exercise": "pushup", "source": "PushUpBench", "view": "unknown",
            "file": f"../research_data/pushupbench_sources/{video.name}", "split": "challenge",
            "protocol_case": category,
            "expected_count": 0 if category == "different exercise" else None,
        })
    for directory, correct in (("Correct sequence", True), ("Wrong sequence", False)):
        for video in sorted((data_root / "kaggle_pushup_sources" / directory).glob("*.mp4")):
            stem = re.sub(r"[^a-z0-9]+", "_", video.stem.lower()).strip("_")
            clips.append({
                "id": f"kaggle_{'correct' if correct else 'wrong'}_{stem}",
                "exercise": "pushup", "source": "KagglePushup", "view": "source_unstandardized",
                "file": f"../research_data/kaggle_pushup_sources/{directory}/{video.name}",
                "split": "external_clip_labels", "expected_form_correct": correct,
            })
    return {"cfrep_revision": prior["cfrep_revision"], "clips": clips, "exclusions": exclusions}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--project", type=Path, default=Path("."))
    ap.add_argument("--preset", choices=[AB_PRESET])
    ap.add_argument("--sessions", type=int, choices=(10, 11, 12), default=12)
    args = ap.parse_args()
    if args.preset:
        manifest = build(args.project, preset=args.preset, sessions=args.sessions)
        path = args.project / "datasets_benchmark" / f"{args.preset}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("x", encoding="utf-8") as output:
            json.dump(manifest, output, indent=2, ensure_ascii=False)
        print(f"{len(manifest['videos'])} videos: {path}")
        raise SystemExit(0)
    manifest = build(args.project)
    path = args.project / "datasets_benchmark/validation_manifest.json"
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(manifest['clips'])} clips, {len(manifest['exclusions'])} source exclusions: {path}")
