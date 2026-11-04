import os
import sys
import uuid
import time
import json
import base64
import asyncio
import numpy as np
import cv2
from fastapi import FastAPI, UploadFile, File, Form, WebSocket, WebSocketDisconnect, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# Project directory
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.append(PROJECT_ROOT)

from core_ai.engine import BiomechanicsEngine
from core_ai.pose_detector import PoseDetector
from exercises.squat import SquatEvaluator
from exercises.pushup import PushupEvaluator
from server.video_processor import process_video_file
from server.gamification import (
    load_user_state, save_user_state, log_workout_rep, end_workout_session, get_leaderboard_data,
    select_training_plan, select_plan_day, CURRICULA
)
from server.database import (
    get_user_by_email, get_user_by_id, create_unverified_user,
    generate_otp, verify_otp, reset_password_with_otp, verify_login,
    update_user_profile, change_user_password, get_all_rank_tiers, RANK_TIERS,
    get_all_events, create_event, toggle_event, delete_event, get_system_stats,
    get_user_events_with_progress, join_user_event
)
from server.email_service import (
    send_real_email, load_email_config, save_email_config, test_smtp_connection
)

app = FastAPI(
    title="AI Physical Activity Assessment System",
    description="Computer Vision System for Exercise Analysis & Pose Assessment",
    version="2.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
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

@app.middleware("http")
async def add_no_cache_headers(request: Request, call_next):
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

@app.get("/")
async def serve_index():
    index_path = os.path.join(PUBLIC_DIR, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path, headers={
            "Cache-Control": "no-cache, no-store, must-revalidate",
            "Pragma": "no-cache",
            "Expires": "0"
        })
    return {"message": "AI Physical Activity Assessment API running."}

@app.get("/api/user-state")
async def get_user_state(user_id: int = None, email: str = None):
    return load_user_state(user_id=user_id, email=email)

@app.get("/api/rank-tiers")
async def get_rank_tiers():
    return {
        "success": True,
        "tiers": get_all_rank_tiers()
    }

@app.get("/api/leaderboard")
async def get_leaderboard_endpoint(type: str = "weekly", user_id: int = None, email: str = None):
    data = get_leaderboard_data(tab_type=type, user_id=user_id, email=email)
    return {
        "success": True,
        "type": type,
        "leaderboard": data
    }

class AlertToggleRequest(BaseModel):
    enabled: bool
    user_id: int = None

@app.post("/api/toggle-alert")
async def toggle_alert(req: AlertToggleRequest):
    state = load_user_state(user_id=req.user_id)
    state["user"]["alert_enabled"] = req.enabled
    save_user_state(state)
    return {"success": True, "alert_enabled": req.enabled}

from typing import Union, Any, Optional

class EndWorkoutRequest(BaseModel):
    elo_gain: int = 35
    user_id: Optional[int] = None
    exercise: str = "squat"
    reps: int = 0
    invalid_reps: int = 0
    form_score: float = 0.0
    calories: float = 0.0
    circuit_step_id: Any = None
    event_id: Any = None

@app.post("/api/end-workout")
async def end_workout(req: EndWorkoutRequest = None):
    gain = req.elo_gain if req else 35
    uid = req.user_id if req else None
    exercise = req.exercise if req else "squat"
    reps = req.reps if req else 0
    invalids = req.invalid_reps if req else 0
    form = req.form_score if req else 0.0
    cals = req.calories if req else 0.0
    step_id = req.circuit_step_id if req else None
    ev_id = req.event_id if req else None
    state = end_workout_session(
        elo_gain=gain, user_id=uid, exercise=exercise,
        reps=reps, invalid_reps=invalids, form_score=form, calories=cals,
        circuit_step_id=step_id, event_id=ev_id
    )
    circuit_done = bool(state.get("circuit", {}).get("all_completed", False))
    comp_events = state.get("completed_events", [])
    day_num = state.get("circuit", {}).get("day", 1)
    return {
        "success": True,
        "user_state": state,
        "circuit_completed": circuit_done,
        "completed_events": comp_events,
        "day": day_num
    }

# ================= TRAINING PLANS & WORKOUT CURRICULA ENDPOINTS =================

class SelectPlanRequest(BaseModel):
    user_id: int = None
    email: str = None
    plan_id: str

@app.post("/api/plans/select")
async def select_plan_endpoint(req: SelectPlanRequest):
    uid = req.user_id
    if not uid and req.email:
        u = get_user_by_email(req.email)
        if u:
            uid = u["id"]
    if not uid:
        state = load_user_state()
        uid = state["user"]["id"]
    new_state = select_training_plan(uid, req.plan_id)
    return {"success": True, "user_state": new_state}

class SelectPlanDayRequest(BaseModel):
    user_id: int = None
    email: str = None
    day: int

@app.post("/api/plans/select-day")
async def select_plan_day_endpoint(req: SelectPlanDayRequest):
    uid = req.user_id
    if not uid and req.email:
        u = get_user_by_email(req.email)
        if u:
            uid = u["id"]
    if not uid:
        state = load_user_state()
        uid = state["user"]["id"]
    new_state = select_plan_day(uid, req.day)
    return {"success": True, "user_state": new_state}

class JoinEventRequest(BaseModel):
    user_id: int = None
    email: str = None
    event_id: int

@app.post("/api/user/events/join")
async def join_event_endpoint(req: JoinEventRequest):
    uid = req.user_id
    if not uid and req.email:
        u = get_user_by_email(req.email)
        if u:
            uid = u["id"]
    if not uid:
        state = load_user_state()
        uid = state["user"]["id"]
    join_user_event(uid, req.event_id)
    new_state = load_user_state(user_id=uid)
    return {"success": True, "user_state": new_state}

# ================= AUTHENTICATION & SECURITY ENDPOINTS =================

class RegisterRequest(BaseModel):
    name: str
    email: str
    password: str
    focus: str = "strength"

@app.post("/api/auth/register")
async def register(req: RegisterRequest):
    uid, err = create_unverified_user(req.name, req.email, req.password, req.focus)
    if err:
        return JSONResponse(status_code=400, content={"success": False, "error": err})
    code = generate_otp(req.email, "register")
    
    # Real email dispatch via SMTP
    email_res = await asyncio.to_thread(send_real_email, req.email, code, "register")

    return {
        "success": True, 
        "message": f"6-digit verification code dispatched to {req.email}",
        "email": req.email,
        "real_email_sent": email_res.get("sent", False),
        "smtp_reason": email_res.get("reason"),
        "simulated_otp": code if not email_res.get("sent") else None
    }

class VerifyOtpRequest(BaseModel):
    email: str
    code: str

@app.post("/api/auth/verify-email")
async def verify_email(req: VerifyOtpRequest):
    ok = verify_otp(req.email, req.code, "register")
    if not ok:
        return JSONResponse(status_code=400, content={"success": False, "error": "Invalid or expired 6-digit verification code."})
    user = get_user_by_email(req.email)
    state = load_user_state(email=req.email)
    return {"success": True, "user": dict(user), "user_state": state}

class LoginRequest(BaseModel):
    email: str
    password: str

@app.post("/api/auth/login")
async def login(req: LoginRequest):
    user, err = verify_login(req.email, req.password)
    if err:
        return JSONResponse(status_code=400, content={"success": False, "error": err})
    state = load_user_state(email=req.email)
    return {"success": True, "user": dict(user), "user_state": state}

class ForgotRequest(BaseModel):
    email: str

@app.post("/api/auth/forgot-password-request")
async def forgot_password_request(req: ForgotRequest):
    user = get_user_by_email(req.email)
    if not user:
        return JSONResponse(status_code=404, content={"success": False, "error": "No athlete account found with this email."})
    code = generate_otp(req.email, "forgot_password")
    
    email_res = await asyncio.to_thread(send_real_email, req.email, code, "forgot_password")

    return {
        "success": True,
        "message": f"Password reset code dispatched to {req.email}",
        "real_email_sent": email_res.get("sent", False),
        "smtp_reason": email_res.get("reason"),
        "simulated_otp": code if not email_res.get("sent") else None
    }

class ForgotVerifyRequest(BaseModel):
    email: str
    code: str
    new_password: str

@app.post("/api/auth/forgot-password-verify")
async def forgot_password_verify(req: ForgotVerifyRequest):
    ok = reset_password_with_otp(req.email, req.code, req.new_password)
    if not ok:
        return JSONResponse(status_code=400, content={"success": False, "error": "Invalid or expired reset code."})
    return {"success": True, "message": "Biometric passkey has been successfully updated. Please sign in."}

class ResendOtpRequest(BaseModel):
    email: str
    action: str = "register"

@app.post("/api/auth/resend-otp")
async def resend_otp(req: ResendOtpRequest):
    code = generate_otp(req.email, req.action)
    email_res = await asyncio.to_thread(send_real_email, req.email, code, req.action)
    return {
        "success": True, 
        "real_email_sent": email_res.get("sent", False),
        "smtp_reason": email_res.get("reason"),
        "simulated_otp": code if not email_res.get("sent") else None
    }

# ================= ADMIN-ONLY SMTP CONFIGURATION ENDPOINTS =================

def check_admin_permission(user_id: int = None, email: str = None) -> bool:
    if user_id:
        u = get_user_by_id(user_id)
        if u and u.get("is_admin"):
            return True
    if email:
        u = get_user_by_email(email)
        if u and u.get("is_admin"):
            return True
    return False

class SmtpConfigRequest(BaseModel):
    user_id: int = None
    email: str = None
    smtp_enabled: bool = True
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_user: str
    smtp_password: str
    from_name: str = "STREAK.FIT Biometrics"

@app.get("/api/settings/smtp-config")
async def get_smtp_config(user_id: int = None, email: str = None):
    # Protect against non-admin inspection
    if not check_admin_permission(user_id, email):
        return JSONResponse(status_code=403, content={"success": False, "error": "Access denied. Only Administrators can access or manage SMTP mail gateway."})
    cfg = load_email_config()
    safe_cfg = dict(cfg)
    if safe_cfg.get("smtp_password"):
        safe_cfg["smtp_password_masked"] = "••••••••••••"
        safe_cfg["smtp_password"] = "••••••••••••"
    return safe_cfg

@app.post("/api/settings/smtp-config")
async def set_smtp_config(req: SmtpConfigRequest):
    if not check_admin_permission(req.user_id, req.email):
        return JSONResponse(status_code=403, content={"success": False, "error": "Access denied. Only Administrators can update SMTP mail gateway."})
    cfg = load_email_config()
    cfg["smtp_enabled"] = req.smtp_enabled
    cfg["smtp_host"] = req.smtp_host
    cfg["smtp_port"] = req.smtp_port
    cfg["smtp_user"] = req.smtp_user.strip()
    if req.smtp_password and req.smtp_password != "••••••••••••":
        cfg["smtp_password"] = req.smtp_password.strip()
    cfg["from_name"] = req.from_name
    save_email_config(cfg)
    return {"success": True, "message": "SMTP configuration saved successfully."}

class TestSmtpRequest(BaseModel):
    user_id: int = None
    email: str = None
    recipient_email: str

@app.post("/api/settings/test-smtp")
async def test_smtp(req: TestSmtpRequest):
    if not check_admin_permission(req.user_id, req.email):
        return JSONResponse(status_code=403, content={"success": False, "error": "Access denied. Only Administrators can test SMTP mail gateway."})
    cfg = load_email_config()
    if not cfg.get("smtp_user") or not cfg.get("smtp_password"):
        return JSONResponse(status_code=400, content={"success": False, "error": "SMTP user and Google App Password must be entered first."})
    
    ok, msg = await asyncio.to_thread(
        test_smtp_connection,
        cfg.get("smtp_host", "smtp.gmail.com"),
        cfg.get("smtp_port", 587),
        cfg.get("smtp_user"),
        cfg.get("smtp_password"),
        req.recipient_email
    )
    if not ok:
        return JSONResponse(status_code=400, content={"success": False, "error": msg})
    return {"success": True, "message": msg}

# ================= COMPETITIVE EVENTS & ADMIN SYSTEM MANAGEMENT =================

@app.get("/api/events")
async def get_active_events_endpoint():
    events = get_all_events(only_active=True)
    return {"success": True, "events": events}

@app.get("/api/admin/system-stats")
async def get_system_stats_endpoint(user_id: int = None, email: str = None):
    if not check_admin_permission(user_id, email):
        return JSONResponse(status_code=403, content={"success": False, "error": "Access denied. Administrator privileges required."})
    stats = get_system_stats()
    return {"success": True, "stats": stats}

@app.get("/api/admin/events")
async def get_admin_events_endpoint(user_id: int = None, email: str = None):
    if not check_admin_permission(user_id, email):
        return JSONResponse(status_code=403, content={"success": False, "error": "Access denied. Administrator privileges required."})
    events = get_all_events(only_active=False)
    return {"success": True, "events": events}

class CreateEventRequest(BaseModel):
    user_id: int = None
    email: str = None
    title: str
    description: str
    exercise: str = "all"
    target_reps: int = 100
    min_form_score: float = 80.0
    reward_elo: int = 200
    reward_xp: int = 500
    badge_icon: str = "military_tech"
    start_date: str = "2026-10-01"
    end_date: str = "2026-10-31"

@app.post("/api/admin/events")
async def create_event_endpoint(req: CreateEventRequest):
    if not check_admin_permission(req.user_id, req.email):
        return JSONResponse(status_code=403, content={"success": False, "error": "Access denied. Administrator privileges required."})
    new_id = create_event(
        title=req.title,
        description=req.description,
        exercise=req.exercise,
        target_reps=req.target_reps,
        min_form_score=req.min_form_score,
        reward_elo=req.reward_elo,
        reward_xp=req.reward_xp,
        badge_icon=req.badge_icon,
        start_date=req.start_date,
        end_date=req.end_date
    )
    events = get_all_events(only_active=False)
    return {"success": True, "new_id": new_id, "events": events}

class AdminActionRequest(BaseModel):
    user_id: int = None
    email: str = None

@app.post("/api/admin/events/{event_id}/toggle")
async def toggle_event_endpoint(event_id: int, req: AdminActionRequest = None, user_id: int = None, email: str = None):
    uid = req.user_id if (req and req.user_id) else user_id
    uemail = req.email if (req and req.email) else email
    if not check_admin_permission(uid, uemail):
        return JSONResponse(status_code=403, content={"success": False, "error": "Access denied. Administrator privileges required."})
    ok, new_status = toggle_event(event_id)
    if not ok:
        return JSONResponse(status_code=404, content={"success": False, "error": "Event not found."})
    events = get_all_events(only_active=False)
    return {"success": True, "is_active": new_status, "events": events}

@app.delete("/api/admin/events/{event_id}")
async def delete_event_endpoint(event_id: int, user_id: int = None, email: str = None):
    if not check_admin_permission(user_id, email):
        return JSONResponse(status_code=403, content={"success": False, "error": "Access denied. Administrator privileges required."})
    delete_event(event_id)
    events = get_all_events(only_active=False)
    return {"success": True, "events": events}

# ================= REAL-TIME WORKOUT DENSITY & ACTIVITY ENDPOINTS =================

@app.get("/api/user/monthly-activity")
async def get_monthly_activity_endpoint(user_id: int = None, email: str = None, year: int = None, month: int = None):
    import datetime
    now = datetime.datetime.now()
    y = year or now.year
    m = month or now.month
    
    uid = user_id
    if not uid and email:
        u = get_user_by_email(email)
        if u:
            uid = u["id"]
    if not uid:
        state = load_user_state()
        uid = state["user"]["id"]

    from server.database import get_user_monthly_activity
    activity = get_user_monthly_activity(uid, y, m)
    return {
        "success": True,
        "year": y,
        "month": m,
        "activity": activity
    }

@app.get("/api/user/workout-history")
async def get_workout_history_endpoint(user_id: int = None, email: str = None, limit: int = 15):
    uid = user_id
    if not uid and email:
        u = get_user_by_email(email)
        if u:
            uid = u["id"]
    if not uid:
        state = load_user_state()
        uid = state["user"]["id"]

    from server.database import get_user_workouts
    workouts = get_user_workouts(uid, limit=limit)
    return {
        "success": True,
        "workouts": workouts
    }

# ================= GROQ AI BIOMETRIC ONBOARDING & CIRCUIT GENERATOR =================

class AiAssessmentRequest(BaseModel):
    user_id: int = None
    email: str = None
    age: int = 24
    height_cm: float = 172.0
    weight_kg: float = 65.0
    gender: str = "male"
    days_per_week: int = 4
    fitness_goal: str = "strength"
    lang: str = "vi"

@app.post("/api/ai/generate-assessment")
async def generate_ai_assessment_endpoint(req: AiAssessmentRequest):
    uid = req.user_id
    if not uid and req.email:
        u = get_user_by_email(req.email)
        if u:
            uid = u["id"]
    if not uid:
        state = load_user_state()
        uid = state["user"]["id"]

    from server.ai_coach import generate_ai_fitness_plan
    plan_result = await asyncio.to_thread(
        generate_ai_fitness_plan,
        age=req.age,
        height_cm=req.height_cm,
        weight_kg=req.weight_kg,
        gender=req.gender,
        days_per_week=req.days_per_week,
        fitness_goal=req.fitness_goal,
        lang=req.lang
    )

    data = plan_result.get("data", {})
    daily_circuit = (
        data.get("daily_circuit")
        or data.get("steps")
        or data.get("circuit")
        or data.get("routine")
        or data.get("exercises")
        or []
    )
    if not isinstance(daily_circuit, list) or len(daily_circuit) == 0:
        reps_squat = 12 if req.age > 40 or req.fitness_goal == "rehab" else 15
        reps_pushup = 8 if req.age > 40 or req.fitness_goal == "rehab" else 12
        daily_circuit = [
            {"id": 1, "exercise": "squat", "title": f"{reps_squat}x Squat Thể Trạng AI (Kiểm Soát Độ Sâu 90°)", "target": reps_squat, "status": "in_progress", "completed": 0, "form_score": 0},
            {"id": 2, "exercise": "pushup", "title": f"{reps_pushup}x Push-up Cân Bằng Khớp (Giữ Thẳng Cột Sống)", "target": reps_pushup, "status": "upcoming", "completed": 0, "form_score": 0},
            {"id": 3, "exercise": "rest", "title": "60s Nghỉ Phục Hồi Khớp & Bù Điện Giải", "status": "upcoming", "duration_sec": 60},
            {"id": 4, "exercise": "squat", "title": f"{max(8, reps_squat-4)}x Squats Bùng Lực Cuối Hiệp", "target": max(8, reps_squat-4), "status": "upcoming", "completed": 0, "form_score": 0}
        ]
    else:
        for idx, step in enumerate(daily_circuit):
            if "id" not in step:
                step["id"] = idx + 1
            if idx == 0:
                step["status"] = "in_progress"
            elif "status" not in step:
                step["status"] = "upcoming"
            if "completed" not in step:
                step["completed"] = 0
            if "form_score" not in step:
                step["form_score"] = 0

    assessment_text = data.get("assessment", "")

    circuit_payload = {
        "day": 1,
        "total_time_mins": 15 + req.days_per_week * 2,
        "xp_bounty": 250,
        "current_step": 1,
        "steps": daily_circuit,
        "ai_generated": True,
        "recommendations": data.get("recommendations", []),
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S")
    }

    update_user_profile(uid, {
        "age": req.age,
        "height_cm": req.height_cm,
        "weight_kg": req.weight_kg,
        "gender": req.gender,
        "days_per_week": req.days_per_week,
        "fitness_goal": req.fitness_goal,
        "ai_assessment": assessment_text,
        "custom_circuit_json": json.dumps(circuit_payload, ensure_ascii=False)
    })

    updated_state = load_user_state(user_id=uid)
    return {
        "success": True,
        "plan": data,
        "source": plan_result.get("source"),
        "user_state": updated_state
    }

class UpdateProfileRequest(BaseModel):
    user_id: int
    name: str = None
    callsign: str = None
    alert_enabled: bool = None
    alert_time: str = None
    primary_focus: str = None
    voice_enabled: bool = None
    voice_lang: str = None
    avatar: str = None

@app.post("/api/settings/update-profile")
async def update_profile(req: UpdateProfileRequest):
    updates = {}
    if req.name is not None: updates["name"] = req.name
    if req.callsign is not None: updates["callsign"] = req.callsign
    if req.alert_enabled is not None: updates["alert_enabled"] = 1 if req.alert_enabled else 0
    if req.alert_time is not None: updates["alert_time"] = req.alert_time
    if req.primary_focus is not None: updates["primary_focus"] = req.primary_focus
    if req.voice_enabled is not None: updates["voice_enabled"] = 1 if req.voice_enabled else 0
    if req.voice_lang is not None: updates["voice_lang"] = req.voice_lang
    if req.avatar is not None: updates["avatar"] = req.avatar

    user = update_user_profile(req.user_id, updates)
    state = load_user_state(user_id=req.user_id)
    return {"success": True, "user": dict(user), "user_state": state}

class ChangePasswordRequest(BaseModel):
    user_id: int
    current_password: str
    new_password: str

@app.post("/api/settings/change-password")
async def change_password(req: ChangePasswordRequest):
    ok, msg = change_user_password(req.user_id, req.current_password, req.new_password)
    if not ok:
        return JSONResponse(status_code=400, content={"success": False, "error": msg})
    return {"success": True, "message": msg}

@app.get("/api/exercises")
async def get_exercises():
    return {
        "exercises": [
            {
                "id": "squat",
                "name": "Squat",
                "target_muscles": "Quadriceps, Glutes, Hamstrings, Core",
                "criteria": "Lower hips until knee angle <= 95 degrees, keep chest upright (torso lean <= 45 degrees)",
                "calories_per_rep": 0.32
            },
            {
                "id": "pushup",
                "name": "Push-up",
                "target_muscles": "Pectorals, Triceps, Anterior Deltoids, Core",
                "criteria": "Lower chest until elbow angle <= 95 degrees, maintain rigid body line (shoulder-hip-ankle >= 145 degrees)",
                "calories_per_rep": 0.28
            }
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
    input_path = os.path.join(BENCHMARK_DIR, req.rel_path.replace("/", os.sep))
    if not os.path.exists(input_path):
        return JSONResponse(status_code=404, content={"success": False, "error": f"File not found: {req.rel_path}"})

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

@app.post("/api/upload-video")
async def upload_video(file: UploadFile = File(...), exercise: str = Form("squat")):
    """Upload custom video and run pose assessment."""
    file_id = str(uuid.uuid4())[:8]
    original_ext = os.path.splitext(file.filename)[1] or ".mp4"
    saved_filename = f"{file_id}_raw{original_ext}"
    input_path = os.path.join(UPLOAD_DIR, saved_filename)
    
    output_filename = f"{file_id}_analyzed.mp4"
    output_path = os.path.join(PROCESSED_DIR, output_filename)

    contents = await file.read()
    with open(input_path, "wb") as f:
        f.write(contents)

    try:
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

@app.websocket("/ws/live")
async def live_analysis_websocket(websocket: WebSocket):
    """
    WebSocket streaming webcam analysis powered by UI-Agnostic BiomechanicsEngine v2.0.
    """
    await websocket.accept()

    engine = BiomechanicsEngine(exercise_type="squat", complexity=0, use_filter=True)
    current_exercise_type = engine.current_exercise

    last_logged_reps = 0
    cached_user_state = load_user_state()

    try:
        while True:
            msg = await websocket.receive()
            if msg.get("type") == "websocket.disconnect":
                break

            frame = None
            if "bytes" in msg and msg["bytes"]:
                # High-speed zero-overhead binary JPEG stream
                img_bytes = msg["bytes"]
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
                    last_logged_reps = 0
                    await websocket.send_json({
                        "type": "exercise_changed",
                        "exercise": current_exercise_type
                    })
                    continue

                elif action == "reset":
                    engine.reset()
                    last_logged_reps = 0
                    await websocket.send_json({
                        "type": "reset_completed",
                        "exercise": current_exercise_type
                    })
                    continue

                elif action == "log_client_rep":
                    # Real-time rep synchronization from client-side 60 FPS GPU engine
                    is_valid = data.get("is_valid", True)
                    ex = data.get("exercise", current_exercise_type)
                    cached_user_state = log_workout_rep(ex, is_valid=is_valid)
                    await websocket.send_json({
                        "type": "rep_synced",
                        "daily_completed": cached_user_state["user"]["daily_completed"],
                        "daily_objective": cached_user_state["user"]["daily_objective"],
                        "circuit_steps": cached_user_state["circuit"]["steps"]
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

            now = time.time()
            telemetry = engine.process_bgr_frame(frame, timestamp=now, draw_skeleton=False)
            telemetry.pop("raw_landmarks", None)

            # Gamification rep synchronization (only update on state changes, never block frame stream)
            if telemetry["reps_count"] > last_logged_reps:
                cached_user_state = log_workout_rep(current_exercise_type, is_valid=True)
                last_logged_reps = telemetry["reps_count"]
            current_user_state = cached_user_state

            response_data = {
                "type": "result",
                **telemetry,
                "daily_completed": current_user_state["user"]["daily_completed"],
                "daily_objective": current_user_state["user"]["daily_objective"],
                "circuit_steps": current_user_state["circuit"]["steps"],
            }

            await websocket.send_json(response_data)

    except WebSocketDisconnect:
        pass
    except Exception as e:
        print(f"WebSocket error: {e}")
    finally:
        engine.close()
