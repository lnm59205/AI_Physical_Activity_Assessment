"""
Kịch bản thực nghiệm tự động Chương 4 (Mục 4.2, 4.3, 4.4):
Đọc trực tiếp từ cache landmarks (.npz) và ground_truth_manifest.json,
xuất JSON, Markdown và CSV cho toàn bộ Bảng 4.1 - 4.7 và dữ liệu vẽ Hình 4.1 - 4.2.
"""
import argparse
from pathlib import Path
from cache_landmarks import provenance
from datasets_benchmark.build_ground_truth_manifest import compute_sha256, validate_manifest
from collections import Counter, defaultdict
import csv
import json
import os
import time
from typing import Dict, List, Optional, Tuple

import numpy as np

from cache_landmarks import (
    BENCHMARK_DIR,
    DEFAULT_CACHE_DIR,
    DEFAULT_MANIFEST,
    build_filter_bank,
    reconstruct_frame_landmarks,
)
from core_ai.engine import BiomechanicsEngine
from core_ai.event_scoring import TOLERANCE_SEC, event_scores, match_events

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DOCS_DIR = os.path.join(BASE_DIR, "docs")

CANONICAL_FAULT_MAP = {
    ("squat", "SHALLOW_DEPTH"): "shallow_squat",
    ("squat", "TORSO_LEAN"): "forward_lean",
    ("squat", "KNEE_VALGUS"): "knee_valgus",
    ("squat", "HEEL_RISE"): "heel_rise",
    ("pushup", "SHALLOW_DEPTH"): "shallow_pushup",
    ("pushup", "HIP_SAG"): "hip_sag",
    ("pushup", "PLANK_SAG"): "hip_sag",
    ("pushup", "HIP_PIKE"): "hip_pike",
    ("situp", "INCOMPLETE_ROM"): "incomplete_rom",
    ("situp", "FOOT_LIFT"): "foot_lift",
    ("pike_pushup", "SHALLOW_PIKE_PUSHUP"): "shallow_pike_pushup",
    ("pike_pushup", "COLLAPSED_HIP_ANGLE"): "collapsed_hip_angle",
    ("good_morning", "INCOMPLETE_HIP_HINGE"): "incomplete_hip_hinge",
    ("good_morning", "EXCESSIVE_KNEE_FLEXION"): "excessive_knee_flexion",
}

ALL_13_FAULTS = [
    ("squat", "shallow_squat"),
    ("squat", "forward_lean"),
    ("squat", "knee_valgus"),
    ("squat", "heel_rise"),
    ("pushup", "shallow_pushup"),
    ("pushup", "hip_sag"),
    ("pushup", "hip_pike"),
    ("situp", "incomplete_rom"),
    ("situp", "foot_lift"),
    ("pike_pushup", "shallow_pike_pushup"),
    ("pike_pushup", "collapsed_hip_angle"),
    ("good_morning", "incomplete_hip_hinge"),
    ("good_morning", "excessive_knee_flexion"),
]

ABLATION_CONFIGS = [
    ("none", "simple_threshold", "1. None + Simple Threshold"),
    ("one_euro", "simple_threshold", "2. 1€ + Simple Threshold"),
    ("none", "fsm", "3. None + FSM 5 pha"),
    ("ema", "fsm", "4. EMA tĩnh + FSM 5 pha"),
    ("one_euro", "fsm", "5. 1€ + FSM 5 pha (Đề xuất)"),
]


def load_cached_video(npz_path: str) -> dict:
    with np.load(npz_path, allow_pickle=False) as d:
        meta = d["meta"]
        return {
            "provenance": json.loads(str(d["provenance"])) if "provenance" in d else {},
            "norm_landmarks": d["norm_landmarks"],
            "world_landmarks": d["world_landmarks"],
            "timestamps": d["timestamps"],
            "blazepose_ms": d["blazepose_ms"],
            "fps": float(meta[0]),
            "width": int(meta[1]),
            "height": int(meta[2]),
        }


def run_cached_sequence(
    cached: dict,
    exercise: str,
    filter_mode: str = "one_euro",
    counter_mode: str = "fsm",
    enable_occlusion_gate: bool = True,
) -> dict:
    engine = BiomechanicsEngine(
        exercise_type=exercise,
        filter_mode=filter_mode,
        counter_mode=counter_mode,
        enable_pose_detector=False,
        enable_occlusion_gate=enable_occlusion_gate,
    )
    fbank = build_filter_bank(filter_mode)
    engine.detector = fbank
    img_shape = (cached["height"], cached["width"], 3)

    angles: List[float] = []
    states: List[str] = []
    statuses = []
    math_ms: List[float] = []
    pred_reps: List[dict] = []
    unassessable_frames = 0
    far_vis_samples: List[float] = []

    n_frames = len(cached["timestamps"])
    for idx in range(n_frames):
        ts = float(cached["timestamps"][idx])
        t0 = time.perf_counter()
        if fbank._locked_torso is not None and ts+1-fbank._lock_last_seen >= 1:
            engine.active_evaluator.interrupt_tracking()
        lms = reconstruct_frame_landmarks(
            cached["norm_landmarks"][idx],
            cached["world_landmarks"][idx],
            img_shape,
            ts+1,
            filter_mode,
            fbank,
        )
        tel = engine.evaluate_landmarks(lms, img_shape, timestamp=ts+1, fps=cached["fps"])
        math_ms.append((time.perf_counter() - t0) * 1000.0)

        angles.append(tel["primary_angle"] if lms and tel.get("primary_angle") and tel["assessment_status"] not in ("PENDING","UNASSESSABLE") else None)
        states.append(tel["state"])
        statuses.append(tel["assessment_status"])
        if tel.get("assessment_status") == "UNASSESSABLE":
            unassessable_frames += 1

        if lms:
            l_vis = min(lms[i]["vis"] for i in (11, 23, 25, 27) if i in lms)
            r_vis = min(lms[i]["vis"] for i in (12, 24, 26, 28) if i in lms)
            far_vis_samples.append(min(l_vis, r_vis))

        if tel.get("rep_just_completed") and tel.get("last_rep_detail"):
            d = dict(tel["last_rep_detail"])
            err_code = d.get("error_code", "NONE")
            canon_fault = CANONICAL_FAULT_MAP.get((exercise, err_code))
            pred_reps.append({
                "time_sec": round(ts, 4), "duration_sec": d.get("duration_sec"),
                "faults": [CANONICAL_FAULT_MAP[exercise,c] for c in d.get("error_codes",[err_code])
                           if (exercise,c) in CANONICAL_FAULT_MAP],
                "unobserved": [CANONICAL_FAULT_MAP.get((exercise,c), c) for c in d.get("unobserved",[])],
                "reason":d.get("feedback"),
                "depth_method":d.get("technique",{}).get("depth_method"),
                "verdict": d.get("verdict", "VALID"),
                "fault": canon_fault,
                "raw_error_code": err_code,
            })

    summary = engine.get_summary()
    return {
        "angles": angles,
        "states": states, "statuses": statuses,
        "timestamps": [float(x) for x in cached["timestamps"]],
        "math_ms": math_ms,
        "blazepose_ms": [float(x) for x in cached["blazepose_ms"]],
        "pred_reps": pred_reps,
        "total_pred_count": len(pred_reps),
        "unassessed_reps": int(summary["unassessed_reps"]),
        "unassessable_frames": unassessable_frames,
        "total_frames": n_frames,
        "mean_far_vis": float(np.mean(far_vis_samples)) if far_vis_samples else 0.0,
    }


def ratio(a,b):
    return round(a/b,4) if b else None


def mean(values):
    return round(float(np.mean(values)),4) if values else None


def matched(video, predictions):
    gt = video["reps"]
    expected = [{"time_sec":r["t_end"]} for r in gt]
    pairs = dict(match_events(expected, predictions, TOLERANCE_SEC))
    return [(r, predictions[pairs[i]] if i in pairs else None) for i,r in enumerate(gt)]


def metrics(group):
    counts, errors = Counter(), []
    matrix = defaultdict(Counter)
    for video, pred in group:
        errors.append(abs(len(video["reps"])-len(pred)))
        pairs = matched(video,pred)
        hits = sum(p is not None for _,p in pairs)
        counts.update(tp=hits,fp=len(pred)-hits,fn=len(pairs)-hits)
        for r,p in pairs:
            if p is None:
                continue
            actual = r["gt_status"]
            verdict = p["verdict"]
            counts["refused"] += verdict == "UNASSESSABLE"
            if actual:
                actual = actual.upper()
                matrix[actual][verdict] += 1
                if actual != "UNASSESSABLE" and verdict != "UNASSESSABLE":
                    counts["assessed"] += 1
                    counts["agree"] += actual == verdict
    return dict(videos=len(group), MAE=mean(errors), exact=mean([v==0 for v in errors]),
                OBO=mean([v<=1 for v in errors]), **event_scores(counts),
                refused=counts["refused"], coverage=ratio(counts["tp"]-counts["refused"],counts["tp"]),
                binary_n=counts["assessed"], agreement=ratio(counts["agree"],counts["assessed"]),
                false_alarm=matrix.get("VALID",{}).get("FAULT",0) if counts["assessed"] else None,
                missed_fault=matrix.get("FAULT",{}).get("VALID",0) if counts["assessed"] else None), dict(matrix)


def fault_metrics(group, exercise, fault):
    counts = Counter()
    for video, pred in group:
        if video["exercise"] != exercise or video.get("label_kind") != "faults":
            continue
        for r,p in matched(video,pred):
            if r["gt_status"] == "unassessable" or (fault=="knee_valgus" and video["view_angle"]!="45_oblique"):
                continue
            positive = fault in r["gt_faults"]
            counts["support"] += positive
            if not p or p["verdict"]=="UNASSESSABLE" or fault in p.get("unobserved",[]):
                counts["missing"] += positive
                continue
            counts["observed"] += 1
            found = fault in p["faults"]
            counts["tp" if found and positive else "fp" if found else "fn" if positive else "tn"] += 1
    scores = event_scores(counts)
    if counts["support"] == counts["missing"]:
        scores.update(f1=None,precision=None,recall=None)
    return dict(exercise=exercise, fault=fault, support=counts["support"], observed=counts["observed"],
                missing_positive=counts["missing"], **scores)


def rep_signal(video, runs):
    times = np.array(runs[2]["timestamps"])
    raw = np.array(runs[2]["angles"],dtype=float)
    for r in video["reps"]:
        if r.get("t_start") is None:
            continue
        mask = (times >= r["t_start"]) & (times <= r["t_end"])
        if mask.sum()<3:
            continue
        signals = [np.asarray(run["angles"],dtype=float)[mask] for run in runs[2:]]
        if not all(np.isfinite(signal).all() for signal in signals):
            continue
        base = np.argmin(raw[mask])
        for mode,signal in zip(("none","ema","one_euro"), signals):
            yield dict(video=video["video_id"],rep=r["rep_id"],mode=mode,
                       jitter=float(np.sqrt(np.mean(np.diff(signal,n=2)**2))),
                       lag_ms=float(1000*(times[mask][np.argmin(signal)]-times[mask][base])),
                       attenuation_deg=float(np.ptp(signals[0])-np.ptp(signal)))


def paired_views(group):
    pairs = defaultdict(dict)
    for v,p in group:
        if not v.get("pair_id") or v.get("sync_sec") is None:
            continue
        for r,pr in matched(v,p):
            key = v["subject_id"],v["exercise"],v["pair_id"],r["rep_id"]
            pairs[key][v["view_angle"]] = (r["t_end"]-v["sync_sec"],pr)
    rows = []
    for key,views in pairs.items():
        a,b = views.get("90_side"),views.get("45_oblique")
        if not a or not b or abs(a[0]-b[0])>.5:
            continue
        rows.append(dict(subject=key[0],exercise=key[1],pair=key[2],rep=key[3],
                         side=a[1]["verdict"] if a[1] else "MISSED",
                         oblique=b[1]["verdict"] if b[1] else "MISSED"))
    return rows


def paired_metrics(group, pairs):
    """Use the same complete trials in each view, including unmatched events."""
    by_pair = Counter((p["subject"],p["exercise"],p["pair"]) for p in pairs)
    complete = defaultdict(list)
    for v,p in group:
        key = (v["subject_id"],v["exercise"],v.get("pair_id"))
        if by_pair[key] and by_pair[key]==len(v["reps"]):
            complete[key].append((v,p))
    paired = [item for items in complete.values() if len(items)==2 for item in items]
    if not paired:
        return []
    rows=[]
    for view in ("90_side","45_oblique"):
        data = [(v,p) for v,p in paired if v["view_angle"]==view]
        ex = data[0][0]["exercise"]
        scores,_=metrics(data)
        per_fault=[fault_metrics(data,x,f)["f1"] for x,f in ALL_13_FAULTS if x==ex]
        rows.append(dict(exercise=ex,view=view,pairs=len(data),MAE=scores["MAE"],
                         macro_f1=mean([x for x in per_fault if x is not None]),
                         mean_far_visibility=mean([v["mean_far_vis"] for v,_ in data]),
                         rejection=ratio(scores["refused"], scores["tp"])))
    return rows


def exception_result(video, run):
    a,b = video["interval"]
    window = [s for t,s in zip(run["timestamps"],run.get("statuses",run["states"])) if a <= t < b]
    preds = [p for p in run["pred_reps"] if a <= p["time_sec"] < b]
    guesses = sum(p["verdict"]!="UNASSESSABLE" for p in preds)
    return dict(video=video["video_id"],scenario=video["view_angle"], frames=len(window),
                false_guess_interval=int(guesses>0) if window else None,
                fully_rejected=int(not guesses and all(s=="UNASSESSABLE" for s in window)) if window else None,
                refused_frames=ratio(window.count("UNASSESSABLE"),len(window)),
                false_guesses=sum(p["verdict"]!="UNASSESSABLE" for p in preds),
                false_reps=len(preds) if video["view_angle"]=="non_exercise" else None)


def timing_rows(paths):
    rows=[]
    for path in paths:
        session=json.loads(Path(path).read_text(encoding="utf8"))
        samples=session["samples"]
        if session.get("source")!="browser_capture" or not samples:
            raise ValueError("Expected browser capture export")
        resolutions={(s["width"],s["height"]) for s in samples}
        if len(resolutions)!=1 or len({s["id"] for s in samples})!=len(samples):
            raise ValueError("Expected one resolution and unique frame IDs")
        w,h=resolutions.pop()
        row=dict(session=Path(path).name,width=w,height=h,frames=session["drawn"],skipped=session["skipped"],
                 fps=session["fps"],latency_samples=len(samples),
                 relock_frames=sum(s["lock"]=="relock_required" for s in samples),
                 jump_frames=sum(s["lock"]=="rejected_jump" for s in samples))
        for k in ("ms","inference_ms","math_ms"):
            for q in (50,95):
                row[f"{k}_p{q}"]=round(float(np.percentile([s[k] for s in samples],q)),2)
        rows.append(row)
    return rows


def run_experiments(manifest_path, cache_dir, out_dir, timing=()):
    manifest = json.loads(Path(manifest_path).read_text(encoding="utf8"))
    if manifest.get("schema_version")=="4.0":
        ok, errors = validate_manifest(manifest)
        if not ok:
            raise ValueError(errors)
    groups = defaultdict(list)
    comparisons = defaultdict(list)
    events, excluded, signals, exceptions = [], [], [], []
    trace = None
    n = 0
    for v in manifest["videos"]:
        vid, ex = v["video_id"], v["exercise"]
        cache = Path(cache_dir)/(vid+".npz")
        if v["split"] in ("calibration", "train", "val"):
            excluded.append(dict(video=vid, reason=v["split"]))
            continue
        if v.get("label_kind") not in {"events","binary","faults","confirmed_empty"} or (
                v["split"] in ("test", "temporal_test") and not v.get("verified_by_human")):
            excluded.append(dict(video=vid,reason="unverified/unlabeled"))
            continue
        if not cache.is_file():
            excluded.append(dict(video=vid,reason="missing cache"))
            continue
        cached = load_cached_video(cache)
        if v.get("file"):
            file = Path(BENCHMARK_DIR)/v["file"]
            window = (v.get("start_sec",0), v.get("end_sec"), v.get("rotate_cw",False))
            if (not file.is_file() or not provenance(file,1,*window).items() <= cached["provenance"].items()
                    or cached["provenance"]["video_sha256"] != v.get("sha256")):
                excluded.append(dict(video=vid,reason="missing file / hash mismatch"))
                continue
        n += 1
        started = time.perf_counter()
        runs = [run_cached_sequence(cached,ex,fm,cm) for fm,cm,_ in ABLATION_CONFIGS]
        main = runs[-1]
        pred = main["pred_reps"]
        events.append(dict(video=vid, seconds=round(time.perf_counter()-started,3),provenance=cached["provenance"],
                           counts=dict(Counter(p["verdict"] for p in pred)),predictions=pred))
        if v["tier"]=="exception":
            if v.get("interval"):
                exceptions.append(exception_result(v,main))
            continue
        source = v["source"]
        groups[source,ex].append(({**v,"mean_far_vis":main["mean_far_vis"]},pred))
        for i,run in enumerate(runs):
            comparisons[source,ex,i].append((v,run["pred_reps"]))
        signals.extend(rep_signal(v,runs))
        if trace is None:
            trace = dict(video_id=vid,exercise=ex,timestamps=main["timestamps"],raw=runs[2]["angles"],
                         ema=runs[3]["angles"],one_euro=main["angles"],fsm_states=main["states"])
    matrices, table1, table2, table3, table4, table5 = {}, [], [], [], [], []
    views, pair_details = [], []
    for (src,ex),group in groups.items():
        row, matrix = metrics(group)
        matrices[src+"/"+ex] = matrix
        table1.append(dict(source=src, exercise=ex,**row))
        for view in sorted({v["view_angle"] for v,_ in group}):
            detail,_=metrics([(v,p) for v,p in group if v["view_angle"]==view])
            views.append(dict(source=src,exercise=ex,view=view,**detail))
        pairs=paired_views(group)
        pair_details.extend(pairs)
        table5.extend(paired_metrics(group,pairs))
        ids = {v["video_id"] for v,_ in group}
        raw_jitter = mean([r["jitter"] for r in signals if r["video"] in ids and r["mode"]=="none"])
        for mode in ("none","ema","one_euro"):
            data = [r for r in signals if r["video"] in ids and r["mode"]==mode]
            jitter = mean([r["jitter"] for r in data])
            delta = round(100*(jitter/raw_jitter-1),2) if raw_jitter and jitter is not None else None
            table3.append(dict(source=src,exercise=ex,mode=mode,n=len(data),delta_jitter_pct=delta,
                               **{k:mean([r[k] for r in data]) for k in ("jitter","lag_ms","attenuation_deg")}))
        for i,(_,_,name) in enumerate(ABLATION_CONFIGS):
            ab,_ = metrics(comparisons[src,ex,i])
            table4.append(dict(source=src,exercise=ex,config=name,MAE=ab["MAE"],exact=ab["exact"],
                               events_f1=ab["f1"],missed=ab["fn"],extra=ab["fp"],
                               extra_per_100=ratio(100*ab["fp"],ab["tp"]+ab["fn"])))
    macro = {}
    for src in sorted({s for s,_ in groups} | {"self_collected_dual_cam"}):
        for ex,fault in ALL_13_FAULTS:
            if src!="self_collected_dual_cam" and (src,ex) not in groups:
                continue
            table2.append(dict(source=src,**fault_metrics(groups.get((src,ex),[]),ex,fault)))
        macro[src] = mean([x["f1"] for x in table2 if x["source"]==src and x["f1"] is not None])
    if trace and signals:
        first = next((v for group in groups.values() for v,_ in group if v["video_id"]==trace["video_id"]),None)
        if first:
            rep = next((r for r in first["reps"] if r.get("t_start") is not None),None)
            if rep:
                ids = [i for i,t in enumerate(trace["timestamps"]) if rep["t_start"]<=t<=rep["t_end"]]
                for key in ("timestamps","raw","ema","one_euro","fsm_states"):
                    trace[key] = [trace[key][i] for i in ids]
    result = dict(status="PRELIMINARY",cached_test_videos=n,excluded=excluded,events=events,signals=signals,
                  by_view=views,paired_reps=pair_details,
                  exception_summary=dict(n=len(exceptions),
                    false_guess_rate=mean([r["false_guess_interval"] for r in exceptions if r["frames"] and r["scenario"]!="non_exercise"]),
                    true_rejection=mean([r["fully_rejected"] for r in exceptions if r["frames"] and r["scenario"]!="non_exercise"]),
                    non_exercise_false_reps=sum(r["false_reps"] or 0 for r in exceptions) if any(r["scenario"]=="non_exercise" for r in exceptions) else None),
                  manifest_sha256=compute_sha256(manifest_path),confusion_matrices=matrices,macro_f1=macro,
                  sample_trace=trace,table_4_1=table1,table_4_2=table2,table_4_3=table3,
                  table_4_4=table4,table_4_5=table5,table_4_6=exceptions,table_4_7=timing_rows(timing))
    _export_outputs(result,out_dir)
    return result


def _write_csv(path: str, rows: List[dict]):
    if not rows:
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def _export_outputs(results: dict, out_dir: str):
    os.makedirs(out_dir, exist_ok=True)
    csv_dir = os.path.join(out_dir, "chapter4_csv")
    json_path = os.path.join(out_dir, "CHAPTER4_RESULTS.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    for idx in range(1, 8):
        key = f"table_4_{idx}"
        if not results.get(key):
            _write_csv(os.path.join(csv_dir,f"{key}.csv"),[{"status":"N/A"}])
            continue
        _write_csv(os.path.join(csv_dir, f"{key}.csv"), results.get(key, []))

    _write_csv(os.path.join(csv_dir,"paired_reps.csv"),results["paired_reps"])
    _write_csv(os.path.join(csv_dir,"by_view.csv"),results["by_view"])
    _write_csv(os.path.join(csv_dir,"excluded.csv"),results["excluded"])
    _write_csv(os.path.join(csv_dir,"rep_signal.csv"),results["signals"])
    md_lines = ["# Chương 4 · Kết quả sơ bộ, chưa nghiệm thu", "",
                "4.1 · Sai số đếm và sự kiện. 4.2 · Mã lỗi. 4.3 · Bộ lọc. 4.4 · Đối chứng. 4.5 · Cặp góc. 4.6 · Ngoại lệ. 4.7 · Camera.", "",
                f"Đã xử lý {results['cached_test_videos']} video. Danh sách loại trừ ở chapter4_csv/excluded.csv.",
                "CFRep và QEVD dùng chẩn đoán. Tỷ lệ từ 0 đến 1. F1 sự kiện ghép một–một ±0,5 s.",
                "Đồng thuận nhị phân chỉ xét cặp chấm được. N/A là thiếu dữ liệu. Bảng 4.7 cần camera vật lý.", ""]
    for idx in range(1, 8):
        key = f"table_4_{idx}"
        rows = results.get(key, [])
        md_lines.append(f"## Bảng 4.{idx}\n")
        if not rows:
            md_lines.append("_N/A · Chưa có dữ liệu phù hợp._\n")
            continue
        headers = list(rows[0].keys())
        md_lines.append("| " + " | ".join(headers) + " |")
        md_lines.append("| " + " | ".join(["---"] * len(headers)) + " |")
        for r in rows:
            md_lines.append("| " + " | ".join(str(r[h]) if r.get(h) is not None else "N/A" for h in headers) + " |")
        md_lines.append("")

    with open(os.path.join(out_dir, "CHAPTER4_TABLES.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md_lines))


def main():
    parser = argparse.ArgumentParser(description="Run Chapter 4 automated experiments from cached landmarks")
    parser.add_argument("--manifest", default=DEFAULT_MANIFEST)
    parser.add_argument("--cache-dir", default=DEFAULT_CACHE_DIR)
    parser.add_argument("--out-dir", default=os.path.join(DOCS_DIR,time.strftime("run-%Y%m%d-%H%M%S")))
    parser.add_argument("--timing", nargs="*", default=[], help="Camera JSON exports (one file per resolution)")
    args = parser.parse_args()

    if Path(args.out_dir,"CHAPTER4_RESULTS.json").exists():
        parser.error("Choose a new output directory")
    res = run_experiments(args.manifest, args.cache_dir, args.out_dir, args.timing)
    print(f"Chapter 4 experiments completed on {res['cached_test_videos']} cached test videos -> {args.out_dir}")


if __name__ == "__main__":
    main()
