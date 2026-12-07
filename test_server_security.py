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
from server.ai_coach import generate_ai_fitness_plan
from server.gamification import end_workout_session, load_user_state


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


def test_backend_security_and_gamification():
    print("2. Kiểm tra Bảo mật API, Token, Path Traversal & Chống cộng đúp Rep (Isolated DB + Mock SMTP)...")
    os.environ["GROQ_API_KEY"] = ""
    orig_db_path = server_db.DB_PATH
    orig_send_email = server_app.send_real_email
    sent_emails = []

    def _mock_send_email(recipient_email, code, action="register"):
        sent_emails.append({"to": recipient_email, "action": action})
        return {"sent": False, "reason": "mocked_in_unit_test"}

    with tempfile.TemporaryDirectory() as tmpdir:
        server_db.DB_PATH = os.path.join(tmpdir, "test_streak_fit.db")
        server_app.send_real_email = _mock_send_email
        try:
            server_db.init_db()
            client = TestClient(app)

            # Unauthenticated admin route -> 401
            r1 = client.get("/api/settings/smtp-config?email=admin@streak.fit")
            assert r1.status_code == 401, f"Expected 401, got {r1.status_code}"

            # /api/user-state must not leak password_hash
            r_state = client.get("/api/user-state")
            assert r_state.status_code == 200
            assert "password_hash" not in r_state.json().get("user", {}), "password_hash leaked in /api/user-state!"

            # Demo athlete login -> token present, no password_hash, 403 on admin route
            r_demo = client.post("/api/auth/login", json={"email": "demo@streak.fit", "password": "streakfit123"})
            assert r_demo.status_code == 200, r_demo.text
            demo_data = r_demo.json()
            assert "token" in demo_data
            assert "password_hash" not in demo_data["user"]
            assert "password_hash" not in demo_data["user_state"]["user"]

            r2 = client.get("/api/admin/events", headers={"Authorization": f"Bearer {demo_data['token']}"})
            assert r2.status_code == 403, f"Expected 403, got {r2.status_code}"

            # Admin login -> 200 on admin route
            r_adm = client.post("/api/auth/login", json={"email": "admin@streak.fit", "password": "streakfit123"})
            assert r_adm.status_code == 200, r_adm.text
            adm_data = r_adm.json()
            assert "token" in adm_data and "password_hash" not in adm_data["user"]
            r3 = client.get("/api/admin/system-stats", headers={"Authorization": f"Bearer {adm_data['token']}"})
            assert r3.status_code == 200, f"Expected 200, got {r3.status_code}"

            # Forgot password for admin must not leak simulated_otp (and must use mocked SMTP, not send real mail)
            r_fp = client.post("/api/auth/forgot-password-request", json={"email": "admin@streak.fit"})
            assert r_fp.status_code == 200 and r_fp.json().get("simulated_otp") is None
            assert len(sent_emails) == 1 and sent_emails[0]["to"] == "admin@streak.fit"

            # Path traversal blocked -> 400
            r4 = client.post("/api/analyze-benchmark", json={"rel_path": "../../server/app.py", "exercise": "squat"})
            assert r4.status_code == 400, f"Expected 400, got {r4.status_code}"

            # Upload invalid extension -> 400
            r5 = client.post("/api/upload-video", files={"file": ("evil.txt", b"hello", "text/plain")}, data={"exercise": "squat"})
            assert r5.status_code == 400, f"Expected 400, got {r5.status_code}"

            # Double-counting prevention
            uid = demo_data["user"]["id"]
            before_daily = load_user_state(user_id=uid)["user"]["daily_completed"]
            after_state = end_workout_session(elo_gain=10, user_id=uid, exercise="squat", reps=10, already_logged_reps=10)
            assert after_state["user"]["daily_completed"] == before_daily, (
                f"Double counted: {before_daily} -> {after_state['user']['daily_completed']}"
            )

            # AI Coach fast fallback
            t0 = time.perf_counter()
            plan = generate_ai_fitness_plan(25, 175, 68, "male", 4, "strength")
            dt_ms = (time.perf_counter() - t0) * 1000.0
            assert plan["source"] == "rule_based_fallback" and dt_ms < 50.0
            print(f"   [OK] Bảo mật API, chống cộng đúp Rep & AI Fallback ({dt_ms:.2f}ms) PASS 100%!")
        finally:
            server_db.DB_PATH = orig_db_path
            server_app.send_real_email = orig_send_email


if __name__ == "__main__":
    test_hud_bgr_and_ascii()
    test_backend_security_and_gamification()
    print("\n=== TẤT CẢ KIỂM THỬ SERVER & HUD ĐẠT CHUẨN 100%! ===")
