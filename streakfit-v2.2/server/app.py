import os
import re
import sys
import uuid
import time
import json
import base64
import asyncio
import numpy as np
import cv2
from fastapi import FastAPI, UploadFile, File, Form, WebSocket, WebSocketDisconnect, Request, Depends, HTTPException, Query
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Union, Any, Optional

# Project directory
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.append(PROJECT_ROOT)

from core_ai.engine import BiomechanicsEngine
from server.video_processor import process_video_file
from server.database import get_user_by_email, get_user_by_id, get_user_workouts
from server.annotation_api import router as annotation_router
from server.gamification import (
    CURRICULA, PLAN_DAYS, select_training_plan, select_plan_day, end_workout_session,
)

app = FastAPI(
    title="AI Physical Activity Assessment System",
    description="Computer Vision System for Exercise Analysis & Pose Assessment",
    version="2.0.0"
)

_allowed_origins = [
    o.strip()
    for o in os.environ.get("ALLOWED_ORIGINS", "http://127.0.0.1:8000,http://localhost:8000").split(",")
    if o.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = os.path.join(PROJECT_ROOT, "server", "uploads")
PROCESSED_DIR = os.path.join(PROJECT_ROOT, "server", "processed")
PUBLIC_DIR = os.path.join(PROJECT_ROOT, "public")
BENCHMARK_DIR = os.path.join(PROJECT_ROOT, "datasets_benchmark")

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(PROCESSED_DIR, exist_ok=True)
os.makedirs(PUBLIC_DIR, exist_ok=True)
os.makedirs(BENCHMARK_DIR, exist_ok=True)


def cleanup_processed_videos(max_age_sec: float = 3600.0, max_files: int = 50) -> int:
    """Remove expired or excess analyzed video files from PROCESSED_DIR."""
    if not os.path.isdir(PROCESSED_DIR):
        return 0
    now = time.time()
    removed = 0
    entries = []
    for name in os.listdir(PROCESSED_DIR):
        path = os.path.join(PROCESSED_DIR, name)
        if name.startswith(".") or not os.path.isfile(path):
            continue
        try:
            mtime = os.path.getmtime(path)
        except OSError:
            continue
        if max_age_sec >= 0 and (now - mtime) > max_age_sec:
            try:
                os.remove(path)
                removed += 1
            except OSError:
                pass
        else:
            entries.append((mtime, path))

    if max_files >= 0 and len(entries) > max_files:
        entries.sort(key=lambda item: item[0])
        for _, path in entries[: len(entries) - max_files]:
            try:
                os.remove(path)
                removed += 1
            except OSError:
                pass
    return removed


@app.on_event("startup")
async def _startup_cleanup():
    cleanup_processed_videos()

@app.middleware("http")
async def add_no_cache_headers(request: Request, call_next):
    if request.url.path.startswith(("/api/annotate", "/annotate", "/research_data", "/benchmarks/")):
        if not request.client or request.client.host not in {"127.0.0.1", "::1", "testclient"}:
            return JSONResponse(status_code=403, content={"error": "Local review only"})
    response = await call_next(request)
    if request.url.path.startswith("/static") or request.url.path == "/":
        response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
    return response

# Static mounts
app.mount("/static", StaticFiles(directory=PUBLIC_DIR), name="static")
app.mount("/processed", StaticFiles(directory=PROCESSED_DIR), name="processed")
app.mount("/benchmarks", StaticFiles(directory=BENCHMARK_DIR), name="benchmarks")
RESEARCH_DATA_DIR = os.path.join(PROJECT_ROOT, "research_data")
if os.path.isdir(RESEARCH_DATA_DIR):
    app.mount("/research_data", StaticFiles(directory=RESEARCH_DATA_DIR), name="research_data")
app.include_router(annotation_router)

@app.get("/annotate", include_in_schema=False)
async def serve_annotate():
    return FileResponse(os.path.join(PUBLIC_DIR, "annotate.html"))

@app.get("/")
@app.get("/demo", include_in_schema=False)
async def serve_index():
    index_path = os.path.join(PUBLIC_DIR, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path, headers={
            "Cache-Control": "no-cache, no-store, must-revalidate",
            "Pragma": "no-cache",
            "Expires": "0"
        })
    return {"message": "AI Physical Activity Assessment API running."}

# ================= STREAMLINED CUTOVER: DISABLED LEGACY ENDPOINTS =================
_DISABLED_ROUTES = (
    ("/api/user-state", ["GET"]),
    ("/api/rank-tiers", ["GET"]),
    ("/api/leaderboard", ["GET"]),
    ("/api/toggle-alert", ["POST"]),
    ("/api/user/events/join", ["POST"]),
    ("/api/auth/login", ["POST"]),
    ("/api/auth/register", ["POST"]),
    ("/api/auth/verify-email", ["POST"]),
    ("/api/auth/forgot-password-request", ["POST"]),
    ("/api/auth/forgot-password-verify", ["POST"]),
    ("/api/auth/resend-otp", ["POST"]),
    ("/api/settings/smtp-config", ["GET", "POST"]),
    ("/api/settings/test-smtp", ["POST"]),
    ("/api/events", ["GET"]),
    ("/api/admin/system-stats", ["GET"]),
    ("/api/admin/events", ["GET", "POST"]),
    ("/api/admin/events/{event_id}/toggle", ["POST"]),
    ("/api/admin/events/{event_id}", ["DELETE"]),
    ("/api/user/monthly-activity", ["GET"]),
    ("/api/ai/generate-assessment", ["POST"]),
    ("/api/settings/update-profile", ["POST"]),
    ("/api/settings/change-password", ["POST"]),
)


async def _disabled_endpoint_handler():
    return JSONResponse(
        status_code=410,
        content={"success": False, "error": "This feature has been disabled in the streamlined STREAK.FIT build."},
    )


for _path, _methods in _DISABLED_ROUTES:
    app.add_api_route(_path, _disabled_endpoint_handler, methods=_methods, include_in_schema=False)


def require_local(request: Request):
    if not request.client or request.client.host not in {"127.0.0.1", "::1", "testclient"}:
        raise HTTPException(403, "Local access only")


def local_user_id(user_id=None, email=None):
    user = get_user_by_id(user_id) if user_id is not None else get_user_by_email(email or "demo")
    if not user:
        raise HTTPException(404, "Local user not found")
    return user["id"]


class LocalRequest(BaseModel):
    user_id: Optional[int] = Field(None, gt=0, le=2**63 - 1)
    email: Optional[str] = None


class PlanRequest(LocalRequest):
    plan_id: str


class DayRequest(LocalRequest):
    day: int = Field(ge=1, le=PLAN_DAYS)


class WorkoutRequest(LocalRequest):
    exercise: str = Field(pattern=r"^[a-zA-Z0-9_-]{1,64}$")
    reps: int = Field(gt=0, le=1000000)
    invalid_reps: int = Field(0, ge=0, le=1000000)
    form_score: float = Field(0, ge=0, le=100)
    calories: float = Field(0, ge=0, allow_inf_nan=False)
    elo_gain: int = Field(0, ge=0, le=1000000)
    circuit_step: Optional[int] = None
    already_logged_reps: int = Field(0, ge=0)


@app.post("/api/plans/select", dependencies=[Depends(require_local)])
def choose_plan(req: PlanRequest):
    if req.plan_id not in CURRICULA:
        raise HTTPException(400, "Unknown plan")
    state = select_training_plan(local_user_id(req.user_id, req.email), req.plan_id)
    return {"success": True, "user_state": state}


@app.post("/api/plans/select-day", dependencies=[Depends(require_local)])
def choose_day(req: DayRequest):
    state = select_plan_day(local_user_id(req.user_id, req.email), req.day)
    return {"success": True, "user_state": state}


@app.post("/api/end-workout", dependencies=[Depends(require_local)])
def finish_workout(req: WorkoutRequest):
    state = end_workout_session(
        user_id=local_user_id(req.user_id, req.email), exercise=req.exercise,
        reps=req.reps, invalid_reps=req.invalid_reps, form_score=req.form_score,
        calories=req.calories, elo_gain=req.elo_gain, circuit_step_id=req.circuit_step,
        already_logged_reps=req.already_logged_reps,
    )
    circuit = state["circuit"]
    return {
        "success": True, "user_state": state, "day": circuit["day"],
        "circuit_completed": bool(circuit.get("all_completed")),
        "completed_events": state.get("completed_events", []),
    }


@app.get("/api/user/workout-history", dependencies=[Depends(require_local)])
def workout_history(user_id: str = "", email: str = "", limit: int = Query(15, ge=1, le=100)):
    # The offline client sends empty query values when signed out.
    if user_id and (len(user_id) > 19 or not user_id.isdecimal() or int(user_id) >= 2**63):
        raise HTTPException(422, "Invalid user_id")
    uid = local_user_id(int(user_id) if user_id else None, email)
    return {"success": True, "workouts": get_user_workouts(uid, limit)}


@app.get("/api/exercises")
async def get_exercises():
    return {
        "exercises": [
            {
                "id": "squat",
                "name": "Squat",
                "tier": "tier_1",
                "target_muscles": "Đùi & Mông (Quadriceps, Glutes, Hamstrings)",
                "criteria": "Hông ngang hoặc thấp hơn gối, kiểm soát lưng, gối và gót chân",
            },
            {
                "id": "pushup",
                "name": "Push-up",
                "tier": "tier_1",
                "target_muscles": "Ngực & Tay sau (Pectorals, Triceps, Core)",
                "criteria": "Góc khuỷu <= 98.5°, giữ thẳng trục Vai–Hông–Cổ chân >= 145°",
            },
            {
                "id": "situp",
                "name": "Sit-up",
                "tier": "tier_2",
                "target_muscles": "Cơ bụng (Rectus Abdominis, Core)",
                "criteria": "Gập thân Vai–Hông–Gối đạt <= 68°, giữ bàn chân cố định trên sàn",
            },
            {
                "id": "pike_pushup",
                "name": "Pike Push-up",
                "tier": "tier_2",
                "target_muscles": "Cơ vai (Anterior/Medial Deltoids, Triceps)",
                "criteria": "Gập khuỷu <= 100° trong tư thế chữ V ngược (Vai–Hông–Cổ chân <= 125°)",
            },
            {
                "id": "good_morning",
                "name": "Bodyweight Good Morning",
                "tier": "tier_2",
                "target_muscles": "Cơ lưng dưới & Chuỗi cơ sau (Erector Spinae, Hamstrings)",
                "criteria": "Gập bản lề hông Vai–Hông–Gối <= 105°, giữ khớp gối >= 135°",
            },
        ]
    }

@app.get("/api/benchmark-samples")
async def get_benchmark_samples():
    """Return pre-installed standard benchmark videos for instant testing across angles and durations."""
    samples = [
        # --- SQUAT DATASETS (SIDE, DIAGONAL, FRONT, 60S+) ---
        {
            "id": "squat_side_60s",
            "title": "Squat - 60s Endurance Pro Set",
            "exercise": "squat",
            "filename": "squat_side_60s_endurance_pro.mp4",
            "rel_path": "squat/squat_side_60s_endurance_pro.mp4",
            "description": "Continuous 1-minute (60.5s) high-rep endurance set, 20 clean squats, 90° sagittal profile (2482x1490)",
            "difficulty": "Endurance Benchmark",
            "angle": "Side View 90°",
            "duration_str": "60s (1 min)"
        },
        {
            "id": "squat_side_10reps",
            "title": "Squat - 10 Reps Standard Cadence",
            "exercise": "squat",
            "filename": "squat_side_10reps_endurance.mp4",
            "rel_path": "squat/squat_side_10reps_endurance.mp4",
            "description": "Official side-profile (90° sagittal plane) form evaluation with full hip-knee parallel depth (30s)",
            "difficulty": "Clinical Standard",
            "angle": "Side View 90°",
            "duration_str": "30s"
        },
        {
            "id": "squat_diagonal_multi",
            "title": "Squat - 45° Diagonal Gym Angle",
            "exercise": "squat",
            "filename": "squat_diagonal_multi_reps.mp4",
            "rel_path": "squat/squat_diagonal_multi_reps.mp4",
            "description": "Realistic gym environment 45-degree angle test for multi-view kinematics robust tracking (1080p)",
            "difficulty": "Perspective Angle",
            "angle": "Diagonal 45°",
            "duration_str": "19s"
        },
        {
            "id": "squat_mobile_vertical",
            "title": "Squat - Studio Vertical Profile",
            "exercise": "squat",
            "filename": "squat_side_profile_gym.mp4",
            "rel_path": "squat/squat_side_profile_gym.mp4",
            "description": "Vertical smartphone video format (1440x2560) for mobile user posture assessment",
            "difficulty": "Mobile Studio",
            "angle": "Side View (Mobile)",
            "duration_str": "17s"
        },
        {
            "id": "squat_deep_form",
            "title": "Squat - Standard Cadence Depth",
            "exercise": "squat",
            "filename": "squat_sample_1.mp4",
            "rel_path": "squat/squat_sample_1.mp4",
            "description": "Side-profile squat demonstration focusing on torso upright posture and knee flexion",
            "difficulty": "Standard Form",
            "angle": "Side View 90°",
            "duration_str": "21s"
        },

        # --- PUSH-UP DATASETS (SIDE, DIAGONAL, FRONT, 60S, 3MIN+) ---
        {
            "id": "pushup_side_60s",
            "title": "Push-up - 60s Endurance Set",
            "exercise": "pushup",
            "filename": "pushup_side_60s_endurance_pro.mp4",
            "rel_path": "pushup/pushup_side_60s_endurance_pro.mp4",
            "description": "Full 1-minute (60s) continuous push-up workout, 90° sagittal profile, lockouts and pacing (720p HD)",
            "difficulty": "Endurance Benchmark",
            "angle": "Side View 90°",
            "duration_str": "60s (1 min)"
        },
        {
            "id": "pushup_side_3min",
            "title": "Push-up - 3.6min Extended Routine",
            "exercise": "pushup",
            "filename": "pushup_side_standard_pro.mp4",
            "rel_path": "pushup/pushup_side_standard_pro.mp4",
            "description": "Long-duration multi-set workout (217s / 3.6 minutes, 6500+ frames) for athlete stamina testing",
            "difficulty": "Pro Stamina Set",
            "angle": "Side View 90°",
            "duration_str": "217s (3.6 min)"
        },
        {
            "id": "pushup_side_10reps",
            "title": "Push-up - 10 Reps Standard",
            "exercise": "pushup",
            "filename": "pushup_side_10reps_endurance.mp4",
            "rel_path": "pushup/pushup_side_10reps_endurance.mp4",
            "description": "Standard 10-rep side angle test with rigid spine alignment and 90-degree elbow flexion (25s)",
            "difficulty": "Form Benchmark",
            "angle": "Side View 90°",
            "duration_str": "25s"
        },
        {
            "id": "pushup_diagonal_gym",
            "title": "Push-up - 4K Cinema Gym Angle",
            "exercise": "pushup",
            "filename": "pushup_diagonal_gym_view.mp4",
            "rel_path": "pushup/pushup_diagonal_gym_view.mp4",
            "description": "Ultra HD Cinema 4K (4096x2160) 45-degree gym perspective view with studio lighting",
            "difficulty": "Cinema 4K (45°)",
            "angle": "Diagonal 45°",
            "duration_str": "17s"
        },
        {
            "id": "pushup_front_long",
            "title": "Push-up - 4.1min Real-World Check",
            "exercise": "pushup",
            "filename": "pushup_sample_2_form_check.mp4",
            "rel_path": "pushup/pushup_sample_2_form_check.mp4",
            "description": "Full-length 4.1-minute (245s, 7364 frames) front-isometric view for real-world adaptive AI evaluation",
            "difficulty": "Multi-Person View",
            "angle": "Front / Diagonal",
            "duration_str": "245s (4.1 min)"
        },
        {
            "id": "pushup_front_4k",
            "title": "Push-up - 4K 50FPS High-Frame Demo",
            "exercise": "pushup",
            "filename": "pushup_sample_1.mp4",
            "rel_path": "pushup/pushup_sample_1.mp4",
            "description": "High frame-rate (50 FPS, 3840x2160) frontal test clip for fast-cadence biomechanics tracking",
            "difficulty": "High FPS Demo",
            "angle": "Frontal View",
            "duration_str": "16s"
        }
    ]
    return {"samples": samples}

class BenchmarkRequest(BaseModel):
    rel_path: str
    exercise: str

@app.post("/api/analyze-benchmark")
async def analyze_benchmark(req: BenchmarkRequest):
    """Analyze a standard benchmark sample directly from local repository."""
    real_base = os.path.realpath(BENCHMARK_DIR)
    input_path = os.path.realpath(os.path.join(BENCHMARK_DIR, req.rel_path.replace("/", os.sep)))
    try:
        if os.path.commonpath([real_base, input_path]) != real_base or input_path == real_base:
            return JSONResponse(status_code=400, content={"success": False, "error": "Invalid benchmark path."})
    except ValueError:
        return JSONResponse(status_code=400, content={"success": False, "error": "Invalid benchmark path."})
    if not os.path.isfile(input_path):
        return JSONResponse(status_code=404, content={"success": False, "error": f"File not found: {req.rel_path}"})

    cleanup_processed_videos()
    file_id = str(uuid.uuid4())[:8]
    output_filename = f"benchmark_{file_id}_analyzed.mp4"
    output_path = os.path.join(PROCESSED_DIR, output_filename)

    try:
        result = await asyncio.to_thread(
            process_video_file,
            input_path=input_path,
            output_path=output_path,
            exercise_type=req.exercise
        )

        result["video_url"] = f"/processed/{output_filename}"
        result["filename"] = output_filename
        result["original_name"] = os.path.basename(req.rel_path)
        return JSONResponse(content=result)
    except Exception as e:
        return JSONResponse(status_code=500, content={"success": False, "error": str(e)})

_ALLOWED_VIDEO_EXTS = {".mp4", ".mov", ".avi", ".webm", ".mkv"}
_MAX_UPLOAD_BYTES = 150 * 1024 * 1024  # 150 MB

@app.post("/api/upload-video")
async def upload_video(file: UploadFile = File(...), exercise: str = Form("squat")):
    """Upload custom video and run pose assessment."""
    if exercise not in set(BiomechanicsEngine.EXERCISE_ALIASES.values()):
        return JSONResponse(status_code=400, content={"error":"Bài tập không hợp lệ."})
    original_ext = os.path.splitext(file.filename or "")[1].lower() or ".mp4"
    if original_ext not in _ALLOWED_VIDEO_EXTS:
        return JSONResponse(status_code=400, content={"success": False, "error": f"Unsupported video format: {original_ext}"})

    cleanup_processed_videos()
    file_id = str(uuid.uuid4())[:8]
    saved_filename = f"{file_id}_raw{original_ext}"
    input_path = os.path.join(UPLOAD_DIR, saved_filename)
    
    output_filename = f"{file_id}_analyzed.mp4"
    output_path = os.path.join(PROCESSED_DIR, output_filename)

    total_bytes = 0
    try:
        with open(input_path, "wb") as f:
            while True:
                chunk = await file.read(1024 * 1024)
                if not chunk:
                    break
                total_bytes += len(chunk)
                if total_bytes > _MAX_UPLOAD_BYTES:
                    f.close()
                    if os.path.exists(input_path):
                        os.remove(input_path)
                    return JSONResponse(status_code=413, content={"success": False, "error": "Video exceeds 150 MB limit."})
                f.write(chunk)

        result = await asyncio.to_thread(
            process_video_file,
            input_path=input_path,
            output_path=output_path,
            exercise_type=exercise
        )

        result["video_url"] = f"/processed/{output_filename}"
        result["filename"] = output_filename
        result["original_name"] = file.filename
        return JSONResponse(content=result)

    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={"success": False, "error": str(e)}
        )
    finally:
        if os.path.exists(input_path):
            try:
                os.remove(input_path)
            except Exception:
                pass

@app.websocket("/ws/live")
async def live_analysis_websocket(
    websocket: WebSocket,
    exercise: str = "squat",
    filter_mode: str = "one_euro",
    counter_mode: str = "fsm",
    complexity: int = 1,
):
    """
    WebSocket streaming webcam analysis powered by the single Python BiomechanicsEngine.
    """

    origins = websocket.headers.getlist("origin")
    origin = origins[0] if origins else ""
    match = re.fullmatch(r"https?://(?:localhost|127[.]0[.]0[.]1)(?::([0-9]{1,5}))?", origin, re.I)
    if (not websocket.client or websocket.client.host not in {"127.0.0.1", "::1", "testclient"}
            or len(origins) > 1 or (origin and (not match or int(match[1] or 0) > 65535))):
        await websocket.close(code=1008)
        return

    safe_complexity = 1 if complexity not in (0, 1) else complexity
    safe_filter = filter_mode if filter_mode in {"one_euro", "ema", "none"} else "one_euro"
    safe_counter = counter_mode if counter_mode in {"fsm", "simple_threshold"} else "fsm"

    engine = BiomechanicsEngine(
        exercise_type=exercise,
        complexity=safe_complexity,
        filter_mode=safe_filter,
        counter_mode=safe_counter,
        require_target_relock=True,
    )
    current_exercise_type = engine.current_exercise

    try:
        # Warm up the graph before accepting the first timed camera frame.
        await asyncio.to_thread(engine.detector.process_frame, np.zeros((360,640,3), np.uint8))
        await websocket.accept()
        while True:
            msg = await websocket.receive()
            if msg.get("type") == "websocket.disconnect":
                break

            frame = None
            frame_id = None
            if "bytes" in msg and msg["bytes"]:
                img_bytes = msg["bytes"]
                if img_bytes.startswith(b"SF01"):
                    frame_id = int.from_bytes(img_bytes[4:8], "big")
                    img_bytes = img_bytes[8:]
                np_arr = np.frombuffer(img_bytes, np.uint8)
                frame = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)

            elif "text" in msg and msg["text"]:
                try:
                    data = json.loads(msg["text"])
                except Exception:
                    continue

                action = data.get("action")
                if action == "change_exercise":
                    new_type = data.get("exercise", "squat")
                    current_exercise_type = engine.set_exercise(new_type, reset_state=True)
                    await websocket.send_json({
                        "type": "exercise_changed",
                        "exercise": current_exercise_type
                    })
                    continue

                elif action == "reset":
                    engine.reset()
                    await websocket.send_json({
                        "type": "reset_completed",
                        "exercise": current_exercise_type
                    })
                    continue

                elif action == "relock_target":
                    engine.relock_target()
                    continue

                elif action == "set_depth_mode":
                    mode = str(data.get("mode", "auto")).strip().lower()
                    squat_ev = engine._registry.get("squat")
                    if squat_ev is not None and mode in {"auto", "image_2d", "world_3d"}:
                        squat_ev.set_depth_mode(mode)
                    await websocket.send_json({"type": "depth_mode_changed", "mode": mode})
                    continue

                elif action == "set_ablation":
                    fm = data.get("filter_mode")
                    cm = data.get("counter_mode")
                    engine.set_ablation_modes(filter_mode=fm, counter_mode=cm)
                    await websocket.send_json({
                        "type": "ablation_changed",
                        "filter_mode": engine.filter_mode,
                        "counter_mode": engine.counter_mode,
                    })
                    continue

                img_b64 = data.get("image")
                if img_b64:
                    if "," in img_b64:
                        img_b64 = img_b64.split(",", 1)[1]
                    img_bytes = base64.b64decode(img_b64)
                    np_arr = np.frombuffer(img_bytes, np.uint8)
                    frame = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)

            if frame is None:
                continue

            now = time.monotonic()
            telemetry = await asyncio.to_thread(engine.process_bgr_frame, frame, timestamp=now, draw_skeleton=False)
            telemetry.pop("raw_landmarks", None)

            response_data = {
                "type": "result",
                "frame_id": frame_id,
                **telemetry,
            }

            await websocket.send_json(response_data)

    except WebSocketDisconnect:
        pass
    except Exception as e:
        print(f"WebSocket error: {e}")
    finally:
        engine.close()
