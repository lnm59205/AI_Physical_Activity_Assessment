"""Audit duplicate Mendeley videos and build centered windows for form training."""
import argparse
from collections import defaultdict
import json
from pathlib import Path

import cv2


def centered_window(video, max_duration):
    cap = cv2.VideoCapture(str(video))
    frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = cap.get(cv2.CAP_PROP_FPS)
    cap.release()
    if frames <= 0 or fps <= 0:
        raise ValueError(f"Cannot read source duration: {video}")
    duration = frames / fps
    window = min(duration, max_duration)
    start = (duration - window) / 2
    return {"start_sec": round(start, 6), "end_sec": round(start + window, 6),
            "source_duration_sec": round(duration, 6)}


def prepare(source, output, window_sec):
    data = json.loads(source.read_text(encoding="utf-8"))
    by_hash = defaultdict(list)
    for clip in data["clips"]:
        by_hash[clip["sha256"]].append(clip)
    eligible = [clips[0] for clips in by_hash.values() if len(clips) == 1]
    excluded = [
        {"id": clip["id"], "reason": "same file with conflicting labels"
         if len({row["expected_form_correct"] for row in copies}) > 1
         else "same file listed more than once"}
        for copies in by_hash.values() if len(copies) > 1 for clip in copies
    ]
    windows = []
    for clip in eligible:
        video = (source.parent / clip["file"]).resolve()
        windows.append({**clip, **centered_window(video, window_sec)})
    report = {**data, "clips": windows, "excluded": excluded, "centered_window_max_sec": window_sec}
    if output.parent.resolve() != source.parent.resolve():
        raise ValueError("Output manifest must stay in the source manifest directory")
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"{len(windows)} clips with unique bytes, {len(excluded)} excluded: {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path("research_data/core_training/mendeley_manifest.json"))
    parser.add_argument("--output", type=Path, default=Path("research_data/core_training/mendeley_windows.json"))
    parser.add_argument("--seconds", type=float, default=12.0)
    args = parser.parse_args()
    if args.seconds <= 0:
        parser.error("--seconds must be positive")
    prepare(args.source, args.output, args.seconds)
