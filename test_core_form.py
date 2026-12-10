"""Regression checks for offline form training and side-view geometry."""
import numpy as np

from core_ai.form_features import form_score, form_verdict, stable_form_verdict, summarize_form
from evaluate_benchmark import _generate_synthetic_sequence
from train_core_form import metrics, subject_split, train
from train_squat_reps import rep_verdict


def test_clip_features_are_stable_under_horizontal_mirroring():
    frames, _, _, _, _ = _generate_synthetic_sequence("pushup_clean_side")
    points = np.full((len(frames), 33, 7), np.nan)
    for i, frame in enumerate(frames):
        for joint, row in frame.items():
            points[i, joint, :3] = (row["x"] / 1280, row["y"] / 720, row["vis"])
    points[:, 25, :3] = (points[:, 23, :3] + points[:, 27, :3]) / 2
    points[:, 26, :3] = (points[:, 24, :3] + points[:, 28, :3]) / 2
    sizes = np.tile((720, 1280), (len(frames), 1))
    times = np.arange(len(frames)) / 30
    features = summarize_form("pushup", points, sizes, times)
    assert features is not None
    mirrored = points.copy()
    mirrored[:, :, 0] = 1 - mirrored[:, :, 0]
    assert np.allclose(features, summarize_form("pushup", mirrored, sizes, times))
    assert np.allclose(features, summarize_form("pushup", points, sizes * 2, times))
    points[:, :, 2] = 0
    assert summarize_form("pushup", points, sizes, times) is None


def test_split_and_unknown_predictions():
    rows = [
        {"participant": str(person), "expected_form_correct": good, "features": np.array([float(good)])}
        for person in range(12) for good in (True, False)
    ]
    held_out = subject_split(rows)
    nonholdout = [row for row in rows if row["participant"] not in held_out]
    assert len(held_out) == 3 and subject_split(rows[::-1]) == held_out
    model = train(nonholdout)
    assert form_verdict(form_score(np.array([1.0]), model)) is True
    assert form_verdict(form_score(np.array([0.0]), model)) is False
    assert form_verdict(0.5, margin=0.15) is None and form_verdict(form_score(None, model)) is None
    test_rows = [
        {**row, "prediction": True if row["expected_form_correct"] else None}
        for row in rows if row["participant"] in held_out
    ]
    report = metrics(test_rows, "prediction")
    assert report["coverage"] == report["agreement_all_clips"] == 0.5
    assert report["confusion"]["bad"] == {"good": 0, "bad": 0, "unassessed": 3}


def test_safety_policies_abstain_instead_of_passing_uncertain_reps():
    positive = {"feature_mean": [0], "feature_scale": [1], "weights": [0], "bias": 1}
    negative = dict(positive, bias=-1)
    decision, low, high = stable_form_verdict(np.array([0.0]), [positive, negative])
    assert decision is None and low < 0.5 < high
    assert stable_form_verdict(np.array([0.0]), [positive, positive])[0] is True
    assert rep_verdict(0.49) is False and rep_verdict(0.55) is None and rep_verdict(0.60) is True


if __name__ == "__main__":
    for test in (test_clip_features_are_stable_under_horizontal_mirroring, test_split_and_unknown_predictions,
                 test_safety_policies_abstain_instead_of_passing_uncertain_reps):
        test()
        print(f"PASS {test.__name__}")
