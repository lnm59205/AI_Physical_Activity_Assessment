from types import SimpleNamespace

from core_ai.pose_detector import PoseDetector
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


def test_live_detector_does_not_reassign_after_occlusion():
    detector = PoseDetector.__new__(PoseDetector)
    detector.filters = {}
    detector.use_filter = False
    detector.enable_target_lock = True
    detector.require_target_relock = True
    detector.reset_filters()

    def observe(center, timestamp):
        if center is None:
            detector.results = None
        else:
            landmarks = [
                SimpleNamespace(x=center, y=0.2 if i < 23 else 0.45, z=0, visibility=0.99)
                for i in range(33)
            ]
            detector.results = SimpleNamespace(pose_landmarks=SimpleNamespace(landmark=landmarks))
        return detector.get_landmarks((720, 1280), timestamp)

    assert observe(0.2, 1.0)
    assert observe(None, 1.03) is None
    assert observe(0.7, 1.06) is None and detector.target_status == "rejected_jump"
    assert observe(0.2, 1.09)
    assert observe(0.7, 2.15) is None and detector.target_status == "relock_required"
    detector.reset_filters()
    assert observe(0.7, 2.2)


if __name__ == "__main__":
    test_pose_target_uses_explicit_selection_when_detector_order_changes()
    test_pose_target_does_not_handoff_when_athlete_leaves()
    test_pose_target_stops_when_two_people_overlap_the_track()
    test_live_detector_does_not_reassign_after_occlusion()
    print("4 target-selection regression cases passed")
