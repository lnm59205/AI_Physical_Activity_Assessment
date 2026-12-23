"""Paired MediaPipe benchmark. Run without arguments for the acceptance sample."""
import argparse
import csv
from datetime import datetime
from pathlib import Path
import platform
import re
from time import perf_counter

import cv2
import mediapipe as mp
import numpy as np

from run_chapter4_experiments import run_cached_sequence

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "docs/acceptance/pose_33_vs_75_summary"


def videos(inputs):
    data = ROOT / "research_data"
    roots = inputs or [data / name for name in
                       ("visual_review/source", "kaggle_pushup_sources", "qevd_sources")]
    found = {}
    for root in roots:
        if inputs and not root.exists():
            raise FileNotFoundError(root)
        for p in sorted(root.rglob("*")) if root.is_dir() else [root]:
            if p.is_file() and p.suffix.lower() in (".mp4", ".mov", ".avi", ".mkv", ".webm", ".m4v"):
                if inputs or re.search(r"push[ _-]*up", str(p.relative_to(data)), re.I):
                    found[p.resolve()] = None
    if not found:
        raise ValueError("No input videos")
    return list(found) if inputs else list(found)[:5]


def block(group, size, hand=False):
    if group is None:
        return np.zeros((size, 4))
    return np.array([(p.x, p.y, p.z, 1 if hand else p.visibility)
                     for p in group.landmark]).reshape(size, 4)


def landmarks(result, n):
    pose = block(result.pose_landmarks, 33)
    if n == 33:
        return pose
    if n != 75:
        raise ValueError(n)
    return np.vstack((pose, block(result.left_hand_landmarks, 21, True),
                      block(result.right_hand_landmarks, 21, True)))


def measure(points, width, height):
    visible = (points[:, :, 3] >= .5) & ((points[:, :, :2] >= 0) &
                                          (points[:, :, :2] <= 1)).all(axis=2)
    wrists = visible[:, 15:17]
    hands = np.zeros_like(wrists)
    for side in range(2):
        if points.shape[1] == 33:
            hands[:, side] = visible[:, 17+side:23:2].all(axis=1)
        else:
            start = 33 + 21 * side
            hands[:, side] = visible[:, start] & (visible[:, start:start+21].sum(axis=1) >= 18)
    both = (hands & wrists).all(axis=1)
    stable = np.zeros_like(both)
    stable[2:] = both[2:] & both[1:-1] & both[:-2]
    xy = points[:, 15:17, :2] * [width, height]
    delta = np.linalg.norm(np.diff(xy, axis=0), axis=2) / np.hypot(width, height)
    return wrists.all(axis=1), stable, delta[wrists[1:] & wrists[:-1]]


def benchmark(path, limit, stride, exercise):
    cap = cv2.VideoCapture(str(path))
    fps = cap.get(cv2.CAP_PROP_FPS)
    samples = {n: dict(norm_landmarks=[], world_landmarks=[], blazepose_ms=[])
               for n in (33, 75)}
    try:
        if not cap.isOpened() or not 0 < fps < 1000:
            raise ValueError(f"Cannot read video or FPS: {path}")
        with mp.solutions.pose.Pose(model_complexity=1) as pose, mp.solutions.holistic.Holistic(
                model_complexity=1) as holistic:
            models = [(33, pose), (75, holistic)]
            for i in range(limit):
                if i:
                    for _ in range(stride - 1):
                        cap.grab()
                ok, frame = cap.read()
                if not ok:
                    break
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                rgb.flags.writeable = False
                for n, model in models:
                    start = perf_counter()
                    result = model.process(rgb)
                    s = samples[n]
                    s["blazepose_ms"].append(1000 * (perf_counter() - start))
                    s["norm_landmarks"].append(landmarks(result, n))
                    s["world_landmarks"].append(block(result.pose_world_landmarks, 33))
                models.reverse()
    finally:
        cap.release()
    if not samples[33]["blazepose_ms"]:
        raise ValueError(f"No frames: {path}")
    h, w = rgb.shape[:2]
    clip = (path.relative_to(ROOT) if path.is_relative_to(ROOT) else path).as_posix()
    if exercise == "auto":
        exercise = "pike_pushup" if "pike" in clip.lower() else "pushup"
    for n, s in samples.items():
        points = np.stack(s["norm_landmarks"])
        wrist, stable, drift = measure(points, w, h)
        s.update(width=w, height=h, fps=fps/stride, timestamps=np.arange(len(points))*stride/fps,
                 norm_landmarks=points[:, :33])
        reps = run_cached_sequence(s, exercise)["pred_reps"]
        yield dict(clip=clip, exercise=exercise, points=n, source_fps=fps,
                   ms=s["blazepose_ms"], wrist=wrist, stable=stable, drift=drift,
                   counted=len(reps), scored=sum(r["verdict"] != "UNASSESSABLE" for r in reps))


def summarize(rows):
    def pool(key):
        return np.concatenate([r[key] for r in rows])
    ms = pool("ms")
    drift = pool("drift")
    r = rows[0]
    single = len(rows) == 1
    return dict(clip=r["clip"] if single else "TOTAL", exercise=r["exercise"] if single else "all",
                points=r["points"], source_fps=r["source_fps"] if single else "",
                frames=len(ms), fps=round(1000/ms.mean(), 2),
                median_ms=round(float(np.median(ms)), 2),
                p95_ms=round(float(np.percentile(ms, 95)), 2),
                wrists_pct=round(100*pool("wrist").mean(), 2),
                stable_hands_pct=round(100*pool("stable").mean(), 2),
                wrist_drift=round(float(drift.mean()), 7) if drift.size else None,
                pairs=len(drift), counted=sum(x["counted"] for x in rows),
                scored=sum(x["scored"] for x in rows))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", nargs="*", type=Path)
    parser.add_argument("--max-frames", type=int, default=80)
    parser.add_argument("--stride", type=int, default=2)
    parser.add_argument("--exercise", choices=["auto", "pushup", "pike_pushup"], default="auto")
    parser.add_argument("--output", type=Path, default=OUTPUT, help="Output file prefix")
    args = parser.parse_args()
    if min(args.max_frames, args.stride) < 1:
        parser.error("Frame limit and stride must be positive")
    start = perf_counter()
    stamp = datetime.now().astimezone().isoformat(timespec="seconds")
    rows = []
    for path in videos(args.inputs):
        print(path, flush=True)
        rows.extend(benchmark(path, args.max_frames, args.stride, args.exercise))
    totals = [summarize([r for r in rows if r["points"] == n]) for n in (33, 75)]
    details = [summarize([r]) for r in rows]
    for r in totals:
        r.update(clip="TOTAL", source_fps="")
    export(args, stamp, perf_counter()-start, totals, details)


def export(args, stamp, elapsed, totals, details):
    meta = dict(started=stamp, seconds=round(elapsed, 2), stride=args.stride,
                max_frames=args.max_frames, python=platform.python_version(),
                mediapipe=mp.__version__, opencv=cv2.__version__, numpy=np.__version__)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.with_suffix(".csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=[*totals[0], *meta])
        writer.writeheader()
        for r in totals + details:
            writer.writerow({**r, **meta})
    lines = ["# Push-up · BlazePose 33 và Holistic 75", "",
             f"{stamp} · {elapsed:.2f} s · {platform.system()} {platform.machine()} · {platform.processor()}",
             "", f"Python {meta['python']} · MediaPipe {mp.__version__} · OpenCV {cv2.__version__} · NumPy {np.__version__}",
             "", f"Từ frame 0, bước {args.stride}, tối đa {args.max_frames} mẫu/clip. Cùng RGB gốc, đổi thứ tự mỗi mẫu, model_complexity=1, khởi tạo lại mỗi clip.",
             "", "| Clip | Điểm | Frame | FPS | P50 ms | P95 ms | Cổ tay % | Tay ổn định % | Drift | Cặp | Đếm | Chấm |",
             "|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for i, r in enumerate(totals + details):
        label = "**Tổng**" if i < 2 else str(i//2)
        lines.append("| " + " | ".join([label] + [str(v) if v is not None else "—"
                     for k, v in r.items() if k not in ("clip", "exercise", "source_fps")]) + " |")
    lines.extend(["", "## Clip", ""])
    for i, r in enumerate(details[::2], 1):
        lines.append(f"{i}. {r['clip']} ({r['exercise']}, {r['source_fps']:.3f} FPS)")
    lines.extend(["", "## Cách đọc", "",
        "- FPS = số mẫu / tổng giây process, gồm mẫu đầu, loại khởi tạo, giải mã và chấm rep. P50/P95 tính trên từng mẫu gộp. Holistic vẫn chạy nhánh mặt, chỉ bỏ kết quả mặt.",
        "- Cổ tay là cả hai điểm pose 15–16 trong ảnh với visibility ≥ 0,5. Drift là trung bình dịch chuyển mỗi cổ tay pose giữa hai mẫu kề cùng clip khi thấy liên tục, chia đường chéo ảnh. Có cả chuyển động thật.",
        "- Tay ổn định yêu cầu thấy cả hai cổ tay và hai bàn tay trong 3 mẫu liên tiếp, tính ở mẫu cuối trên tổng frame. 33 dùng 3 điểm ngón mỗi bên với cùng ngưỡng. 75 yêu cầu mỗi bàn tay có gốc và ≥18/21 điểm trong ảnh. Hai tiêu chí khác nhau, không suy ra độ chính xác.",
        "- StreakFit One Euro + FSM và cổng che khuất dùng 33 điểm thân chung. Chấm gồm rep có verdict khác UNASSESSABLE. Không có nhãn đối chứng.", ""])
    args.output.with_suffix(".md").write_text("\n".join(lines), encoding="utf8")


if __name__ == "__main__":
    main()
