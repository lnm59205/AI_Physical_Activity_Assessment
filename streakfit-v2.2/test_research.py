"""Regression checks for timestamp matching, posture sampling and view guidance."""
from copy import deepcopy

from evaluate_benchmark import _evaluate_synthetic_clip, _generate_synthetic_sequence
from evaluate_research import match_events, summarize
from evaluate_sampling_rate import resample
from exercises.pushup import PushupEvaluator
from exercises.squat import SquatEvaluator
from exercises.squat_technique import SquatTechnique
from review_technique import assess, reviewer_packet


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
            ev._observe_posture(ts, ev.cfg["plank_body_min_angle"] + 10.0 - 20 * ts)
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


def test_front_view_cannot_establish_valgus():
    frames, _, _, _, _ = _generate_synthetic_sequence("squat_valgus")
    ev = SquatEvaluator()
    warnings = 0
    for index, raw in enumerate(frames):
        ev.evaluate(raw, (720, 1280, 3), 1 + index / 30)
        packet = ev.to_telemetry_dict()
        if packet["depth_view_limited"]:
            assert not packet["is_valid_depth"]
        warnings += packet["feedback_code"] == "SQUAT_VIEW_LIMITED"
    assert warnings > 0
    assert ev.invalid_reps == 0 and ev.unassessed_reps == 3
    assert all("KNEE_VALGUS" in rep["unobserved"] for rep in ev.rep_details)
    ev.evaluate(None, (720, 1280, 3), 10)
    assert not ev.to_telemetry_dict(has_person=False)["depth_view_limited"]


def test_pushup_view_advisory_when_ankles_are_hidden():
    frames, _, _, _, _ = _generate_synthetic_sequence("pushup_clean_side")
    ev = PushupEvaluator()
    ev.evaluate(frames[0], (720, 1280, 3), 1)
    assert not ev.to_telemetry_dict()["form_view_limited"]
    hidden = {i: point for i, point in frames[1].items() if i not in (27, 28)}
    ev.evaluate(hidden, (720, 1280, 3), 1.04)
    assert ev.to_telemetry_dict()["form_view_limited"]
    ev.evaluate(None, (720, 1280, 3), 1.08)
    assert not ev.to_telemetry_dict(has_person=False)["form_view_limited"]
    ev.evaluate(frames[2], (720, 1280, 3), 1.12)
    assert not ev.to_telemetry_dict()["form_view_limited"]


def test_world_squat_angle_obeys_visibility():
    ev = SquatEvaluator(depth_mode="world_3d")
    pose = {joint: {"world": xyz, "vis": 1.0, "world_vis": 1.0} for joint, xyz in (
        (23, (1.0, 0.0, 0.0)), (25, (0.0, 0.0, 0.0)), (27, (0.0, 0.0, 1.0)),
    )}
    assert ev._world_knee_angle(pose, (23, 25, 27)) == 90.0
    pose[25]["world_vis"] = 0.0
    assert ev._world_knee_angle(pose, (23, 25, 27)) is None


def test_research_knee_guard_requires_sustained_visible_flexion():
    ev = PushupEvaluator(knee_extension_guard=True)
    bent = ((1, 0, 0, 0, 1.0), (0, 0, 0, 0, 1.0), (0, 1, 0, 0, 1.0))
    hidden = (None, None, None)
    for now in (1.0, 1.1, 1.2):
        ev._observe_knee_extension(now, bent, hidden)
    ev._observe_knee_extension(1.23, hidden, hidden)
    for now in (1.27, 1.36, 1.45):
        ev._observe_knee_extension(now, bent, hidden)
        assert not ev.knee_flexion_detected
    ev._observe_knee_extension(1.54, bent, hidden)
    assert ev.knee_flexion_detected
    ev._reset_posture_window()
    assert not ev.knee_flexion_detected


def test_scaled_wrist_requires_consecutive_evidence():
    ev = PushupEvaluator()
    assert not ev._sustained_wrist_drift(1.0, 0.50)
    assert not ev._sustained_wrist_drift(1.04, 0.28)
    assert not ev._sustained_wrist_drift(1.08, 0.50)
    assert not ev._sustained_wrist_drift(1.24, 0.50)
    assert not ev._sustained_wrist_drift(1.30, 0.50)
    assert ev._sustained_wrist_drift(1.35, 0.50)


def test_squat_depth_evidence():
    def classify(samples):
        track = SquatTechnique(SquatEvaluator().cfg)
        for i, offset in enumerate(samples):
            body = None if offset is None else (0.95, offset, 90.0, 0)
            track.observe(1 + i / 20, 85, body, (None, None))
        return track.detail(1, 2, 160, body)["depth_check"]

    for issue,expected in (("joints","below"),("projection","unassessed"),("disagree","unassessed")):
        probe = SquatTechnique(SquatEvaluator().cfg)
        sample = (.95,.08,90,0)
        for t,k,b in ((1,90,sample),(1.05,77,None),(1.1,85,sample)):
            probe.observe(t,k,b,(None,None),issue)
        info = probe.detail(1,1.2,160,sample)
        assert info["depth_check"] == expected
        assert info["depth_bridged"] == (issue=="joints")
        assert info["depth_gap_reason"] == issue

    assert classify([-0.2, -0.08, -0.12]) == "above"
    assert classify([-0.1, 0.08, 0.06, -0.1]) == "below"
    assert classify([-0.1, 0.08, -0.1]) == "unassessed"
    assert classify([-0.1, -0.01, 0.01, -0.1]) == "below"
    assert classify([-0.1, 0.01, 0.02, -0.1]) == "below"
    assert classify([0, 0]) == "below"
    assert classify([-.006,-.006]) == "above"
    assert classify([.001,.001]) == "below"
    assert classify([-.02,.001,-.02]) == "above"
    assert classify([0]) == "unassessed"
    assert classify([-0.1, None, -0.1]) == "unassessed"
    assert classify([0.08, None, 0.08]) == "unassessed"
    assert classify([0.08, None, 0.08, None, 0.06]) == "below"
    assert classify([0.08, None, -0.08, None, 0.06]) == "unassessed"
    for knees, vis, peak, expected in [([100, 65, 90], .95, .08, True),
                                        ([85, 85, 85], .95, .08, False),
                                        ([100, 65, 90], .75, .08, False),
                                        ([100, 65, 90], .95, .45, False)]:
        track = SquatTechnique(SquatEvaluator().cfg)
        for i, offset in enumerate([-.02, peak, -.12]):
            track.observe(1+i/9, knees[i], (vis, offset, 90, 0), (None, None))
        assert track.depth_confirmed == expected


def test_squat_heel_rise_requires_visible_continuous_motion():
    cfg = SquatEvaluator().cfg
    check = SquatTechnique(cfg)
    body = (0.95, -0.08, 160.0)
    for _ in range(3):
        check.calibrate(174.0, body, ((4., .95, 100., 600., 607., 580.), (7., .75, 100., 600., 612., 580.)))
    check.observe(1.00, 100.0, body, ((28., .95, 100., 560., 607., 555.), None))
    check.observe(1.05, 85.0, body, (None, None))
    check.observe(1.15, 80.0, body, ((28., .95, 100., 560., 607., 555.), None))
    check.observe(1.20, 90.0, body, ((29., .95, 100., 560., 607., 555.), None))
    assert check.detail(1.0, 1.20, 158.0, body)["heel_check"] == "unassessed"
    check.observe(1.30, 120.0, body, ((29., .95, 100., 560., 607., 555.), None))
    result = check.detail(1.0, 1.30, 158.0, body)
    assert result["heel_check"] == "heel_rise"
    assert result["heel_side"] == "left"
    assert result["bottom_sec"] == 1.15
    assert result["hip_below_knee_leg_ratio"] == -0.08
    assert result["standing_check"] == "not_confirmed_at_count"


def test_step_clears_only_moving_foot():
    check = SquatTechnique(SquatEvaluator().cfg)
    flat = (0., .95, 100., 600., 600., 580., 200.)
    moved = (*flat[:-1], 300.)
    body = (.95,.08,90.,0)
    for _ in range(3):
        check.calibrate(170,body,(flat,flat))
    check.calibrate(170,body,(moved,flat))
    assert check.references == [None,flat]
    for _ in range(2):
        check.calibrate(170,body,(moved,flat))
    assert check.references == [moved,flat]
    for i in range(5):
        check.observe(1+i*.05,90,body,((24.,.95,100.,559.,600.,555.,200.),flat))
    assert check.detail(1,1.2,170,body)["heel_checks"] == {"left":"unassessed","right":"no_sustained_rise"}


def test_pushup_does_not_close_rep_with_both_elbows_hidden():
    evaluator = PushupEvaluator()
    evaluator.state = "UP"
    evaluator.has_plank_baseline = True
    evaluator.last_valid_pose_time = 1.0
    frames, *_ = _generate_synthetic_sequence("pushup_clean_side")
    pose = deepcopy(frames[0])
    pose[13]["vis"] = pose[14]["vis"] = 0.1
    evaluator.evaluate(pose, (720, 1280, 3), 1.1)
    assert evaluator.state == "UP" and not evaluator.rep_just_completed
    assert evaluator.current_primary_angle == 0
    evaluator.evaluate(pose, (720, 1280, 3), 1.5)
    assert evaluator.state == "READY" and not evaluator.has_plank_baseline


def test_independent_annotations_keep_unknowns_separate():
    refs = [{"time_sec": 1.0, "valid": True}, {"time_sec": 2.0, "valid": True}]
    template = reviewer_packet({"clips": [{
        "id": "clip", "file": "clip.mp4", "exercise": "squat", "view": "side", "events": refs,
    }]})
    first, second = deepcopy(template), deepcopy(template)
    for i, reviewer in enumerate((first, second)):
        reviewer["reviewer_id"] = f"reviewer-{i}"
        reviewer["clips"][0]["reps"][0]["labels"] = {"SHALLOW_DEPTH": "present", "TORSO_LEAN": "absent"}
        reviewer["clips"][0]["reps"][1]["labels"] = {
            "SHALLOW_DEPTH": "unobservable" if i else "present", "TORSO_LEAN": "present",
        }
    result = {"clips": [{
        "id": "clip", "reference_events": refs,
        "results": {"guarded": {"events": [{"time_sec": 1.0, "error_code": "SHALLOW_DEPTH"}]}},
    }]}
    report = assess(template, first, second, result, 0.45)
    depth, torso = report["results"]
    assert depth["primary_error"]["tp"] == 1 and depth["consensus_labels"] == 1
    assert torso["primary_error"]["fn"] == 1 and torso["cohen_kappa"] == 1
    assert len(report["requires_adjudication_or_better_view"]) == 1


def test_squat_does_not_change_verdict_when_world_points_drop_at_lockout():
    frames, *_ = _generate_synthetic_sequence("squat_shallow")
    stable = SquatEvaluator(depth_mode="world_3d")
    interrupted = SquatEvaluator(depth_mode="world_3d")
    shape = (720, 1280, 3)
    for index, frame in enumerate(frames):
        points = {k: {**v, "world": (v["x"] / 720, v["y"] / 720, 0), "world_vis": v["vis"]}
                  for k, v in frame.items()}
        timestamp = 1 + index / 30
        stable.evaluate(points, shape, timestamp)
        interrupted.evaluate(frame if stable.rep_just_completed else points, shape, timestamp)
        if stable.rep_just_completed:
            assert stable.last_rep_detail["error_code"] == "SHALLOW_DEPTH"
            assert interrupted.last_rep_detail is None
            assert interrupted.reps_count == interrupted.invalid_reps == 0
            interrupted.evaluate(points, shape, timestamp + 1 / 30)
            assert interrupted.last_rep_detail["error_code"] == "SHALLOW_DEPTH"
            return
    raise AssertionError("No rep completed")


if __name__ == "__main__":
    for test in (
        test_timestamp_matching,
        test_squat_does_not_change_verdict_when_world_points_drop_at_lockout, test_posture_clock, test_sagging_at_multiple_rates,
        test_front_view_cannot_establish_valgus, test_pushup_view_advisory_when_ankles_are_hidden,
        test_world_squat_angle_obeys_visibility, test_scaled_wrist_requires_consecutive_evidence,
        test_research_knee_guard_requires_sustained_visible_flexion,
        test_step_clears_only_moving_foot, test_squat_depth_evidence, test_squat_heel_rise_requires_visible_continuous_motion,
        test_pushup_does_not_close_rep_with_both_elbows_hidden,
        test_independent_annotations_keep_unknowns_separate,
    ):
        test()
        print(f"PASS {test.__name__}")
