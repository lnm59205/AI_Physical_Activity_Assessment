"""Build the numeric dataset archive for the Kaggle model-selection notebook."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


def build(project, destination):
    features = project / "research_data/cloud_replay"
    squat = json.loads((features / "squat_features.json").read_text(encoding="utf-8"))
    clip = json.loads((features / "clip_features.json").read_text(encoding="utf-8"))
    form_report = json.loads((project / "docs/CORE_FORM_TRAIN_RESULTS.json").read_text(encoding="utf-8"))
    clip["rows"] = [row for row in clip["rows"] if row["exercise"] == "pushup"]
    payloads = {name: json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
                for name, data in (("squat_features.json", squat), ("clip_features.json", clip))}
    meta = {
        "dataset": "streakfit-kaggle-core-v1",
        "cfrep_revision": squat["cfrep_revision"],
        "squat_reference_reps": sum(len(c["expected"]) for c in squat["clips"]),
        "squat_source_clips": len(squat["clips"]),
        "squat_participant_groups": sorted({c["participant"] for c in squat["clips"]}),
        "mendeley_pushup_clips": len(clip["rows"]),
        "kaggle_external_pushup_clips": len(clip["external"]),
        "pushup_held_out_participants": form_report["held_out_participants"],
        "sha256": {name: hashlib.sha256(data).hexdigest() for name, data in payloads.items()},
        "sources": {
            "CFRep": "https://github.com/lc-leonardo/CFRep",
            "Mendeley Multi-View Fitness v3": "https://data.mendeley.com/datasets/kgbb3yn47p/3",
            "Kaggle Push-up evaluation": "https://www.kaggle.com/datasets/mohamadashrafsalama/pushup",
        },
    }
    destination.parent.mkdir(parents=True, exist_ok=True)
    partial = destination.with_suffix(".part")
    with ZipFile(partial, "w", compression=ZIP_DEFLATED) as archive:
        for name, data in payloads.items():
            archive.writestr(name, data)
        archive.writestr("streakfit_dataset.json", json.dumps(meta, indent=2))
        archive.write(project / "notebooks/train_kaggle_core.py", "train_kaggle_core.py")
        archive.write(project / "core_ai/event_scoring.py", "core_ai/event_scoring.py")
        archive.writestr("SOURCES.txt", "\n".join([
            "STREAK.FIT research features, no video files.",
            "CFRep - video-derived features and referee labels: " + meta["sources"]["CFRep"],
            "Mendeley - video-derived features and clip labels, CC BY 4.0: " + meta["sources"]["Mendeley Multi-View Fitness v3"],
            "Kaggle - external comparison labels and features, CC BY-NC-SA 4.0: " + meta["sources"]["Kaggle Push-up evaluation"],
        ]) + "\n")
    partial.replace(destination)
    return meta


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    project = Path(__file__).resolve().parent.parent
    parser.add_argument("--output", type=Path, default=project / "notebooks/streakfit_kaggle_dataset.zip")
    args = parser.parse_args()
    print(json.dumps(build(project, args.output), indent=2))
