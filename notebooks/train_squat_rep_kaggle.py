"""Select a squat repetition classifier without reusing test participants in calibration."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path
import platform
from zipfile import ZIP_DEFLATED, ZipFile

import joblib
import numpy as np
import sklearn
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.utils.class_weight import compute_sample_weight

from core_ai.event_scoring import event_scores, match_events


DATASET_FILE = "streakfit_squat_reps_v2.json"
SEED = 173
CONFIGS = ("logistic_base_2d", "logistic_with_finish", "random_forest_with_finish", "gradient_boosting_with_finish")
THRESHOLDS = ((0.50, 0.50), (0.48, 0.55), (0.45, 0.60), (0.50, 0.60),
              (0.45, 0.70), (0.50, 0.70), (0.55, 0.70), (0.55, 0.80))
RETENTION = 0.90


def load_package(path):
    with ZipFile(path) as archive:
        data = archive.read(DATASET_FILE)
        digest = hashlib.sha256(data).hexdigest()
        if digest != archive.read(DATASET_FILE + ".sha256").decode("ascii").strip():
            raise ValueError("Dataset checksum does not match this archive")
    result = json.loads(data)
    if result.get("schema") != "streakfit-squat-rep-v2":
        raise ValueError("Unrecognized dataset schema")
    return result, digest


def examples(dataset):
    output = []
    for clip in dataset["clips"]:
        refs, candidates = clip["reference"], clip["candidates"]
        matches = dict(match_events(refs, candidates, dataset["match_tolerance_sec"]))
        extras = set(range(len(candidates))) - set(matches.values())
        base = {key: clip[key] for key in ("subject", "view", "detector")}
        base["clip"] = clip["id"]
        for index, ref in enumerate(refs):
            candidate = candidates[matches[index]] if index in matches else None
            output.append({
                **base, "rep": ref["id"], "target": ref["valid"],
                "reference_end_sec": ref["time_sec"],
                "detected_end_sec": candidate["time_sec"] if candidate else None,
                "values": candidate["values"] if candidate else None,
                "rules": candidate["rules"] if candidate else None,
            })
        for index in sorted(extras):
            candidate = candidates[index]
            output.append({
                **base, "rep": f"extra_{index + 1}", "target": None, "reference_end_sec": None,
                "detected_end_sec": candidate["time_sec"], "values": candidate["values"], "rules": candidate["rules"],
            })
    return output


def splits(rows):
    for subject in sorted({r["subject"] for r in rows}):
        development = [r for r in rows if r["subject"] != subject]
        evaluation = [r for r in rows if r["subject"] == subject]
        yield subject, development, evaluation


def fit(config, rows, base_count):
    usable = [r for r in rows if r["target"] is not None and r["values"] is not None]
    y = np.asarray([r["target"] for r in usable], dtype=bool)
    if len(np.unique(y)) != 2:
        raise ValueError("Training split needs both valid and invalid labeled repetitions")
    n_columns = len(usable[0]["values"]) if config != "logistic_base_2d" else base_count
    x = np.asarray([r["values"][:n_columns] for r in usable], dtype=float)
    stages = [("impute", SimpleImputer(strategy="median", add_indicator=True, keep_empty_features=True))]
    if config.startswith("logistic"):
        stages.append(("scale", StandardScaler()))
        classifier = LogisticRegression(C=0.7, max_iter=500, random_state=SEED)
    elif config.startswith("random_forest"):
        classifier = RandomForestClassifier(n_estimators=48, max_depth=4, min_samples_leaf=4,
                                            random_state=SEED, n_jobs=1)
    else:
        classifier = GradientBoostingClassifier(n_estimators=40, max_depth=2, min_samples_leaf=4,
                                                learning_rate=0.07, random_state=SEED)
    pipeline = Pipeline([*stages, ("classifier", classifier)])
    pipeline.fit(x, y, classifier__sample_weight=compute_sample_weight("balanced", y))
    return pipeline, n_columns


def predict(model, rows):
    estimator, count = model
    present = [index for index, row in enumerate(rows) if row["values"] is not None]
    scores = [None] * len(rows)
    if present:
        x = np.asarray([rows[index]["values"][:count] for index in present], dtype=float)
        for index, score in zip(present, estimator.predict_proba(x)[:, 1], strict=True):
            scores[index] = float(score)
    return scores


def classify(score, thresholds):
    if score is None:
        return None
    flag, accept = thresholds
    if score >= accept:
        return True
    if score < flag:
        return False
    return None


def evaluate(rows, predictions):
    counts = Counter(zip((row["target"] for row in rows), predictions, strict=True))
    invalid_total = sum(n for (label, _), n in counts.items() if label is False)
    valid_total = sum(n for (label, _), n in counts.items() if label is True)
    missed = sum(r["target"] is not None and r["detected_end_sec"] is None for r in rows)
    invalid_metrics = event_scores({
        "tp": counts[False, False],
        "fp": counts[True, False] + counts[None, False],
        "fn": counts[False, True] + counts[False, None],
    })
    return {
        "refs": invalid_total + valid_total, "valid_refs": valid_total, "invalid_refs": invalid_total,
        "valid_accepted": counts[True, True], "valid_flagged": counts[True, False],
        "invalid_accepted": counts[False, True], "invalid_flagged": counts[False, False],
        "unassessed_refs": counts[True, None] + counts[False, None], "missed_refs": missed,
        "extra_accepted": counts[None, True], "extra_flagged": counts[None, False],
        "decision_coverage": round(1 - (counts[True, None] + counts[False, None]) / (invalid_total + valid_total), 4),
        "invalid_f1": invalid_metrics["f1"],
    }


def choose(rows, base_count):
    baseline = evaluate(rows, [row["rules"] for row in rows])
    floor = math.ceil(RETENTION * baseline["valid_accepted"])

    def rank(item):
        _, _, metrics = item
        retained = metrics["valid_accepted"]
        if retained < floor:
            return (False, retained, -(metrics["invalid_accepted"] + metrics["extra_accepted"]),
                    metrics["invalid_f1"] or 0)
        return (True, -(metrics["invalid_accepted"] + metrics["extra_accepted"]),
                metrics["invalid_f1"] or 0, retained)

    candidates = []
    folds = list(splits(rows))
    for config in CONFIGS:
        inner_rows, inner_scores = [], []
        for _, development, validation in folds:
            inner_rows.extend(validation)
            inner_scores.extend(predict(fit(config, development, base_count), validation))
        for thresholds in THRESHOLDS:
            metrics = evaluate(inner_rows, [classify(score, thresholds) for score in inner_scores])
            candidates.append((config, thresholds, metrics))
    config, thresholds, metrics = max(candidates, key=rank)
    return config, thresholds, {**metrics, "min_valid_accepted": floor}


def write_csv(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        output = csv.DictWriter(stream, fieldnames=list(rows[0]))
        output.writeheader()
        output.writerows(rows)


def run(dataset_path, output):
    dataset, digest = load_package(dataset_path)
    rows = examples(dataset)
    base_count = dataset["base_feature_count"]
    results, learned, folds, predictions = [], [], [], []
    for subject, development, evaluation in splits(rows):
        config, thresholds, calibration = choose(development, base_count)
        scores = predict(fit(config, development, base_count), evaluation)
        predicted = [classify(score, thresholds) for score in scores]
        results.extend(evaluation)
        learned.extend(predicted)
        folds.append({"held_out": subject, "model": config, "flag_below": thresholds[0],
                      "accept_at": thresholds[1], "train_subjects": sorted({r["subject"] for r in development}),
                      "calibration": calibration})
        for row, score, verdict in zip(evaluation, scores, predicted, strict=True):
            entry = {key: value for key, value in row.items() if key != "values"}
            predictions.append({**entry, "validity_score": score, "prediction": verdict, "model": config})

    segments = defaultdict(list)
    for row, prediction in zip(results, learned, strict=True):
        segments["all"].append((row, prediction))
        segments[row["view"]].append((row, prediction))
    audits = []
    for view, pairs in sorted(segments.items()):
        items, predictions_here = zip(*pairs, strict=True)
        for name, values in (("current_rules", [r["rules"] for r in items]),
                             ("nested_model_selection", predictions_here)):
            audits.append({"view": view, "method": name, **evaluate(items, values)})

    current = evaluate(results, [row["rules"] for row in results])
    learned_metrics = evaluate(results, learned)
    passes = (
        learned_metrics["invalid_accepted"] + learned_metrics["extra_accepted"]
        < current["invalid_accepted"] + current["extra_accepted"]
        and learned_metrics["valid_accepted"] >= math.ceil(RETENTION * current["valid_accepted"])
        and (learned_metrics["invalid_f1"] or 0) >= (current["invalid_f1"] or 0)
    )
    config, thresholds, calibration = choose(rows, base_count)
    estimator, columns = fit(config, rows, base_count)
    output.mkdir(parents=True, exist_ok=True)
    bundle = {
        "estimator": estimator, "feature_names": dataset["feature_names"][:columns],
        "thresholds": thresholds, "dataset_sha256": digest, "training_sklearn": sklearn.__version__,
        "finish_lookahead_sec": dataset["finish_lookahead_sec"], "passes_promotion_gate": passes,
    }
    joblib.dump(bundle, output / "squat_rep_candidate.joblib")
    summary = {
        "dataset_sha256": digest, "python": platform.python_version(), "sklearn": sklearn.__version__,
        "references": dataset["reference_labels"], "subjects": dataset["subjects"],
        "finish_lookahead_sec": dataset["finish_lookahead_sec"], "retention_floor": RETENTION,
        "deployment_note": "Experiment. Compare with ratings on separate footage before enabling.",
        "passes_promotion_gate": bool(passes), "folds": folds, "current_rules": current,
        "nested_model_selection": learned_metrics, "final_model": config, "final_thresholds": thresholds,
        "final_calibration": calibration,
    }
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    write_csv(output / "predictions.csv", predictions)
    write_csv(output / "metrics_by_view.csv", audits)
    with ZipFile(output / "streakfit_squat_rep_results.zip", "w", ZIP_DEFLATED) as archive:
        for name in ("summary.json", "predictions.csv", "metrics_by_view.csv", "squat_rep_candidate.joblib"):
            archive.write(output / name, name)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(run(args.dataset, args.output), indent=2))
