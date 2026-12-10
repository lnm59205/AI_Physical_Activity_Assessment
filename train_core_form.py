"""Train and compare a geometry-based form classifier without starting the app."""
import argparse
from collections import Counter
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import platform

import numpy as np
from scipy.optimize import minimize

from core_ai.form_features import FEATURE_NAMES, form_score, form_verdict, stable_form_verdict, summarize_form
from exercises.pushup import PushupEvaluator
from exercises.squat import SquatEvaluator


REGULARIZATION = 0.05
SPLIT_SALT = "mendeley-v3-side-form-v1/"
FEATURE_SUBSETS = {
    "pushup": {"depth": (0, 1, 2), "alignment": (3, 4, 5, 6, 7)},
    "squat": {"depth": (0, 1, 2, 3), "alignment": (4, 5, 6)},
}


def evaluate_legacy(exercise, landmarks, shapes, times):
    from evaluate_cached_validation import clip_form_decision, keypoints

    evaluator = PushupEvaluator() if exercise == "pushup" else SquatEvaluator()
    for row, (height, width), timestamp in zip(landmarks, shapes, times):
        evaluator.evaluate(keypoints(row, height, width), (height, width, 3), 1.0 + timestamp - times[0])
    return clip_form_decision(evaluator.reps_count, evaluator.invalid_reps)


def load_rows(manifest, cache, source=None, view=None):
    meta = json.loads(manifest.read_text(encoding="utf-8"))
    rows = []
    for clip in meta["clips"]:
        if "expected_form_correct" not in clip or (source and clip["source"] != source) or (view and clip["view"] != view):
            continue
        with np.load(cache / f"{clip['id']}.npz", allow_pickle=False) as clip_data:
            points, shapes, times = (clip_data[k] for k in ("landmarks", "shapes", "times"))
            features = summarize_form(clip["exercise"], points, shapes, times)
            baseline = evaluate_legacy(clip["exercise"], points, shapes, times)
        rows.append({
            **{k: clip[k] for k in ("id", "exercise", "source", "view", "expected_form_correct")},
            "participant": clip.get("participant"), "features": features, "legacy": baseline,
        })
    return rows


def subject_split(rows):
    groups = {row["participant"] for row in rows}
    if None in groups or len(groups) < 8:
        raise ValueError("Training requires at least eight named participants")
    ordered = sorted(groups, key=lambda p: hashlib.sha256((SPLIT_SALT + p).encode()).digest())
    return set(ordered[:max(2, round(len(ordered) / 4))])


def train(rows, columns=None):
    usable = [row for row in rows if row["features"] is not None]
    y = np.asarray([row["expected_form_correct"] for row in usable], dtype=float)
    if len(np.unique(y)) != 2:
        raise ValueError("Training requires observable examples of both form labels")
    X = np.stack([row["features"] for row in usable])
    mean = X.mean(axis=0)
    scale = X.std(axis=0)
    scale[scale < 1e-8] = 1.0
    X = (X - mean) / scale
    if columns is not None:
        X = X[:, columns]
    weights = np.where(y == 1, 0.5 / y.sum(), 0.5 / (len(y) - y.sum()))

    def objective(beta):
        coefs = beta[:-1]
        logits = X @ coefs + beta[-1]
        value = np.dot(weights, np.logaddexp(0.0, logits) - y * logits) + 0.5 * REGULARIZATION * np.dot(coefs, coefs)
        residual = weights * (np.exp(-np.logaddexp(0.0, -logits)) - y)
        gradient = np.r_[X.T @ residual + REGULARIZATION * coefs, residual.sum()]
        return value, gradient

    result = minimize(objective, np.zeros(X.shape[1] + 1), jac=True, method="L-BFGS-B")
    if not result.success:
        raise RuntimeError(f"Logistic training failed: {result.message}")
    model_weights = result.x[:-1] if columns is None else np.zeros_like(mean)
    if columns is not None:
        model_weights[list(columns)] = result.x[:-1]
    return {
        "feature_mean": mean.tolist(), "feature_scale": scale.tolist(),
        "weights": model_weights.tolist(), "bias": float(result.x[-1]),
        "training_labeled": len(rows), "training_usable": len(usable),
    }


def metrics(rows, prediction):
    names = {True: "good", False: "bad", None: "unassessed"}
    counts = {label: dict.fromkeys(names.values(), 0) for label in ("good", "bad")}
    for row in rows:
        actual = names[row["expected_form_correct"]]
        counts[actual][names[row[prediction]]] += 1
    if not rows:
        return {"clips": 0}
    decided = sum(counts[label]["good"] + counts[label]["bad"] for label in counts)
    agreement = counts["good"]["good"] + counts["bad"]["bad"]
    bad_count = sum(counts["bad"].values())
    recall = [counts[label][label] / sum(counts[label].values()) for label in counts if sum(counts[label].values())]
    return {
        "clips": len(rows), "coverage": round(decided / len(rows), 4),
        "agreement_all_clips": round(agreement / len(rows), 4),
        "agreement_decided": round(agreement / decided, 4) if decided else None,
        "balanced_agreement": round(float(np.mean(recall)), 4) if len(recall) == 2 else None,
        "bad_accepted_rate": round(counts["bad"]["good"] / bad_count, 4) if bad_count else None,
        "confusion": counts,
    }


def annotate(rows, model):
    result = []
    for row in rows:
        score = form_score(row["features"], model)
        record = {k: v for k, v in row.items() if k != "features"}
        record.update(score=round(score, 5) if score is not None else None, learned=form_verdict(score),
                      learned_margin=form_verdict(score, margin=0.15))
        result.append(record)
    return result


def participant_stability(rows, annotated, models):
    for raw, result in zip(rows, annotated, strict=True):
        decision, low, high = stable_form_verdict(raw["features"], models)
        result.update(learned_stable=decision, stability_low=round(low, 5) if low is not None else None,
                      stability_high=round(high, 5) if high is not None else None)
    return annotated


def cross_validate(development, columns):
    predictions = []
    for group in sorted({row["participant"] for row in development}):
        fold_test = [row for row in development if row["participant"] == group]
        fold_train = [row for row in development if row["participant"] != group]
        predictions.extend(annotate(fold_test, train(fold_train, columns)))
    return predictions


def choose_features(exercise, development):
    candidates = {"all": None, **FEATURE_SUBSETS[exercise]}
    predictions = {name: cross_validate(development, columns) for name, columns in candidates.items()}
    scores = {name: metrics(out, "learned") for name, out in predictions.items()}
    chosen = max(scores, key=lambda name: (
        scores[name]["balanced_agreement"], -scores[name]["bad_accepted_rate"],
    ))
    return chosen, candidates[chosen], predictions[chosen], scores


def write_json(path, value):
    def encode(item):
        if isinstance(item, np.ndarray):
            return item.tolist()
        raise TypeError(f"Cannot encode {type(item).__name__}")

    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_suffix(".part")
    partial.write_text(json.dumps(value, indent=2, ensure_ascii=False, default=encode) + "\n", encoding="utf-8")
    partial.replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=Path("research_data/core_training/mendeley_windows.json"))
    parser.add_argument("--cache", type=Path, default=Path("research_data/core_training/pose_window"))
    parser.add_argument("--external-manifest", type=Path, default=Path("datasets_benchmark/validation_manifest.json"))
    parser.add_argument("--external-cache", type=Path, default=Path("research_data/pose_cache"))
    parser.add_argument("--skip-external", action="store_true", help="Run only the Mendeley evaluations")
    parser.add_argument("--feature-input", type=Path, help="Train from precomputed clip features")
    parser.add_argument("--feature-output", type=Path, help="Save clip features without video")
    parser.add_argument("--model", type=Path, default=Path("models/core_form_mendeley_v3.json"))
    parser.add_argument("--report", type=Path, default=Path("docs/CORE_FORM_TRAIN_RESULTS.json"))
    args = parser.parse_args()
    if args.feature_input:
        payload = json.loads(args.feature_input.read_text(encoding="utf-8"))
        rows, metadata = payload["rows"], payload["metadata"]
        external = [] if args.skip_external else payload["external"]
    else:
        rows = load_rows(args.manifest, args.cache, source="MendeleyFitnessV3", view="side")
        metadata = json.loads(args.manifest.read_text(encoding="utf-8"))
        metadata.pop("clips")
        metadata["feature_extraction_mediapipe"] = version("mediapipe")
        external = [] if args.skip_external else load_rows(args.external_manifest, args.external_cache, source="KagglePushup")
    if args.feature_output:
        write_json(args.feature_output, {"metadata": metadata, "rows": rows, "external": external})
    test_groups = subject_split(rows)
    models = {
        "schema_version": 1, "input_scope": "side-view video clip",
        "training_dataset": metadata["source"], "regularization": REGULARIZATION,
        "window_max_sec": metadata["centered_window_max_sec"], "exercises": {},
    }
    results = {
        "external_dataset_used_to_fit_or_select": False,
        "label_unit": "clip", "test_group_scheme": SPLIT_SALT, "held_out_participants": sorted(test_groups),
        "dataset": {k: metadata[k] for k in ("source", "license", "archive_sha256_provider_metadata", "centered_window_max_sec", "excluded")},
        "environment": {"python": platform.python_version(), "feature_extraction_mediapipe": metadata.get("feature_extraction_mediapipe"),
                        "numpy": np.__version__, "scipy": version("scipy")},
        "exercises": {},
    }
    for exercise, names in FEATURE_NAMES.items():
        candidates = [row for row in rows if row["exercise"] == exercise]
        testing = [row for row in candidates if row["participant"] in test_groups]
        development = [row for row in candidates if row["participant"] not in test_groups]
        chosen, columns, cv_test, selection_scores = choose_features(exercise, development)
        fitted = train(development, columns)
        stability_models = [
            train([row for row in development if row["participant"] != group], columns)
            for group in sorted({row["participant"] for row in development})
        ]
        models["exercises"][exercise] = {
            **fitted, "feature_names": list(names), "recommended_camera": "side", "feature_subset": chosen,
            "participant_stability_models": stability_models,
        }
        datasets = {
            "development_leave_one_subject_out": cv_test,
            "held_out_participants": participant_stability(testing, annotate(testing, fitted), stability_models),
        }
        challenge = [row for row in external if row["exercise"] == exercise]
        if challenge:
            datasets["external_kaggle"] = participant_stability(challenge, annotate(challenge, fitted), stability_models)
        results["exercises"][exercise] = {
            "training_participants": sorted({row["participant"] for row in development}),
            "training_label_counts": dict(Counter("good" if row["expected_form_correct"] else "bad" for row in development)),
            "feature_selection": {"chosen": chosen, "leave_one_subject_out": selection_scores},
            "evaluations": {
                key: {**{mode: metrics(samples, mode) for mode in ("legacy", "learned", "learned_margin", "learned_stable")
                         if samples and mode in samples[0]}, "clips": samples}
                for key, samples in datasets.items()
            },
        }
        print(exercise, {key: metrics(samples, "learned") for key, samples in datasets.items()}, flush=True)
    write_json(args.model, models)
    write_json(args.report, results)


if __name__ == "__main__":
    main()
