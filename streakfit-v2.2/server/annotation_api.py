import json
import cv2
import re
from datetime import datetime, timezone
from pathlib import Path
import os
from typing import List, Optional

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from cache_landmarks import (
    BENCHMARK_DIR,
    DEFAULT_CACHE_DIR,
    cache_single_video,
)
from datasets_benchmark.build_ground_truth_manifest import (
    AB_PRESET, B_SUBJECTS, validate_manifest, ALLOWED_FAULTS, compute_sha256,
    VALID_GT_STATUS,
)
from run_chapter4_experiments import load_cached_video, run_cached_sequence

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRESET = os.getenv("STREAKFIT_MANIFEST_PRESET")
if PRESET and PRESET != AB_PRESET:
    raise ValueError(f"Unknown manifest preset: {PRESET}")
MANIFEST_PATH = os.path.join(BENCHMARK_DIR, f"{PRESET or 'evaluation_manifest'}.json")

router = APIRouter(prefix="/api/annotate", tags=["annotation"])


def _load_manifest(manifest_path: Optional[str] = None) -> dict:
    path = manifest_path or MANIFEST_PATH
    with open(path, "r", encoding="utf-8") as f:
        manifest = json.load(f)
    if PRESET and not manifest_path and manifest.get("preset") != PRESET:
        raise ValueError("Manifest preset mismatch")
    if manifest.get("preset") == AB_PRESET:
        ok, errors = validate_manifest(manifest)
        if not ok:
            raise ValueError(errors)
    return manifest


def _save_manifest(manifest: dict, manifest_path: Optional[str] = None) -> None:
    path = manifest_path or MANIFEST_PATH
    tmp_path = path + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
    history = Path(path).parent / "annotation_history"
    history.mkdir(exist_ok=True)
    snapshot = history / (compute_sha256(path) + ".json")
    if not snapshot.exists():
        snapshot.write_bytes(Path(path).read_bytes())
    os.replace(tmp_path, path)


def _resolve_video_url(rel_file: str) -> Optional[str]:
    norm = rel_file.replace("\\", "/")
    abs_path = os.path.normpath(os.path.join(BENCHMARK_DIR, norm))
    if not os.path.isfile(abs_path):
        return None
    if norm.startswith("../research_data/"):
        sub = norm[len("../research_data/"):]
        return f"/research_data/{sub}"
    return f"/benchmarks/{norm}"


class RepInput(BaseModel):
    rep_id: int
    t_start: float
    t_peak: float
    t_end: float
    gt_status: str
    gt_faults: List[str] = []


class SaveAnnotationRequest(BaseModel):
    reps: List[RepInput]
    reviewer: str = ""
    confirmed_empty: bool = False
    sync_sec: Optional[float] = None
    subject_id: Optional[str] = None
    interval: Optional[List[float]] = None
    assisted: bool = False


@router.get("/videos")
async def list_annotation_videos():
    manifest = _load_manifest()
    items = []
    for v in manifest.get("videos", []):
        rel_file = v.get("file", "")
        video_url = _resolve_video_url(rel_file)
        items.append({
            "video_id": v["video_id"],
            "subject_id": v.get("subject_id"),
            "exercise": v.get("exercise"),
            "tier": v.get("tier"),
            "view_angle": v.get("view_angle"),
            "split": v.get("split"),
            "dataset": v.get("dataset"),
            "session": v.get("session"),
            "pair_id": v.get("pair_id"),
            "has_file": video_url is not None,
            "video_url": video_url,
            "verified_by_human": bool(v.get("verified_by_human", False)),
            "total_reps": v.get("total_reps"),
            "allowed_faults": sorted(ALLOWED_FAULTS.get(v.get("exercise", ""), set())),
        })
    return {"success": True, "count": len(items), "videos": items}


@router.get("/video/{video_id}")
async def get_annotation_video(video_id: str):
    manifest = _load_manifest()
    for v in manifest.get("videos", []):
        if v["video_id"] == video_id:
            return {
                "success": True,
                "video": v,
                "video_url": _resolve_video_url(v.get("file", "")),
                "allowed_faults": sorted(ALLOWED_FAULTS.get(v.get("exercise", ""), set())),
            }
    return JSONResponse(status_code=404, content={"success": False, "error": f"Video {video_id} not found."})


@router.post("/prelabel/{video_id}")
async def prelabel_video(video_id: str):
    """Gợi ý trước danh sách rep từ cache/video để người gán nhãn duyệt và chỉnh sửa."""
    manifest = _load_manifest()
    target = next((v for v in manifest.get("videos", []) if v["video_id"] == video_id), None)
    if target is None:
        return JSONResponse(status_code=404, content={"success": False, "error": f"Video {video_id} not found."})

    if manifest.get("preset") == AB_PRESET and target["split"] in ("temporal_test", "test"):
        return JSONResponse(status_code=403, content={"error": "Locked test set"})
    abs_video = os.path.normpath(os.path.join(BENCHMARK_DIR, target.get("file", "")))
    if not os.path.isfile(abs_video):
        return JSONResponse(status_code=404, content={"success": False, "error": "Video file not found on disk."})

    if not target.get("verified_by_human"):
        return JSONResponse(status_code=400, content={"error":"Gán nhãn độc lập trước khi xem dự đoán."})
    os.makedirs(DEFAULT_CACHE_DIR, exist_ok=True)
    npz_path = os.path.join(DEFAULT_CACHE_DIR, f"{video_id}.npz")
    if compute_sha256(abs_video) != target.get("sha256"):
        return JSONResponse(status_code=409, content={"error":"Video đã thay đổi."})
    if not os.path.isfile(npz_path):
        cache_single_video(abs_video, npz_path, 1, target.get("start_sec",0), target.get("end_sec"), target.get("rotate_cw",False))

    cached = load_cached_video(npz_path)
    if cached["provenance"].get("video_sha256") != target["sha256"]:
        return JSONResponse(status_code=409,content={"error":"Cache không khớp video."})
    res = run_cached_sequence(cached, target["exercise"], filter_mode="one_euro", counter_mode="fsm", enable_occlusion_gate=True)

    proposed_reps = []
    for idx, p in enumerate(res["pred_reps"], start=1):
        t_end = float(p["time_sec"])
        t_start = t_peak = None
        verdict = p.get("verdict", "VALID")
        status = "valid" if verdict == "VALID" else ("unassessable" if verdict == "UNASSESSABLE" else "fault")
        faults = p.get("faults", []) if status == "fault" else []
        proposed_reps.append({
            "rep_id": idx,
            "t_start": t_start,
            "t_peak": t_peak,
            "t_end": round(t_end, 2),
            "gt_status": status,
            "gt_faults": faults,
        })

    return {
        "success": True,
        "video_id": video_id,
        "prelabeled_draft": True,
        "proposed_reps": proposed_reps,
    }


@router.post("/save/{video_id}")
async def save_annotation(video_id: str, req: SaveAnnotationRequest):
    manifest = _load_manifest()
    target = next((v for v in manifest.get("videos", []) if v["video_id"] == video_id), None)
    if target is None:
        return JSONResponse(status_code=404, content={"success": False, "error": f"Video {video_id} not found."})

    def invalid(msg):
        return JSONResponse(status_code=400, content={"success":False,"error":msg})

    path = Path(BENCHMARK_DIR) / target["file"]
    if not path.is_file():
        return invalid("Chưa có video gốc.")
    if req.assisted or not re.fullmatch(r"[A-Za-z0-9_-]{2,40}", req.reviewer):
        return invalid("Cần mã người đánh giá độc lập. Không xác minh bản gợi ý.")
    if bool(req.reps) == req.confirmed_empty:
        return invalid("Xác nhận riêng nếu video không có rep.")
    digest = compute_sha256(path)
    if target.get("sha256") and target["sha256"] != digest:
        return invalid("Tệp gốc đã thay đổi.")
    cap = cv2.VideoCapture(str(path))
    fps, count = cap.get(cv2.CAP_PROP_FPS), cap.get(cv2.CAP_PROP_FRAME_COUNT)
    ok, _ = cap.read()
    cap.release()
    if not ok or not fps > 0 or not count > 0:
        return invalid("Không giải mã được video.")
    duration = count / fps
    start = target.get("start_sec", 0)
    end = min(target.get("end_sec") or duration, duration)
    if target.get("pair_id") and (req.sync_sec is None or not 0 <= req.sync_sec < duration):
        return invalid("Thiếu mốc đồng bộ hợp lệ.")
    if target.get("tier") == "exception":
        if not req.interval or len(req.interval)!=2 or not 0 <= req.interval[0] < req.interval[1] <= duration:
            return invalid("Cần khoảng ngoại lệ hợp lệ.")
        if manifest.get("preset") == AB_PRESET:
            if req.subject_id not in B_SUBJECTS:
                return invalid("Dataset B requires S02-S07.")
        elif not re.fullmatch(r"S[0-9]{2,4}", req.subject_id or "") or req.subject_id in ("S01","S02"):
            return invalid("Cần mã người tập ngoài nhóm hiệu chuẩn.")
        target.update(subject_id=req.subject_id, interval=req.interval)
    ex = target.get("exercise", "")
    allowed = ALLOWED_FAULTS.get(ex, set())
    cleaned_reps = []
    for idx, r in enumerate(req.reps, start=1):
        if r.rep_id != idx or (r.gt_status == "fault") != bool(r.gt_faults):
            return invalid("Kiểm tra thứ tự rep và mã lỗi.")
        if not (start <= r.t_start < r.t_peak < r.t_end <= end):
            return JSONResponse(status_code=400, content={"success": False, "error": f"Invalid timestamps on rep {idx}"})
        if r.gt_status not in VALID_GT_STATUS:
            return JSONResponse(status_code=400, content={"success": False, "error": f"Invalid gt_status on rep {idx}"})
        bad_faults = [f for f in r.gt_faults if f not in allowed]
        if bad_faults:
            return JSONResponse(status_code=400, content={"success": False, "error": f"Invalid faults {bad_faults} for {ex}"})
        if not start <= round(r.t_start,3) < round(r.t_peak,3) < round(r.t_end,3) <= end:
            return invalid("Các mốc phải phân biệt tới mili giây.")
        start = round(r.t_end,3)
        cleaned_reps.append({
            "rep_id": idx,
            "t_start": round(float(r.t_start), 3),
            "t_peak": round(float(r.t_peak), 3),
            "t_end": round(float(r.t_end), 3),
            "gt_status": r.gt_status,
            "gt_faults": list(r.gt_faults) if r.gt_status == "fault" else [],
        })

    if target.get("label_kind") in {"binary","events"}:
        target["source_reps"] = target["reps"]
    target["reps"] = cleaned_reps
    target["total_reps"] = len(cleaned_reps)
    target.update(status="verified", label_kind="faults" if req.reps else "confirmed_empty",
                  reviewer=req.reviewer, verified_by_human=True, sha256=digest,
                  verified_at=datetime.now(timezone.utc).isoformat(), sync_sec=req.sync_sec)
    _save_manifest(manifest)
    return {"success": True, "video_id": video_id, "total_reps": len(cleaned_reps), "verified_by_human": True}
