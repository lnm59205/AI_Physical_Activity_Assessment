"""Verify local recordings and candidate provenance without writing labels."""
import argparse
import json
from collections import Counter,defaultdict
from pathlib import Path

import cv2
from datasets_benchmark.build_ground_truth_manifest import AB_PRESET, compute_sha256, validate_manifest

BASE = Path(__file__).resolve().parent
DATA = BASE / "datasets_benchmark"


def check_recording(v):
    errors=[]
    path = DATA/v["file"]
    if not path.is_file():
        return ["missing video"]
    if not v.get("verified_by_human") or not v.get("reviewer"):
        errors.append("not independently verified")
    if compute_sha256(path)!=v.get("sha256"):
        errors.append("checksum not confirmed")
    cap=cv2.VideoCapture(str(path))
    try:
        width,height,fps,n=[cap.get(k) for k in (cv2.CAP_PROP_FRAME_WIDTH,cv2.CAP_PROP_FRAME_HEIGHT,
                                               cv2.CAP_PROP_FPS,cv2.CAP_PROP_FRAME_COUNT)]
        if not fps>0 or not n>0 or not cap.read()[0]:
            return errors+["cannot decode video"]
        if (width,height)!=(1280,720) or abs(fps-30)>.1:
            errors.append("expected 1280x720 at 30 fps")
        if v["tier"]=="exception":
            if not v.get("interval") or not 0<=v["interval"][0]<v["interval"][1]<=n/fps:
                errors.append("invalid exception interval")
            if v["subject_id"].startswith("EXC_"):
                errors.append("missing participant code")
        elif v.get("dataset") != "A" and (
                not v.get("pair_id") or v.get("sync_sec") is None or not 0<=v["sync_sec"]<n/fps):
            errors.append("missing pair / invalid sync")
        for r in v["reps"]:
            if r.get("t_start") is None or r.get("t_peak") is None or not 0<=r["t_start"]<r["t_peak"]<r["t_end"]<=n/fps:
                errors.append("invalid timing")
            if bool(r["gt_faults"])!=(r["gt_status"]=="fault"):
                errors.append("incomplete fault labels")
    finally:
        cap.release()
    return errors


def candidates():
    # These transition cues locate candidate clips, never individual reps.
    folder=BASE/"research_data"/"qevd_sources"
    if not (folder/"samples.json").exists():
        return []
    rows=[]
    for sample in json.loads((folder/"samples.json").read_text(encoding="utf8"))["samples"]:
        path=folder/Path(sample["filepath"]).name
        if not path.exists():
            continue
        for d in sample["feedback_events"]["detections"]:
            if "moving on to pushup" in d["label"].lower():
                rows.append(dict(file=path.name, hint_sec=round(d["support"][0]/sample["metadata"]["frame_rate"],2),
                                 sha256=compute_sha256(path), status="unverified cue only"))
    return rows


def audit(manifest):
    valid, errors = validate_manifest(manifest)
    rows = manifest["videos"]
    ab = manifest.get("preset") == AB_PRESET
    local = rows if ab else [v for v in rows if v["source"]=="self_collected_dual_cam"]
    issues = {}
    pairs = defaultdict(list)
    passed = Counter()
    seen = set()
    for v in local:
        problems=check_recording(v)
        if v.get("sha256") and v["sha256"] in seen:
            problems.append("duplicate recording")
        seen.add(v.get("sha256"))
        if problems:
            issues[v["video_id"]]=problems
        else:
            if v["tier"]!="exception" and not (ab and v.get("dataset") == "A"):
                pairs[v["pair_id"]].append(v)
            else:
                passed[v["split"]] += 1
    for key, pair in pairs.items():
        if (len(pair)!=2 or {v["view_angle"] for v in pair}!={"90_side","45_oblique"}
                or len({(v["subject_id"],v["exercise"],v["split"]) for v in pair})!=1):
            issues[key]=["invalid pair"]
            continue
        a,b=pair
        if abs(a["sync_sec"] - b["sync_sec"]) > .5 or len(a["reps"])!=len(b["reps"]) or any(
            r["rep_id"]!=s["rep_id"] or abs((r["t_end"]-a["sync_sec"])-(s["t_end"]-b["sync_sec"]))>.5
            for r,s in zip(a["reps"],b["reps"])):
            issues[key]=["synchronization / rep ID disagreement"]
        else:
            passed[a["split"]] += 2
    if ab:
        return dict(preset=AB_PRESET, design=manifest.get("design"), validation_errors=errors,
                    recorded=sum((DATA/v["file"]).is_file() for v in local),
                    verified_by_split={s: passed[s] for s in ("train", "val", "temporal_test", "test")},
                    ready_to_lock=False, issues=issues), None
    original=json.loads((DATA/"public_30_sha256.json").read_text(encoding="utf8"))["clips"]
    verified=sum((DATA/c["file"]).is_file() and compute_sha256(DATA/c["file"])==c["sha256"] for c in original)
    independent=Counter(v["exercise"] for v in rows if v["split"]=="test" and v.get("verified_by_human")
                        and (v["source"],v["exercise"]) in {("CFRep","squat"),("QEVD","pushup")}
                        and v.get("source_split") not in (None,"development")
                        and (DATA/v["file"]).is_file() and compute_sha256(DATA/v["file"])==v.get("sha256"))
    cal=[v for v in local if v["split"]=="calibration"]
    lock=dict(config_sha256=compute_sha256(BASE/"core_ai/biomechanics_config.json"),
              calibration={v["video_id"]:dict(sha256=v.get("sha256"),reps=v["reps"],sync=v["sync_sec"]) for v in cal})
    cal_ok=valid and passed["calibration"]==20 and not any(k.startswith(("S01","S02")) for k in issues)
    return dict(design=manifest["design"],validation_errors=errors,recorded=sum((DATA/v["file"]).is_file() for v in local),
                expected_calibration=sum(v["expected_reps"] for v in cal),
                observed_calibration=sum(len(v["reps"]) for v in cal if v.get("verified_by_human")),
                expected_test=sum(v["expected_reps"] for v in local if v["split"]=="test"),
                verified_calibration=passed["calibration"],verified_self_test=passed["test"],
                original_hashes_matched=verified,public_shortfall={ex:max(0,15-independent[ex]) for ex in ("squat","pushup")},
                ready_to_lock=cal_ok, issues=issues, qevd_candidates=candidates()),lock


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--manifest",type=Path,default=DATA/"evaluation_manifest.json")
    parser.add_argument("--lock",type=Path,help="Create a new calibration lock only after independent verification")
    parser.add_argument("--out",type=Path)
    args=parser.parse_args()
    report,lock=audit(json.loads(args.manifest.read_text(encoding="utf8")))
    if args.out:
        with args.out.open("x",encoding="utf8") as f:
            json.dump(report,f,indent=2,ensure_ascii=False)
    print(json.dumps({k:v for k,v in report.items() if k != "qevd_candidates"},indent=2))
    if args.lock:
        if not report["ready_to_lock"]:
            parser.error("Calibration incomplete. No lock created.")
        with args.lock.open("x",encoding="utf8") as f:
            json.dump(lock,f,indent=2)
