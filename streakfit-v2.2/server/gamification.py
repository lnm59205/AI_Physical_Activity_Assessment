import os
from copy import deepcopy
import json
import time
from server.database import get_user_by_id, get_user_by_email, update_user_profile, get_db, calculate_rank_tier, RANK_TIERS

STATE_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "database", "user_state.json")

# ================= 7-DAY COMPREHENSIVE BIOMECHANICS CURRICULA =================
CURRICULA = {
    "strength": {
        "id": "strength",
        "name": "Giáo Án Sức Mạnh Đột Phá",
        "name_en": "Hypertrophy & Strength Mastery",
        "description": "Tập trung tối ưu độ sâu khớp gối và trục lưng thẳng, phát triển sức mạnh bền bỉ theo chuẩn NSCA.",
        "icon": "fitness_center",
        "duration_days": 7,
        "days": [
            {
                "day": 1,
                "title": "Nền Tảng Gập Gối & Trọng Tâm",
                "total_time_mins": 15,
                "xp_bounty": 250,
                "steps": [
                    {"id": 1, "exercise": "squat", "title": "15x Bodyweight Squats (Độ Sâu Chuẩn ≤ 95°)", "target": 15, "status": "in_progress", "completed": 0, "form_score": 0},
                    {"id": 2, "exercise": "pushup", "title": "12x Push-ups (Khóa Trục Cột Sống)", "target": 12, "status": "upcoming", "completed": 0, "form_score": 0},
                    {"id": 3, "exercise": "rest", "title": "60s Nghỉ Phục Hồi & Bù Nước", "duration_sec": 60, "status": "upcoming"},
                    {"id": 4, "exercise": "squat", "title": "10x Squats Giữ Nhịp Điệu (Tempo Squat)", "target": 10, "status": "upcoming", "completed": 0, "form_score": 0}
                ]
            },
            {
                "day": 2,
                "title": "Khóa Trục Cột Sống & Lực Đẩy Thân Trên",
                "total_time_mins": 16,
                "xp_bounty": 260,
                "steps": [
                    {"id": 1, "exercise": "pushup", "title": "15x Push-ups (Khóa Góc Khuỷu ≤ 90°)", "target": 15, "status": "in_progress", "completed": 0, "form_score": 0},
                    {"id": 2, "exercise": "squat", "title": "12x Explosive Squats (Bùng Nổ Gót Chân)", "target": 12, "status": "upcoming", "completed": 0, "form_score": 0},
                    {"id": 3, "exercise": "rest", "title": "60s Nghỉ Cơ Lõi (Plank Recovery)", "duration_sec": 60, "status": "upcoming"},
                    {"id": 4, "exercise": "pushup", "title": "10x Close-Grip Push-ups (Tăng Tải Tam Đầu)", "target": 10, "status": "upcoming", "completed": 0, "form_score": 0}
                ]
            },
            {
                "day": 3,
                "title": "Nghỉ Tích Cực & Phục Hồi Độ Linh Hoạt",
                "total_time_mins": 10,
                "xp_bounty": 150,
                "steps": [
                    {"id": 1, "exercise": "squat", "title": "10x Deep Squat Mobility (Giãn Khớp Háng)", "target": 10, "status": "in_progress", "completed": 0, "form_score": 0},
                    {"id": 2, "exercise": "rest", "title": "90s Hít Thở Sâu & Uống Nước", "duration_sec": 90, "status": "upcoming"},
                    {"id": 3, "exercise": "pushup", "title": "8x Scapular Push-ups (Kích Hoạt Xương Bả Vai)", "target": 8, "status": "upcoming", "completed": 0, "form_score": 0}
                ]
            },
            {
                "day": 4,
                "title": "Siêu Khối Toàn Thân (Full-Body Biomechanics)",
                "total_time_mins": 20,
                "xp_bounty": 300,
                "steps": [
                    {"id": 1, "exercise": "squat", "title": "18x Deep Squats (Đùi Song Song Sàn)", "target": 18, "status": "in_progress", "completed": 0, "form_score": 0},
                    {"id": 2, "exercise": "pushup", "title": "15x Standard Push-ups (Không Võng Lưng)", "target": 15, "status": "upcoming", "completed": 0, "form_score": 0},
                    {"id": 3, "exercise": "rest", "title": "60s Active Rest & Water Break", "duration_sec": 60, "status": "upcoming"},
                    {"id": 4, "exercise": "squat", "title": "15x Isometric Pause Squats", "target": 15, "status": "upcoming", "completed": 0, "form_score": 0}
                ]
            },
            {
                "day": 5,
                "title": "Nhịp Độ Bùng Nổ & Sức Bền Cơ Bắp",
                "total_time_mins": 18,
                "xp_bounty": 280,
                "steps": [
                    {"id": 1, "exercise": "pushup", "title": "16x Tempo Push-ups (2s Xuống 1s Lên)", "target": 16, "status": "in_progress", "completed": 0, "form_score": 0},
                    {"id": 2, "exercise": "squat", "title": "16x High-Cadence Squats", "target": 16, "status": "upcoming", "completed": 0, "form_score": 0},
                    {"id": 3, "exercise": "rest", "title": "60s Water Break", "duration_sec": 60, "status": "upcoming"},
                    {"id": 4, "exercise": "pushup", "title": "12x Explosive Lockout Push-ups", "target": 12, "status": "upcoming", "completed": 0, "form_score": 0}
                ]
            },
            {
                "day": 6,
                "title": "Đỉnh Cao Thể Lực & Thử Thách Rep Cuối",
                "total_time_mins": 22,
                "xp_bounty": 350,
                "steps": [
                    {"id": 1, "exercise": "squat", "title": "20x Maximum Depth Squats", "target": 20, "status": "in_progress", "completed": 0, "form_score": 0},
                    {"id": 2, "exercise": "pushup", "title": "16x Perfect Form Push-ups", "target": 16, "status": "upcoming", "completed": 0, "form_score": 0},
                    {"id": 3, "exercise": "rest", "title": "60s Hydration Break", "duration_sec": 60, "status": "upcoming"},
                    {"id": 4, "exercise": "squat", "title": "15x Burnout Squats (Cháy Hết Mình)", "target": 15, "status": "upcoming", "completed": 0, "form_score": 0}
                ]
            },
            {
                "day": 7,
                "title": "Thả Lỏng & Hiệu Chuẩn Lại Khung Xương",
                "total_time_mins": 12,
                "xp_bounty": 200,
                "steps": [
                    {"id": 1, "exercise": "squat", "title": "10x Slow Controlled Squats", "target": 10, "status": "in_progress", "completed": 0, "form_score": 0},
                    {"id": 2, "exercise": "rest", "title": "60s Phục Hồi Thần Kinh Cơ", "duration_sec": 60, "status": "upcoming"},
                    {"id": 3, "exercise": "pushup", "title": "10x Slow Concentric Push-ups", "target": 10, "status": "upcoming", "completed": 0, "form_score": 0}
                ]
            }
        ]
    },
    "calisthenics": {
        "id": "calisthenics",
        "name": "Calisthenics Khóa Trục Cốt Lõi",
        "name_en": "Olympic Calisthenics & Core Lock",
        "description": "Tập trung kiểm soát từng milimet cơ thể, khóa chặt trục thẳng từ đầu đến gót chân.",
        "icon": "sports_gymnastics",
        "duration_days": 7,
        "days": [
            {
                "day": 1,
                "title": "Khóa Trục Plank & Hít Đất Chuẩn Form",
                "total_time_mins": 15,
                "xp_bounty": 250,
                "steps": [
                    {"id": 1, "exercise": "pushup", "title": "14x Strict Plank Push-ups", "target": 14, "status": "in_progress", "completed": 0, "form_score": 0},
                    {"id": 2, "exercise": "squat", "title": "15x Pistol Prep Squats (Thăng Bằng Chân)", "target": 15, "status": "upcoming", "completed": 0, "form_score": 0},
                    {"id": 3, "exercise": "rest", "title": "60s Hồi Phục Khớp Cổ Tay", "duration_sec": 60, "status": "upcoming"},
                    {"id": 4, "exercise": "pushup", "title": "10x Diamond Push-ups (Góc Nhọn)", "target": 10, "status": "upcoming", "completed": 0, "form_score": 0}
                ]
            },
            {
                "day": 2,
                "title": "Độ Khóa Khớp Gối & Cân Bằng Đơn Tuyến",
                "total_time_mins": 15,
                "xp_bounty": 250,
                "steps": [
                    {"id": 1, "exercise": "squat", "title": "16x Narrow Stance Squats (Khép Háng)", "target": 16, "status": "in_progress", "completed": 0, "form_score": 0},
                    {"id": 2, "exercise": "pushup", "title": "12x Hollow Body Push-ups", "target": 12, "status": "upcoming", "completed": 0, "form_score": 0},
                    {"id": 3, "exercise": "rest", "title": "60s Giãn Cơ Cột Sống", "duration_sec": 60, "status": "upcoming"},
                    {"id": 4, "exercise": "squat", "title": "12x Pause Squats (Giữ Đáy 2s)", "target": 12, "status": "upcoming", "completed": 0, "form_score": 0}
                ]
            },
            {
                "day": 3,
                "title": "Nghỉ Dưỡng & Vận Động Khớp Thụ Động",
                "total_time_mins": 10,
                "xp_bounty": 150,
                "steps": [
                    {"id": 1, "exercise": "squat", "title": "8x Cossack Stretch Squats", "target": 8, "status": "in_progress", "completed": 0, "form_score": 0},
                    {"id": 2, "exercise": "rest", "title": "90s Hít Thở Sâu", "duration_sec": 90, "status": "upcoming"},
                    {"id": 3, "exercise": "pushup", "title": "8x Pike Push-up Angle Check", "target": 8, "status": "upcoming", "completed": 0, "form_score": 0}
                ]
            },
            {
                "day": 4,
                "title": "Kháng Lực Thân Trên & Trục Cột Sống Thẳng",
                "total_time_mins": 18,
                "xp_bounty": 280,
                "steps": [
                    {"id": 1, "exercise": "pushup", "title": "18x Military Push-ups (Khuỷu Sát Thân)", "target": 18, "status": "in_progress", "completed": 0, "form_score": 0},
                    {"id": 2, "exercise": "squat", "title": "18x Deep Bodyweight Squats", "target": 18, "status": "upcoming", "completed": 0, "form_score": 0},
                    {"id": 3, "exercise": "rest", "title": "60s Nghỉ Bù Nước", "duration_sec": 60, "status": "upcoming"},
                    {"id": 4, "exercise": "pushup", "title": "14x Wide Grip Push-ups", "target": 14, "status": "upcoming", "completed": 0, "form_score": 0}
                ]
            },
            {
                "day": 5,
                "title": "Kiểm Soát Tốc Độ & Hạ Người Chậm (Eccentric)",
                "total_time_mins": 18,
                "xp_bounty": 290,
                "steps": [
                    {"id": 1, "exercise": "squat", "title": "15x 3-Second Descent Squats", "target": 15, "status": "in_progress", "completed": 0, "form_score": 0},
                    {"id": 2, "exercise": "pushup", "title": "15x 3-Second Descent Push-ups", "target": 15, "status": "upcoming", "completed": 0, "form_score": 0},
                    {"id": 3, "exercise": "rest", "title": "60s Phục Hồi Cơ", "duration_sec": 60, "status": "upcoming"},
                    {"id": 4, "exercise": "squat", "title": "12x Explosive Lockout Squats", "target": 12, "status": "upcoming", "completed": 0, "form_score": 0}
                ]
            },
            {
                "day": 6,
                "title": "Thử Thách Calisthenics Titan Toàn Diện",
                "total_time_mins": 20,
                "xp_bounty": 340,
                "steps": [
                    {"id": 1, "exercise": "pushup", "title": "20x High Volume Push-ups", "target": 20, "status": "in_progress", "completed": 0, "form_score": 0},
                    {"id": 2, "exercise": "squat", "title": "20x Full ROM Squats", "target": 20, "status": "upcoming", "completed": 0, "form_score": 0},
                    {"id": 3, "exercise": "rest", "title": "60s Uống Nước", "duration_sec": 60, "status": "upcoming"},
                    {"id": 4, "exercise": "pushup", "title": "15x Burnout Push-ups", "target": 15, "status": "upcoming", "completed": 0, "form_score": 0}
                ]
            },
            {
                "day": 7,
                "title": "Khôi Phục Cân Bằng Trục Cơ Thể",
                "total_time_mins": 12,
                "xp_bounty": 200,
                "steps": [
                    {"id": 1, "exercise": "squat", "title": "10x Easy Squats", "target": 10, "status": "in_progress", "completed": 0, "form_score": 0},
                    {"id": 2, "exercise": "rest", "title": "60s Hồi Phục", "duration_sec": 60, "status": "upcoming"},
                    {"id": 3, "exercise": "pushup", "title": "10x Form Check Push-ups", "target": 10, "status": "upcoming", "completed": 0, "form_score": 0}
                ]
            }
        ]
    },
    "fatloss": {
        "id": "fatloss",
        "name": "Đốt Mỡ & Tăng Thể Lực (Metabolic HIIT)",
        "name_en": "Metabolic Conditioning & HIIT",
        "description": "Tần suất cao, thời gian nghỉ ngắn, kích hoạt tối đa nhịp tim Zone 3 và giải phóng năng lượng.",
        "icon": "local_fire_department",
        "duration_days": 7,
        "days": [
            {
                "day": 1,
                "title": "Kích Hoạt Tim Mạch & Đốt Cháy Calo",
                "total_time_mins": 14,
                "xp_bounty": 260,
                "steps": [
                    {"id": 1, "exercise": "squat", "title": "20x Rapid Cadence Squats", "target": 20, "status": "in_progress", "completed": 0, "form_score": 0},
                    {"id": 2, "exercise": "pushup", "title": "15x Fast Tempo Push-ups", "target": 15, "status": "upcoming", "completed": 0, "form_score": 0},
                    {"id": 3, "exercise": "rest", "title": "45s Short Rest Break", "duration_sec": 45, "status": "upcoming"},
                    {"id": 4, "exercise": "squat", "title": "15x Jump-Ready Squats", "target": 15, "status": "upcoming", "completed": 0, "form_score": 0}
                ]
            },
            {
                "day": 2,
                "title": "Tăng Tốc Biomechanics Thân Trên",
                "total_time_mins": 14,
                "xp_bounty": 260,
                "steps": [
                    {"id": 1, "exercise": "pushup", "title": "18x High Rep Push-ups", "target": 18, "status": "in_progress", "completed": 0, "form_score": 0},
                    {"id": 2, "exercise": "squat", "title": "18x Fast Squats", "target": 18, "status": "upcoming", "completed": 0, "form_score": 0},
                    {"id": 3, "exercise": "rest", "title": "45s Water Break", "duration_sec": 45, "status": "upcoming"},
                    {"id": 4, "exercise": "pushup", "title": "12x Burnout Push-ups", "target": 12, "status": "upcoming", "completed": 0, "form_score": 0}
                ]
            },
            {
                "day": 3,
                "title": "Nghỉ Tích Cực & Duy Trì Nhịp Thở",
                "total_time_mins": 10,
                "xp_bounty": 150,
                "steps": [
                    {"id": 1, "exercise": "squat", "title": "12x Gentle Squats", "target": 12, "status": "in_progress", "completed": 0, "form_score": 0},
                    {"id": 2, "exercise": "rest", "title": "60s Rest", "duration_sec": 60, "status": "upcoming"},
                    {"id": 3, "exercise": "pushup", "title": "10x Steady Push-ups", "target": 10, "status": "upcoming", "completed": 0, "form_score": 0}
                ]
            },
            {
                "day": 4,
                "title": "Siêu Tổ Hợp Đốt Năng Lượng (Tabata Style)",
                "total_time_mins": 16,
                "xp_bounty": 290,
                "steps": [
                    {"id": 1, "exercise": "squat", "title": "22x Max Cadence Squats", "target": 22, "status": "in_progress", "completed": 0, "form_score": 0},
                    {"id": 2, "exercise": "pushup", "title": "16x Rapid Push-ups", "target": 16, "status": "upcoming", "completed": 0, "form_score": 0},
                    {"id": 3, "exercise": "rest", "title": "40s Quick Breath", "duration_sec": 40, "status": "upcoming"},
                    {"id": 4, "exercise": "squat", "title": "18x Power Squats", "target": 18, "status": "upcoming", "completed": 0, "form_score": 0}
                ]
            },
            {
                "day": 5,
                "title": "Sức Bền Tim Mạch & Cơ Bắp",
                "total_time_mins": 16,
                "xp_bounty": 280,
                "steps": [
                    {"id": 1, "exercise": "pushup", "title": "16x Continuous Push-ups", "target": 16, "status": "in_progress", "completed": 0, "form_score": 0},
                    {"id": 2, "exercise": "squat", "title": "20x Continuous Squats", "target": 20, "status": "upcoming", "completed": 0, "form_score": 0},
                    {"id": 3, "exercise": "rest", "title": "45s Water Break", "duration_sec": 45, "status": "upcoming"},
                    {"id": 4, "exercise": "pushup", "title": "14x End-Set Push-ups", "target": 14, "status": "upcoming", "completed": 0, "form_score": 0}
                ]
            },
            {
                "day": 6,
                "title": "Thử Thách Đốt 500 Calo Cuối Tuần",
                "total_time_mins": 20,
                "xp_bounty": 350,
                "steps": [
                    {"id": 1, "exercise": "squat", "title": "25x High Volume Squats", "target": 25, "status": "in_progress", "completed": 0, "form_score": 0},
                    {"id": 2, "exercise": "pushup", "title": "20x High Volume Push-ups", "target": 20, "status": "upcoming", "completed": 0, "form_score": 0},
                    {"id": 3, "exercise": "rest", "title": "60s Rest", "duration_sec": 60, "status": "upcoming"},
                    {"id": 4, "exercise": "squat", "title": "20x Finish Line Squats", "target": 20, "status": "upcoming", "completed": 0, "form_score": 0}
                ]
            },
            {
                "day": 7,
                "title": "Hạ Nhiệt & Phục Hồi Thần Tốc",
                "total_time_mins": 10,
                "xp_bounty": 180,
                "steps": [
                    {"id": 1, "exercise": "squat", "title": "10x Slow Recovery Squats", "target": 10, "status": "in_progress", "completed": 0, "form_score": 0},
                    {"id": 2, "exercise": "rest", "title": "60s Rest", "duration_sec": 60, "status": "upcoming"},
                    {"id": 3, "exercise": "pushup", "title": "10x Slow Push-ups", "target": 10, "status": "upcoming", "completed": 0, "form_score": 0}
                ]
            }
        ]
    },
    "beginner": {
        "id": "beginner",
        "name": "Tân Binh Nhập Môn & Chuẩn Hóa Tư Thế",
        "name_en": "Beginner Biomechanics Foundation",
        "description": "Dành cho người mới bắt đầu. Từng bước làm quen với góc độ đo AI, sửa dáng lưng và đầu gối an toàn.",
        "icon": "accessibility_new",
        "duration_days": 7,
        "days": [
            {
                "day": 1,
                "title": "Làm Quen Góc Gập Khớp Gối & Cột Sống",
                "total_time_mins": 12,
                "xp_bounty": 200,
                "steps": [
                    {"id": 1, "exercise": "squat", "title": "10x Squats Nhập Môn (Độ Sâu Thong Thả)", "target": 10, "status": "in_progress", "completed": 0, "form_score": 0},
                    {"id": 2, "exercise": "pushup", "title": "8x Push-ups Tư Thế Cơ Bản", "target": 8, "status": "upcoming", "completed": 0, "form_score": 0},
                    {"id": 3, "exercise": "rest", "title": "60s Nghỉ Thảnh Thơi & Bù Nước", "duration_sec": 60, "status": "upcoming"},
                    {"id": 4, "exercise": "squat", "title": "8x Squats Cân Chỉnh Trọng Tâm", "target": 8, "status": "upcoming", "completed": 0, "form_score": 0}
                ]
            },
            {
                "day": 2,
                "title": "Ổn Định Nhịp Thở & Thẳng Lưng",
                "total_time_mins": 12,
                "xp_bounty": 200,
                "steps": [
                    {"id": 1, "exercise": "pushup", "title": "10x Push-ups Nhập Môn", "target": 10, "status": "in_progress", "completed": 0, "form_score": 0},
                    {"id": 2, "exercise": "squat", "title": "10x Squats Nhịp Đều", "target": 10, "status": "upcoming", "completed": 0, "form_score": 0},
                    {"id": 3, "exercise": "rest", "title": "60s Nghỉ Ngơi", "duration_sec": 60, "status": "upcoming"},
                    {"id": 4, "exercise": "pushup", "title": "8x Push-ups Giữ Khớp", "target": 8, "status": "upcoming", "completed": 0, "form_score": 0}
                ]
            },
            {
                "day": 3,
                "title": "Nghỉ Dưỡng Làm Quen Cơ Thể",
                "total_time_mins": 10,
                "xp_bounty": 150,
                "steps": [
                    {"id": 1, "exercise": "squat", "title": "8x Squats Nhẹ Nhàng", "target": 8, "status": "in_progress", "completed": 0, "form_score": 0},
                    {"id": 2, "exercise": "rest", "title": "60s Uống Nước", "duration_sec": 60, "status": "upcoming"},
                    {"id": 3, "exercise": "pushup", "title": "6x Push-ups Thả Lỏng", "target": 6, "status": "upcoming", "completed": 0, "form_score": 0}
                ]
            },
            {
                "day": 4,
                "title": "Nâng Cao Độ Sâu & Độ Thẳng",
                "total_time_mins": 14,
                "xp_bounty": 220,
                "steps": [
                    {"id": 1, "exercise": "squat", "title": "12x Deep Squats Chuẩn Xương Hông", "target": 12, "status": "in_progress", "completed": 0, "form_score": 0},
                    {"id": 2, "exercise": "pushup", "title": "10x Push-ups Khóa Cột Sống", "target": 10, "status": "upcoming", "completed": 0, "form_score": 0},
                    {"id": 3, "exercise": "rest", "title": "60s Active Rest", "duration_sec": 60, "status": "upcoming"},
                    {"id": 4, "exercise": "squat", "title": "10x Squats Giữ Thăng Bằng", "target": 10, "status": "upcoming", "completed": 0, "form_score": 0}
                ]
            },
            {
                "day": 5,
                "title": "Duy Trì Độ Bền Nhẹ Nhàng",
                "total_time_mins": 14,
                "xp_bounty": 220,
                "steps": [
                    {"id": 1, "exercise": "pushup", "title": "12x Push-ups Vững Chắc", "target": 12, "status": "in_progress", "completed": 0, "form_score": 0},
                    {"id": 2, "exercise": "squat", "title": "12x Squats Nhịp Nhàng", "target": 12, "status": "upcoming", "completed": 0, "form_score": 0},
                    {"id": 3, "exercise": "rest", "title": "60s Nghỉ Ngơi", "duration_sec": 60, "status": "upcoming"},
                    {"id": 4, "exercise": "pushup", "title": "8x Push-ups Tự Tin", "target": 8, "status": "upcoming", "completed": 0, "form_score": 0}
                ]
            },
            {
                "day": 6,
                "title": "Tốt Nghiệp Khóa Tân Binh",
                "total_time_mins": 15,
                "xp_bounty": 250,
                "steps": [
                    {"id": 1, "exercise": "squat", "title": "15x Perfect Form Squats", "target": 15, "status": "in_progress", "completed": 0, "form_score": 0},
                    {"id": 2, "exercise": "pushup", "title": "12x Perfect Form Push-ups", "target": 12, "status": "upcoming", "completed": 0, "form_score": 0},
                    {"id": 3, "exercise": "rest", "title": "60s Nghỉ Ngơi", "duration_sec": 60, "status": "upcoming"},
                    {"id": 4, "exercise": "squat", "title": "10x Celebration Squats", "target": 10, "status": "upcoming", "completed": 0, "form_score": 0}
                ]
            },
            {
                "day": 7,
                "title": "Phục Hồi Sẵn Sàng Lên Hạng Đồng",
                "total_time_mins": 10,
                "xp_bounty": 180,
                "steps": [
                    {"id": 1, "exercise": "squat", "title": "8x Easy Squats", "target": 8, "status": "in_progress", "completed": 0, "form_score": 0},
                    {"id": 2, "exercise": "rest", "title": "60s Rest", "duration_sec": 60, "status": "upcoming"},
                    {"id": 3, "exercise": "pushup", "title": "8x Easy Push-ups", "target": 8, "status": "upcoming", "completed": 0, "form_score": 0}
                ]
            }
        ]
    }
}

# Repeat the weekly templates without sharing mutable steps between days.
PLAN_DAYS = 30
for plan in CURRICULA.values():
    week = plan["days"]
    plan["days"] = [
        dict(deepcopy(week[i % len(week)]), day=i + 1) for i in range(PLAN_DAYS)
    ]
    plan["duration_days"] = PLAN_DAYS


DEFAULT_CIRCUIT = CURRICULA["strength"]["days"][0]

# Comprehensive Leaderboard Datasets Across All 7 Competitive Tiers
GLOBAL_TOP_100_DATA = [
    # Titan Tier (2500+ ELO)
    {"id": "g-1", "name": "Viktor Vance 🏆", "callsign": "VV", "avatar": "VV", "elo": 2940, "reps": 490, "streak": 120, "country": "🇸🇪 Thụy Điển", "age": 28, "height_cm": 184, "weight_kg": 82, "gender": "male", "fitness_goal": "calisthenics", "form_score": 99.2},
    {"id": "g-2", "name": "Li Wei (李伟) 🐉", "callsign": "LW", "avatar": "LW", "elo": 2860, "reps": 465, "streak": 98, "country": "🇨🇳 Trung Quốc", "age": 26, "height_cm": 175, "weight_kg": 70, "gender": "male", "fitness_goal": "calisthenics", "form_score": 98.8},
    {"id": "g-3", "name": "Sarah Jenkins ⚡", "callsign": "SJ", "avatar": "SJ", "elo": 2790, "reps": 440, "streak": 85, "country": "🇺🇸 Hoa Kỳ", "age": 25, "height_cm": 168, "weight_kg": 58, "gender": "female", "fitness_goal": "strength", "form_score": 98.4},
    {"id": "g-4", "name": "Kenji Takahashi 🥋", "callsign": "KT", "avatar": "KT", "elo": 2680, "reps": 420, "streak": 76, "country": "🇯🇵 Nhật Bản", "age": 29, "height_cm": 173, "weight_kg": 68, "gender": "male", "fitness_goal": "mobility", "form_score": 97.9},
    {"id": "g-5", "name": "Mateo Silva 🦁", "callsign": "MS", "avatar": "MS", "elo": 2570, "reps": 405, "streak": 65, "country": "🇧🇷 Brazil", "age": 27, "height_cm": 180, "weight_kg": 78, "gender": "male", "fitness_goal": "strength", "form_score": 97.5},
    {"id": "g-6", "name": "Emma Watson 🌟", "callsign": "EW", "avatar": "EW", "elo": 2520, "reps": 395, "streak": 60, "country": "🇬🇧 Vương quốc Anh", "age": 24, "height_cm": 165, "weight_kg": 55, "gender": "female", "fitness_goal": "endurance", "form_score": 97.1},

    # Diamond Tier (2000 - 2499 ELO)
    {"id": "g-7", "name": "Marcus Koenig", "callsign": "MK", "avatar": "MK", "elo": 2470, "reps": 385, "streak": 55, "country": "🇩🇪 Đức", "age": 30, "height_cm": 182, "weight_kg": 80, "gender": "male", "fitness_goal": "strength", "form_score": 96.8},
    {"id": "g-8", "name": "Đặng Hoàng Nam", "callsign": "HN", "avatar": "HN", "elo": 2420, "reps": 375, "streak": 52, "country": "🇻🇳 Việt Nam", "age": 23, "height_cm": 174, "weight_kg": 68, "gender": "male", "fitness_goal": "calisthenics", "form_score": 96.5},
    {"id": "g-9", "name": "Elena Rostova", "callsign": "ER", "avatar": "ER", "elo": 2370, "reps": 360, "streak": 48, "country": "🇷🇺 Nga", "age": 25, "height_cm": 170, "weight_kg": 60, "gender": "female", "fitness_goal": "mobility", "form_score": 96.2},
    {"id": "g-10", "name": "Carlos Mendez", "callsign": "CM", "avatar": "CM", "elo": 2320, "reps": 350, "streak": 45, "country": "🇪🇸 Tây Ban Nha", "age": 28, "height_cm": 178, "weight_kg": 76, "gender": "male", "fitness_goal": "strength", "form_score": 95.8},
    {"id": "g-11", "name": "Chloe Dupont", "callsign": "CD", "avatar": "CD", "elo": 2270, "reps": 340, "streak": 42, "country": "🇫🇷 Pháp", "age": 26, "height_cm": 167, "weight_kg": 56, "gender": "female", "fitness_goal": "endurance", "form_score": 95.5},
    {"id": "g-12", "name": "Liam O'Connor", "callsign": "LO", "avatar": "LO", "elo": 2220, "reps": 330, "streak": 39, "country": "🇮🇪 Ireland", "age": 27, "height_cm": 185, "weight_kg": 83, "gender": "male", "fitness_goal": "strength", "form_score": 95.1},
    {"id": "g-13", "name": "Yuto Nakata", "callsign": "YN", "avatar": "YN", "elo": 2180, "reps": 320, "streak": 36, "country": "🇯🇵 Nhật Bản", "age": 24, "height_cm": 172, "weight_kg": 65, "gender": "male", "fitness_goal": "calisthenics", "form_score": 94.8},
    {"id": "g-14", "name": "Isabella Rossi", "callsign": "IR", "avatar": "IR", "elo": 2140, "reps": 310, "streak": 34, "country": "🇮🇹 Ý", "age": 25, "height_cm": 166, "weight_kg": 57, "gender": "female", "fitness_goal": "mobility", "form_score": 94.5},
    {"id": "g-15", "name": "David Chen", "callsign": "DC", "avatar": "DC", "elo": 2100, "reps": 305, "streak": 32, "country": "🇨🇦 Canada", "age": 26, "height_cm": 176, "weight_kg": 71, "gender": "male", "fitness_goal": "strength", "form_score": 94.2},
    {"id": "g-16", "name": "Lucas Santos", "callsign": "LS", "avatar": "LS", "elo": 2060, "reps": 295, "streak": 30, "country": "🇧🇷 Brazil", "age": 29, "height_cm": 179, "weight_kg": 75, "gender": "male", "fitness_goal": "endurance", "form_score": 93.9},
    {"id": "g-17", "name": "Amara Diallo", "callsign": "AD", "avatar": "AD", "elo": 2020, "reps": 290, "streak": 28, "country": "🇸🇳 Senegal", "age": 23, "height_cm": 183, "weight_kg": 79, "gender": "male", "fitness_goal": "calisthenics", "form_score": 93.6},

    # Platinum Tier (1500 - 1999 ELO)
    {"id": "g-18", "name": "Alex Morrison", "callsign": "AM", "avatar": "AM", "elo": 1980, "reps": 285, "streak": 26, "country": "🇦🇺 Úc", "age": 27, "height_cm": 181, "weight_kg": 77, "gender": "male", "fitness_goal": "strength", "form_score": 94.0},
    {"id": "g-19", "name": "Noah Althaus", "callsign": "NA", "avatar": "NA", "elo": 1950, "reps": 280, "streak": 25, "country": "🇨🇭 Thụy Sĩ", "age": 28, "height_cm": 177, "weight_kg": 72, "gender": "male", "fitness_goal": "endurance", "form_score": 93.7},
    {"id": "g-20", "name": "Sophia Mueller", "callsign": "SM", "avatar": "SM", "elo": 1920, "reps": 275, "streak": 24, "country": "🇦🇹 Áo", "age": 24, "height_cm": 169, "weight_kg": 59, "gender": "female", "fitness_goal": "mobility", "form_score": 93.5},
    {"id": "g-21", "name": "Nguyễn Tuấn Kiệt", "callsign": "TK", "avatar": "TK", "elo": 1890, "reps": 270, "streak": 23, "country": "🇻🇳 Việt Nam", "age": 25, "height_cm": 173, "weight_kg": 67, "gender": "male", "fitness_goal": "calisthenics", "form_score": 93.2},
    {"id": "g-22", "name": "Lars Lindqvist", "callsign": "LL", "avatar": "LL", "elo": 1860, "reps": 265, "streak": 22, "country": "🇳🇴 Na Uy", "age": 31, "height_cm": 186, "weight_kg": 85, "gender": "male", "fitness_goal": "strength", "form_score": 93.0},
    {"id": "g-23", "name": "Gabriel Costa", "callsign": "GC", "avatar": "GC", "elo": 1830, "reps": 260, "streak": 21, "country": "🇵🇹 Bồ Đào Nha", "age": 26, "height_cm": 176, "weight_kg": 73, "gender": "male", "fitness_goal": "strength", "form_score": 92.7},
    {"id": "g-24", "name": "Ji-hoon Park", "callsign": "JP", "avatar": "JP", "elo": 1800, "reps": 255, "streak": 20, "country": "🇰🇷 Hàn Quốc", "age": 23, "height_cm": 175, "weight_kg": 68, "gender": "male", "fitness_goal": "calisthenics", "form_score": 92.4},
    {"id": "g-25", "name": "Maya Lin", "callsign": "ML", "avatar": "ML", "elo": 1770, "reps": 250, "streak": 19, "country": "🇹🇼 Đài Loan", "age": 25, "height_cm": 164, "weight_kg": 53, "gender": "female", "fitness_goal": "mobility", "form_score": 92.1},
    {"id": "g-26", "name": "Henrik Nielsen", "callsign": "HN", "avatar": "HN", "elo": 1740, "reps": 245, "streak": 18, "country": "🇩🇰 Đan Mạch", "age": 29, "height_cm": 183, "weight_kg": 81, "gender": "male", "fitness_goal": "endurance", "form_score": 91.8},
    {"id": "g-27", "name": "Camila Torres", "callsign": "CT", "avatar": "CT", "elo": 1710, "reps": 240, "streak": 18, "country": "🇲🇽 Mexico", "age": 26, "height_cm": 168, "weight_kg": 58, "gender": "female", "fitness_goal": "strength", "form_score": 91.5},
    {"id": "g-28", "name": "Oliver Smith", "callsign": "OS", "avatar": "OS", "elo": 1680, "reps": 235, "streak": 17, "country": "🇬🇧 Vương quốc Anh", "age": 27, "height_cm": 179, "weight_kg": 76, "gender": "male", "fitness_goal": "strength", "form_score": 91.2},
    {"id": "g-29", "name": "Trần Bảo Vy", "callsign": "BV", "avatar": "BV", "elo": 1650, "reps": 230, "streak": 16, "country": "🇻🇳 Việt Nam", "age": 22, "height_cm": 162, "weight_kg": 50, "gender": "female", "fitness_goal": "mobility", "form_score": 91.0},
    {"id": "g-30", "name": "Jan Kowalski", "callsign": "JK", "avatar": "JK", "elo": 1620, "reps": 225, "streak": 16, "country": "🇵🇱 Ba Lan", "age": 30, "height_cm": 180, "weight_kg": 79, "gender": "male", "fitness_goal": "strength", "form_score": 90.7},
    {"id": "g-31", "name": "Ananya Sharma", "callsign": "AS", "avatar": "AS", "elo": 1590, "reps": 220, "streak": 15, "country": "🇮🇳 Ấn Độ", "age": 24, "height_cm": 165, "weight_kg": 55, "gender": "female", "fitness_goal": "mobility", "form_score": 90.4},
    {"id": "g-32", "name": "Finn Van Der Berg", "callsign": "FB", "avatar": "FB", "elo": 1560, "reps": 215, "streak": 15, "country": "🇳🇱 Hà Lan", "age": 28, "height_cm": 188, "weight_kg": 86, "gender": "male", "fitness_goal": "endurance", "form_score": 90.1},
    {"id": "g-33", "name": "Mia Johansson", "callsign": "MJ", "avatar": "MJ", "elo": 1530, "reps": 210, "streak": 14, "country": "🇸🇪 Thụy Điển", "age": 23, "height_cm": 171, "weight_kg": 61, "gender": "female", "fitness_goal": "calisthenics", "form_score": 89.8},
    {"id": "g-34", "name": "Lê Minh Quân", "callsign": "MQ", "avatar": "MQ", "elo": 1510, "reps": 205, "streak": 14, "country": "🇻🇳 Việt Nam", "age": 24, "height_cm": 175, "weight_kg": 69, "gender": "male", "fitness_goal": "strength", "form_score": 89.5},

    # Gold Tier (1000 - 1499 ELO)
    {"id": "g-35", "name": "Tariq Al-Mansoor", "callsign": "TM", "avatar": "TM", "elo": 1480, "reps": 200, "streak": 13, "country": "🇦🇪 UAE", "age": 29, "height_cm": 182, "weight_kg": 81, "gender": "male", "fitness_goal": "strength", "form_score": 89.2},
    {"id": "g-36", "name": "Zoe Robinson", "callsign": "ZR", "avatar": "ZR", "elo": 1460, "reps": 195, "streak": 13, "country": "🇳🇿 New Zealand", "age": 25, "height_cm": 167, "weight_kg": 57, "gender": "female", "fitness_goal": "endurance", "form_score": 89.0},
    {"id": "g-37", "name": "Ethan Brooks", "callsign": "EB", "avatar": "EB", "elo": 1440, "reps": 190, "streak": 12, "country": "🇺🇸 Hoa Kỳ", "age": 26, "height_cm": 178, "weight_kg": 75, "gender": "male", "fitness_goal": "calisthenics", "form_score": 88.7},
    {"id": "g-38", "name": "Phạm Hoàng Long", "callsign": "HL", "avatar": "HL", "elo": 1420, "reps": 188, "streak": 12, "country": "🇻🇳 Việt Nam", "age": 23, "height_cm": 171, "weight_kg": 65, "gender": "male", "fitness_goal": "strength", "form_score": 88.5},
    {"id": "g-39", "name": "Astrid Lind", "callsign": "AL", "avatar": "AL", "elo": 1400, "reps": 185, "streak": 11, "country": "🇫🇮 Phần Lan", "age": 27, "height_cm": 170, "weight_kg": 60, "gender": "female", "fitness_goal": "mobility", "form_score": 88.2},
    {"id": "g-40", "name": "Diego Ramirez", "callsign": "DR", "avatar": "DR", "elo": 1380, "reps": 182, "streak": 11, "country": "🇦🇷 Argentina", "age": 28, "height_cm": 176, "weight_kg": 73, "gender": "male", "fitness_goal": "strength", "form_score": 88.0},
    {"id": "g-41", "name": "Hana Tanaka", "callsign": "HT", "avatar": "HT", "elo": 1360, "reps": 180, "streak": 10, "country": "🇯🇵 Nhật Bản", "age": 24, "height_cm": 163, "weight_kg": 52, "gender": "female", "fitness_goal": "calisthenics", "form_score": 87.7},
    {"id": "g-42", "name": "Arthur Lefebvre", "callsign": "AL", "avatar": "AL", "elo": 1340, "reps": 178, "streak": 10, "country": "🇫🇷 Pháp", "age": 30, "height_cm": 181, "weight_kg": 79, "gender": "male", "fitness_goal": "endurance", "form_score": 87.5},
    {"id": "g-43", "name": "Vũ Thị Mai", "callsign": "TM", "avatar": "TM", "elo": 1320, "reps": 175, "streak": 10, "country": "🇻🇳 Việt Nam", "age": 22, "height_cm": 160, "weight_kg": 49, "gender": "female", "fitness_goal": "mobility", "form_score": 87.2},
    {"id": "g-44", "name": "Simon Becker", "callsign": "SB", "avatar": "SB", "elo": 1300, "reps": 172, "streak": 9, "country": "🇩🇪 Đức", "age": 27, "height_cm": 179, "weight_kg": 77, "gender": "male", "fitness_goal": "strength", "form_score": 87.0},
    {"id": "g-45", "name": "Chloe Evans", "callsign": "CE", "avatar": "CE", "elo": 1280, "reps": 170, "streak": 9, "country": "🇬🇧 Vương quốc Anh", "age": 25, "height_cm": 166, "weight_kg": 56, "gender": "female", "fitness_goal": "endurance", "form_score": 86.8},
    {"id": "g-46", "name": "Min-seo Kim", "callsign": "MK", "avatar": "MK", "elo": 1260, "reps": 168, "streak": 9, "country": "🇰🇷 Hàn Quốc", "age": 23, "height_cm": 168, "weight_kg": 58, "gender": "female", "fitness_goal": "calisthenics", "form_score": 86.5},
    {"id": "g-47", "name": "Oscar Larsson", "callsign": "OL", "avatar": "OL", "elo": 1240, "reps": 165, "streak": 8, "country": "🇸🇪 Thụy Điển", "age": 29, "height_cm": 184, "weight_kg": 82, "gender": "male", "fitness_goal": "strength", "form_score": 86.2},
    {"id": "g-48", "name": "Nguyễn Đức Thắng", "callsign": "DT", "avatar": "DT", "elo": 1220, "reps": 162, "streak": 8, "country": "🇻🇳 Việt Nam", "age": 24, "height_cm": 174, "weight_kg": 68, "gender": "male", "fitness_goal": "strength", "form_score": 86.0},
    {"id": "g-49", "name": "Lucia Fernandez", "callsign": "LF", "avatar": "LF", "elo": 1200, "reps": 160, "streak": 8, "country": "🇪🇸 Tây Ban Nha", "age": 26, "height_cm": 169, "weight_kg": 61, "gender": "female", "fitness_goal": "mobility", "form_score": 85.8},
    {"id": "g-50", "name": "Thomas Weber", "callsign": "TW", "avatar": "TW", "elo": 1180, "reps": 158, "streak": 7, "country": "🇨🇭 Thụy Sĩ", "age": 28, "height_cm": 178, "weight_kg": 75, "gender": "male", "fitness_goal": "endurance", "form_score": 85.5},
    {"id": "g-51", "name": "Emily Davis", "callsign": "ED", "avatar": "ED", "elo": 1160, "reps": 155, "streak": 7, "country": "🇺🇸 Hoa Kỳ", "age": 24, "height_cm": 165, "weight_kg": 55, "gender": "female", "fitness_goal": "strength", "form_score": 85.2},
    {"id": "g-52", "name": "Ngô Quang Huy", "callsign": "QH", "avatar": "QH", "elo": 1140, "reps": 152, "streak": 7, "country": "🇻🇳 Việt Nam", "age": 23, "height_cm": 172, "weight_kg": 66, "gender": "male", "fitness_goal": "calisthenics", "form_score": 85.0},
    {"id": "g-53", "name": "Marco Fontana", "callsign": "MF", "avatar": "MF", "elo": 1120, "reps": 150, "streak": 6, "country": "🇮🇹 Ý", "age": 31, "height_cm": 177, "weight_kg": 74, "gender": "male", "fitness_goal": "strength", "form_score": 84.8},
    {"id": "g-54", "name": "Chen Yu", "callsign": "CY", "avatar": "CY", "elo": 1100, "reps": 148, "streak": 6, "country": "🇨🇳 Trung Quốc", "age": 25, "height_cm": 173, "weight_kg": 67, "gender": "male", "fitness_goal": "calisthenics", "form_score": 84.5},
    {"id": "g-55", "name": "Fatima Zahra", "callsign": "FZ", "avatar": "FZ", "elo": 1080, "reps": 145, "streak": 6, "country": "🇲🇦 Morocco", "age": 26, "height_cm": 167, "weight_kg": 57, "gender": "female", "fitness_goal": "endurance", "form_score": 84.2},
    {"id": "g-56", "name": "Jack Wilson", "callsign": "JW", "avatar": "JW", "elo": 1060, "reps": 142, "streak": 5, "country": "🇦🇺 Úc", "age": 28, "height_cm": 182, "weight_kg": 80, "gender": "male", "fitness_goal": "strength", "form_score": 84.0},
    {"id": "g-57", "name": "Đoàn Ngọc Linh", "callsign": "NL", "avatar": "NL", "elo": 1040, "reps": 140, "streak": 5, "country": "🇻🇳 Việt Nam", "age": 21, "height_cm": 163, "weight_kg": 52, "gender": "female", "fitness_goal": "mobility", "form_score": 83.8},
    {"id": "g-58", "name": "Jonas Fischer", "callsign": "JF", "avatar": "JF", "elo": 1020, "reps": 138, "streak": 5, "country": "🇦🇹 Áo", "age": 27, "height_cm": 180, "weight_kg": 78, "gender": "male", "fitness_goal": "endurance", "form_score": 83.5},
    {"id": "g-59", "name": "Amber Rose", "callsign": "AR", "avatar": "AR", "elo": 1005, "reps": 135, "streak": 5, "country": "🇬🇧 Vương quốc Anh", "age": 24, "height_cm": 168, "weight_kg": 58, "gender": "female", "fitness_goal": "calisthenics", "form_score": 83.2},

    # Silver Tier (600 - 999 ELO)
    {"id": "g-60", "name": "Brandon Scott", "callsign": "BS", "avatar": "BS", "elo": 980, "reps": 132, "streak": 5, "country": "🇺🇸 Hoa Kỳ", "age": 26, "height_cm": 178, "weight_kg": 76, "gender": "male", "fitness_goal": "strength", "form_score": 83.0},
    {"id": "g-61", "name": "Lê Thị Hoa", "callsign": "TH", "avatar": "TH", "elo": 960, "reps": 130, "streak": 4, "country": "🇻🇳 Việt Nam", "age": 23, "height_cm": 161, "weight_kg": 50, "gender": "female", "fitness_goal": "mobility", "form_score": 82.8},
    {"id": "g-62", "name": "Ivan Petrenko", "callsign": "IP", "avatar": "IP", "elo": 940, "reps": 128, "streak": 4, "country": "🇺🇦 Ukraine", "age": 29, "height_cm": 181, "weight_kg": 80, "gender": "male", "fitness_goal": "strength", "form_score": 82.5},
    {"id": "g-63", "name": "Kaito Suzuki", "callsign": "KS", "avatar": "KS", "elo": 920, "reps": 125, "streak": 4, "country": "🇯🇵 Nhật Bản", "age": 25, "height_cm": 171, "weight_kg": 65, "gender": "male", "fitness_goal": "calisthenics", "form_score": 82.2},
    {"id": "g-64", "name": "Maria Santos", "callsign": "MS", "avatar": "MS", "elo": 900, "reps": 122, "streak": 4, "country": "🇧🇷 Brazil", "age": 27, "height_cm": 166, "weight_kg": 58, "gender": "female", "fitness_goal": "endurance", "form_score": 82.0},
    {"id": "g-65", "name": "Hoàng Gia Bảo", "callsign": "GB", "avatar": "GB", "elo": 880, "reps": 120, "streak": 4, "country": "🇻🇳 Việt Nam", "age": 22, "height_cm": 175, "weight_kg": 69, "gender": "male", "fitness_goal": "strength", "form_score": 81.8},
    {"id": "g-66", "name": "Felix Meyer", "callsign": "FM", "avatar": "FM", "elo": 860, "reps": 118, "streak": 3, "country": "🇩🇪 Đức", "age": 28, "height_cm": 179, "weight_kg": 77, "gender": "male", "fitness_goal": "endurance", "form_score": 81.5},
    {"id": "g-67", "name": "Sophie Laurent", "callsign": "SL", "avatar": "SL", "elo": 840, "reps": 115, "streak": 3, "country": "🇫🇷 Pháp", "age": 24, "height_cm": 167, "weight_kg": 56, "gender": "female", "fitness_goal": "calisthenics", "form_score": 81.2},
    {"id": "g-68", "name": "Daniel Kim", "callsign": "DK", "avatar": "DK", "elo": 820, "reps": 112, "streak": 3, "country": "🇰🇷 Hàn Quốc", "age": 26, "height_cm": 174, "weight_kg": 67, "gender": "male", "fitness_goal": "strength", "form_score": 81.0},
    {"id": "g-69", "name": "Bùi Minh Trí", "callsign": "MT", "avatar": "MT", "elo": 800, "reps": 110, "streak": 3, "country": "🇻🇳 Việt Nam", "age": 25, "height_cm": 173, "weight_kg": 66, "gender": "male", "fitness_goal": "calisthenics", "form_score": 80.8},
    {"id": "g-70", "name": "Clara Morel", "callsign": "CM", "avatar": "CM", "elo": 780, "reps": 108, "streak": 3, "country": "🇧🇪 Bỉ", "age": 25, "height_cm": 168, "weight_kg": 59, "gender": "female", "fitness_goal": "mobility", "form_score": 80.5},
    {"id": "g-71", "name": "Lucas Moretti", "callsign": "LM", "avatar": "LM", "elo": 760, "reps": 105, "streak": 3, "country": "🇮🇹 Ý", "age": 27, "height_cm": 177, "weight_kg": 74, "gender": "male", "fitness_goal": "strength", "form_score": 80.2},
    {"id": "g-72", "name": "Trần Văn Hùng", "callsign": "VH", "avatar": "VH", "elo": 740, "reps": 102, "streak": 3, "country": "🇻🇳 Việt Nam", "age": 23, "height_cm": 170, "weight_kg": 64, "gender": "male", "fitness_goal": "endurance", "form_score": 80.0},
    {"id": "g-73", "name": "Anna Hansen", "callsign": "AH", "avatar": "AH", "elo": 720, "reps": 100, "streak": 2, "country": "🇩🇰 Đan Mạch", "age": 24, "height_cm": 169, "weight_kg": 60, "gender": "female", "fitness_goal": "calisthenics", "form_score": 79.8},
    {"id": "g-74", "name": "Leo Andersson", "callsign": "LA", "avatar": "LA", "elo": 700, "reps": 98, "streak": 2, "country": "🇸🇪 Thụy Điển", "age": 28, "height_cm": 182, "weight_kg": 80, "gender": "male", "fitness_goal": "strength", "form_score": 79.5},
    {"id": "g-75", "name": "Đinh Quốc Việt", "callsign": "QV", "avatar": "QV", "elo": 680, "reps": 95, "streak": 2, "country": "🇻🇳 Việt Nam", "age": 24, "height_cm": 172, "weight_kg": 66, "gender": "male", "fitness_goal": "calisthenics", "form_score": 79.2},
    {"id": "g-76", "name": "Maya Patel", "callsign": "MP", "avatar": "MP", "elo": 660, "reps": 92, "streak": 2, "country": "🇮🇳 Ấn Độ", "age": 23, "height_cm": 164, "weight_kg": 54, "gender": "female", "fitness_goal": "mobility", "form_score": 79.0},
    {"id": "g-77", "name": "Adam Kovacs", "callsign": "AK", "avatar": "AK", "elo": 640, "reps": 90, "streak": 2, "country": "🇭🇺 Hungary", "age": 29, "height_cm": 179, "weight_kg": 76, "gender": "male", "fitness_goal": "endurance", "form_score": 78.8},
    {"id": "g-78", "name": "Phan Thanh Bình", "callsign": "TB", "avatar": "TB", "elo": 620, "reps": 88, "streak": 2, "country": "🇻🇳 Việt Nam", "age": 25, "height_cm": 174, "weight_kg": 68, "gender": "male", "fitness_goal": "strength", "form_score": 78.5},
    {"id": "g-79", "name": "Chloe White", "callsign": "CW", "avatar": "CW", "elo": 605, "reps": 85, "streak": 2, "country": "🇨🇦 Canada", "age": 22, "height_cm": 166, "weight_kg": 56, "gender": "female", "fitness_goal": "calisthenics", "form_score": 78.2},

    # Bronze Tier (300 - 599 ELO)
    {"id": "g-80", "name": "Hugo Bernard", "callsign": "HB", "avatar": "HB", "elo": 580, "reps": 82, "streak": 2, "country": "🇫🇷 Pháp", "age": 26, "height_cm": 176, "weight_kg": 73, "gender": "male", "fitness_goal": "strength", "form_score": 78.0},
    {"id": "g-81", "name": "Nguyễn Khánh An", "callsign": "KA", "avatar": "KA", "elo": 560, "reps": 80, "streak": 2, "country": "🇻🇳 Việt Nam", "age": 21, "height_cm": 162, "weight_kg": 51, "gender": "female", "fitness_goal": "mobility", "form_score": 77.8},
    {"id": "g-82", "name": "Taro Yamada", "callsign": "TY", "avatar": "TY", "elo": 540, "reps": 78, "streak": 2, "country": "🇯🇵 Nhật Bản", "age": 27, "height_cm": 170, "weight_kg": 65, "gender": "male", "fitness_goal": "calisthenics", "form_score": 77.5},
    {"id": "g-83", "name": "Elena Popova", "callsign": "EP", "avatar": "EP", "elo": 520, "reps": 75, "streak": 2, "country": "🇧🇬 Bulgaria", "age": 25, "height_cm": 167, "weight_kg": 58, "gender": "female", "fitness_goal": "endurance", "form_score": 77.2},
    {"id": "g-84", "name": "Võ Văn Trường", "callsign": "VT", "avatar": "VT", "elo": 500, "reps": 72, "streak": 2, "country": "🇻🇳 Việt Nam", "age": 24, "height_cm": 173, "weight_kg": 67, "gender": "male", "fitness_goal": "strength", "form_score": 77.0},
    {"id": "g-85", "name": "Samuel Green", "callsign": "SG", "avatar": "SG", "elo": 480, "reps": 70, "streak": 1, "country": "🇺🇸 Hoa Kỳ", "age": 28, "height_cm": 180, "weight_kg": 79, "gender": "male", "fitness_goal": "calisthenics", "form_score": 76.8},
    {"id": "g-86", "name": "Kenji Sato", "callsign": "KS", "avatar": "KS", "elo": 450, "reps": 68, "streak": 1, "country": "🇯🇵 Nhật Bản", "age": 25, "height_cm": 172, "weight_kg": 66, "gender": "male", "fitness_goal": "strength", "form_score": 76.5},
    {"id": "g-87", "name": "Lưu Cẩm Tú", "callsign": "CT", "avatar": "CT", "elo": 430, "reps": 65, "streak": 1, "country": "🇻🇳 Việt Nam", "age": 22, "height_cm": 160, "weight_kg": 49, "gender": "female", "fitness_goal": "mobility", "form_score": 76.2},
    {"id": "g-88", "name": "Matteo Ricci", "callsign": "MR", "avatar": "MR", "elo": 410, "reps": 62, "streak": 1, "country": "🇮🇹 Ý", "age": 29, "height_cm": 178, "weight_kg": 75, "gender": "male", "fitness_goal": "endurance", "form_score": 76.0},
    {"id": "g-89", "name": "Paul Zimmermann", "callsign": "PZ", "avatar": "PZ", "elo": 380, "reps": 60, "streak": 1, "country": "🇩🇪 Đức", "age": 26, "height_cm": 181, "weight_kg": 80, "gender": "male", "fitness_goal": "strength", "form_score": 75.8},
    {"id": "g-90", "name": "Trương Mỹ Duyên", "callsign": "MD", "avatar": "MD", "elo": 360, "reps": 58, "streak": 1, "country": "🇻🇳 Việt Nam", "age": 23, "height_cm": 164, "weight_kg": 53, "gender": "female", "fitness_goal": "calisthenics", "form_score": 75.5},
    {"id": "g-91", "name": "Lucas Rossi", "callsign": "LR", "avatar": "LR", "elo": 340, "reps": 55, "streak": 1, "country": "🇮🇹 Ý", "age": 26, "height_cm": 177, "weight_kg": 74, "gender": "male", "fitness_goal": "calisthenics", "form_score": 75.2},
    {"id": "g-92", "name": "Filip Novak", "callsign": "FN", "avatar": "FN", "elo": 320, "reps": 52, "streak": 1, "country": "🇨🇿 Séc", "age": 27, "height_cm": 175, "weight_kg": 71, "gender": "male", "fitness_goal": "endurance", "form_score": 75.0},
    {"id": "g-93", "name": "Nguyễn Văn Đạt", "callsign": "VD", "avatar": "VD", "elo": 305, "reps": 50, "streak": 1, "country": "🇻🇳 Việt Nam", "age": 24, "height_cm": 171, "weight_kg": 65, "gender": "male", "fitness_goal": "strength", "form_score": 74.8},

    # Recruit Tier (0 - 299 ELO)
    {"id": "g-94", "name": "Max Taylor", "callsign": "MT", "avatar": "MT", "elo": 280, "reps": 45, "streak": 1, "country": "🇦🇺 Úc", "age": 25, "height_cm": 176, "weight_kg": 73, "gender": "male", "fitness_goal": "strength", "form_score": 74.5},
    {"id": "g-95", "name": "Đặng Thị Hà", "callsign": "TH", "avatar": "TH", "elo": 250, "reps": 40, "streak": 1, "country": "🇻🇳 Việt Nam", "age": 22, "height_cm": 162, "weight_kg": 50, "gender": "female", "fitness_goal": "mobility", "form_score": 74.0},
    {"id": "g-96", "name": "Chloe Dupont", "callsign": "CD", "avatar": "CD", "elo": 210, "reps": 35, "streak": 1, "country": "🇫🇷 Pháp", "age": 24, "height_cm": 165, "weight_kg": 54, "gender": "female", "fitness_goal": "calisthenics", "form_score": 73.5},
    {"id": "g-97", "name": "Liam Nguyen", "callsign": "LN", "avatar": "LN", "elo": 180, "reps": 30, "streak": 1, "country": "🇨🇦 Canada", "age": 23, "height_cm": 173, "weight_kg": 66, "gender": "male", "fitness_goal": "endurance", "form_score": 73.0},
    {"id": "g-98", "name": "Trần Phúc Thịnh", "callsign": "PT", "avatar": "PT", "elo": 140, "reps": 25, "streak": 1, "country": "🇻🇳 Việt Nam", "age": 21, "height_cm": 170, "weight_kg": 63, "gender": "male", "fitness_goal": "strength", "form_score": 72.5},
    {"id": "g-99", "name": "Sara Lindgren", "callsign": "SL", "avatar": "SL", "elo": 90, "reps": 20, "streak": 1, "country": "🇸🇪 Thụy Điển", "age": 23, "height_cm": 167, "weight_kg": 57, "gender": "female", "fitness_goal": "calisthenics", "form_score": 72.0},
    {"id": "g-100", "name": "Arthur Pendelton", "callsign": "AP", "avatar": "AP", "elo": 50, "reps": 15, "streak": 1, "country": "🇬🇧 Vương quốc Anh", "age": 26, "height_cm": 178, "weight_kg": 75, "gender": "male", "fitness_goal": "mobility", "form_score": 71.0},
]

WEEKLY_COMPETITORS = [
    {"id": "w-1", "name": "Marcus K. 👑", "callsign": "MK", "avatar": "MK", "elo": 1840, "reps": 420, "streak": 30, "country": "🇩🇪 Đức", "age": 29, "height_cm": 182, "weight_kg": 80, "gender": "male", "fitness_goal": "strength", "form_score": 96.5},
    {"id": "w-2", "name": "Sarah T. 🥉", "callsign": "ST", "avatar": "ST", "elo": 1610, "reps": 350, "streak": 8, "country": "🇺🇸 Hoa Kỳ", "age": 25, "height_cm": 167, "weight_kg": 57, "gender": "female", "fitness_goal": "endurance", "form_score": 95.8},
    {"id": "w-3", "name": "David Chen", "callsign": "DC", "avatar": "DC", "elo": 1580, "reps": 310, "streak": 12, "country": "🇨🇦 Canada", "age": 26, "height_cm": 176, "weight_kg": 71, "gender": "male", "fitness_goal": "strength", "form_score": 95.2},
    {"id": "w-4", "name": "Elena Rostova", "callsign": "ER", "avatar": "ER", "elo": 1540, "reps": 290, "streak": 5, "country": "🇷🇺 Nga", "age": 24, "height_cm": 170, "weight_kg": 60, "gender": "female", "fitness_goal": "mobility", "form_score": 94.6},
    {"id": "w-5", "name": "Đặng Hoàng Nam", "callsign": "HN", "avatar": "HN", "elo": 1420, "reps": 265, "streak": 14, "country": "🇻🇳 Việt Nam", "age": 23, "height_cm": 174, "weight_kg": 68, "gender": "male", "fitness_goal": "calisthenics", "form_score": 94.0},
    {"id": "w-6", "name": "Sofia Martinez", "callsign": "SM", "avatar": "SM", "elo": 1180, "reps": 220, "streak": 9, "country": "🇪🇸 Tây Ban Nha", "age": 27, "height_cm": 165, "weight_kg": 56, "gender": "female", "fitness_goal": "endurance", "form_score": 92.5},
    {"id": "w-7", "name": "Trần Bảo Vy", "callsign": "BV", "avatar": "BV", "elo": 890, "reps": 195, "streak": 6, "country": "🇻🇳 Việt Nam", "age": 22, "height_cm": 162, "weight_kg": 50, "gender": "female", "fitness_goal": "mobility", "form_score": 91.0},
    {"id": "w-8", "name": "Kenji Sato", "callsign": "KS", "avatar": "KS", "elo": 450, "reps": 180, "streak": 3, "country": "🇯🇵 Nhật Bản", "age": 28, "height_cm": 172, "weight_kg": 66, "gender": "male", "fitness_goal": "strength", "form_score": 88.5},
    {"id": "w-9", "name": "Lucas Rossi", "callsign": "LR", "avatar": "LR", "elo": 340, "reps": 130, "streak": 4, "country": "🇮🇹 Ý", "age": 26, "height_cm": 178, "weight_kg": 74, "gender": "male", "fitness_goal": "calisthenics", "form_score": 86.0},
    {"id": "w-10", "name": "Chloe Dupont", "callsign": "CD", "avatar": "CD", "elo": 120, "reps": 95, "streak": 2, "country": "🇫🇷 Pháp", "age": 25, "height_cm": 166, "weight_kg": 54, "gender": "female", "fitness_goal": "mobility", "form_score": 84.5},
]

FRIENDS_COMPETITORS = [
    {"id": "f-1", "name": "David Chen", "callsign": "DC", "avatar": "DC", "elo": 1580, "reps": 310, "streak": 12, "country": "🇨🇦 Canada", "age": 26, "height_cm": 176, "weight_kg": 71, "gender": "male", "fitness_goal": "strength", "form_score": 95.2},
    {"id": "f-2", "name": "Đặng Hoàng Nam", "callsign": "HN", "avatar": "HN", "elo": 1420, "reps": 265, "streak": 14, "country": "🇻🇳 Việt Nam", "age": 23, "height_cm": 174, "weight_kg": 68, "gender": "male", "fitness_goal": "calisthenics", "form_score": 94.0},
    {"id": "f-3", "name": "Sarah T. 🥉", "callsign": "ST", "avatar": "ST", "elo": 1610, "reps": 350, "streak": 8, "country": "🇺🇸 Hoa Kỳ", "age": 25, "height_cm": 167, "weight_kg": 57, "gender": "female", "fitness_goal": "endurance", "form_score": 95.8},
    {"id": "f-4", "name": "Trần Bảo Vy", "callsign": "BV", "avatar": "BV", "elo": 890, "reps": 195, "streak": 6, "country": "🇻🇳 Việt Nam", "age": 22, "height_cm": 162, "weight_kg": 50, "gender": "female", "fitness_goal": "mobility", "form_score": 91.0},
    {"id": "f-5", "name": "Elena Rostova", "callsign": "ER", "avatar": "ER", "elo": 1540, "reps": 290, "streak": 5, "country": "🇷🇺 Nga", "age": 24, "height_cm": 170, "weight_kg": 60, "gender": "female", "fitness_goal": "mobility", "form_score": 94.6},
]

def enrich_athlete_entry(entry: dict) -> dict:
    elo = entry.get("elo", 0)
    tier_name, next_tier_name, elo_needed, min_elo, next_elo, tier_id = calculate_rank_tier(elo)
    tier_obj = next((t for t in RANK_TIERS if t["id"] == tier_id), RANK_TIERS[0])
    
    h_m = (entry.get("height_cm", 172) or 172) / 100.0
    w_kg = entry.get("weight_kg", 65) or 65
    bmi = round(w_kg / (h_m * h_m), 1)

    res = dict(entry)
    res.update({
        "tier_id": tier_id,
        "tier_name": tier_name,
        "tier_name_vi": tier_obj.get("name_vi", tier_name),
        "tier_name_zh": tier_obj.get("name_zh", tier_name),
        "tier_name_ja": tier_obj.get("name_ja", tier_name),
        "tier_icon": tier_obj.get("icon", "shield_person"),
        "tier_color": tier_obj.get("badge_color", "#94a3b8"),
        "tier_min_elo": min_elo,
        "tier_next_elo": next_elo,
        "elo_needed": elo_needed,
        "bmi": bmi
    })
    return res

def get_leaderboard_data(tab_type: str = "weekly", user_id: int = None, email: str = None, user_dict: dict = None) -> list:
    if not user_dict:
        if user_id:
            u_row = get_user_by_id(user_id)
            user_dict = dict(u_row) if u_row else None
        elif email:
            u_row = get_user_by_email(email)
            user_dict = dict(u_row) if u_row else None
    
    if not user_dict:
        # Fallback to default
        state = load_user_state()
        user_dict = state["user"]

    is_admin = bool(user_dict.get("role") == "admin" or str(user_dict.get("email", "")).lower() in ("admin", "admin@streak.fit") or user_dict.get("name") == "Administrator")
    curr_elo = user_dict.get("elo", 0)

    user_entry = {
        "id": f"user-{user_dict.get('id', 1)}",
        "name": f"{user_dict.get('name', 'Athlete')} (Bạn) ⭐",
        "callsign": user_dict.get("callsign", "AT") or "AT",
        "avatar": user_dict.get("avatar") or user_dict.get("callsign", "AT") or "AT",
        "elo": curr_elo,
        "reps": user_dict.get("daily_completed", 0),
        "streak": user_dict.get("streak_days", 0),
        "country": "🇻🇳 Việt Nam",
        "age": user_dict.get("age", 24) or 24,
        "height_cm": user_dict.get("height_cm", 172.0) or 172.0,
        "weight_kg": user_dict.get("weight_kg", 65.0) or 65.0,
        "gender": user_dict.get("gender", "male") or "male",
        "fitness_goal": user_dict.get("fitness_goal", "strength") or "strength",
        "form_score": 96.0,
        "email": user_dict.get("email", ""),
        "role": user_dict.get("role", "athlete"),
        "is_user": True
    }

    if tab_type == "global":
        raw_list = [dict(a) for a in GLOBAL_TOP_100_DATA]
        if not is_admin:
            raw_list.append(dict(user_entry))
        raw_list.sort(key=lambda x: x["elo"], reverse=True)
        enriched = []
        for idx, item in enumerate(raw_list):
            item["rank"] = idx + 1
            enriched.append(enrich_athlete_entry(item))
        # Ensure user stays visible even if near rank 100
        if not is_admin and any(item.get("is_user") for item in enriched[100:]):
            top_part = enriched[:99]
            user_part = [item for item in enriched if item.get("is_user")]
            return top_part + user_part
        return enriched[:100]

    elif tab_type == "friends":
        raw_list = [dict(a) for a in FRIENDS_COMPETITORS]
        if not is_admin:
            raw_list.append(dict(user_entry))
        raw_list.sort(key=lambda x: x["reps"], reverse=True)
        enriched = []
        for idx, item in enumerate(raw_list):
            item["rank"] = idx + 1
            enriched.append(enrich_athlete_entry(item))
        return enriched

    else:  # weekly
        raw_list = [dict(a) for a in WEEKLY_COMPETITORS]
        if not is_admin:
            raw_list.append(dict(user_entry))
        raw_list.sort(key=lambda x: x["reps"], reverse=True)
        enriched = []
        for idx, item in enumerate(raw_list):
            item["rank"] = idx + 1
            enriched.append(enrich_athlete_entry(item))
        return enriched

def load_user_state(user_id: int = None, email: str = None):
    # Retrieve user from SQLite DB
    user_row = None
    if user_id:
        user_row = get_user_by_id(user_id)
    elif email:
        user_row = get_user_by_email(email)
    
    if not user_row:
        # Default to first verified user or id 1
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE is_verified = 1 ORDER BY id ASC LIMIT 1")
        row = cursor.fetchone()
        conn.close()
        user_row = dict(row) if row else None

    if not user_row:
        user_row = {
            "id": 1,
            "name": "Alex Minh",
            "email": "alex.minh@streak.fit",
            "callsign": "AM",
            "elo": 0,
            "tier": "Recruit Tier",
            "next_tier": "Bronze Tier",
            "elo_needed": 300,
            "streak_days": 0,
            "personal_best_streak": 0,
            "streak_freezes": 1,
            "max_freezes": 2,
            "alert_enabled": 1,
            "alert_time": "20:00",
            "daily_objective": 30,
            "daily_completed": 0,
            "primary_focus": "strength"
        }

    user_dict = dict(user_row)
    user_dict.pop("password_hash", None)
    # Ensure boolean alert_enabled
    user_dict["alert_enabled"] = bool(user_dict.get("alert_enabled", 1))

    # Recalculate tier accurately based on current ELO
    curr_elo = user_dict.get("elo", 0)
    tier_name, next_tier_name, elo_needed, min_elo, next_elo, tier_id = calculate_rank_tier(curr_elo)
    user_dict["tier"] = tier_name
    user_dict["next_tier"] = next_tier_name
    user_dict["elo_needed"] = elo_needed
    user_dict["tier_min_elo"] = min_elo
    user_dict["tier_next_elo"] = next_elo
    user_dict["tier_id"] = tier_id

    # Calculate user's current training day based on streak
    user_day = max(1, user_dict.get("streak_days", 0) + 1)
    
    # Active curriculum based on user's fitness_goal
    user_goal = (user_dict.get("fitness_goal") or "strength").lower()
    if user_goal not in CURRICULA:
        user_goal = "strength"
    plan_info = CURRICULA[user_goal]

    # Load circuit steps state: prefer user's custom AI circuit from DB
    circuit = None
    custom_circuit_raw = user_dict.get("custom_circuit_json")
    if custom_circuit_raw:
        try:
            circuit = json.loads(custom_circuit_raw)
            if isinstance(circuit, dict) and not circuit.get("day"):
                circuit["day"] = user_day
            # Validate that circuit has actual non-empty steps
            if not isinstance(circuit, dict) or not circuit.get("steps") or len(circuit.get("steps")) == 0:
                circuit = None
        except Exception:
            circuit = None

    if not circuit or not circuit.get("steps") or len(circuit.get("steps")) == 0:
        import copy
        # Pick the matching day from plan, wrapping at the end
        day_idx = (user_day - 1) % len(plan_info["days"])
        circuit = copy.deepcopy(plan_info["days"][day_idx])
        circuit["plan_id"] = user_goal
        circuit["plan_name"] = plan_info["name"]

    # Active plan metadata for frontend Roadmap & Day Switching
    current_circuit_day = circuit.get("day", 1)
    active_plan = {
        "id": plan_info["id"],
        "plan_id": plan_info["id"],
        "name": plan_info["name"],
        "name_en": plan_info["name_en"],
        "description": plan_info["description"],
        "icon": plan_info["icon"],
        "current_day": current_circuit_day,
        "total_days": plan_info["duration_days"],
        "days": [
            {
                "day": d["day"],
                "title": d["title"],
                "total_time_mins": d.get("total_time_mins", 15),
                "xp_bounty": d.get("xp_bounty", 250),
                "is_current": (d["day"] == current_circuit_day),
                "is_completed": (d["day"] < current_circuit_day)
            }
            for d in plan_info["days"]
        ]
    }

    # Available plans list for plan switching modal
    available_plans = [
        {
            "id": p["id"],
            "name": p["name"],
            "name_en": p["name_en"],
            "description": p["description"],
            "icon": p["icon"],
            "duration_days": p["duration_days"],
            "is_active": (p["id"] == user_goal)
        }
        for p in CURRICULA.values()
    ]

    # Check if user is administrator
    is_admin = bool(user_dict.get("role") == "admin" or user_dict.get("email", "").lower() in ("admin", "admin@streak.fit") or user_dict.get("name") == "Administrator")
    user_dict["is_admin"] = is_admin

    # Build authentic enriched weekly leaderboard
    weekly_board = get_leaderboard_data(tab_type="weekly", user_dict=user_dict)

    # Real-time ghost match / personal best calculation from DB
    from server.database import get_user_personal_bests
    pb_data = get_user_personal_bests(user_dict["id"])
    if pb_data["has_data"] and pb_data["last_session"]:
        last_s = pb_data["last_session"]
        ghost_reps = last_s.get("reps", 0)
        ghost_form = last_s.get("form_score", 0.0)
        ghost_date = last_s.get("created_at")
        has_past = True
    else:
        ghost_reps = 0
        ghost_form = 0.0
        ghost_date = None
        has_past = False

    yesterday_stat = {
        "reps": ghost_reps,
        "form_score": round(ghost_form, 1),
        "avg_depth": 88.0 if ghost_reps > 0 else 0.0,
        "delta_needed": max(1, (ghost_reps + 2) - user_dict.get("daily_completed", 0)) if has_past else 15,
        "date": ghost_date,
        "has_past_session": has_past
    }

    # Real user events with user-specific participation and progress
    from server.database import get_user_events_with_progress
    events = get_user_events_with_progress(user_dict["id"])

    return {
        "user": user_dict,
        "yesterday": yesterday_stat,
        "circuit": circuit,
        "active_plan": active_plan,
        "available_plans": available_plans,
        "leaderboard": weekly_board,
        "events": events
    }

def select_training_plan(user_id: int, plan_id: str):
    """Switch user's active training plan and reset circuit to Day 1 of selected plan"""
    if plan_id not in CURRICULA:
        plan_id = "strength"
    import copy
    plan_info = CURRICULA[plan_id]
    day1_circuit = copy.deepcopy(plan_info["days"][0])
    day1_circuit["plan_id"] = plan_id
    day1_circuit["plan_name"] = plan_info["name"]

    update_user_profile(user_id, {
        "fitness_goal": plan_id,
        "custom_circuit_json": json.dumps(day1_circuit, ensure_ascii=False)
    })
    return load_user_state(user_id=user_id)

def select_plan_day(user_id: int, day_num: int):
    """Switch active daily workout circuit to a specific day within user's active plan"""
    state = load_user_state(user_id=user_id)
    user_goal = (state["user"].get("fitness_goal") or "strength").lower()
    if user_goal not in CURRICULA:
        user_goal = "strength"
    plan_info = CURRICULA[user_goal]
    
    import copy
    target_day = None
    for d in plan_info["days"]:
        if d["day"] == day_num:
            target_day = copy.deepcopy(d)
            break
    if not target_day:
        target_day = copy.deepcopy(plan_info["days"][0])
        
    target_day["plan_id"] = user_goal
    target_day["plan_name"] = plan_info["name"]

    update_user_profile(user_id, {
        "custom_circuit_json": json.dumps(target_day, ensure_ascii=False)
    })
    return load_user_state(user_id=user_id)

def save_user_state(state):
    os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2, ensure_ascii=False)

def log_workout_rep(exercise_type, is_valid=True, user_id=None):
    state = load_user_state(user_id=user_id)
    uid = state["user"]["id"]

    if is_valid:
        new_completed = state["user"]["daily_completed"] + 1
        update_user_profile(uid, {"daily_completed": new_completed})
        state["user"]["daily_completed"] = new_completed

        # Update current circuit step if matched
        for step in state["circuit"]["steps"]:
            if step["status"] == "in_progress" and step.get("exercise") == exercise_type:
                step["completed"] = min(step["target"], step.get("completed", 0) + 1)
                if step["completed"] >= step["target"]:
                    step["status"] = "completed"
                    next_idx = state["circuit"]["steps"].index(step) + 1
                    if next_idx < len(state["circuit"]["steps"]):
                        state["circuit"]["steps"][next_idx]["status"] = "in_progress"
                break
        
        # Persist updated circuit
        update_user_profile(uid, {"custom_circuit_json": json.dumps(state["circuit"], ensure_ascii=False)})

    return state

def end_workout_session(elo_gain=35, user_id=None, exercise="squat", reps=0, invalid_reps=0, form_score=0.0, calories=0.0, circuit_step_id=None, event_id=None, already_logged_reps=0):
    from server.database import log_workout_session_db, record_workout_for_active_events
    state = load_user_state(user_id=user_id)
    uid = state["user"]["id"]
    delta_reps = max(0, int(reps) - max(0, int(already_logged_reps or 0)))

    # 1. Update event progress and calculate bonus reward ELO
    completed_events = record_workout_for_active_events(uid, exercise, reps, form_score)
    event_bonus_elo = sum(e.get("reward_elo", 0) for e in completed_events)
    
    total_elo_gain = elo_gain + event_bonus_elo
    new_elo = state["user"]["elo"] + total_elo_gain
    
    tier_name, next_tier_name, elo_needed, _, _, _ = calculate_rank_tier(new_elo)
    new_streak = state["user"]["streak_days"] + (1 if state["user"]["streak_days"] == 0 and reps > 0 else 0)
    new_daily = state["user"].get("daily_completed", 0) + delta_reps

    profile_updates = {
        "elo": new_elo,
        "tier": tier_name,
        "next_tier": next_tier_name,
        "elo_needed": elo_needed,
        "streak_days": new_streak,
        "daily_completed": new_daily
    }

    # 2. Update Circuit Step Progression
    circuit = state.get("circuit")
    if circuit and "steps" in circuit:
        matched_step = None
        if circuit_step_id is not None:
            for s in circuit["steps"]:
                if str(s.get("id")) == str(circuit_step_id) or s.get("id") == circuit_step_id:
                    matched_step = s
                    break
        if not matched_step:
            for s in circuit["steps"]:
                if s.get("status") == "in_progress" and s.get("exercise") == exercise:
                    matched_step = s
                    break
        
        if matched_step:
            matched_step["completed"] = min(matched_step.get("target", 15), matched_step.get("completed", 0) + delta_reps)
            matched_step["form_score"] = max(matched_step.get("form_score", 0), form_score)
            if matched_step["completed"] >= matched_step.get("target", 15) or reps >= matched_step.get("target", 15):
                matched_step["status"] = "completed"
                # Unlock next step
                idx = circuit["steps"].index(matched_step)
                if idx + 1 < len(circuit["steps"]):
                    next_s = circuit["steps"][idx + 1]
                    if next_s.get("status") != "completed":
                        next_s["status"] = "in_progress"
        
        # Check if all exercise steps in circuit are completed
        all_done = all(s.get("status") == "completed" or s.get("exercise") == "rest" for s in circuit["steps"])
        if all_done and not circuit.get("all_completed"):
            circuit["all_completed"] = True
            bounty = circuit.get("xp_bounty", 250)
            profile_updates["elo"] += (bounty // 5)  # Bonus 50 ELO for finishing daily circuit
            t_name, nt_name, e_needed, _, _, _ = calculate_rank_tier(profile_updates["elo"])
            profile_updates["tier"] = t_name
            profile_updates["next_tier"] = nt_name
            profile_updates["elo_needed"] = e_needed
            
        profile_updates["custom_circuit_json"] = json.dumps(circuit, ensure_ascii=False)

    update_user_profile(uid, profile_updates)

    # Log to real workouts database
    if reps > 0:
        log_workout_session_db(uid, exercise, reps, invalid_reps, form_score, calories)

    fresh_state = load_user_state(user_id=uid)
    if completed_events:
        fresh_state["completed_events"] = completed_events
    return fresh_state
