"""Run local acceptance checks from any working directory."""
import os
import re
from html.parser import HTMLParser
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent
REPORT = ROOT / "docs/acceptance/offline_readiness_report.md"
ROUTES = ("/", "/demo", "/annotate", "/api/exercises")


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


class Resources(HTMLParser):
    def __init__(self):
        super().__init__()
        self.external = []
        self.in_style = False

    def check(self, url):
        if re.match(r"^(?:https?:|//)", url.strip().replace(chr(92), "/"), re.I):
            self.external.append(url.strip())

    def css(self, source):
        # Consume quoted display strings separately from imports and URL functions.
        tokens = r"""(?:@import\s+|url\s*\(\s*)(?:"([^"]*)"|'([^']*)'|([^\s;)]+))|"[^"]*"|'[^']*'"""
        for match in re.finditer(tokens, re.sub(r"/\*.*?\*/", "", source, flags=re.S), re.I):
            self.check(next((v for v in match.groups() if v), ""))

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.in_style = tag == "style"
        self.css(a.get("style") or "")
        if tag in ("script", "img", "source", "link"):
            self.check(a.get("href" if tag == "link" else "src") or "")
            for candidate in (a.get("srcset") or a.get("imagesrcset") or "").split(","):
                self.check(candidate)

    def handle_data(self, data):
        if self.in_style:
            self.css(data)

    def handle_endtag(self, tag):
        if tag == "style":
            self.in_style = False


def scan_public(folder):
    files = sorted(p for p in folder.rglob("*") if p.suffix.lower() in (".html", ".css"))
    require(files, f"No HTML/CSS in {folder}")
    errors = []
    for path in files:
        parser = Resources()
        source = path.read_text(encoding="utf-8-sig")
        if path.suffix.lower() == ".css":
            parser.css(source)
        else:
            parser.feed(source)
            parser.close()
        errors.extend(f"{path.name}: {url}" for url in parser.external)
    require(not errors, "\n".join(errors))
    return len(files)


def check_api():
    from fastapi.testclient import TestClient
    with TemporaryDirectory() as tmp:
        path = str(Path(tmp) / "acceptance.db")
        # database initializes on first import. Discovery may already have loaded it.
        with patch.dict(os.environ, STREAKFIT_DB_PATH=path):
            import server.database as db
            import server.app as server
        with patch.dict(os.environ, STREAKFIT_DB_PATH=path), patch.object(server, "PROCESSED_DIR", tmp):
            db.init_db()
            with TestClient(server.app, follow_redirects=False) as client:
                def request(route, body=None):
                    res = client.get(route) if body is None else client.post(route, json=body)
                    require(res.status_code == 200, f"{route} HTTP {res.status_code}")
                    if route.startswith("/api/"):
                        return res.json()
                    require("text/html" in res.headers["content-type"], route)

                for route in ROUTES:
                    payload = request(route)
                require(payload.get("exercises"), "Empty exercise list")
                history = "/api/user/workout-history?limit=100"
                plan = request("/api/plans/select", {"plan_id": "strength", "user_id": None})
                require(plan["success"], "Plan selection failed")
                uid = plan["user_state"]["user"]["id"]
                seeded = {row["id"] for row in request(history)["workouts"]}
                state = request("/api/plans/select-day", {"day": 2, "user_id": uid})["user_state"]
                require(state["active_plan"]["current_day"] == 2, "Wrong day")
                step = state["circuit"]["steps"][0]
                saved = request("/api/end-workout", dict(exercise=step["exercise"], reps=5,
                                circuit_step=step["id"], form_score=85, invalid_reps=1))
                require(saved["success"] and saved["day"] == 2, "Workout not saved")
                rows = [row for row in request(history)["workouts"] if row["id"] not in seeded]
                require(len(rows) == 1 and rows[0]["user_id"] == uid and rows[0]["reps"] == 5
                        and rows[0]["exercise"] == step["exercise"], "Unexpected history")


def benchmark():
    import cv2
    from core_ai.engine import BiomechanicsEngine
    clip = next(iter(sorted((ROOT / "research_data/cfrep_sources").glob("squat*.mp4"))), None)
    require(clip, "Missing local squat clip")
    cap = cv2.VideoCapture(str(clip))
    try:
        fps = cap.get(cv2.CAP_PROP_FPS)
        require(cap.isOpened() and fps > 0, f"Cannot decode {clip}")
        engine = BiomechanicsEngine(exercise_type="squat", complexity=1, use_filter=True)
        try:
            visible = count = 0
            start = perf_counter()
            for i in range(30):
                ok, frame = cap.read()
                if not ok:
                    break
                packet = engine.process_bgr_frame(frame, timestamp=1 + i / fps)
                visible += int(packet["person_visible"])
                count += 1
            elapsed = perf_counter() - start
        finally:
            engine.close()
    finally:
        cap.release()
    require(visible, f"No person detected in {clip}")
    return (f"`{clip.name}` · {count} khung hình trong {elapsed:.3f} s · "
            f"**{count / elapsed:.2f} FPS** · nhận diện người ở {visible}/{count} khung hình.")


def main():
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    lines = ["# Kiểm tra offline StreakFit v2.2", ""]
    try:
        n = scan_public(ROOT / "public")
        lines.append(f"- PASS · {n} tệp HTML/CSS không tham chiếu tài nguyên ngoài qua thẻ hoặc CSS đã kiểm tra.")
        check_api()
        lines.append(f"- PASS · HTTP 200 cho {', '.join(ROUTES)} qua TestClient.")
        lines.append("- PASS · SQLite tạm, chọn strength → ngày 2 → kết thúc → lịch sử ghi đúng 5 lần.")
        lines.append("- PASS · BiomechanicsEngine · " + benchmark())
        lines.extend(["", "Tốc độ gồm giải mã và phân tích, không tính khởi tạo mô hình. "
                      "Chưa kiểm tra yêu cầu mạng động của JavaScript trong trình duyệt ngắt mạng."])
    except Exception as exc:
        lines.append(f"- FAIL · {exc}")
        raise
    finally:
        REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(REPORT)


if __name__ == "__main__":
    main()
