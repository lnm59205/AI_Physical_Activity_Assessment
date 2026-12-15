"""
Bước tiền xử lý thực nghiệm Giai đoạn 4:
Chạy MediaPipe BlazePose 01 lần duy nhất trên các video trong ground_truth_manifest.json,
lưu chuỗi 33 landmarks thô theo từng frame kèm thời gian suy luận (blazepose_ms) ra .npz
để các kịch bản Mục 4.2, 4.3, 4.4 tái lập công bằng và chạy trong vài giây.
"""
import argparse
import json
import os
import time
from typing import Dict, List, Optional

import cv2
import numpy as np

from types import SimpleNamespace
from pathlib import Path
import mediapipe as mp
from core_ai.frames import video_size
from datasets_benchmark.build_ground_truth_manifest import compute_sha256
from core_ai.pose_detector import PoseDetector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
BENCHMARK_DIR = os.path.join(BASE_DIR, "datasets_benchmark")
DEFAULT_MANIFEST = os.path.join(BENCHMARK_DIR, "evaluation_manifest.json")
DEFAULT_CACHE_DIR = os.path.join(BENCHMARK_DIR, "cache_v4")


def provenance(video_path, complexity=1, start=0, end=None, rotate=False):
    model = ("lite", "full", "heavy")[complexity]
    folder = Path(mp.__file__).parent / "modules" / "pose_landmark"
    return dict(video_sha256=compute_sha256(video_path),
                model_sha256=compute_sha256(folder / f"pose_landmark_{model}.tflite"),
                config_sha256=compute_sha256(Path(BASE_DIR)/"core_ai"/"biomechanics_config.json"),
                mediapipe=mp.__version__, smooth=True, target_lock=True, complexity=complexity,
                start=start, end=end, rotate=rotate)


def cache_single_video(video_path, out_npz_path, complexity=1, start=0, end=None, rotate=False):
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise RuntimeError(f"Cannot open video: {video_path}")

    fps = float(cap.get(cv2.CAP_PROP_FPS) or 30.0)
    if fps <= 1e-3:
        fps = 30.0
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 1280)
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 720)

    width, height = video_size(height, width) if rotate else video_size(width, height)
    detector = PoseDetector(complexity=complexity, smooth=True, filter_mode="none")
    info = provenance(video_path, complexity, start, end, rotate)
    info.update(width=width, height=height, fps=fps)
    norm_frames: List[np.ndarray] = []
    world_frames: List[np.ndarray] = []
    timestamps: List[float] = []
    latencies_ms: List[float] = []

    frame_idx = int(np.ceil(start*fps))
    if frame_idx:
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            ts = frame_idx / fps
            if end is not None and ts > end:
                break
            if rotate:
                frame = cv2.rotate(frame, cv2.ROTATE_90_CLOCKWISE)
            if frame.shape[:2] != (height, width):
                frame = cv2.resize(frame, (width, height), interpolation=cv2.INTER_AREA)
            t0 = time.perf_counter()
            results = detector.process_frame(frame)
            dt_ms = (time.perf_counter() - t0) * 1000.0

            n_arr = np.zeros((33, 4), dtype=np.float32)
            w_arr = np.zeros((33, 4), dtype=np.float32)
            if results and results.pose_landmarks:
                for i, lm in enumerate(results.pose_landmarks.landmark):
                    n_arr[i] = (lm.x, lm.y, lm.z, lm.visibility)
            if results and getattr(results, "pose_world_landmarks", None):
                for i, wlm in enumerate(results.pose_world_landmarks.landmark):
                    w_arr[i] = (wlm.x, wlm.y, wlm.z, getattr(wlm, "visibility", n_arr[i, 3]))

            norm_frames.append(n_arr)
            world_frames.append(w_arr)
            timestamps.append(ts)
            latencies_ms.append(dt_ms)
            frame_idx += 1
    finally:
        cap.release()
        detector.close()

    os.makedirs(os.path.dirname(out_npz_path), exist_ok=True)
    np.savez_compressed(
        out_npz_path,
        provenance=json.dumps(info),
        norm_landmarks=np.stack(norm_frames) if norm_frames else np.zeros((0, 33, 4), dtype=np.float32),
        world_landmarks=np.stack(world_frames) if world_frames else np.zeros((0, 33, 4), dtype=np.float32),
        timestamps=np.asarray(timestamps, dtype=np.float64),
        blazepose_ms=np.asarray(latencies_ms, dtype=np.float32),
        meta=np.asarray([fps, float(width), float(height)], dtype=np.float64),
    )
    return {
        "frames": len(timestamps), "provenance": info,
        "fps": fps,
        "width": width,
        "height": height,
        "mean_blazepose_ms": round(float(np.mean(latencies_ms)) if latencies_ms else 0.0, 3),
    }


def build_filter_bank(filter_mode):
    return PoseDetector(filter_mode=filter_mode, init_pose=False)


def reconstruct_frame_landmarks(norm_frame, world_frame, img_shape, timestamp, filter_mode, filter_bank):
    """Use the production tracking, filtering, visibility and projection code."""
    def points(array):
        if array is None or not np.any(array[:, 3]):
            return None
        return SimpleNamespace(landmark=[SimpleNamespace(x=x, y=y, z=z, visibility=v)
                                         for x,y,z,v in array.tolist()])

    filter_bank.results = SimpleNamespace(pose_landmarks=points(norm_frame),
                                          pose_world_landmarks=points(world_frame))
    return filter_bank.get_landmarks(img_shape, timestamp=timestamp)


def main():
    parser = argparse.ArgumentParser(description="Cache raw BlazePose landmarks for STREAK.FIT Test Set")
    parser.add_argument("--manifest", default=DEFAULT_MANIFEST)
    parser.add_argument("--cache-dir", default=DEFAULT_CACHE_DIR)
    parser.add_argument("--split", default="all", choices=["test", "diagnostic", "calibration", "all"])
    parser.add_argument("--limit", type=int, default=0, help="Max videos to cache (0 = all available)")
    parser.add_argument("--complexity", type=int, default=1, choices=[0, 1, 2])
    parser.add_argument("--skip-existing", action="store_true", help="Reuse existing .npz files in cache-dir")
    args = parser.parse_args()

    with open(args.manifest, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    os.makedirs(args.cache_dir, exist_ok=True)
    cached_entries = []
    skipped_missing = 0

    for video in manifest.get("videos", []):
        if args.split != "all" and video.get("split") != args.split:
            continue
        vid = video["video_id"]
        abs_video = os.path.normpath(os.path.join(BENCHMARK_DIR, video["file"]))
        if not os.path.isfile(abs_video):
            skipped_missing += 1
            continue

        if video.get("label_kind") == "unlabeled":
            continue
        window = (video.get("start_sec",0), video.get("end_sec"), video.get("rotate_cw",False))
        out_npz = os.path.join(args.cache_dir, f"{vid}.npz")
        if args.skip_existing and os.path.isfile(out_npz):
            with np.load(out_npz, allow_pickle=False) as d:
                saved = json.loads(str(d["provenance"]))
                if not provenance(abs_video, args.complexity, *window).items() <= saved.items():
                    raise ValueError(f"Stale cache: {vid}")
                meta = d["meta"]
                bp = d["blazepose_ms"]
                info = {
                    "frames": int(len(d["timestamps"])),
                    "fps": float(meta[0]),
                    "width": int(meta[1]),
                    "height": int(meta[2]),
                    "mean_blazepose_ms": round(float(np.mean(bp)) if len(bp) else 0.0, 3),
                }
        else:
            info = cache_single_video(abs_video, out_npz, args.complexity, *window)
        cached_entries.append({"video_id": vid, "cache_file": f"{vid}.npz", **info})
        print(f"[CACHED] {vid}: {info['frames']} frames ({info['mean_blazepose_ms']} ms/frame)")

        if args.limit > 0 and len(cached_entries) >= args.limit:
            break

    index_path = os.path.join(args.cache_dir, "cache_index.json")
    with open(index_path, "w", encoding="utf-8") as f:
        json.dump(
            {"cached_count": len(cached_entries), "skipped_missing": skipped_missing, "entries": cached_entries},
            f,
            indent=2,
            ensure_ascii=False,
        )
    print(f"Done: cached {len(cached_entries)} videos (skipped {skipped_missing} pending files). Index -> {index_path}")


if __name__ == "__main__":
    main()
