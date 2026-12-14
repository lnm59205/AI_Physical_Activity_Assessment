import os
import json
import urllib.request
import urllib.error
import re

def _load_local_env():
    env_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env")
    if os.path.exists(env_path):
        try:
            with open(env_path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith("#") and "=" in line:
                        k, v = line.split("=", 1)
                        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
        except Exception:
            pass


_load_local_env()

GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "").strip()
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = os.environ.get("GROQ_MODEL", "qwen/qwen3.8-27b").strip() or "qwen/qwen3.8-27b"

def calculate_bmi(height_cm: float, weight_kg: float) -> tuple:
    if height_cm <= 0 or weight_kg <= 0:
        return 22.0, "Bình thường / Normal"
    height_m = height_cm / 100.0
    bmi = round(weight_kg / (height_m * height_m), 1)
    if bmi < 18.5:
        category = "Cần tăng cân (Underweight)"
    elif bmi < 25.0:
        category = "Lý tưởng (Normal weight)"
    elif bmi < 30.0:
        category = "Thừa cân nhẹ (Overweight)"
    else:
        category = "Cần giảm mỡ (Obese)"
    return bmi, category

def _build_fallback_plan(bmi: float, bmi_cat: str, age: int, days_per_week: int) -> dict:
    reps_squat = 12 if bmi > 25 or age > 40 else 18
    reps_pushup = 8 if bmi > 25 else 12
    return {
        "success": True,
        "source": "rule_based_fallback",
        "data": {
            "bmi": bmi,
            "bmi_category": bmi_cat,
            "assessment": f"Chỉ số thể trạng BMI đạt {bmi} ({bmi_cat}). Hệ cơ xương khớp cần kích hoạt với tần suất {days_per_week} buổi/tuần, ưu tiên biên độ chuyển động hông an toàn và giữ cột sống trung tính.",
            "recommendations": [
                "Hạ đùi song song mặt sàn (khớp gối ~90°) để kích hoạt tối đa cơ tứ đầu và cơ mông.",
                "Giữ thân người thẳng khi chống đẩy, siết chặt cơ core để bảo vệ vùng thắt lưng.",
                "Duy trì uống đủ nước và nghỉ ngơi 60s giữa các hiệp cường độ cao."
            ],
            "daily_circuit": [
                {"id": 1, "exercise": "squat", "title": f"{reps_squat}x Squat Thể Trạng AI (Kiểm Soát Độ Sâu 90°)", "target": reps_squat, "status": "in_progress", "completed": 0, "form_score": 0},
                {"id": 2, "exercise": "pushup", "title": f"{reps_pushup}x Push-up Cân Bằng Khớp (Giữ Thẳng Cột Sống)", "target": reps_pushup, "status": "upcoming", "completed": 0, "form_score": 0},
                {"id": 3, "exercise": "rest", "title": "60s Nghỉ Phục Hồi Khớp & Bù Điện Giải", "status": "upcoming", "duration_sec": 60},
                {"id": 4, "exercise": "squat", "title": f"{max(8, reps_squat-4)}x Squats Bùng Lực Cuối Hiệp", "target": max(8, reps_squat-4), "status": "upcoming", "completed": 0, "form_score": 0}
            ]
        }
    }


def generate_ai_fitness_plan(age: int, height_cm: float, weight_kg: float, gender: str, days_per_week: int, fitness_goal: str, lang: str = "vi") -> dict:
    bmi, bmi_cat = calculate_bmi(height_cm, weight_kg)
    api_key = os.environ.get("GROQ_API_KEY", GROQ_API_KEY).strip()
    if not api_key or api_key == "your_groq_api_key_here":
        return _build_fallback_plan(bmi, bmi_cat, age, days_per_week)

    prompt = f"""Bạn là Chuyên Gia Trưởng AI Sinh Cơ Học Thể Thao của nền tảng STREAK.FIT (Hệ thống thị giác máy tính MediaPipe đo góc khớp thời gian thực).
Thông số học viên mới:
- Tuổi: {age}
- Giới tính: {gender}
- Chiều cao: {height_cm} cm
- Cân nặng: {weight_kg} kg (BMI: {bmi} - {bmi_cat})
- Tần suất tập luyện: {days_per_week} ngày/tuần
- Định hướng rèn luyện: {fitness_goal}
- Ngôn ngữ yêu cầu: {lang} (Nếu là vi thì dùng Tiếng Việt, nếu en dùng Tiếng Anh, zh dùng Tiếng Trung, ja dùng Tiếng Nhật)

Yêu cầu chuyên môn:
1. Phân tích thể trạng hiện tại: Đánh giá chỉ số BMI, áp lực lên hệ thống cơ xương khớp (khớp gối, cột sống), khả năng chịu tải.
2. Lời khuyên sinh cơ học: Đưa ra 3 khuyến nghị thiết thực về góc độ chuyển động (ví dụ: góc hạ hông squat, góc khóa khuỷu tay pushup).
3. Thiết lập GIÁO ÁN HÔM NAY (Daily Micro-Circuit) tương thích trực tiếp với hệ thống AI Vision của STREAK.FIT gồm 4 bước (bài tập chỉ dùng 'squat', 'pushup', hoặc 'rest'). Số rep phù hợp với thể trạng {bmi_cat} và mục tiêu {fitness_goal}.

Định dạng trả về: Chỉ trả về chuỗi JSON duy nhất, KHÔNG kèm markdown hoặc bất kỳ văn bản nào khác.
Cấu trúc JSON:
{{
  "bmi": {bmi},
  "bmi_category": "{bmi_cat}",
  "assessment": "Đoạn phân tích thể trạng và năng lực sinh cơ học từ 2-3 câu ngắn gọn súc tích",
  "recommendations": [
    "Lời khuyên 1 về góc khớp hoặc nhịp thở",
    "Lời khuyên 2 về an toàn tập luyện",
    "Lời khuyên 3 về dinh dưỡng / phục hồi"
  ],
  "daily_circuit": [
    {{
      "id": 1,
      "exercise": "squat",
      "title": "Tên bài tập squat cụ thể (vd: 15x Squat Chuẩn Góc 90°)",
      "target": 15,
      "status": "in_progress",
      "completed": 0,
      "form_score": 0
    }},
    {{
      "id": 2,
      "exercise": "pushup",
      "title": "Tên bài push-up cụ thể (vd: 12x Push-up Khóa Cột Sống)",
      "target": 12,
      "status": "upcoming",
      "completed": 0,
      "form_score": 0
    }},
    {{
      "id": 3,
      "exercise": "rest",
      "title": "60s Nghỉ Phục Hồi Sinh Cơ & Bù Nước",
      "status": "upcoming",
      "duration_sec": 60
    }},
    {{
      "id": 4,
      "exercise": "squat",
      "title": "Tên bài thử thách rep cuối (vd: 10x Explosive Squats)",
      "target": 10,
      "status": "upcoming",
      "completed": 0,
      "form_score": 0
    }}
  ]
}}"""

    payload = {
        "model": GROQ_MODEL,
        "messages": [
            {"role": "system", "content": "You are a professional sports biomechanics AI. Always return strict valid JSON only."},
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.25,
        "max_tokens": 850
    }

    try:
        req = urllib.request.Request(
            GROQ_URL,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "User-Agent": "StreakFit/1.0"
            }
        )
        with urllib.request.urlopen(req, timeout=12) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            raw = data["choices"][0]["message"]["content"].strip()
            # Clean markdown codeblocks if model wrapped in ```json
            if raw.startswith("```"):
                raw = re.sub(r"^```(?:json)?\s*", "", raw)
                raw = re.sub(r"\s*```$", "", raw)
            parsed = json.loads(raw)
            return {
                "success": True,
                "source": "groq_qwen_ai",
                "data": parsed
            }
    except Exception as e:
        print(f"Groq API error fallback: {e}")
        return _build_fallback_plan(bmi, bmi_cat, age, days_per_week)
