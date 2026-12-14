"""Export labeled, automatically detected squat cycles for the Kaggle experiment."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import numpy as np

from core_ai.form_features import angle
from train_squat_reps import FEATURES, TOLERANCE_SEC, detect, ground_truth


ROOT = Path(__file__).resolve().parents[1]
DATASET_FILE = "streakfit_squat_reps_v2.json"
FINISH_LOOKAHEAD_SEC = 0.35
BASE = FEATURES["image_2d"]
WORLD = FEATURES["image_and_world"][len(BASE):]
FINISH = ("finish_knee_2d_deg", "finish_hip_2d_deg", "finish_knee_3d_deg", "finish_hip_3d_deg")


def tail_angles(trace, end, next_start):
    """Measure extension after the counter fires, capped before the next cycle."""
    landmarks, shapes, times = trace
    interval = (times >= end - 0.01) & (times <= min(end + FINISH_LOOKAHEAD_SEC, next_start))
    tail = landmarks[interval]
    if len(tail) < 3:
        return [None] * len(FINISH)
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
    return [upper_quantile(points, visibility, *pair)
            for points, visibility in ((image, confidence), (world, world_confidence))
            for pair in chains]


def pack_clip(entry, manifest, cache):
    view = entry["view"]
    detector = "image_2d" if view == "side" else "world_3d"
    refs = ground_truth(entry, manifest.parent / entry["file"])
    with np.load(cache, allow_pickle=False) as data:
        trace = tuple(data[key] for key in ("landmarks", "shapes", "times"))
    candidates = detect(trace, (detector,))[detector]
    for index, rep in enumerate(candidates):
        features = rep["features"]
        image, image_world = features["image_2d"], features["image_and_world"]
        finish = tail_angles(
            trace, rep["time_sec"], candidates[index + 1]["start_sec"] if index + 1 < len(candidates) else np.inf,
        )
        rep["values"] = (
            [*image.tolist(), *(image_world[len(BASE):].tolist() if image_world is not None else [None] * len(WORLD)),
             *finish] if image is not None else None
        )
        del rep["features"]
    subject = {"m32": "m3"}.get(entry["participant"], entry["participant"])
    return {"id": entry["id"], "subject": subject, "view": view, "detector": detector,
            "reference": refs, "candidates": candidates}


def build(destination):
    manifest = ROOT / "datasets_benchmark/validation_manifest.json"
    source = json.loads(manifest.read_text(encoding="utf-8"))
    clips = [
        pack_clip(clip, manifest, ROOT / "research_data/pose_cache" / f"{clip['id']}.npz")
        for clip in source["clips"] if clip["source"] == "CFRep" and clip["exercise"] == "squat"
    ]
    labels = Counter("valid" if r["valid"] else "invalid" for clip in clips for r in clip["reference"])
    info = {
        "schema": "streakfit-squat-rep-v2",
        "source": "https://github.com/lc-leonardo/CFRep",
        "cfrep_revision": source["cfrep_revision"],
        "reference_labels": dict(labels),
        "subjects": sorted({clip["subject"] for clip in clips}),
        "match_tolerance_sec": TOLERANCE_SEC,
        "finish_lookahead_sec": FINISH_LOOKAHEAD_SEC,
        "base_feature_count": len(BASE),
        "feature_names": [*BASE, *WORLD, *FINISH],
        "clips": clips,
    }
    payload = json.dumps(info, allow_nan=False, separators=(",", ":")).encode("utf-8")
    digest = hashlib.sha256(payload).hexdigest()
    destination.parent.mkdir(parents=True, exist_ok=True)
    partial = destination.with_suffix(".part")
    with ZipFile(partial, "w", compression=ZIP_DEFLATED) as archive:
        archive.writestr(DATASET_FILE, payload)
        archive.writestr(DATASET_FILE + ".sha256", digest + "\n")
        archive.write(ROOT / "notebooks/train_squat_rep_kaggle.py", "train_squat_rep_kaggle.py")
        archive.write(ROOT / "core_ai/event_scoring.py", "core_ai/event_scoring.py")
        archive.writestr("SOURCES.txt",
                         "Derived numeric features and binary referee labels. No source videos in this bundle.\n"
                         "CFRep: https://github.com/lc-leonardo/CFRep\n"
                         "Alves, Li, and Xu. RepVal, ACM/IEEE SEC 2025.\n"
                         "Use within the research project. The source repository identifies the dataset as "
                         "open-access; this archive makes no separate redistribution license claim.\n")
    partial.replace(destination)
    print(f"{destination}: {sum(labels.values())} refs, {len(clips)} clips, {len(info['subjects'])} subjects")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "notebooks/streakfit_squat_rep_dataset_v2.zip")
    build(parser.parse_args().output)
