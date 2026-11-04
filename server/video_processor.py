import os
import cv2
import time
import subprocess
import imageio_ffmpeg
from core_ai.engine import BiomechanicsEngine

def draw_hud_overlay(img, exercise, fps=30.0, current_sec=0.0):
    """Draw professional, English-based HUD overlay on video frame (no Unicode encoding bugs)."""
    h, w = img.shape[:2]

    # 1. Header Bar (Dark semi-transparent glassmorphism)
    overlay = img.copy()
    cv2.rectangle(overlay, (0, 0), (w, 80), (15, 23, 42), -1)
    cv2.addWeighted(overlay, 0.82, img, 0.18, 0, img)

    # Exercise Title
    cv2.putText(img, f"EXERCISE: {exercise.name.upper()}", (20, 32),
                cv2.FONT_HERSHEY_DUPLEX, 0.75, (6, 182, 212), 2, cv2.LINE_AA)
    
    # FSM State
    state_color = (16, 185, 129) if exercise.state in ["READY", "BOTTOM"] else (245, 158, 11)
    cv2.putText(img, f"STATE: {exercise.state}", (20, 64),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, state_color, 1, cv2.LINE_AA)

    # Valid Reps
    cv2.putText(img, "VALID REPS", (w - 380, 26),
                cv2.FONT_HERSHEY_SIMPLEX, 0.45, (148, 163, 184), 1, cv2.LINE_AA)
    cv2.putText(img, f"{exercise.reps_count}", (w - 380, 64),
                cv2.FONT_HERSHEY_DUPLEX, 1.1, (16, 185, 129), 2, cv2.LINE_AA)

    # Failed Reps
    cv2.putText(img, "FAILED", (w - 240, 26),
                cv2.FONT_HERSHEY_SIMPLEX, 0.45, (148, 163, 184), 1, cv2.LINE_AA)
    cv2.putText(img, f"{exercise.invalid_reps}", (w - 240, 64),
                cv2.FONT_HERSHEY_DUPLEX, 1.1, (244, 63, 94), 2, cv2.LINE_AA)

    # Form Score %
    cv2.putText(img, "FORM SCORE", (w - 120, 26),
                cv2.FONT_HERSHEY_SIMPLEX, 0.45, (148, 163, 184), 1, cv2.LINE_AA)
    score_color = (16, 185, 129) if exercise.form_score >= 80 else (245, 158, 11)
    cv2.putText(img, f"{int(exercise.form_score)}%", (w - 120, 64),
                cv2.FONT_HERSHEY_DUPLEX, 1.0, score_color, 2, cv2.LINE_AA)

    # 2. Bottom Banner: AI Feedback & Time
    overlay_bot = img.copy()
    cv2.rectangle(overlay_bot, (0, h - 52), (w, h), (15, 23, 42), -1)
    cv2.addWeighted(overlay_bot, 0.85, img, 0.15, 0, img)

    status_prefix = "[PERFECT]" if exercise.is_form_correct else "[ALERT]"
    msg_color = (16, 185, 129) if exercise.is_form_correct else (244, 63, 94)
    feedback_str = f"{status_prefix} {exercise.feedback_message}"
    
    # Truncate feedback if too long to prevent overlapping with time
    if len(feedback_str) > 55:
        feedback_str = feedback_str[:52] + "..."

    cv2.putText(img, feedback_str, (20, h - 18),
                cv2.FONT_HERSHEY_DUPLEX, 0.65, msg_color, 1, cv2.LINE_AA)

    # Video Time Stamp Badge
    mins = int(current_sec // 60)
    secs = int(current_sec % 60)
    time_str = f"TIME {mins:02d}:{secs:02d}"
    cv2.putText(img, time_str, (w - 140, h - 18),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, (203, 213, 225), 1, cv2.LINE_AA)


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
    prev_reps = 0
    prev_invalid = 0

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                break

            if need_resize:
                frame = cv2.resize(frame, (target_w, target_h), interpolation=cv2.INTER_AREA)

            current_time = frame_idx / fps

            # Unified Core AI frame evaluation + skeleton render
            engine.process_bgr_frame(frame, timestamp=current_time, draw_skeleton=True)

            # Timeline event capture
            if evaluator.reps_count > prev_reps:
                timeline_events.append({
                    'time': round(current_time, 2),
                    'type': 'REP_SUCCESS',
                    'message': evaluator.feedback_message or f"Rep {evaluator.reps_count} chuẩn biomechanics"
                })
                prev_reps = evaluator.reps_count

            if evaluator.invalid_reps > prev_invalid:
                timeline_events.append({
                    'time': round(current_time, 2),
                    'type': 'REP_FAILED',
                    'message': evaluator.feedback_message or "Rep lỗi tư thế"
                })
                prev_invalid = evaluator.invalid_reps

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

    return {
        'success': True,
        'exercise_type': evaluator.name.lower(),
        'total_frames': total_frames,
        'fps': round(fps, 1),
        'duration_seconds': round(duration, 2),
        'summary': summary,
        'timeline_events': timeline_events
    }
