from core_ai.pose_target import PoseTargetLock, Torso


def test_pose_target_uses_explicit_selection_when_detector_order_changes():
    lock = PoseTargetLock((0.25, 0.50))
    athlete = Torso(0.25, 0.50, 0.18)
    bystander = Torso(0.65, 0.50, 0.30)
    assert lock.select([bystander, athlete], 0.0) == (1, "locked")
    assert lock.select([Torso(0.27, 0.50, 0.18), bystander], 0.07) == (0, "locked")


def test_pose_target_does_not_handoff_when_athlete_leaves():
    lock = PoseTargetLock((0.25, 0.50))
    athlete = Torso(0.25, 0.50, 0.18)
    bystander = Torso(0.65, 0.50, 0.30)
    assert lock.select([athlete], 0.0) == (0, "locked")
    assert lock.select([bystander], 0.10) == (None, "missing")
    assert lock.select([bystander], 0.31) == (None, "reselect")
    assert lock.select([athlete], 0.50) == (None, "reselect")


def test_pose_target_stops_when_two_people_overlap_the_track():
    lock = PoseTargetLock((0.25, 0.50))
    athlete = Torso(0.25, 0.50, 0.18)
    assert lock.select([athlete], 0.0) == (0, "locked")
    assert lock.select([Torso(0.26, 0.50, 0.18), Torso(0.28, 0.50, 0.19)], 0.07) == (None, "ambiguous")
    assert lock.select([athlete], 0.14) == (None, "reselect")


if __name__ == "__main__":
    test_pose_target_uses_explicit_selection_when_detector_order_changes()
    test_pose_target_does_not_handoff_when_athlete_leaves()
    test_pose_target_stops_when_two_people_overlap_the_track()
    print("3 target-selection regression cases passed")
