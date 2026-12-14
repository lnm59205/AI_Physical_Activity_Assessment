import os
import sqlite3
import hashlib
import hmac
import time
import secrets

DB_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "database")
DB_PATH = os.path.join(DB_DIR, "streak_fit.db")
_LEGACY_STATIC_SALT = "streak_fit_biomechanics_salt_2026"


def get_db():
    os.makedirs(DB_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("ascii"), 100_000)
    return f"pbkdf2_sha256${salt}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    if not stored_hash:
        return False
    if stored_hash.startswith("pbkdf2_sha256$"):
        try:
            _, salt, hex_dk = stored_hash.split("$", 2)
            dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("ascii"), 100_000)
            return hmac.compare_digest(dk.hex(), hex_dk)
        except Exception:
            return False
    legacy = hashlib.sha256((password + _LEGACY_STATIC_SALT).encode("utf-8")).hexdigest()
    return hmac.compare_digest(legacy, stored_hash)

# ================= RANK TIERS SYSTEM =================
RANK_TIERS = [
    {
        "id": "recruit",
        "name": "Recruit Tier",
        "name_vi": "Hạng Tân Binh",
        "name_zh": "新兵段位",
        "name_ja": "ルーキー級",
        "min_elo": 0,
        "max_elo": 299,
        "icon": "shield_person",
        "badge_color": "#94a3b8",
        "bg_gradient": "from-slate-600 to-slate-800",
        "criteria": "Starting baseline. Master fundamental movement forms and stability.",
        "criteria_vi": "Khởi đầu rèn luyện. Làm quen form chuyển động cơ bản và thăng bằng.",
        "criteria_zh": "初始基线。掌握基础动作与身体平衡。",
        "criteria_ja": "初期基準。基礎動作とバランスの習得。"
    },
    {
        "id": "bronze",
        "name": "Bronze Tier",
        "name_vi": "Hạng Đồng",
        "name_zh": "青铜段位",
        "name_ja": "ブロンズ級",
        "min_elo": 300,
        "max_elo": 599,
        "icon": "military_tech",
        "badge_color": "#cd7f32",
        "bg_gradient": "from-amber-700 to-amber-900",
        "criteria": "Consistent depth and cadence with >75% form accuracy.",
        "criteria_vi": "Độ sâu và nhịp độ ổn định, độ chuẩn form > 75%.",
        "criteria_zh": "动作深度与节奏稳定，动作准确率 > 75%。",
        "criteria_ja": "深さとテンポが安定、フォーム精度 75% 超。"
    },
    {
        "id": "silver",
        "name": "Silver Tier",
        "name_vi": "Hạng Bạc",
        "name_zh": "白银段位",
        "name_ja": "シルバー級",
        "min_elo": 600,
        "max_elo": 999,
        "icon": "award_star",
        "badge_color": "#cbd5e1",
        "bg_gradient": "from-slate-400 to-slate-600",
        "criteria": "Solid core stability and controlled eccentric/concentric phases.",
        "criteria_vi": "Trọng tâm vững chắc, kiểm soát tốt giai đoạn hạ và nâng người.",
        "criteria_zh": "核心稳定，离心与向心控制良好。",
        "criteria_ja": "体幹の安定、エキセントリック・コンセントリック動作の制御。"
    },
    {
        "id": "gold",
        "name": "Gold Tier",
        "name_vi": "Hạng Vàng",
        "name_zh": "黄金段位",
        "name_ja": "ゴールド級",
        "min_elo": 1000,
        "max_elo": 1499,
        "icon": "workspace_premium",
        "badge_color": "#eab308",
        "bg_gradient": "from-yellow-500 to-amber-600",
        "criteria": "Clinical joint angles (femur parallel, spine neutral) under fatigue.",
        "criteria_vi": "Góc khớp chuẩn xác (đùi song song sàn, lưng thẳng) ngay cả khi mỏi.",
        "criteria_zh": "精准关节角度（大腿平行、脊柱中立），疲劳状态下依然标准。",
        "criteria_ja": "関節角度の正確性（大腿水平、背骨直立）、疲労時も維持。"
    },
    {
        "id": "platinum",
        "name": "Platinum Tier",
        "name_vi": "Bạch Kim",
        "name_zh": "铂金段位",
        "name_ja": "プラチナ級",
        "min_elo": 1500,
        "max_elo": 1999,
        "icon": "diamond",
        "badge_color": "#06b6d4",
        "bg_gradient": "from-cyan-500 to-blue-600",
        "criteria": "Elite athletic execution with sustained power tempo and zero false reps.",
        "criteria_vi": "Kỹ thuật vận động viên đỉnh cao, giữ nhịp bùng nổ, không lỗi kỹ thuật.",
        "criteria_zh": "精英运动员水平，持续爆发节奏，零失误动作。",
        "criteria_ja": "エリート選手レベル、ハイテンポ維持、無効レップゼロ。"
    },
    {
        "id": "diamond",
        "name": "Diamond Tier",
        "name_vi": "Kim Cương",
        "name_zh": "钻石段位",
        "name_ja": "ダイヤモンド級",
        "min_elo": 2000,
        "max_elo": 2499,
        "icon": "stars",
        "badge_color": "#3b82f6",
        "bg_gradient": "from-blue-500 to-indigo-600",
        "criteria": "Flawless biomechanical efficiency across all movement disciplines.",
        "criteria_vi": "Hiệu suất sinh cơ học hoàn hảo trên tất cả các bài tập.",
        "criteria_zh": "所有动作领域的完美生物力学校准与效率。",
        "criteria_ja": "全種目で完璧なバイオメカニクス効率と姿勢制御。"
    },
    {
        "id": "titan",
        "name": "Grandmaster Titan",
        "name_vi": "Đại Kiện Tướng",
        "name_zh": "大师巅峰",
        "name_ja": "グランドマスター",
        "min_elo": 2500,
        "max_elo": 99999,
        "icon": "trophy",
        "badge_color": "#a855f7",
        "bg_gradient": "from-purple-500 to-pink-600",
        "criteria": "Apex physical mastery. Top 0.1% worldwide biomechanics leaderboard.",
        "criteria_vi": "Đỉnh cao thể lực toàn diện. Top 0.1% bảng xếp hạng thể chất toàn cầu.",
        "criteria_zh": "巅峰运动大师。全球生物力学排行榜前 0.1%。",
        "criteria_ja": "究極の身体能力。世界バイオメカニクスリーダーボード上位 0.1%。"
    }
]

def calculate_rank_tier(elo: int):
    for i, tier in enumerate(RANK_TIERS):
        if tier["min_elo"] <= elo <= tier["max_elo"]:
            if i + 1 < len(RANK_TIERS):
                next_tier = RANK_TIERS[i+1]["name"]
                elo_needed = max(0, RANK_TIERS[i+1]["min_elo"] - elo)
                next_tier_elo = RANK_TIERS[i+1]["min_elo"]
            else:
                next_tier = "Apex Maximum"
                elo_needed = 0
                next_tier_elo = tier["min_elo"]
            return tier["name"], next_tier, elo_needed, tier["min_elo"], next_tier_elo, tier["id"]
    return RANK_TIERS[0]["name"], RANK_TIERS[1]["name"], 300, 0, 300, "recruit"

def get_all_rank_tiers():
    return RANK_TIERS

def init_db():
    conn = get_db()
    cursor = conn.cursor()

    # 1. Users table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            callsign TEXT,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            is_verified INTEGER DEFAULT 0,
            elo INTEGER DEFAULT 0,
            tier TEXT DEFAULT 'Recruit Tier',
            next_tier TEXT DEFAULT 'Bronze Tier',
            elo_needed INTEGER DEFAULT 300,
            streak_days INTEGER DEFAULT 0,
            personal_best_streak INTEGER DEFAULT 0,
            streak_freezes INTEGER DEFAULT 1,
            max_freezes INTEGER DEFAULT 2,
            alert_enabled INTEGER DEFAULT 1,
            alert_time TEXT DEFAULT '20:00',
            daily_objective INTEGER DEFAULT 30,
            daily_completed INTEGER DEFAULT 0,
            primary_focus TEXT DEFAULT 'strength',
            voice_enabled INTEGER DEFAULT 1,
            voice_lang TEXT DEFAULT 'en-US',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # 2. OTP Codes table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS otp_codes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT NOT NULL,
            code TEXT NOT NULL,
            action TEXT NOT NULL,
            created_at REAL NOT NULL,
            expires_at REAL NOT NULL,
            used INTEGER DEFAULT 0
        )
    """)

    # 3. Workouts table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS workouts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            exercise TEXT NOT NULL,
            reps INTEGER DEFAULT 0,
            invalid_reps INTEGER DEFAULT 0,
            form_score REAL DEFAULT 0.0,
            calories REAL DEFAULT 0.0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()

    # Ensure all migration columns exist in users table
    columns_to_add = [
        ("role", "TEXT DEFAULT 'athlete'"),
        ("age", "INTEGER DEFAULT 24"),
        ("height_cm", "REAL DEFAULT 172.0"),
        ("weight_kg", "REAL DEFAULT 65.0"),
        ("gender", "TEXT DEFAULT 'male'"),
        ("days_per_week", "INTEGER DEFAULT 4"),
        ("fitness_goal", "TEXT DEFAULT 'strength'"),
        ("ai_assessment", "TEXT DEFAULT ''"),
        ("custom_circuit_json", "TEXT DEFAULT ''"),
        ("avatar", "TEXT DEFAULT ''")
    ]
    cursor.execute("PRAGMA table_info(users)")
    existing_cols = [c[1] for c in cursor.fetchall()]
    for col_name, col_def in columns_to_add:
        if col_name not in existing_cols:
            try:
                cursor.execute(f"ALTER TABLE users ADD COLUMN {col_name} {col_def}")
            except Exception:
                pass
    conn.commit()

    # 4. Events table (Admin-configurable Competitions & Challenges)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            exercise TEXT DEFAULT 'all',
            target_reps INTEGER DEFAULT 100,
            min_form_score REAL DEFAULT 80.0,
            reward_elo INTEGER DEFAULT 200,
            reward_xp INTEGER DEFAULT 500,
            badge_icon TEXT DEFAULT 'military_tech',
            start_date TEXT NOT NULL,
            end_date TEXT NOT NULL,
            is_active INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()

    # Seed initial events if table is empty
    cursor.execute("SELECT COUNT(*) FROM events")
    if cursor.fetchone()[0] == 0:
        cursor.execute("""
            INSERT INTO events (title, description, exercise, target_reps, min_form_score, reward_elo, reward_xp, badge_icon, start_date, end_date, is_active)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
        """, (
            "Giải Đấu Squat Chuẩn Động Học Mùa Thu",
            "Thực hiện 150 lần Squat đúng góc đùi song song sàn (độ sâu ≤ 95°). Nhận thưởng ELO và XP vinh danh toàn hệ thống.",
            "squat", 150, 85.0, 250, 500, "trophy", "2026-10-01", "2026-10-15"
        ))
        cursor.execute("""
            INSERT INTO events (title, description, exercise, target_reps, min_form_score, reward_elo, reward_xp, badge_icon, start_date, end_date, is_active)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
        """, (
            "Thử Thách Khóa Trục Cột Sống Hít Đất",
            "100 lần Push-up với góc thân người đạt chuẩn plank (≥ 145°), duy trì nhịp độ ổn định và hít thở đều đặn.",
            "pushup", 100, 80.0, 200, 400, "military_tech", "2026-10-01", "2026-10-12"
        ))
        cursor.execute("""
            INSERT INTO events (title, description, exercise, target_reps, min_form_score, reward_elo, reward_xp, badge_icon, start_date, end_date, is_active)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
        """, (
            "Chiến Dịch Siêu Cấp Calisthenics Titan",
            "Tích lũy 300 reps tổng hợp các bài tập trong tuần. Mở khóa huy hiệu Kim Cương & Titan danh giá.",
            "all", 300, 85.0, 350, 800, "diamond", "2026-10-01", "2026-10-25"
        ))
        conn.commit()

    # 5. User Events Participation table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            event_id INTEGER NOT NULL,
            progress_reps INTEGER DEFAULT 0,
            form_score REAL DEFAULT 0.0,
            is_completed INTEGER DEFAULT 0,
            joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            completed_at TIMESTAMP,
            UNIQUE(user_id, event_id)
        )
    """)
    conn.commit()

    # Seed dedicated Administrator account
    cursor.execute("SELECT id FROM users WHERE email IN ('admin', 'admin@streak.fit')")
    admin_user = cursor.fetchone()
    if not admin_user:
        cursor.execute("""
            INSERT INTO users (
                name, callsign, email, password_hash, is_verified, elo, tier, 
                next_tier, elo_needed, streak_days, personal_best_streak, 
                streak_freezes, max_freezes, alert_enabled, alert_time, 
                daily_objective, daily_completed, primary_focus, role
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            "Administrator", "AD", "admin@streak.fit", hash_password("streakfit123"), 1,
            2800, "Grandmaster Titan", "Apex Maximum", 0, 0, 0, 2, 2, 1, "20:00",
            30, 0, "strength", "admin"
        ))
        conn.commit()
    else:
        cursor.execute(
            "UPDATE users SET role = 'admin', is_verified = 1 WHERE id = ?",
            (admin_user["id"],),
        )
        conn.commit()

    # Seed Demo Athlete account (demo@streak.fit / streakfit123) only on first run (or when RESET_DEMO_ON_START=1)
    cursor.execute("SELECT id FROM users WHERE email IN ('demo', 'demo@streak.fit')")
    demo_user = cursor.fetchone()
    if not demo_user:
        cursor.execute("""
            INSERT INTO users (
                name, callsign, email, password_hash, is_verified, elo, tier, 
                next_tier, elo_needed, streak_days, personal_best_streak, 
                streak_freezes, max_freezes, alert_enabled, alert_time, 
                daily_objective, daily_completed, primary_focus, role,
                age, height_cm, weight_kg, gender, fitness_goal, ai_assessment
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            "Vận Động Viên Demo (Pro)", "DM", "demo@streak.fit", hash_password("streakfit123"), 1,
            2450, "Diamond Tier", "Grandmaster Titan", 50, 18, 25, 2, 2, 1, "20:00",
            40, 28, "strength", "athlete",
            25, 175.0, 68.0, "male", "strength",
            "Chỉ số BMI chuẩn 22.2. Khớp gối và cột sống linh hoạt tốt. Khuyến nghị duy trì cường độ bùng nổ 4-5 buổi/tuần."
        ))
        conn.commit()
        demo_id = cursor.lastrowid
    else:
        demo_id = demo_user["id"]
        if os.environ.get("RESET_DEMO_ON_START") == "1":
            cursor.execute("""
                UPDATE users SET name = 'Vận Động Viên Demo (Pro)', callsign = 'DM',
                password_hash = ?, elo = 2450, tier = 'Diamond Tier', next_tier = 'Grandmaster Titan',
                elo_needed = 50, streak_days = 18, personal_best_streak = 25, streak_freezes = 2,
                daily_objective = 40, daily_completed = 28, role = 'athlete', is_verified = 1,
                age = 25, height_cm = 175.0, weight_kg = 68.0, gender = 'male', fitness_goal = 'strength',
                ai_assessment = 'Chỉ số BMI chuẩn 22.2. Khớp gối và cột sống linh hoạt tốt. Khuyến nghị duy trì cường độ bùng nổ 4-5 buổi/tuần.'
                WHERE id = ?
            """, (hash_password("streakfit123"), demo_id))
            conn.commit()

    # Pre-populate sample workouts for Demo account if fewer than 5 records exist
    cursor.execute("SELECT COUNT(*) FROM workouts WHERE user_id = ?", (demo_id,))
    demo_workout_count = cursor.fetchone()[0]
    if demo_workout_count < 5:
        sample_sessions = [
            ("squat", 35, 1, 96.5, 125.0, "2026-10-02 09:15:00"),
            ("pushup", 25, 0, 94.2, 90.0, "2026-10-02 09:30:00"),
            ("squat", 40, 2, 97.0, 140.0, "2026-10-01 18:20:00"),
            ("pushup", 30, 1, 95.5, 105.0, "2026-10-01 18:40:00"),
            ("squat", 30, 0, 95.0, 110.0, "2026-09-30 08:10:00"),
            ("pushup", 22, 1, 93.0, 80.0, "2026-09-29 19:15:00"),
            ("squat", 45, 1, 98.2, 155.0, "2026-09-28 07:45:00"),
            ("pushup", 28, 0, 96.0, 100.0, "2026-09-27 18:00:00"),
            ("squat", 35, 1, 95.5, 120.0, "2026-09-26 09:00:00"),
            ("squat", 50, 0, 98.5, 175.0, "2026-09-25 17:30:00"),
            ("pushup", 35, 2, 94.0, 120.0, "2026-09-24 18:15:00"),
            ("squat", 38, 1, 96.8, 130.0, "2026-09-23 08:30:00"),
        ]
        for ex, reps, inv, form, cal, dt in sample_sessions:
            cursor.execute("""
                INSERT INTO workouts (user_id, exercise, reps, invalid_reps, form_score, calories, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (demo_id, ex, reps, inv, form, cal, dt))
        conn.commit()

    # Seed demo user participation in active events
    if demo_id:
        cursor.execute("SELECT COUNT(*) FROM user_events WHERE user_id = ?", (demo_id,))
        if cursor.fetchone()[0] == 0:
            cursor.execute("""
                INSERT OR IGNORE INTO user_events (user_id, event_id, progress_reps, form_score, is_completed, joined_at)
                VALUES (?, 1, 85, 96.2, 0, '2026-10-02 08:00:00')
            """, (demo_id,))
            cursor.execute("""
                INSERT OR IGNORE INTO user_events (user_id, event_id, progress_reps, form_score, is_completed, joined_at)
                VALUES (?, 2, 45, 94.8, 0, '2026-10-03 09:30:00')
            """, (demo_id,))
            conn.commit()

    conn.close()

# Initialize DB on load
init_db()

# ================= AUTH & USER CRUD =================

def _enrich_user_dict(row):
    if not row:
        return None
    u = dict(row)
    email = u.get("email", "").lower()
    role = u.get("role", "athlete")
    u["is_admin"] = bool(role == "admin" or email in ("admin", "admin@streak.fit") or u.get("name") == "Administrator")
    return u

def get_user_by_email(email: str):
    conn = get_db()
    cursor = conn.cursor()
    clean_email = email.strip().lower()
    if clean_email in ("admin", "admin@streak.fit"):
        cursor.execute("SELECT * FROM users WHERE email IN ('admin', 'admin@streak.fit') ORDER BY id ASC LIMIT 1")
    elif clean_email in ("demo", "demo@streak.fit"):
        cursor.execute("SELECT * FROM users WHERE email IN ('demo', 'demo@streak.fit') ORDER BY id ASC LIMIT 1")
    else:
        cursor.execute("SELECT * FROM users WHERE email = ?", (clean_email,))
    row = cursor.fetchone()
    conn.close()
    return _enrich_user_dict(row)

def get_user_by_id(user_id: int):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
    row = cursor.fetchone()
    conn.close()
    return _enrich_user_dict(row)

def create_unverified_user(name: str, email: str, password: str, focus: str = "strength"):
    conn = get_db()
    cursor = conn.cursor()
    email_clean = email.strip().lower()
    
    # Check if already exists
    cursor.execute("SELECT * FROM users WHERE email = ?", (email_clean,))
    existing = cursor.fetchone()
    if existing:
        if existing["is_verified"] == 1:
            conn.close()
            return None, "Email is already registered. Please sign in."
        else:
            # Update password and name for unverified user
            callsign = "".join([part[0].upper() for part in name.strip().split()][:2]) or "AT"
            cursor.execute("""
                UPDATE users SET name = ?, callsign = ?, password_hash = ?, primary_focus = ?
                WHERE email = ?
            """, (name, callsign, hash_password(password), focus, email_clean))
            conn.commit()
            conn.close()
            return existing["id"], None

    callsign = "".join([part[0].upper() for part in name.strip().split()][:2]) or "AT"
    cursor.execute("""
        INSERT INTO users (
            name, callsign, email, password_hash, is_verified, 
            elo, tier, next_tier, elo_needed, streak_days, personal_best_streak, 
            streak_freezes, max_freezes, alert_enabled, alert_time, 
            daily_objective, daily_completed, primary_focus
        )
        VALUES (?, ?, ?, ?, 0, 0, 'Recruit Tier', 'Bronze Tier', 300, 0, 0, 1, 2, 1, '20:00', 30, 0, ?)
    """, (name, callsign, email_clean, hash_password(password), focus))
    conn.commit()
    user_id = cursor.lastrowid
    conn.close()
    return user_id, None

def generate_otp(email: str, action: str = "register") -> str:
    """Generate 6-digit OTP code valid for 10 minutes."""
    code = f"{secrets.randbelow(900000) + 100000}"
    now = time.time()
    expires = now + 600  # 10 minutes

    conn = get_db()
    cursor = conn.cursor()
    # Mark old codes as used
    cursor.execute("UPDATE otp_codes SET used = 1 WHERE email = ? AND action = ?", (email.strip().lower(), action))
    cursor.execute("""
        INSERT INTO otp_codes (email, code, action, created_at, expires_at, used)
        VALUES (?, ?, ?, ?, ?, 0)
    """, (email.strip().lower(), code, action, now, expires))
    conn.commit()
    conn.close()
    return code

def verify_otp(email: str, code: str, action: str = "register") -> bool:
    conn = get_db()
    cursor = conn.cursor()
    now = time.time()
    cursor.execute("""
        SELECT * FROM otp_codes 
        WHERE email = ? AND code = ? AND action = ? AND used = 0 AND expires_at > ?
        ORDER BY id DESC LIMIT 1
    """, (email.strip().lower(), code.strip(), action, now))
    row = cursor.fetchone()
    if row:
        cursor.execute("UPDATE otp_codes SET used = 1 WHERE id = ?", (row["id"],))
        if action == "register":
            cursor.execute("UPDATE users SET is_verified = 1 WHERE email = ?", (email.strip().lower(),))
        conn.commit()
        conn.close()
        return True
    conn.close()
    return False

def reset_password_with_otp(email: str, code: str, new_password: str) -> bool:
    if not verify_otp(email, code, action="forgot_password"):
        return False
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET password_hash = ? WHERE email = ?", 
                   (hash_password(new_password), email.strip().lower()))
    conn.commit()
    conn.close()
    return True

def verify_login(email: str, password: str):
    user = get_user_by_email(email)
    if not user:
        return None, "Athlete credentials not found."
    if user["is_verified"] != 1:
        return None, "Email address has not been verified yet. Please enter your verification code."

    if not verify_password(password, user["password_hash"]):
        return None, "Invalid Biometric Passkey / Password."

    # Transparently upgrade legacy SHA-256 password hash to PBKDF2-SHA256
    if not user["password_hash"].startswith("pbkdf2_sha256$"):
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("UPDATE users SET password_hash = ? WHERE id = ?", (hash_password(password), user["id"]))
        conn.commit()
        conn.close()
        user = get_user_by_id(user["id"])

    return user, None

def update_user_profile(user_id: int, updates: dict):
    conn = get_db()
    cursor = conn.cursor()
    allowed_fields = [
        "name", "callsign", "alert_enabled", "alert_time", "daily_objective",
        "daily_completed", "elo", "tier", "next_tier", "elo_needed", "streak_days",
        "streak_freezes", "primary_focus", "voice_enabled", "voice_lang",
        "age", "height_cm", "weight_kg", "gender", "days_per_week",
        "fitness_goal", "ai_assessment", "custom_circuit_json", "avatar"
    ]
    set_clauses = []
    values = []
    for k, v in updates.items():
        if k in allowed_fields:
            set_clauses.append(f"{k} = ?")
            values.append(v)
    if set_clauses:
        values.append(user_id)
        cursor.execute(f"UPDATE users SET {', '.join(set_clauses)} WHERE id = ?", tuple(values))
        conn.commit()
    conn.close()
    return get_user_by_id(user_id)

def change_user_password(user_id: int, old_pass: str, new_pass: str):
    user = get_user_by_id(user_id)
    if not user:
        return False, "User not found"
    if not verify_password(old_pass, user["password_hash"]):
        return False, "Current password does not match"
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET password_hash = ? WHERE id = ?", (hash_password(new_pass), user_id))
    conn.commit()
    conn.close()
    return True, "Password updated successfully"

# ================= REAL-TIME WORKOUTS & ACTIVITY HEATMAP =================

def log_workout_session_db(user_id: int, exercise: str, reps: int, invalid_reps: int = 0, form_score: float = 0.0, calories: float = 0.0):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO workouts (user_id, exercise, reps, invalid_reps, form_score, calories, created_at)
        VALUES (?, ?, ?, ?, ?, ?, datetime('now'))
    """, (user_id, exercise, reps, invalid_reps, form_score, calories))
    conn.commit()
    conn.close()

def get_user_workouts(user_id: int, limit: int = 15):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, user_id, exercise, reps, invalid_reps, form_score, calories, created_at
        FROM workouts
        WHERE user_id = ?
        ORDER BY created_at DESC
        LIMIT ?
    """, (user_id, limit))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_user_monthly_activity(user_id: int, year: int, month: int):
    """
    Returns day-by-day workout aggregation for the specified month.
    Categories:
      - 'rest': 0 reps (Không tập)
      - 'active': 1-49 reps (Có tập)
      - 'intense': 50+ reps (50+ Tập nhiều)
    """
    conn = get_db()
    cursor = conn.cursor()
    month_str = f"{year:04d}-{month:02d}"
    cursor.execute("""
        SELECT strftime('%Y-%m-%d', created_at) as day_date,
               SUM(reps) as total_reps,
               COUNT(id) as sessions_count,
               AVG(form_score) as avg_form
        FROM workouts
        WHERE user_id = ? AND strftime('%Y-%m', created_at) = ?
        GROUP BY strftime('%Y-%m-%d', created_at)
    """, (user_id, month_str))
    rows = cursor.fetchall()
    conn.close()
    
    activity = {}
    for r in rows:
        reps = r["total_reps"] or 0
        if reps >= 50:
            tier = "intense" # 50+ reps
        elif reps > 0:
            tier = "active"  # 1-49 reps
        else:
            tier = "rest"    # 0 reps
        activity[r["day_date"]] = {
            "reps": reps,
            "sessions": r["sessions_count"],
            "avg_form": round(r["avg_form"] or 0, 1),
            "tier": tier
        }
    return activity

def get_user_personal_bests(user_id: int):
    """
    Calculate real-time personal bests from DB workouts for ghost arena.
    """
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT exercise, MAX(reps) as best_reps, AVG(form_score) as avg_form, COUNT(id) as total_sessions
        FROM workouts
        WHERE user_id = ?
        GROUP BY exercise
    """, (user_id,))
    rows = cursor.fetchall()

    cursor.execute("""
        SELECT reps, form_score, created_at, exercise
        FROM workouts
        WHERE user_id = ?
        ORDER BY created_at DESC
        LIMIT 1
    """, (user_id,))
    last_session = cursor.fetchone()
    conn.close()

    bests = {r["exercise"]: dict(r) for r in rows}
    return {
        "bests": bests,
        "last_session": dict(last_session) if last_session else None,
        "has_data": len(rows) > 0
    }

# ================= EVENTS & SYSTEM ADMIN STATS =================

def get_all_events(only_active: bool = False):
    conn = get_db()
    cursor = conn.cursor()
    if only_active:
        cursor.execute("SELECT * FROM events WHERE is_active = 1 ORDER BY id DESC")
    else:
        cursor.execute("SELECT * FROM events ORDER BY id DESC")
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def create_event(title: str, description: str, exercise: str = "all", target_reps: int = 100,
                 min_form_score: float = 80.0, reward_elo: int = 200, reward_xp: int = 500,
                 badge_icon: str = "military_tech", start_date: str = "2026-10-01", end_date: str = "2026-10-31"):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO events (title, description, exercise, target_reps, min_form_score, reward_elo, reward_xp, badge_icon, start_date, end_date, is_active)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
    """, (title.strip(), description.strip(), exercise.strip().lower(), target_reps, min_form_score, reward_elo, reward_xp, badge_icon.strip(), start_date.strip(), end_date.strip()))
    conn.commit()
    new_id = cursor.lastrowid
    conn.close()
    return new_id

def toggle_event(event_id: int):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT is_active FROM events WHERE id = ?", (event_id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        return False, "Sự kiện không tồn tại."
    new_status = 0 if row["is_active"] else 1
    cursor.execute("UPDATE events SET is_active = ? WHERE id = ?", (new_status, event_id))
    conn.commit()
    conn.close()
    return True, new_status

def delete_event(event_id: int):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM events WHERE id = ?", (event_id,))
    conn.commit()
    conn.close()
    return True

def get_user_events_with_progress(user_id: int):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT e.*, 
               ue.progress_reps, 
               ue.form_score as user_form_score, 
               ue.is_completed, 
               ue.joined_at, 
               ue.completed_at
        FROM events e
        LEFT JOIN user_events ue ON e.id = ue.event_id AND ue.user_id = ?
        WHERE e.is_active = 1
        ORDER BY e.id DESC
    """, (user_id,))
    rows = cursor.fetchall()
    conn.close()
    
    events = []
    for r in rows:
        d = dict(r)
        d["is_joined"] = bool(d.get("joined_at") is not None)
        prog = d.get("progress_reps") or 0
        tgt = d.get("target_reps") or 100
        d["progress_reps"] = prog
        d["percent"] = min(100, int((prog / tgt) * 100)) if tgt > 0 else 0
        d["is_completed"] = bool(d.get("is_completed"))
        events.append(d)
    return events

def join_user_event(user_id: int, event_id: int):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT OR IGNORE INTO user_events (user_id, event_id, progress_reps, form_score, is_completed, joined_at)
        VALUES (?, ?, 0, 0.0, 0, CURRENT_TIMESTAMP)
    """, (user_id, event_id))
    conn.commit()
    conn.close()
    return True

def record_workout_for_active_events(user_id: int, exercise: str, reps: int, form_score: float):
    """
    Credits reps and form score to all active joined events for this user matching exercise.
    Returns list of newly completed events with rewards earned.
    """
    if reps <= 0 or not user_id:
        return []
    
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT e.id, e.title, e.target_reps, e.reward_elo, e.reward_xp, e.exercise,
               ue.progress_reps, ue.is_completed
        FROM events e
        JOIN user_events ue ON e.id = ue.event_id
        WHERE ue.user_id = ? AND e.is_active = 1 AND ue.is_completed = 0
    """, (user_id,))
    
    joined_events = cursor.fetchall()
    completed_events = []
    
    for ev in joined_events:
        ev_exercise = (ev["exercise"] or "all").lower()
        if ev_exercise in ("all", exercise.lower()):
            new_prog = (ev["progress_reps"] or 0) + reps
            tgt = ev["target_reps"] or 100
            is_done = 1 if new_prog >= tgt else 0
            
            if is_done:
                cursor.execute("""
                    UPDATE user_events 
                    SET progress_reps = ?, form_score = ?, is_completed = 1, completed_at = CURRENT_TIMESTAMP
                    WHERE user_id = ? AND event_id = ?
                """, (new_prog, form_score, user_id, ev["id"]))
                completed_events.append({
                    "id": ev["id"],
                    "title": ev["title"],
                    "reward_elo": ev["reward_elo"],
                    "reward_xp": ev["reward_xp"],
                    "reps_achieved": new_prog
                })
            else:
                cursor.execute("""
                    UPDATE user_events 
                    SET progress_reps = ?, form_score = ?
                    WHERE user_id = ? AND event_id = ?
                """, (new_prog, form_score, user_id, ev["id"]))
                
    conn.commit()
    conn.close()
    return completed_events

def get_system_stats():
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM users")
    total_users = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM users WHERE is_verified = 1")
    verified_users = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM workouts")
    total_workouts = cursor.fetchone()[0]

    cursor.execute("SELECT SUM(reps) FROM workouts")
    sum_reps = cursor.fetchone()[0] or 0

    cursor.execute("SELECT AVG(form_score) FROM workouts WHERE reps > 0")
    avg_form = round(cursor.fetchone()[0] or 95.0, 1)

    cursor.execute("SELECT COUNT(*) FROM events WHERE is_active = 1")
    active_events = cursor.fetchone()[0]

    cursor.execute("""
        SELECT id, name, callsign, email, role, elo, tier, streak_days, daily_completed, is_verified, created_at
        FROM users
        ORDER BY id ASC
    """)
    users_list = [dict(r) for r in cursor.fetchall()]

    conn.close()

    return {
        "total_users": total_users,
        "verified_users": verified_users,
        "total_workouts": total_workouts,
        "total_reps": sum_reps,
        "avg_form_score": avg_form,
        "active_events_count": active_events,
        "users": users_list
    }
