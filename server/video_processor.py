import os
import math
import cv2
import time
import subprocess
import unicodedata
import imageio_ffmpeg
from core_ai.engine import BiomechanicsEngine

# OpenCV uses BGR color order
HUD_BGR = {
    "bg_dark": (42, 23, 15),       # #0f172a
    "cyan": (212, 182, 6),         # #06b6d4
    "emerald": (129, 185, 16),     # #10b981
    "amber": (11, 158, 245),       # #f59e0b
    "rose": (94, 63, 244),         # #f43f5e
    "slate_muted": (184, 163, 148),# #94a3b8
    "slate_light": (225, 213, 203),# #cbd5e1
}


def _to_ascii_hud(text: str) -> str:
    if not text:
        return ""
    cleaned = str(text).replace("đ", "d").replace("Đ", "D")
    normalized = unicodedata.normalize("NFKD", cleaned)
    return normalized.encode("ascii", "ignore").decode("ascii")


def draw_angle_arc(img, landmarks, exercise):
    """Draw active knee/elbow joint angle arc and degree readout directly on the frame."""
    angle = float(getattr(exercise, "current_primary_angle", 0.0) or 0.0)
    if not landmarks or angle <= 0.0:
        return
    chains = ((11, 13, 15), (12, 14, 16)) if exercise.exercise_id == "pushup" else ((23, 25, 27), (24, 26, 28))
    valid = [
        c for c in chains
        if all(idx in landmarks and landmarks[idx].get("vis", 0.0) >= 0.35 for idx in c)
    ]
    if not valid:
        return
    a_id, b_id, c_id = max(valid, key=lambda c: min(landmarks[i]["vis"] for i in c))
    ax, ay = landmarks[a_id]["x"], landmarks[a_id]["y"]
    bx, by = landmarks[b_id]["x"], landmarks[b_id]["y"]
    cx, cy = landmarks[c_id]["x"], landmarks[c_id]["y"]
    ang1 = math.degrees(math.atan2(ay - by, ax - bx))
    ang2 = math.degrees(math.atan2(cy - by, cx - bx))
    sweep = (ang2 - ang1 + 180.0) % 360.0 - 180.0
    start, end = sorted((ang1, ang1 + sweep))
    arc_bgr = HUD_BGR["emerald"] if exercise.is_form_correct else HUD_BGR["rose"]
    h, w = img.shape[:2]
    r = max(14, min(26, int(round(min(w, h) / 20))))
    cv2.ellipse(img, (bx, by), (r, r), 0, start, end, arc_bgr, 2, cv2.LINE_AA)
    label = f"{round(angle)} deg"
    fs = max(0.45, min(0.7, w / 900.0))
    (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, fs, 2)
    lx = min(max(6, bx + r + 6), max(6, w - tw - 12))
    ly = max(th + 10, min(h - 40, by))
    cv2.rectangle(img, (lx - 4, ly - th - 5), (lx + tw + 4, ly + 4), HUD_BGR["bg_dark"], -1)
    cv2.putText(img, label, (lx, ly), cv2.FONT_HERSHEY_SIMPLEX, fs, arc_bgr, 2, cv2.LINE_AA)


def draw_hud_overlay(img, exercise, fps=30.0, current_sec=0.0):
    """Draw responsive, overlap-free HUD overlay on video frame (BGR colors, ASCII-safe)."""
    h, w = img.shape[:2]
    compact = w < 640
    header_h = 62 if compact else 78
    footer_h = 42 if compact else 52

    # 1. Header Bar
    overlay = img.copy()
    cv2.rectangle(overlay, (0, 0), (w, header_h), HUD_BGR["bg_dark"], -1)
    cv2.addWeighted(overlay, 0.84, img, 0.16, 0, img)

    title_scale = 0.48 if compact else 0.72
    sub_scale = 0.38 if compact else 0.55
    lbl_scale = 0.34 if compact else 0.44
    val_scale = 0.65 if compact else 1.05
    pad_x = 10 if compact else 20

    cv2.putText(img, f"{exercise.name.upper()}", (pad_x, 24 if compact else 32),
                cv2.FONT_HERSHEY_DUPLEX, title_scale, HUD_BGR["cyan"], 1 if compact else 2, cv2.LINE_AA)

    state_color = HUD_BGR["emerald"] if exercise.state in ["READY", "BOTTOM"] else HUD_BGR["amber"]
    ang_val = getattr(exercise, "current_primary_angle", 0.0) or 0.0
    state_txt = f"{exercise.state} | {ang_val:.0f} deg" if ang_val > 0 else f"STATE: {exercise.state}"
    cv2.putText(img, state_txt, (pad_x, 48 if compact else 62),
                cv2.FONT_HERSHEY_SIMPLEX, sub_scale, state_color, 1, cv2.LINE_AA)

    # Right-aligned metric columns that never overlap left title even at w=360
    col_w = 58 if compact else 120
    cols = [
        ("VALID", f"{exercise.reps_count}", HUD_BGR["emerald"]),
        ("FAIL", f"{exercise.invalid_reps}", HUD_BGR["rose"]),
        ("FORM", f"{int(exercise.form_score)}%" if exercise.reps_count + exercise.invalid_reps else "--", HUD_BGR["emerald"] if exercise.form_score >= 80 else HUD_BGR["amber"]),
    ]
    for idx, (lbl, val, col_bgr) in enumerate(cols):
        cx = w - (3 - idx) * col_w - (4 if compact else 16)
        cv2.putText(img, lbl, (cx, 20 if compact else 25),
                    cv2.FONT_HERSHEY_SIMPLEX, lbl_scale, HUD_BGR["slate_muted"], 1, cv2.LINE_AA)
        cv2.putText(img, val, (cx, 50 if compact else 62),
                    cv2.FONT_HERSHEY_DUPLEX, val_scale, col_bgr, 1 if compact else 2, cv2.LINE_AA)

    # 2. Bottom Banner: AI Feedback & Time
    overlay_bot = img.copy()
    cv2.rectangle(overlay_bot, (0, h - footer_h), (w, h), HUD_BGR["bg_dark"], -1)
    cv2.addWeighted(overlay_bot, 0.86, img, 0.14, 0, img)

    mins = int(current_sec // 60)
    secs = int(current_sec % 60)
    time_str = f"{mins:02d}:{secs:02d}" if compact else f"TIME {mins:02d}:{secs:02d}"
    time_x = w - (58 if compact else 130)
    cv2.putText(img, time_str, (time_x, h - (14 if compact else 18)),
                cv2.FONT_HERSHEY_SIMPLEX, 0.44 if compact else 0.55, HUD_BGR["slate_light"], 1, cv2.LINE_AA)

    status_prefix = "[OK]" if (compact and exercise.is_form_correct) else ("[ERR]" if compact else ("[PERFECT]" if exercise.is_form_correct else "[ALERT]"))
    msg_color = HUD_BGR["emerald"] if exercise.is_form_correct else HUD_BGR["rose"]
    raw_msg = getattr(exercise, "hud_message", "") or exercise.feedback_message
    feedback_str = f"{status_prefix} {_to_ascii_hud(raw_msg)}"
    max_chars = 28 if compact else 52
    if len(feedback_str) > max_chars:
        feedback_str = feedback_str[:max_chars - 3] + "..."

    cv2.putText(img, feedback_str, (pad_x, h - (14 if compact else 18)),
                cv2.FONT_HERSHEY_SIMPLEX if compact else cv2.FONT_HERSHEY_DUPLEX,
                0.42 if compact else 0.62, msg_color, 1, cv2.LINE_AA)


def process_video_file(input_path: str, output_path: str, exercise_type: str = "squat", progress_dict: dict = None, task_id: str = None) -> dict:
    """
    Process input video:
    - Extract 33 MediaPipe Pose landmarks
    - Evaluate reps & posture kinematics using FSM
    - Draw sleek HUD and skeleton
    - Transcode to web-ready H.264 MP4
    - Return complete statistics and timeline
    """
    cap = cv2.VideoCapture(input_path)
    if not cap.isOpened():
        raise ValueError(f"Cannot open video file: {input_path}")

    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = cap.get(cv2.CAP_PROP_FPS)
    if fps <= 0 or fps > 120:
        fps = 30.0

    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    duration = total_frames / fps if total_frames > 0 else 0

    # Auto-scale high-res (4K/1440p) down to max 1280px for high speed and smooth playback
    max_dim = 1280
    need_resize = False
    if max(width, height) > max_dim:
        scale = max_dim / float(max(width, height))
        target_w = int(width * scale)
        target_h = int(height * scale)
        target_w = target_w if target_w % 2 == 0 else target_w - 1
        target_h = target_h if target_h % 2 == 0 else target_h - 1
        need_resize = True
    else:
        target_w = width if width % 2 == 0 else width - 1
        target_h = height if height % 2 == 0 else height - 1
        need_resize = (target_w != width or target_h != height)

    # Initialize unified Core AI Biomechanics Engine
    engine = BiomechanicsEngine(exercise_type=exercise_type, complexity=1, use_filter=True)
    evaluator = engine.active_evaluator

    temp_raw_output = output_path + ".temp.mp4"
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    writer = cv2.VideoWriter(temp_raw_output, fourcc, fps, (target_w, target_h))

    frame_idx = 0
    timeline_events = []
    evaluation_time_offset = 1.0
    rep_event_types = {"PASS": "REP_SUCCESS", "FAIL": "REP_FAILED", "UNASSESSED": "REP_UNASSESSED"}

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                break

            if need_resize:
                frame = cv2.resize(frame, (target_w, target_h), interpolation=cv2.INTER_AREA)

            current_time = frame_idx / fps

            # Unified Core AI frame evaluation + skeleton render (timestamp >= 1.0 avoids frame-0 clock reset)
            telemetry = engine.process_bgr_frame(frame, timestamp=evaluation_time_offset + current_time, draw_skeleton=True)
            draw_angle_arc(frame, telemetry.get("raw_landmarks"), evaluator)

            if telemetry["rep_just_completed"]:
                timeline_events.append({
                    "time": round(current_time, 2),
                    "type": rep_event_types[telemetry["last_rep_detail"]["result"]],
                    "message": evaluator.feedback_message,
                })

            # Render HUD
            draw_hud_overlay(frame, evaluator, fps=fps, current_sec=current_time)

            writer.write(frame)
            frame_idx += 1

            if progress_dict is not None and task_id:
                progress_dict[task_id] = {
                    'frame': frame_idx,
                    'total_frames': total_frames,
                    'percent': int((frame_idx / total_frames) * 100) if total_frames > 0 else 0
                }

    finally:
        cap.release()
        writer.release()
        engine.close()

    # Transcode to H.264 web standard
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [
        ffmpeg_exe,
        "-y",
        "-i", temp_raw_output,
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-preset", "fast",
        "-crf", "23",
        output_path
    ]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)

    if os.path.exists(temp_raw_output):
        try:
            os.remove(temp_raw_output)
        except Exception:
            pass

    summary = evaluator.get_summary()
    # Publish the video clock for all rep timestamps and seek targets.
    for rep, event in zip(summary["rep_details"], timeline_events):
        rep["time_stamp"] = event["time"]
        if "technique" in rep:
            technique = rep["technique"]
            for key in ("start_sec", "bottom_sec", "counted_sec"):
                if technique.get(key) is not None:
                    technique[key] = round(max(0.0, technique[key] - evaluation_time_offset), 3)

    return {
        'success': True,
        'exercise_type': evaluator.name.lower(),
        'total_frames': total_frames,
        'fps': round(fps, 1),
        'duration_seconds': round(duration, 2),
        'summary': summary,
        'timeline_events': timeline_events
    }
