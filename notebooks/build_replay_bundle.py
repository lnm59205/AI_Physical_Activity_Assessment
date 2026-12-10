"""Package training code and extracted numeric features for cloud notebook replay."""
import argparse
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


CODE = (
    "train_core_form.py", "train_squat_reps.py", "core_ai/event_scoring.py",
    "core_ai/form_features.py", "core_ai/geometry.py", "core_ai/biomechanics_config.json",
    "exercises/base_exercise.py", "exercises/pushup.py", "exercises/squat.py",
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--features", type=Path, default=Path("research_data/cloud_replay"))
    parser.add_argument("--output", type=Path, default=Path("notebooks/streakfit_core_replay.zip"))
    args = parser.parse_args()
    source = Path(__file__).resolve().parent.parent
    args.output.parent.mkdir(parents=True, exist_ok=True)
    scratch = args.output.with_suffix(".part")
    with ZipFile(scratch, "w", compression=ZIP_DEFLATED) as archive:
        for code in CODE:
            archive.write(source / code, code)
        for name in ("squat_features.json", "clip_features.json"):
            archive.write(args.features / name, f"inputs/{name}")
        archive.writestr("inputs/SOURCES.md",
                         "CFRep squat labels: https://github.com/lc-leonardo/CFRep\n"
                         "Mendeley training curves, CC BY 4.0: https://data.mendeley.com/datasets/kgbb3yn47p/3\n"
                         "Kaggle external check, CC BY-NC-SA 4.0: https://www.kaggle.com/datasets/mohamadashrafsalama/pushup\n"
                         "This archive contains numeric features and labels for research replay.\n")
    scratch.replace(args.output)
    print(args.output)


if __name__ == "__main__":
    main()
