"""Compare form classifiers on participant-separated validation folds."""
import argparse
from collections import defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path
import platform
from zipfile import ZIP_DEFLATED, ZipFile

import numpy as np
import sklearn
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.utils.class_weight import compute_sample_weight

from core_ai.event_scoring import TOLERANCE_SEC, event_scores, match_events


MODELS = ("logistic", "random_forest", "gradient_boosting")
ACCEPT_THRESHOLDS = (0.50, 0.55, 0.60, 0.65, 0.70)
SEED = 173


def estimator(name):
    if name == "logistic":
        return make_pipeline(StandardScaler(), LogisticRegression(C=0.7, max_iter=500, random_state=SEED))
    if name == "random_forest":
        return RandomForestClassifier(n_estimators=48, max_depth=4, min_samples_leaf=4, n_jobs=1, random_state=SEED)
    return GradientBoostingClassifier(n_estimators=36, learning_rate=0.07, max_depth=2,
                                      min_samples_leaf=4, random_state=SEED)


def predict(name, training, testing):
    usable = [r for r in training if r["target"] is not None and r["features"] is not None]
    y = np.asarray([r["target"] for r in usable], dtype=bool)
    if len(np.unique(y)) != 2:
        raise ValueError(f"{name} requires both classes in every training fold")
    x = np.asarray([r["features"] for r in usable])
    weights = compute_sample_weight("balanced", y)
    model = estimator(name)
    if name == "logistic":
        model.fit(x, y, logisticregression__sample_weight=weights)
    else:
        model.fit(x, y, sample_weight=weights)
    observable = [i for i, row in enumerate(testing) if row["features"] is not None]
    scores = [None] * len(testing)
    if observable:
        inputs = np.asarray([testing[i]["features"] for i in observable])
        for i, score in zip(observable, model.predict_proba(inputs)[:, 1], strict=True):
            scores[i] = float(score)
    return [{**row, "score": score} for row, score in zip(testing, scores, strict=True)]


def decision(score, accept_threshold):
    if score is None or 0.5 <= score < accept_threshold:
        return None
    return score >= accept_threshold


def decisions(rows, threshold=None):
    return [
        {**row, "prediction": row["rule"] if threshold is None else decision(row["score"], threshold)}
        for row in rows
    ]


def metrics(rows):
    labels = [r for r in rows if r["target"] is not None]
    good = [r for r in labels if r["target"] is True]
    bad = [r for r in labels if r["target"] is False]
    valid_accepted = sum(r["prediction"] is True for r in good)
    invalid_flagged = sum(r["prediction"] is False for r in bad)
    judged = sum(r["prediction"] is not None for r in labels)
    return {
        "labeled": len(labels), "valid_labels": len(good), "invalid_labels": len(bad),
        "valid_accepted": valid_accepted, "invalid_flagged": invalid_flagged,
        "invalid_accepted": sum(r["prediction"] is True for r in bad),
        "extra_accepted": sum(r["prediction"] is True for r in rows if r["target"] is None),
        "unassessed": len(labels) - judged,
        "agreement": round((valid_accepted + invalid_flagged) / len(labels), 5) if labels else None,
        "coverage": round(judged / len(labels), 5) if labels else None,
    }


def inner_choices(rows, names, retention):
    groups = [r["group"] for r in rows]
    splits = list(GroupKFold(n_splits=min(3, len(set(groups)))).split(rows, groups=groups))
    floor = math.ceil(retention * metrics(decisions(rows))["valid_accepted"])
    candidates = []
    for name in names:
        oof = []
        for training, validation in splits:
            train_rows = [rows[i] for i in training]
            test_rows = [rows[i] for i in validation]
            if {r["group"] for r in train_rows} & {r["group"] for r in test_rows}:
                raise AssertionError("Participant leaked into model selection")
            oof.extend(predict(name, train_rows, test_rows))
        for threshold in ACCEPT_THRESHOLDS:
            result = metrics(decisions(oof, threshold))
            candidates.append({"model": name, "accept_threshold": threshold, "min_valid_accepted": floor,
                               "meets_retention_target": result["valid_accepted"] >= floor, **result})

    def rank(row):
        meets = row["meets_retention_target"]
        false_pass = row["invalid_accepted"] + row["extra_accepted"]
        return meets, -false_pass if meets else row["valid_accepted"], row["agreement"], row["coverage"]

    best_per_model = {
        name: max((row for row in candidates if row["model"] == name), key=rank) for name in names
    }
    return best_per_model, max(best_per_model.values(), key=rank)


def squat_rows(clips, detector):
    rows = []
    for clip in clips:
        actual = clip["expected"]
        predicted = clip["detected"][detector]
        pairs = dict(match_events(actual, predicted, TOLERANCE_SEC))
        used = set(pairs.values())
        for i, label in enumerate(actual):
            candidate = predicted[pairs[i]] if i in pairs else None
            rows.append({"id": f"{clip['id']}:{label['id']}", "group": clip["participant"], "view": clip["view"],
                         "target": label["valid"], "detected": candidate is not None, "ref_end_sec": label["time_sec"],
                         "end_sec": candidate["time_sec"] if candidate else None,
                         "features": candidate["features"]["image_and_world"] if candidate else None,
                         "rule": candidate["rules"] if candidate else None})
        for j, candidate in enumerate(predicted):
            if j not in used:
                rows.append({"id": f"{clip['id']}:extra:{j}", "group": clip["participant"], "view": clip["view"],
                             "target": None, "detected": True, "ref_end_sec": None, "end_sec": candidate["time_sec"],
                             "features": candidate["features"]["image_and_world"], "rule": candidate["rules"]})
    return rows


def clip_rows(rows):
    return [{"id": r["id"], "group": r["participant"], "view": r["view"], "target": r["expected_form_correct"],
             "features": r["features"], "rule": r["legacy"]} for r in rows if r["exercise"] == "pushup"]


def read_assets(folder):
    marker = json.loads((folder / "streakfit_dataset.json").read_text(encoding="utf-8"))
    payloads = []
    for name in ("squat_features.json", "clip_features.json"):
        path = folder / name
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != marker["sha256"][name]:
            raise ValueError(f"Checksum mismatch for {name}")
        payloads.append(json.loads(path.read_text(encoding="utf-8")))
    return marker, *payloads


def write_csv(path, rows):
    fields = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("w", encoding="utf-8-sig", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def compare_detectors(clips):
    report = []
    for detector in ("image_2d", "world_3d"):
        all_rows = squat_rows(clips, detector)
        for view in ["all", *sorted({r["view"] for r in all_rows})]:
            rows = [r for r in all_rows if view == "all" or r["view"] == view]
            counts = {
                "tp": sum(r["target"] is not None and r["detected"] for r in rows),
                "fp": sum(r["target"] is None for r in rows),
                "fn": sum(r["target"] is not None and not r["detected"] for r in rows),
            }
            report.append({"detector": detector, "view": view, **event_scores(counts)})
    return report


def run(asset_dir, output, configured_retention=0.85, smoke=False):
    marker, squat, clip = read_assets(asset_dir)
    names = MODELS
    all_predictions = []
    selections = []

    def record(rows, task, split, model, fold="", threshold=None):
        for row in rows:
            result = {k: v for k, v in row.items() if k != "features"}
            all_predictions.append({"task": task, "split": split, "model": model, "fold": fold,
                                    "accept_threshold": threshold, **result})

    def record_models(development, testing, best, selected, task, split, fold=""):
        record(decisions(testing), task, split, "current_rules", fold)
        for name, config in best.items():
            threshold = config["accept_threshold"]
            attempt = decisions(predict(name, development, testing), threshold)
            record(attempt, task, split, name, fold, threshold)
            if name == selected["model"]:
                record(attempt, task, split, "inner_selected", fold, threshold)

    detector_metrics = compare_detectors(squat["clips"])
    rows = squat_rows(squat["clips"], "world_3d")
    participants = sorted({r["group"] for r in rows})
    for participant in (participants[:2] if smoke else participants):
        development = [r for r in rows if r["group"] != participant]
        heldout = [r for r in rows if r["group"] == participant]
        best, selected = inner_choices(development, names, configured_retention)
        selections.extend({"task": "squat_rep", "fold": participant, "selected": name == selected["model"], **config}
                          for name, config in best.items())
        record_models(development, heldout, best, selected, "squat_rep", "person_heldout", participant)

    holdout_groups = set(marker["pushup_held_out_participants"])
    rows = clip_rows(clip["rows"])
    development = [r for r in rows if r["group"] not in holdout_groups]
    heldout = [r for r in rows if r["group"] in holdout_groups]
    best, selected = inner_choices(development, names, configured_retention)
    selections.extend({"task": "pushup_clip", "fold": "development", "selected": name == selected["model"], **config}
                      for name, config in best.items())
    for split, evaluation in (("person_heldout", heldout), ("kaggle_external", clip_rows(clip["external"]))):
        record_models(development, evaluation, best, selected, "pushup_clip", split)

    table = defaultdict(list)
    for row in all_predictions:
        table[row["task"], row["split"], row["model"]].append(row)
    summary = []
    for (task, split, name), cases in sorted(table.items()):
        views = ["all"]
        if task == "squat_rep":
            views.extend(sorted({r["view"] for r in cases}))
        for view in views:
            selected_cases = [r for r in cases if view == "all" or r["view"] == view]
            summary.append({"task": task, "split": split, "model": name, "view": view, **metrics(selected_cases)})
    output.mkdir(parents=True, exist_ok=True)
    files = ["summary.json", "model_metrics.csv", "detection_metrics.csv", "fold_choices.csv", "predictions.csv"]
    (output / files[0]).write_text(json.dumps({
        "dataset": marker, "smoke_run": smoke, "retention_target": configured_retention,
        "seed": SEED, "accept_thresholds": ACCEPT_THRESHOLDS, "match_tolerance_sec": TOLERANCE_SEC,
        "environment": {"python": platform.python_version(), "numpy": np.__version__, "scikit_learn": sklearn.__version__},
        "pushup_selected_on_development": selected["model"],
        "squat_detector_for_form_comparison": "world_3d",
        "metrics": summary,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for name, data in zip(files[1:], (summary, detector_metrics, selections, all_predictions), strict=True):
        write_csv(output / name, data)
    bundle = output / ("streakfit_kaggle_smoke.zip" if smoke else "streakfit_kaggle_results.zip")
    with ZipFile(bundle, "w", compression=ZIP_DEFLATED) as archive:
        for name in files:
            archive.write(output / name, name)
    return bundle


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--asset-dir", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--retention", type=float, default=0.85)
    ap.add_argument("--smoke", action="store_true")
    args = ap.parse_args()
    if not 0 <= args.retention <= 1:
        ap.error("--retention must be between 0 and 1")
    print(run(args.asset_dir, args.output, args.retention, args.smoke))


if __name__ == "__main__":
    main()
