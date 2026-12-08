"""Build the research manifest from the pinned CFRep labels and QEVD visual annotations."""
import argparse
import hashlib
import json
from pathlib import Path

import cv2

CFREP_REVISION = "da6cc27faad9abb49134bd5ae0e7c96915b76f8e"
CFREP_CLIPS = (
    "squat_side_m1_12_0", "squat_side_m2_9_3", "squat_side_m3_11_0", "squat_side_m4_11_1",
    "squat_side_w1_12_0", "squat_side_w2_12_0", "squat_side_w4_7_6",
    "squat_diag_m2_8_6", "squat_front_m2_13_0", "squat_diag_w4_10_3", "squat_front_w4_12_0",
)

# Timestamps read from consecutive images every 0.3 s, without using the
# system's outputs. QEVD feedback suggests which clips to inspect and is not
# a reference label for the form of individual repetitions.
QEVD = (
    ("0009", "squat", 59.8, 69.7, [61.4, 62.9, 64.4, 65.9, 67.7, 69.2]),
    ("0013", "squat", 63.3, 72.0, [64.4, 65.6, 67.4, 69.5, 71.0]),
    ("0014", "squat", 67.0, 76.8, [68.1, 70.5, 72.9, 76.5]),
    ("0016", "squat", 62.6, 72.6, [64.1, 66.8, 69.2, 72.2]),
    ("0009", "pushup", 83.0, 100.3, [85.4, 87.5, 89.1, 91.4, 93.2, 95.6, 97.4, 99.8]),
    ("0019", "pushup", 63.0, 73.8, []),
)


def build(directory):
    clips = []
    excluded = []
    source = directory.parent / "research_data" / "cfrep_sources"
    for name in CFREP_CLIPS:
        video = source / f"{name}.mp4"
        label_path, = sorted(source.glob(f"{name}_*.json"))
        raw = label_path.read_bytes()
        data = json.loads(raw)
        cap = cv2.VideoCapture(str(video))
        fps = cap.get(cv2.CAP_PROP_FPS)
        cap.release()
        if fps <= 0:
            raise ValueError(f"Cannot read source FPS: {video}")
        segments = [segment for segment in data["annotations"] if segment["label"] in ("rep", "no-rep")]
        if any(s["end"] < s["start"] for s in segments) or any(
            b["start"] <= a["end"] for a, b in zip(segments, segments[1:])
        ):
            excluded.append({"id": name, "reason": "overlapping or inverted source annotation intervals"})
            continue
        labels = "".join(str(int(segment["label"] == "rep")) for segment in segments)
        if labels != data["binary_label"]:
            raise ValueError(f"Segment labels differ from binary labels: {label_path}")
        clips.append({
            "id": name, "source": "CFRep", "participant": name.split("_")[2],
            "exercise": "squat", "view": {"diag": "diagonal"}.get(name.split("_")[1], name.split("_")[1]),
            "file": f"../research_data/cfrep_sources/{video.name}",
            "label_file": label_path.name, "label_sha256": hashlib.sha256(raw).hexdigest(),
            "events": [{"time_sec": round(segment["end"] / fps, 4), "valid": segment["label"] == "rep"}
                       for segment in segments],
        })
    for participant, exercise, start, end, events in QEVD:
        clips.append({
            "id": f"qevd_{participant}_{exercise}", "source": "QEVD", "participant": participant,
            "exercise": exercise, "view": "front", "file": f"../research_data/qevd_sources/{participant}.mp4",
            "start_sec": start, "end_sec": end, "rotate_cw": True,
            "events": [{"time_sec": timestamp, "valid": None} for timestamp in events],
        })
    return {"cfrep_revision": CFREP_REVISION, "exclusions": excluded, "clips": clips}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--directory", type=Path, default=Path("datasets_benchmark"))
    args = ap.parse_args()
    manifest = build(args.directory)
    path = args.directory / "research_manifest.json"
    path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"{len(manifest['clips'])} clips in {path}")
