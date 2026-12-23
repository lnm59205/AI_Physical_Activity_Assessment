"""python evaluate_three_branches.py --manifest PATH --cache-dir DIR --out DIR

Input is the annotated dataset_ab_30day manifest and cache_landmarks NPZs.
A single FSM pass supplies both boundaries and rule predictions.
"""
import argparse
import csv
import json
from pathlib import Path

import numpy as np
from scipy.special import expit

from core_ai.form_features import angle
from run_chapter4_experiments import (
    ALL_13_FAULTS, DEFAULT_MANIFEST, DEFAULT_CACHE_DIR, load_cached_video,
    matched, run_cached_sequence, provenance, BENCHMARK_DIR,
)

try:
    from lightgbm import LGBMClassifier
except (ImportError, OSError):
    LGBMClassifier = None
try:
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler
except ImportError:
    StandardScaler = None
    HistGradientBoostingClassifier = None

TESTS = {"temporal_test": "A Temporal Test", "test": "B Unseen Subjects"}
FAULTS = [(e, f) for e, f in ALL_13_FAULTS if e in ("squat", "pushup")]
FEATURES = [f"{joint}_{stat}" for joint in ("knee", "hip", "elbow", "shoulder", "lean")
            for stat in ("min", "max", "range")] + [
    "down_sec", "bottom_sec", "up_sec", "wrist_drift", "elbow_at_bottom",
    "shoulder_at_bottom", "wrist_shoulder_offset"]


def rep_features(exercise, landmarks, times, width, height):
    """MediaPipe normalized x,y,z,visibility. Keep a fixed side for wrist tracking."""
    if len(times) < 6:
        return None
    joints = np.array([11, 13, 15, 23, 25, 27])
    sides = [landmarks[:, joints + i] for i in (0, 1)]
    def visible(side):
        return (side[:, :, 3] >= .45).all(axis=1) & np.isfinite(side[:, :, :2]).all(axis=(1, 2))

    side = max(sides, key=lambda s: visible(s).sum())
    mask = visible(side)
    if mask.sum() < max(6, .35 * len(times)):
        return None
    t = np.asarray(times)[mask]
    s, e, w, h, k, a = (side[mask, :, :2] * [width, height]).transpose(1, 0, 2)
    length = np.median(np.linalg.norm(s - h, axis=1))
    if length < 1e-6 or np.any(np.diff(t) <= 0):
        return None
    knee, hip = angle(h, k, a), angle(s, h, k)
    elbow, shoulder = angle(s, e, w), angle(h, s, e)
    lean = angle(s, h, h + [0, -1])
    signals = [knee, hip, elbow, shoulder, lean]
    if not np.isfinite(signals).all():
        return None
    primary = knee if exercise == "squat" else elbow
    bottom = int(primary.argmin())
    low = primary <= primary.min() + .1 * np.ptp(primary)
    left = right = bottom
    while left and low[left - 1]:
        left -= 1
    while right + 1 < len(t) and low[right + 1]:
        right += 1
    stats = [v for x in signals for v in (x.min(), x.max(), np.ptp(x))]
    return np.array(stats + [t[left]-t[0], t[right]-t[left], t[-1]-t[right],
                             np.linalg.norm(w-w[0], axis=1).max()/length,
                             elbow[bottom], shoulder[bottom], abs(w[bottom, 0]-s[bottom, 0])/length])


def collect(videos, cache_dir):
    rows, excluded = [], []
    seen = {}
    sessions = {}
    for v in videos:
        split, ex, vid = v["split"], v["exercise"], v["video_id"]
        if split not in ("train", "val", *TESTS) or ex not in ("squat", "pushup"):
            continue
        if v.get("dataset") and v["dataset"] != ("B" if split == "test" else "A"):
            raise ValueError(f"Dataset/split mismatch: {vid}")
        if split != "test" and v.get("session") is not None:
            order = ("train", "val", "temporal_test").index(split)
            sessions.setdefault(v["subject_id"], []).append((int(v["session"]), order))
        if v.get("label_kind") != "faults" or (split in TESTS and not v.get("verified_by_human")):
            excluded.append(vid)
            continue
        for key in (vid, v.get("sha256"), v.get("file")):
            if key and seen.setdefault(key, split) != split:
                raise ValueError(f"Cross-split video: {vid}")
        cache = load_cached_video(Path(cache_dir) / (vid + ".npz"))
        if v.get("file"):
            meta = provenance(Path(BENCHMARK_DIR)/v["file"], 1, v.get("start_sec", 0),
                              v.get("end_sec"), v.get("rotate_cw", False))
            if meta["video_sha256"] != v.get("sha256") or not meta.items() <= cache["provenance"].items():
                raise ValueError(f"Stale cache: {vid}")
        predictions = run_cached_sequence(cache, ex)["pred_reps"]
        previous = 0
        for p in predictions:
            end = p["time_sec"]
            start = max(previous, end - p["duration_sec"] - .25)
            times = cache["timestamps"]
            mask = (times >= start) & (times <= end + .00005)
            p["x"] = rep_features(ex, cache["norm_landmarks"][mask], times[mask],
                                  cache["width"], cache["height"])
            previous = end
        for gt, p in matched(v, predictions):
            if gt["gt_status"] not in ("valid", "fault"):
                continue
            rows.append(dict(split=split, subject=v["subject_id"], exercise=ex,
                             view=v["view_angle"], labels=gt["gt_faults"],
                             rule=p["faults"] if p else [],
                             unobserved=p.get("unobserved", []) if p else [],
                             x=p["x"] if p and p["verdict"] != "UNASSESSABLE" else None))
    for sequence in sessions.values():
        ordered = sorted(sequence)
        if any(i > j or (a == b and i != j) for (a,i), (b,j) in zip(ordered, ordered[1:])):
            raise ValueError("Temporal split overlap or reversed sessions")
    return rows, excluded


def stump_boost(x, y):
    """Offline fallback only. Newton boosting with quantile cuts and L2 leaf penalty."""
    cuts = []
    for j, col in enumerate(x.T):
        values = np.unique(np.quantile(col, np.linspace(0, 1, 17)))
        for cut in (values[1:] + values[:-1])/2:
            mask = col <= cut
            if min(mask.sum(), (~mask).sum()) >= 4:
                cuts.append((j, cut, mask))
    trees = []
    logits = np.zeros(len(y))
    for _ in range(40):
        if not cuts:
            break
        p = expit(logits)
        g, h = y-p, p*(1-p)
        def gain(item):
            return sum(g[m].sum()**2/(h[m].sum()+1) for m in (item[2], ~item[2]))
        j, cut, mask = max(cuts, key=gain)
        a, b = [.1*g[m].sum()/(h[m].sum()+1) for m in (mask, ~mask)]
        logits += np.where(mask, a, b)
        trees.append((j, cut, a, b))

    def predict(z):
        return expit(sum((np.where(z[:, j] <= c, a, b) for j, c, a, b in trees), np.zeros(len(z))))
    return predict


def fit(branch, x, y):
    if branch == "LR":
        if StandardScaler is None:
            from train_core_form import train
            m = train([dict(features=a, expected_form_correct=b) for a, b in zip(x, y)])
            return "SciPy LR", lambda z: expit(((z-m["feature_mean"])/m["feature_scale"]) @ m["weights"] + m["bias"])
        scaler = StandardScaler().fit(x)
        model = LogisticRegression(class_weight="balanced", max_iter=1000).fit(scaler.transform(x), y)
        return "StandardScaler + LR", lambda z: model.predict_proba(scaler.transform(z))[:, 1]
    if LGBMClassifier is not None:
        model = LGBMClassifier(n_estimators=60, max_depth=3, num_leaves=7, learning_rate=.06,
                               min_child_samples=5, reg_lambda=1, random_state=42, n_jobs=1, verbosity=-1)
    elif HistGradientBoostingClassifier is not None:
        model = HistGradientBoostingClassifier(max_iter=60, max_depth=3, max_leaf_nodes=7,
                    learning_rate=.06, min_samples_leaf=5, l2_regularization=1, random_state=42,
                    early_stopping=False)
    else:
        return "NumPy boosted stumps", stump_boost(x, y)
    model.fit(x, y)
    return type(model).__name__, lambda z: model.predict_proba(z)[:, 1]


def metrics(y, pred):
    tp, fp, tn, fn = [int(np.sum((y == a) & (pred == b))) for a, b in ((1,1),(0,1),(0,0),(1,0))]
    return dict(tp=tp, fp=fp, tn=tn, fn=fn,
                precision=tp/max(1,tp+fp) if len(y) else None,
                recall=tp/max(1,tp+fn) if len(y) else None,
                f1=2*tp/max(1,2*tp+fp+fn) if len(y) else None)


def threshold(y, scores):
    return float(max(np.unique(np.r_[scores, .5]),
                     key=lambda t: (metrics(y, scores >= t)["f1"], -abs(t-.5))))


def evaluate(rows, min_train=5, min_val=1):
    if min(min_train, min_val) < 1:
        raise ValueError("Minimum class counts must be positive")
    unseen = {r["subject"] for r in rows if r["split"] == "test"}
    if unseen & {r["subject"] for r in rows if r["split"] != "test"}:
        raise ValueError("Dataset B subject overlap")
    results = []
    for ex, fault in FAULTS:
        pool = [r for r in rows if r["exercise"] == ex and
                (fault != "knee_valgus" or r["view"] == "45_oblique")]
        groups = {}
        for split in ("train", "val", *TESTS):
            base = [r for r in pool if r["split"] == split]
            ok = [r for r in base if r["x"] is not None and fault not in r["unobserved"]]
            groups[split] = (ok, np.array([fault in r["labels"] for r in ok], dtype=int), len(base))
        counts = {}
        for split in ("train", "val"):
            y = groups[split][1]
            counts[split+"_pos"] = int(y.sum())
            counts[split+"_neg"] = len(y)-int(y.sum())
        enough = all(counts[s+"_"+c] >= n for s,n in (("train",min_train),("val",min_val))
                     for c in ("pos","neg"))
        def matrix(split):
            return np.stack([r["x"] for r in groups[split][0]])
        for branch in ("Rule", "LR", "Boost"):
            backend, cutoff, predict = "FSM", None, None
            status = "rule"
            if branch != "Rule":
                status = "insufficient_samples_rule"
                if enough:
                    backend, predict = fit(branch, matrix("train"), groups["train"][1])
                    cutoff = threshold(groups["val"][1], predict(matrix("val")))
                    status = "trained"
            for split, name in TESTS.items():
                ok, y, total = groups[split]
                pred = (predict(matrix(split)) >= cutoff if predict and ok else
                        np.array([fault in r["rule"] for r in ok]))
                results.append(dict(split=name, exercise=ex, fault=fault, branch=branch,
                                    backend=backend, status=status, threshold=cutoff, **counts,
                                    n=len(ok), eligible=total, subjects=len({r["subject"] for r in ok}),
                                    coverage=len(ok)/total if total else None, **metrics(y, pred)))
    for r in results:
        group = [a for a in results if a["split"] == r["split"] and a["branch"] == r["branch"]]
        trained = [a for a in group if a["status"] == "trained"]
        ml_scores = [a["f1"] for a in trained if a["f1"] is not None]
        scores = [a["f1"] for a in group if a["f1"] is not None]
        r["macro_f1"] = float(np.mean(scores)) if scores else None
        r["macro_f1_ml_only"] = float(np.mean(ml_scores)) if ml_scores else None
        r["ml_trained_faults"] = len(trained)
        r["rule_fallback_faults"] = sum(a["status"] == "insufficient_samples_rule" for a in group)
    return dict(lightgbm_available=LGBMClassifier is not None, sklearn_available=StandardScaler is not None,
                min_train=min_train, min_val=min_val, features=FEATURES, results=results)


def write_report(report, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    rows = report["results"]
    (out/"three_branches.json").write_text(json.dumps(report, indent=2, allow_nan=False), encoding="utf8")
    with (out/"three_branches.csv").open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        for row in rows:
            writer.writerow(row if row["macro_f1_ml_only"] is not None else dict(row, macro_f1_ml_only="N/A"))
    lines = ["# Chương 4 · Đối chứng ba nhánh", "",
             f"LightGBM khả dụng = {report['lightgbm_available']} · scikit-learn khả dụng = {report['sklearn_available']}",
             f"Tối thiểu mỗi lớp ở train là {report['min_train']}, ở validation là {report['min_val']}.",
             "Dấu * chỉ nhánh dùng lại FSM do thiếu mẫu. Coverage = số rep chấm được / số rep GT đủ điều kiện.",
             "Macro-F1 tính cả lỗi dùng lại FSM, bỏ lỗi không có rep chấm được. Mẫu số bằng 0 cho điểm 0 khi có rep.",
             f"Số video bị loại do nhãn hoặc xác minh = {len(report.get('excluded', []))}."]
    def fmt(x):
        return "—" if x is None else f"{x:.3f}"
    for name in TESTS.values():
        group = [r for r in rows if r["split"] == name]
        lines += ["", "## " + name, "", "Macro-F1 · " + " · ".join(
            b + " " + fmt(next(r["macro_f1"] for r in group if r["branch"] == b))
            for b in ("Rule", "LR", "Boost")), "",
            "| Branch | macro_f1_ml_only | ml_trained_faults | rule_fallback_faults |",
            "|---|---:|---:|---:|"]
        for branch in ("Rule", "LR", "Boost"):
            summary = next(r for r in group if r["branch"] == branch)
            score = summary["macro_f1_ml_only"]
            lines.append(f"| {branch} | {fmt(score) if score is not None else 'N/A'} | "
                         f"{summary['ml_trained_faults']} | {summary['rule_fallback_faults']} |")
        lines += ["",
            "| Bài / lỗi | Nhánh | Mô hình | n/GT | Người | Coverage | P | R | F1 | TP/FP/TN/FN |",
            "|---|---|---|---:|---:|---:|---:|---:|---:|---|"]
        for r in group:
            star = "*" if r["status"].startswith("insufficient") else ""
            lines.append("| " + " | ".join([r["exercise"]+" / "+r["fault"], r["branch"]+star,
                         r["backend"], f"{r['n']}/{r['eligible']}", str(r["subjects"]),
                         *(fmt(r[k]) for k in ("coverage","precision","recall","f1")),
                         "/".join(str(r[k]) for k in ("tp","fp","tn","fn"))]) + " |")
    (out/"three_branches.md").write_text("\n".join(lines)+"\n", encoding="utf8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=Path(DEFAULT_MANIFEST))
    parser.add_argument("--cache-dir", type=Path, default=Path(DEFAULT_CACHE_DIR))
    parser.add_argument("--out", type=Path, default=Path("docs/three_branches"))
    args = parser.parse_args()
    videos = json.loads(args.manifest.read_text(encoding="utf-8-sig"))["videos"]
    rows, excluded = collect(videos, args.cache_dir)
    if not rows:
        parser.error("No labeled reps. Supply an annotated A/B manifest with label_kind=faults.")
    report = evaluate(rows)
    report["excluded"] = excluded
    write_report(report, args.out)
    print(f"{len(rows)} labeled reps, {len(excluded)} excluded videos. Reports in {args.out}")


if __name__ == "__main__":
    main()
