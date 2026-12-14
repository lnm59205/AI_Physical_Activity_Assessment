"""
Reproducible fetcher & slicer for the public Qualcomm Exercise Video Dataset Benchmark
(QEVD-FIT-COACH, hosted openly on Hugging Face: Voxel51/qualcomm-exercise-video-dataset-benchmark).

Usage:
    python datasets_benchmark/fetch_qevd_subset.py

Downloads only the required source videos into a temporary cache, slices the exact
human-coach-annotated exercise segments into datasets_benchmark/qevd/, and removes
the large full-session downloads afterward.
"""
import os
import subprocess
import tempfile
import urllib.request
import imageio_ffmpeg

HF_BASE = "https://huggingface.co/datasets/Voxel51/qualcomm-exercise-video-dataset-benchmark/resolve/main/"
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "qevd")

# Curated segments directly anchored to Qualcomm QEVD-FIT-COACH human coach annotations
# rotate_cw=True corrects QEVD mobile recordings stored 90deg CCW in raw 640x360 stream
SEGMENTS = [
    # --- SQUAT CLEAN ---
    {
        "out": "qevd_0009_squat_clean.mp4",
        "src": "data/0009.mp4",
        "start": 57.5, "end": 81.0, "rotate_cw": True,
        "exercise": "squat", "category": "clean",
        "qevd_note": "Love your form! Nice deep squats! 5 reps!",
    },
    {
        "out": "qevd_0016_squat_clean.mp4",
        "src": "data/0016.mp4",
        "start": 60.5, "end": 84.5, "rotate_cw": True,
        "exercise": "squat", "category": "clean",
        "qevd_note": "Wow that's a deep squat! I love your form here. 5 reps!",
    },
    # --- SQUAT FORM ERRORS ---
    {
        "out": "qevd_0013_squat_shallow_err.mp4",
        "src": "data/0013.mp4",
        "start": 61.5, "end": 81.5, "rotate_cw": True,
        "exercise": "squat", "category": "form_error",
        "qevd_note": "Your stance is still too narrow! The squats are too shallow.",
    },
    {
        "out": "qevd_0006_squat_shallow_err.mp4",
        "src": "data/0006.mp4",
        "start": 61.0, "end": 82.0, "rotate_cw": True,
        "exercise": "squat", "category": "form_error",
        "qevd_note": "Your stance is too narrow and your squats are too shallow!",
    },
    {
        "out": "qevd_0010_squat_shallow_err.mp4",
        "src": "data/0010.mp4",
        "start": 61.0, "end": 81.5, "rotate_cw": True,
        "exercise": "squat", "category": "form_error",
        "qevd_note": "Try to go deeper with your squats! Stance too narrow.",
    },
    # --- PUSH-UP CLEAN ---
    {
        "out": "qevd_0148_pushup_clean.mp4",
        "src": "data/0148.mp4",
        "start": 60.0, "end": 84.0, "rotate_cw": False,
        "exercise": "pushup", "category": "clean",
        "qevd_note": "Yes, those are some great push-ups. Awesome form! That's 5...",
    },
    {
        "out": "qevd_0009_pushup_clean.mp4",
        "src": "data/0009.mp4",
        "start": 81.0, "end": 105.0, "rotate_cw": True,
        "exercise": "pushup", "category": "clean",
        "qevd_note": "Moving on to pushups! Yes! That's it! 3, 4, 5",
    },
    # --- PUSH-UP FORM ERRORS ---
    {
        "out": "qevd_0015_pushup_err.mp4",
        "src": "data/0015.mp4",
        "start": 83.0, "end": 105.5, "rotate_cw": True,
        "exercise": "pushup", "category": "form_error",
        "qevd_note": "Try to go lower with the push ups! Keep your back straight!",
    },
    {
        "out": "qevd_0154_pushup_err.mp4",
        "src": "data/0154.mp4",
        "start": 83.5, "end": 105.0, "rotate_cw": False,
        "exercise": "pushup", "category": "form_error",
        "qevd_note": "Knee push-ups... Keep your back straight!",
    },
    # --- REAL HUMAN ANTI-CHEAT / NEGATIVE CLIPS ---
    {
        "out": "qevd_0006_anticheat_jumping_jacks.mp4",
        "src": "data/0006.mp4",
        "start": 35.5, "end": 50.0, "rotate_cw": True,
        "exercise": "anticheat", "category": "anticheat",
        "qevd_note": "Jumping jacks (standing arm/leg movement - must yield 0 squat & 0 pushup reps)",
    },
    {
        "out": "qevd_0012_anticheat_arm_wave.mp4",
        "src": "data/0012.mp4",
        "start": 39.5, "end": 47.0, "rotate_cw": True,
        "exercise": "anticheat", "category": "anticheat",
        "qevd_note": "You are only moving your arms! (standing arm-wave anti-cheat)",
    },
    {
        "out": "qevd_0019_anticheat_plank_hold.mp4",
        "src": "data/0019.mp4",
        "start": 59.0, "end": 71.5, "rotate_cw": True,
        "exercise": "anticheat", "category": "anticheat",
        "qevd_note": "We're on push-ups right now not planks! (static plank hold -> 0 pushup reps)",
    },
    {
        "out": "qevd_0010_anticheat_idle_standing.mp4",
        "src": "data/0010.mp4",
        "start": 86.5, "end": 97.5, "rotate_cw": True,
        "exercise": "anticheat", "category": "anticheat",
        "qevd_note": "Still waiting for you to start! (standing idle -> 0 reps)",
    },
]


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    needed_sources = sorted({s["src"] for s in SEGMENTS if not os.path.exists(os.path.join(OUT_DIR, s["out"]))})
    if not needed_sources:
        print(f"[OK] All {len(SEGMENTS)} QEVD benchmark clips already exist in {OUT_DIR}")
        return

    with tempfile.TemporaryDirectory() as tmpdir:
        local_src = {}
        for src in needed_sources:
            dst = os.path.join(tmpdir, os.path.basename(src))
            url = HF_BASE + src
            print(f"[DL] Downloading {src} ...")
            req = urllib.request.Request(url, headers={"User-Agent": "StreakFit-Research/1.0"})
            with urllib.request.urlopen(req, timeout=60) as resp, open(dst, "wb") as f:
                f.write(resp.read())
            local_src[src] = dst
            print(f"     Saved ({os.path.getsize(dst) / (1024 * 1024):.1f} MB)")

        for seg in SEGMENTS:
            out_path = os.path.join(OUT_DIR, seg["out"])
            if os.path.exists(out_path):
                continue
            in_path = local_src[seg["src"]]
            dur = seg["end"] - seg["start"]
            cmd = [
                ffmpeg_exe, "-y",
                "-ss", f"{seg['start']:.2f}",
                "-i", in_path,
                "-t", f"{dur:.2f}",
            ]
            if seg.get("rotate_cw"):
                cmd.extend(["-vf", "transpose=1"])
            cmd.extend([
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "fast", "-crf", "23",
                "-an",
                out_path,
            ])
            subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
            print(f"[SLICE] {seg['out']} ({dur:.1f}s) <- {seg['src']} [{seg['start']}..{seg['end']}s]")

    print(f"\n[DONE] Ready: {len(SEGMENTS)} real-world QEVD-FIT-COACH clips in {OUT_DIR}")


if __name__ == "__main__":
    main()
