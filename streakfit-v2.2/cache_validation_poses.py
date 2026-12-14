"""Decode each validation video once and cache timestamped 2D and inferred 3D landmarks."""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import hashlib
import json
from pathlib import Path

import cv2
import numpy as np

from core_ai.pose_detector import PoseDetector


def cache_signature(clip, video, fps_limit, max_edge):
    content = {
        "clip": {key: clip.get(key) for key in ("id", "start_sec", "end_sec", "rotate_cw")},
        "video_size": video.stat().st_size,
        "video_mtime_ns": video.stat().st_mtime_ns,
        "fps_limit": fps_limit, "max_edge": max_edge, "model_complexity": 1,
    }
    return hashlib.sha256(json.dumps(content, sort_keys=True).encode()).hexdigest()


def extract(job):
    clip, manifest_dir, cache, fps_limit, max_edge = job
    cv2.setNumThreads(1)
    video = manifest_dir / clip["file"]
    target = cache / f"{clip['id']}.npz"
    signature = cache_signature(clip, video, fps_limit, max_edge)
    if target.is_file():
        with np.load(target, allow_pickle=False) as stored:
            if stored["signature"].item() == signature:
                return clip["id"], len(stored["times"]), True
    cap = cv2.VideoCapture(str(video))
    detector = None
    try:
        fps = cap.get(cv2.CAP_PROP_FPS)
        if not cap.isOpened() or not 0 < fps <= 120:
            raise ValueError(f"Cannot decode {video}")
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        first = round(clip.get("start_sec", 0) * fps)
        last = min(total, round(clip["end_sec"] * fps)) if "end_sec" in clip else total
        if not 0 <= first < last:
            raise ValueError(f"Invalid clip bounds for {video}")
        cap.set(cv2.CAP_PROP_POS_FRAMES, first)
        detector = PoseDetector(complexity=1)
        rows, times, dimensions = [], [], []
        missing_tail_frames = 0
        every = max(1, int(np.ceil(fps / fps_limit))) if fps > fps_limit * 1.1 else 1
        for index in range(first, last):
            if not cap.grab():
                missing_tail_frames = last - index
                # Container metadata can overstate the decodable tail. Explicit research
                # slices must still reach their annotated endpoint.
                allowed = 1 if "end_sec" in clip else min(round(fps), max(1, round(total * 0.03)))
                if missing_tail_frames > allowed:
                    raise ValueError(f"Video ended early at frame {index} in {video.name}")
                break
            if (index - first) % every:
                continue
            ok, frame = cap.retrieve()
            if not ok:
                raise ValueError(f"Cannot retrieve frame {index} from {video.name}")
            if clip.get("rotate_cw"):
                frame = cv2.rotate(frame, cv2.ROTATE_90_CLOCKWISE)
            height, width = frame.shape[:2]
            if max(height, width) > max_edge:
                scale = max_edge / max(height, width)
                width, height = max(2, round(width * scale)), max(2, round(height * scale))
                frame = cv2.resize(frame, (width, height), interpolation=cv2.INTER_AREA)
            timestamp = index / fps
            detector.process_frame(frame)
            keypoints = detector.get_landmarks(frame.shape, timestamp=1.0 + (index - first) / fps)
            world = getattr(detector.results, "pose_world_landmarks", None)
            value = np.full((33, 7), np.nan, dtype=np.float32)
            for key, landmark in (keypoints or {}).items():
                value[key, :3] = (landmark["norm_x"], landmark["norm_y"], landmark["vis"])
                if world is not None and key < len(world.landmark):
                    mark = world.landmark[key]
                    value[key, 3:] = (mark.x, mark.y, mark.z, mark.visibility)
            rows.append(value)
            times.append(timestamp)
            dimensions.append((height, width))
        if not times:
            raise ValueError(f"No decoded frames in {video.name}")
        partial = target.with_suffix(".partial.npz")
        np.savez_compressed(partial, times=times, shapes=dimensions, landmarks=rows, signature=signature,
                            missing_tail_frames=missing_tail_frames)
        partial.replace(target)
        return clip["id"], len(times), False
    finally:
        cap.release()
        if detector is not None:
            detector.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=Path("datasets_benchmark/validation_manifest.json"))
    parser.add_argument("--cache", type=Path, default=Path("research_data/pose_cache"))
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--fps-limit", type=float, default=32)
    parser.add_argument("--max-edge", type=int, default=1280)
    parser.add_argument("--clip", action="append", help="Extract only the named clip IDs")
    args = parser.parse_args()
    if args.fps_limit <= 0 or args.max_edge < 2 or args.workers < 1:
        parser.error("fps, image size and worker count must be positive")
    clips = json.loads(args.manifest.read_text(encoding="utf-8"))["clips"]
    clips = [clip for clip in clips if not args.clip or clip["id"] in args.clip]
    if not clips or (args.clip and len(clips) != len(set(args.clip))):
        parser.error("No clips selected or unknown clip ID")
    args.cache.mkdir(parents=True, exist_ok=True)
    jobs = [(clip, args.manifest.parent, args.cache, args.fps_limit, args.max_edge) for clip in clips]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(extract, job): job[0]["id"] for job in jobs}
        failures = []
        for future in as_completed(futures):
            try:
                name, n, cached = future.result()
                print(f"{name}: {n} frames {'(cached)' if cached else ''}", flush=True)
            except Exception as exc:
                failures.append((futures[future], str(exc)))
                print(f"{futures[future]}: {exc}", flush=True)
    if failures:
        raise SystemExit(f"{len(failures)} clips could not be processed.")


if __name__ == "__main__":
    main()
