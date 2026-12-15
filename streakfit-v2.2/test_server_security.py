import os
import sys
import tempfile
import time
import numpy as np
from fastapi.testclient import TestClient

if sys.stdout.encoding != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

from exercises.pushup import PushupEvaluator
from server.video_processor import draw_hud_overlay, _to_ascii_hud
import server.database as server_db
import server.app as server_app
from server.app import app


def test_hud_bgr_and_ascii():
    print("1. Kiểm tra Video HUD chuẩn màu BGR & ASCII...")
    img = np.zeros((720, 1280, 3), dtype=np.uint8)
    ev = PushupEvaluator()
    ev.feedback_message = "Độ sâu chuẩn! Đẩy lên."
    ev.hud_message = ""
    draw_hud_overlay(img, ev)
    header = img[10:40, 18:220]
    assert header[:, :, 0].max() > header[:, :, 2].max(), "Màu tiêu đề phải là Cyan theo thứ tự BGR!"
    assert _to_ascii_hud("Độ sâu chuẩn!") == "Do sau chuan!"
    print("   [OK] HUD BGR & ASCII hoạt động chuẩn xác!")


def test_streamlined_server_security_and_cleanup():
    print("2. Kiểm tra Cắt bỏ endpoint thừa, bỏ seed Admin, Path Traversal & Dọn file processed...")
    orig_db_path = server_db.DB_PATH
    orig_processed_dir = server_app.PROCESSED_DIR

    with tempfile.TemporaryDirectory() as tmpdir:
        server_db.DB_PATH = os.path.join(tmpdir, "test_streak_fit.db")
        proc_dir = os.path.join(tmpdir, "processed")
        os.makedirs(proc_dir, exist_ok=True)
        server_app.PROCESSED_DIR = proc_dir
        try:
            server_db.init_db()
            assert server_db.get_user_by_email("admin@streak.fit") is None, "Hardcoded admin@streak.fit must not be seeded!"

            client = TestClient(app)

            # Disabled legacy endpoints must return 410 Gone
            for method, path in [
                ("GET", "/api/leaderboard"),
                ("GET", "/api/rank-tiers"),
                ("GET", "/api/user-state"),
                ("GET", "/api/user/monthly-activity"),
                ("GET", "/api/user/workout-history"),
                ("GET", "/api/settings/smtp-config"),
                ("GET", "/api/admin/events"),
                ("POST", "/api/auth/verify-email"),
                ("POST", "/api/auth/resend-otp"),
                ("POST", "/api/ai/generate-assessment"),
            ]:
                resp = client.request(method, path)
                assert resp.status_code == 410, f"Expected 410 for {method} {path}, got {resp.status_code}"

            # Core endpoints remain active
            r_ex = client.get("/api/exercises")
            assert r_ex.status_code == 200 and len(r_ex.json().get("exercises", [])) >= 2

            # Path traversal blocked -> 400
            r4 = client.post("/api/analyze-benchmark", json={"rel_path": "../../server/app.py", "exercise": "squat"})
            assert r4.status_code == 400, f"Expected 400, got {r4.status_code}"

            # Upload invalid extension -> 400
            r5 = client.post("/api/upload-video", files={"file": ("evil.txt", b"hello", "text/plain")}, data={"exercise": "squat"})
            assert r5.status_code == 400, f"Expected 400, got {r5.status_code}"

            # Processed video TTL cleanup
            old_file = os.path.join(proc_dir, "expired_analyzed.mp4")
            fresh_file = os.path.join(proc_dir, "fresh_analyzed.mp4")
            with open(old_file, "wb") as f:
                f.write(b"old")
            with open(fresh_file, "wb") as f:
                f.write(b"fresh")
            old_ts = time.time() - 7200.0
            os.utime(old_file, (old_ts, old_ts))

            removed = server_app.cleanup_processed_videos(max_age_sec=3600.0, max_files=50)
            assert removed == 1, f"Expected 1 expired file removed, got {removed}"
            assert not os.path.exists(old_file) and os.path.exists(fresh_file)

            print("   [OK] Cắt bỏ endpoint, bảo mật đường dẫn & dọn file tạm PASS 100%!")
        finally:
            server_db.DB_PATH = orig_db_path
            server_app.PROCESSED_DIR = orig_processed_dir


if __name__ == "__main__":
    test_hud_bgr_and_ascii()
    test_streamlined_server_security_and_cleanup()
    print("\n=== TẤT CẢ KIỂM THỬ SERVER & HUD ĐẠT CHUẨN 100%! ===")
