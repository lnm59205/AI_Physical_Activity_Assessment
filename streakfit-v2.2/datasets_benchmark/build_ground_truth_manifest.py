import argparse
import math
from pathlib import Path
import cv2
import hashlib
import json
import os
from typing import Dict, List, Optional, Tuple

BENCHMARK_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BENCHMARK_DIR)

VALID_EXERCISES = ("squat", "pushup", "situp", "pike_pushup", "good_morning")
VALID_SPLITS = ("calibration", "test")
VALID_VIEWS = ("90_side", "45_oblique", "occluded", "frontal_0", "non_exercise", "public")
VALID_GT_STATUS = ("valid", "fault", "unassessable")

ALLOWED_FAULTS = {
    "squat": {"shallow_squat", "forward_lean", "knee_valgus", "heel_rise"},
    "pushup": {"shallow_pushup", "hip_sag", "hip_pike"},
    "situp": {"incomplete_rom", "foot_lift"},
    "pike_pushup": {"shallow_pike_pushup", "collapsed_hip_angle"},
    "good_morning": {"incomplete_hip_hinge", "excessive_knee_flexion"},
}


def compute_sha256(file_path: str) -> str:
    h = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def public_candidates():
    """Retain original source semantics. Development clips remain diagnostic."""
    base = Path(BENCHMARK_DIR)
    source = json.loads((base / "validation_manifest.json").read_text(encoding="utf8"))
    hashes = {r["video_id"]: r["sha256"] for r in json.loads(
        (base / "public_30_sha256.json").read_text(encoding="utf8"))["clips"]}
    for c in source["clips"]:
        if (c["source"], c["exercise"]) not in {("CFRep", "squat"), ("QEVD", "pushup")}:
            continue
        if c["source"] == "CFRep" and c["id"] not in hashes:
            continue  # frozen diagnostic cohort
        path = base / c["file"]
        sha = compute_sha256(path) if path.is_file() else None
        if sha and c["id"] in hashes and sha != hashes[c["id"]]:
            raise ValueError(f"File changed: {path}")
        events = c.get("events", [])
        starts = [None] * len(events)
        if c["source"] == "CFRep" and sha:
            labels = list(path.parent.glob(path.stem + "_*.json"))
            if labels:
                label, = labels
                raw = json.loads(label.read_text(encoding="utf8"))
                segments = [s for s in raw["annotations"] if s["label"] in ("rep", "no-rep")]
                cap = cv2.VideoCapture(str(path))
                fps = cap.get(cv2.CAP_PROP_FPS)
                cap.release()
                for i, (s, ev) in enumerate(zip(segments, events, strict=True)):
                    if abs(s["end"]/fps - ev["time_sec"]) > .001 or (s["label"] == "rep") != ev["valid"]:
                        raise ValueError(f"Inconsistent source: {label}")
                    starts[i] = round(s["start"]/fps, 4)
        reps = [dict(rep_id=i+1, t_start=starts[i], t_peak=None, t_end=e["time_sec"],
                     gt_status={True:"valid", False:"fault", None:None}[e.get("valid")], gt_faults=[])
                for i, e in enumerate(events)]
        yield dict(video_id=c["id"], subject_id=f"{c['source']}_{c['participant']}",
                   exercise=c["exercise"], tier="tier_1", source=c["source"], source_split=c["split"],
                   split="diagnostic", file=c["file"], sha256=sha, source_view=c.get("view"),
                   view_angle={"side":"90_side", "diagonal":"45_oblique", "front":"frontal_0"}.get(c.get("view"),"unknown"),
                   start_sec=c.get("start_sec",0), end_sec=c.get("end_sec"), rotate_cw=c.get("rotate_cw",False),
                   status="source" if sha else "missing", verified_by_human=False,
                   label_kind=("binary" if c["source"]=="CFRep" else "events") if reps else "unlabeled",
                   total_reps=len(reps) if reps else None, reps=reps)


def _build_self_collected_entry(
    video_id: str,
    subject_id: str,
    exercise: str,
    tier: str,
    view_angle: str,
    split: str,
    rep_count: int,
    self_dir: Optional[str] = None,
) -> dict:
    rel_file = f"self_collected/{split}/{exercise}/{video_id}.mp4"
    if self_dir:
        rel_file = os.path.relpath(os.path.join(self_dir, video_id + ".mp4"), BENCHMARK_DIR).replace("\\", "/")
    path = Path(BENCHMARK_DIR) / rel_file
    sha256 = compute_sha256(path) if path.is_file() else None
    return {
        "expected_reps": rep_count, "label_kind": "unlabeled", "verified_by_human": False,
        "pair_id": None if tier == "exception" else f"{subject_id}_{exercise}",
        "sync_sec": None,
        "video_id": video_id,
        "subject_id": subject_id,
        "exercise": exercise,
        "tier": tier,
        "source": "self_collected_dual_cam",
        "view_angle": view_angle,
        "split": split,
        "file": rel_file,
        "sha256": sha256,
        "status": "recorded" if sha256 else "pending_recording",
        "total_reps": None,
        "reps": [],
    }



AB_PRESET = "dataset_ab_30day"
B_SUBJECTS = tuple(f"S{i:02d}" for i in range(2, 8))


def _ab_plan(sessions):
    """Yield fixed recording slots independently of files and labels."""
    if type(sessions) is not int or not 10 <= sessions <= 12:
        raise ValueError("Dataset A requires 10-12 sessions")
    views = ("90_side", "45_oblique")
    exercises = ("squat", "pushup")
    for n in range(1, sessions + 1):
        split = "train" if n <= 6 else "val" if n <= 8 else "temporal_test"
        for ex in exercises:
            yield dict(video_id=f"A_S01_{n:02d}_{ex}", dataset="A", subject_id="S01",
                       session=n, exercise=ex, view_angle=views[(n-1) % 2],
                       split=split, tier="tier_1", pair_id=None)
    for subject in B_SUBJECTS:
        for ex in exercises:
            pair = f"B_{subject}_{ex}"
            for view in views:
                yield dict(video_id=f"{pair}_{view}", dataset="B", subject_id=subject,
                           exercise=ex, view_angle=view, split="test", tier="tier_1", pair_id=pair)
    # docs/quy_trinh_thu_thap_du_lieu.md, E01-E08
    exceptions = (
        ("E01", "S02", "squat", "occluded", "knee_occluded"),
        ("E02", "S03", "pushup", "occluded", "elbow_occluded"),
        ("E03", "S04", "squat", "occluded", "foot_out_of_frame"),
        ("E04", "S05", "pushup", "occluded", "wrist_out_of_frame"),
        ("E05", "S06", "squat", "frontal_0", "frontal_depth"),
        ("E06", "S07", "pushup", "frontal_0", "frontal_descent"),
        ("E07", "S03", "squat", "non_exercise", "walk_across"),
        ("E08", "S04", "pushup", "non_exercise", "wave_hand"),
    )
    for code, subject, exercise, view, scenario in exceptions:
        yield dict(video_id=f"B_EXC_{code[1:]}", dataset="B", subject_id=subject,
                   exception_code=code, scenario=scenario, exercise=exercise, view_angle=view,
                   split="test", tier="exception", pair_id=None)


def build_dataset_ab(sessions=12, self_dir=None):
    videos = []
    for slot in _ab_plan(sessions):
        exception = slot["tier"] == "exception"
        video = _build_self_collected_entry(
            slot["video_id"], slot["subject_id"], slot["exercise"], slot["tier"],
            slot["view_angle"], slot["split"], 0 if exception else 10, self_dir)
        video.update(slot)
        if slot["dataset"] == "A":
            video["source"] = "self_collected_single_cam"
        if exception:
            video["expected_verdict"] = "UNASSESSABLE"
        videos.append(video)
    return dict(schema_version="4.0", preset=AB_PRESET, sessions=sessions,
                design=dict(train=12, val=4, temporal_test=2*(sessions-8), test=32),
                split_policy=dict(sessions_per_week=[2, 3], locked_test=True), videos=videos)


def _validate_ab(manifest, videos, errors):
    try:
        slots = {v["video_id"]: v for v in _ab_plan(manifest.get("sessions"))}
    except ValueError as exc:
        errors.append(str(exc))
        return
    if manifest.get("split_policy", {}).get("locked_test") is not True:
        errors.append("Dataset B must remain locked")
    counts = {split: sum(v["split"] == split for v in slots.values())
              for split in ("train", "val", "temporal_test", "test")}
    if manifest.get("design") != counts:
        errors.append("Incorrect split counts in design")
    if {v["video_id"] for v in videos} != slots.keys():
        errors.append("Missing or unexpected recording slots")
    for video in videos:
        vid = video["video_id"]
        slot = slots.get(vid)
        if not slot:
            continue
        allowed = B_SUBJECTS if slot["tier"] == "exception" else (slot["subject_id"],)
        if video.get("subject_id") not in allowed:
            errors.append(f"Subject leakage or incorrect subject: {vid}")
        for key, value in slot.items():
            if key != "subject_id" and video.get(key) != value:
                errors.append(f"Invalid {key} for recording slot/pair: {vid}")
        if slot["pair_id"] and video.get("verified_by_human"):
            sync = video.get("sync_sec")
            if not isinstance(sync, (float, int)) or not math.isfinite(sync) or sync < 0:
                errors.append(f"Missing or invalid sync: {vid}")


def build_manifest(self_dir: Optional[str] = None, *, preset=None, sessions=12) -> dict:
    """Xây dựng manifest chuẩn 118 video (20 Calibration + 98 Held-out Test)."""
    if preset == AB_PRESET:
        return build_dataset_ab(sessions, self_dir)
    if preset is not None:
        raise ValueError(f"Unknown preset: {preset}")
    videos: List[dict] = []

    # 1. Self-collected Tier 1 (Squat, Push-up): 8 subjects x 2 exercises x 2 views = 32 videos (10 reps each)
    for s_idx in range(1, 9):
        subj = f"S{s_idx:02d}"
        split = "calibration" if s_idx <= 2 else "test"
        for ex in ("squat", "pushup"):
            for view in ("90_side", "45_oblique"):
                vid = f"{subj}_{ex}_{view}"
                videos.append(_build_self_collected_entry(vid, subj, ex, "tier_1", view, split, 10, self_dir))

    # 2. Self-collected Tier 2 (Sit-up, Pike Push-up, Good Morning): 6 subjects x 3 exercises x 2 views = 36 videos (8 reps each)
    for s_idx in range(1, 7):
        subj = f"S{s_idx:02d}"
        split = "calibration" if s_idx <= 2 else "test"
        for ex in ("situp", "pike_pushup", "good_morning"):
            for view in ("90_side", "45_oblique"):
                vid = f"{subj}_{ex}_{view}"
                videos.append(_build_self_collected_entry(vid, subj, ex, "tier_2", view, split, 8, self_dir))

    # 3. Exception Set: 20 videos (always split="test", gt_status="unassessable")
    exception_scenarios = [
        ("squat", "occluded"), ("squat", "occluded"), ("squat", "frontal_0"), ("squat", "occluded"),
        ("pushup", "occluded"), ("pushup", "occluded"), ("pushup", "frontal_0"), ("pushup", "occluded"),
        ("situp", "occluded"), ("situp", "occluded"), ("situp", "frontal_0"),
        ("pike_pushup", "occluded"), ("pike_pushup", "occluded"), ("pike_pushup", "frontal_0"),
        ("good_morning", "occluded"), ("good_morning", "occluded"), ("good_morning", "frontal_0"),
        ("squat", "non_exercise"), ("pushup", "non_exercise"), ("situp", "non_exercise"),
    ]
    for e_idx, (ex, view) in enumerate(exception_scenarios, start=1):
        vid = f"EXC_{e_idx:02d}_{ex}_{view}"
        entry = _build_self_collected_entry(vid, f"EXC_{e_idx:02d}", ex, "exception", view, "test", 0, self_dir)
        entry["expected_verdict"] = "UNASSESSABLE"
        videos.append(entry)

    videos.extend(public_candidates())
    return {
        "schema_version": "4.0",
        "design": {"self":88, "calibration":20, "test":98, "public":{"squat":15, "pushup":15}},
        "split_policy": {
            "calibration_subjects": ["S01", "S02"],
            "calibration_videos": sum(1 for v in videos if v["split"] == "calibration"),
            "test_videos": sum(1 for v in videos if v["split"] == "test"),
            "total_videos": len(videos),
        },
        "videos": videos,
    }


def validate_manifest(manifest: dict) -> Tuple[bool, List[str]]:
    """Kiểm tra tính toàn vẹn của ground_truth_manifest.json (không rò rỉ người tập, đúng số lượng)."""
    errors: List[str] = []
    videos = manifest.get("videos", [])
    if len({v["video_id"] for v in videos}) != len(videos):
        errors.append("Duplicate video ID")
    if manifest.get("preset") == AB_PRESET:
        _validate_ab(manifest, videos, errors)
        splits = ("train", "val", "temporal_test", "test")
    else:
        splits = ("calibration", "test", "diagnostic")
        cal_subjects = {v["subject_id"] for v in videos if v.get("split") == "calibration"}
        test_subjects = {v["subject_id"] for v in videos if v.get("split") == "test"}
        overlap = cal_subjects & test_subjects
        if overlap:
            errors.append(f"Subject leakage between calibration and test splits: {sorted(overlap)}")

        cal_count = sum(1 for v in videos if v.get("split") == "calibration")
        if cal_subjects != {"S01","S02"}:
            errors.append("Wrong calibration subjects")
        self_videos = [v for v in videos if v["source"]=="self_collected_dual_cam"]
        if len(self_videos)!=88 or sum(v["expected_reps"] for v in self_videos if v["split"]=="calibration")!=176:
            errors.append("Invalid recording design")
        if cal_count != 20:
            errors.append(f"Expected 20 calibration videos, found {cal_count}")
    for v in videos:
        ex, vid = v["exercise"], v["video_id"]
        if ex not in VALID_EXERCISES or v["split"] not in splits:
            errors.append(f"Invalid exercise/split: {vid}")
            continue
        if v.get("label_kind") not in {"binary","events","faults","confirmed_empty","unlabeled"}:
            errors.append(f"Invalid label kind: {vid}")
        if v["source"]!="self_collected_dual_cam" and v.get("source_split")=="development" and v["split"]!="diagnostic":
            errors.append(f"Development video cannot enter test: {vid}")
        if v.get("verified_by_human") and (v["status"] != "verified" or not v.get("reviewer") or not v.get("sha256")):
            errors.append(f"Invalid verification: {vid}")
        reps = v.get("reps", [])
        if v["total_reps"] != (None if v["label_kind"]=="unlabeled" else len(reps)) or (reps and v["label_kind"]=="unlabeled"):
            errors.append(f"Invalid count: {vid}")
        if v["label_kind"]=="confirmed_empty" and reps or v["label_kind"]=="faults" and not reps:
            errors.append(f"Inconsistent label type: {vid}")
        prev = v.get("start_sec",0)
        for i,rep in enumerate(reps,1):
            if rep["rep_id"] != i:
                errors.append(f"Invalid rep order: {vid}")
            a,b,c = (rep[k] for k in ("t_start","t_peak","t_end"))
            if c is None or not math.isfinite(c) or c <= prev or (a is not None and not prev <= a < c) or (b is not None and not (a or 0) < b < c):
                errors.append(f"Invalid timestamps: {vid}")
            if v.get("verified_by_human") and (a is None or b is None or bool(rep["gt_faults"])!=(rep["gt_status"]=="fault")):
                errors.append(f"Missing human observations: {vid}")
            prev = c
            if rep["gt_status"] not in VALID_GT_STATUS and v["label_kind"] != "events":
                errors.append(f"Invalid status: {vid}")
            if set(rep["gt_faults"]) - ALLOWED_FAULTS[ex]:
                errors.append(f"Invalid fault: {vid}")
    return len(errors) == 0, errors


def main():
    parser = argparse.ArgumentParser(description="Build & validate STREAK.FIT 118-video ground_truth_manifest.json")
    parser.add_argument("--self-dir", default=None, help="Optional folder containing self-collected .mp4 files")
    parser.add_argument("--out", default=os.path.join(BENCHMARK_DIR, "evaluation_manifest.json"))
    args = parser.parse_args()

    manifest = build_manifest(self_dir=args.self_dir)
    ok, errs = validate_manifest(manifest)
    if not ok:
        raise RuntimeError("Manifest validation failed:\n" + "\n".join(errs))

    # Never truncate an annotated manifest.
    with open(args.out, "x", encoding="utf8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
    print(args.out, manifest["split_policy"])


if __name__ == "__main__":
    main()
