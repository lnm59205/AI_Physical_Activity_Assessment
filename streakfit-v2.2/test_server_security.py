import os
import unittest
from unittest.mock import patch
from starlette.websockets import WebSocketDisconnect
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


class LiveSecurity(unittest.TestCase):
    def test_live_access(self):
        client = TestClient(app)
        with patch("server.app.BiomechanicsEngine") as engine:
            for origin in ("https://external.example", "http://localhost.evil", "null"):
                with self.assertRaises(WebSocketDisconnect) as denied:
                    with client.websocket_connect("/ws/live", headers={"origin": origin}):
                        self.fail("External origin accepted")
                self.assertEqual(denied.exception.code, 1008)
            with patch("server.app.WebSocket.client", new=type("Peer", (), {"host": "192.0.2.1"})()):
                with self.assertRaises(WebSocketDisconnect) as denied:
                    with client.websocket_connect("/ws/live"):
                        self.fail("Remote client accepted")
                self.assertEqual(denied.exception.code, 1008)
            engine.assert_not_called()
            for origin in ("", "http://localhost:8000", "https://127.0.0.1"):
                with client.websocket_connect("/ws/live", headers={"origin": origin}):
                    pass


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
                ("POST", "/api/auth/login"),
                ("GET", "/api/settings/smtp-config"),
                ("GET", "/api/admin/events"),
                ("POST", "/api/auth/verify-email"),
                ("POST", "/api/auth/resend-otp"),
                ("POST", "/api/ai/generate-assessment"),
            ]:
                resp = client.request(method, path)
                assert resp.status_code == 410, f"Expected 410 for {method} {path}, got {resp.status_code}"

            for path, methods in server_app._DISABLED_ROUTES:
                for method in methods:
                    assert client.request(method, path.replace("{event_id}", "1")).status_code == 410

            history = "/api/user/workout-history"
            remote = TestClient(app, client=("192.0.2.1", 1234))
            assert remote.get(history).status_code == 403
            result = client.post("/api/plans/select", json={"user_id": None, "plan_id": "strength"}).json()
            assert result["success"] and len(result["user_state"]["active_plan"]["days"]) == 30
            uid = server_db.get_user_by_email("demo")["id"]
            assert result["user_state"]["user"]["id"] == uid
            assert "password_hash" not in result["user_state"]["user"]
            day_url = "/api/plans/select-day"
            assert client.post(day_url, json={"day": 31}).status_code == 422
            state = client.post(day_url, json={"user_id": uid, "day": 30}).json()["user_state"]
            assert state["active_plan"]["current_day"] == 30
            step = state["circuit"]["steps"][0]
            session = {"exercise": step["exercise"], "reps": 5, "already_logged_reps": 2,
                       "circuit_step": step["id"], "form_score": 85, "invalid_reps": 1}
            saved = client.post("/api/end-workout", json=session).json()
            assert saved["success"] and saved["day"] == 30
            assert saved["user_state"]["user"]["daily_completed"] == state["user"]["daily_completed"] + 3
            rows = client.get(history + "?user_id=&email=&limit=1").json()["workouts"]
            assert len(rows) == 1 and rows[0]["user_id"] == uid and rows[0]["reps"] == 5
            assert client.get(history + "?user_id=99999").status_code == 404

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
    LiveSecurity("test_live_access").debug()
    test_hud_bgr_and_ascii()
    test_streamlined_server_security_and_cleanup()
    print("\n=== TẤT CẢ KIỂM THỬ SERVER & HUD ĐẠT CHUẨN 100%! ===")
