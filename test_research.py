"""Regression checks for timestamp matching, posture sampling and view guidance."""
from evaluate_benchmark import _evaluate_synthetic_clip, _generate_synthetic_sequence
from evaluate_research import match_events, summarize
from evaluate_sampling_rate import resample
from exercises.pushup import PushupEvaluator
from exercises.squat import SquatEvaluator


def test_timestamp_matching():
    expected = [{"time_sec": 0.0, "valid": True}, {"time_sec": 0.4, "valid": False}]
    predicted = [{"time_sec": 0.28, "valid": True}, {"time_sec": 0.68, "valid": True}]
    assert match_events(expected, predicted, 0.3) == ((0, 0), (1, 1))
    result = summarize(expected, predicted, 0.3)
    assert result["detection"]["f1"] == 1.0
    assert result["invalid_form"]["fn"] == 1
    assert result["invalid_form"]["f1"] == 0.0
    unknown = summarize([{"time_sec": 0.0, "valid": None}], [{"time_sec": 0.0, "valid": False}], 0.1)
    assert unknown["detection"]["tp"] == 1 and unknown["invalid_form"]["f1"] is None


def test_posture_clock():
    for fps in (24, 30, 60):
        ev = PushupEvaluator()
        for frame in range(fps + 1):
            ts = frame / fps
            ev._observe_posture(ts, 155 - 20 * ts)
        assert abs(ev._posture_ratio() - 0.5) < 1e-9
    ev._reset_posture_window()
    ev._observe_posture(0.0, 130.0)
    ev._observe_posture(0.05, None)
    ev._observe_posture(0.1, 130.0)
    ev._observe_posture(0.4, 160.0)
    assert ev.posture_observed_sec == 0


def test_sagging_at_multiple_rates():
    frames, _, _, _, _ = _generate_synthetic_sequence("pushup_sagging", jitter_px=2.0, seed=0)
    for fps in (24, 30, 60):
        result = _evaluate_synthetic_clip(list(resample(frames, fps)), "pushup", fps=fps)
        assert [r["error_code"] for r in result["rep_details"]] == ["HIP_SAG", "HIP_SAG"]


def test_view_advisory_keeps_valgus_results():
    frames, _, _, _, _ = _generate_synthetic_sequence("squat_valgus")
    ev = SquatEvaluator()
    warnings = 0
    for index, raw in enumerate(frames):
        ev.evaluate(raw, (720, 1280, 3), 1 + index / 30)
        warnings += ev.to_telemetry_dict()["feedback_code"] == "SQUAT_VIEW_LIMITED"
    assert warnings > 0
    assert ev.invalid_reps == 3
    ev.evaluate(None, (720, 1280, 3), 10)
    assert not ev.to_telemetry_dict(has_person=False)["depth_view_limited"]


if __name__ == "__main__":
    for test in (test_timestamp_matching, test_posture_clock, test_sagging_at_multiple_rates, test_view_advisory_keeps_valgus_results):
        test()
        print(f"PASS {test.__name__}")
