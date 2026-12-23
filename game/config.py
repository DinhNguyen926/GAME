"""Global configuration, constants, palettes, and spell/gesture definitions."""

from __future__ import annotations
import os
import sys

# Screen & timing
SCREEN_W = 1280
SCREEN_H = 720
FPS = 60
GAME_TITLE = "THE LAST MAGE – Pháp Sư Cuối Cùng (21-Point Hand Control)"

# Arena bounds during boss fights
ARENA_LEFT = 48
ARENA_RIGHT = SCREEN_W - 48
ARENA_TOP = 92
ARENA_BOTTOM = SCREEN_H - 96

# Paths (supports both normal Python execution and PyInstaller frozen .exe)
if getattr(sys, "frozen", False):
    RESOURCE_DIR = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    RESOURCE_DIR = BASE_DIR

DEFAULT_MODEL_PATHS = [
    os.path.join(BASE_DIR, "hand_landmarker.task"),
    os.path.join(RESOURCE_DIR, "hand_landmarker.task"),
    os.path.join(BASE_DIR, "models", "hand_landmarker.task"),
    os.path.join(RESOURCE_DIR, "models", "hand_landmarker.task"),
    os.path.join(BASE_DIR, "assets", "hand_landmarker.task"),
]

# Colors
C_BG_DARK = (11, 10, 20)
C_PANEL = (18, 17, 32)
C_PANEL_ALPHA = (16, 15, 28, 224)
C_BORDER = (98, 88, 148)
C_BORDER_GOLD = (224, 188, 108)
C_TEXT = (242, 240, 248)
C_TEXT_DIM = (172, 168, 198)
C_GOLD = (246, 206, 104)
C_CYAN = (96, 224, 248)
C_ARCANE = (146, 128, 255)
C_FIRE = (255, 118, 52)
C_ICE = (112, 228, 255)
C_THUNDER = (255, 232, 92)
C_SHIELD = (118, 245, 206)
C_CRIMSON = (224, 58, 76)
C_GREEN = (98, 218, 132)
C_PURPLE = (176, 98, 245)

# Hand gesture identifiers
GESTURE_NONE = "NONE"
GESTURE_POINT = "POINT"        # 1 finger (Index) -> Arcane Bolt
GESTURE_FIST = "FIST"          # 0 fingers -> Fireball (Ch1 reward)
GESTURE_PEACE = "PEACE"        # 2 fingers (V-sign) -> Ice Arrow (Ch2 reward)
GESTURE_THREE = "THREE"        # 3 fingers -> Thunder (Ch3 reward)
GESTURE_FOUR = "FOUR"          # 4 fingers (no thumb) -> Hidden Spell: Arcane Nova!
GESTURE_OPEN_PALM = "OPEN"     # 5 fingers -> Magical Shield (Ch4 reward) / Mana Focus
GESTURE_PINCH = "PINCH"        # Thumb + Index touch (OK / Pinch) -> UI Confirm

GESTURE_LABELS_VI = {
    GESTURE_NONE: "Không có tay",
    GESTURE_POINT: "1 Ngón (Chỉ trỏ)",
    GESTURE_FIST: "Nắm đấm (0 ngón)",
    GESTURE_PEACE: "2 Ngón (Chữ V)",
    GESTURE_THREE: "3 Ngón tay",
    GESTURE_FOUR: "4 Ngón (Phép Ẩn)",
    GESTURE_OPEN_PALM: "Xòe bàn tay (5 ngón)",
    GESTURE_PINCH: "Chụm ngón (Xác nhận)",
}

# Spells definition
SPELLS = {
    "arcane": {
        "id": "arcane",
        "name": "Tia Ma Pháp",
        "en_name": "Arcane Bolt",
        "gesture": GESTURE_POINT,
        "gesture_vi": "1 Ngón (Chỉ trỏ)",
        "key_hint": "Chuột trái / 1",
        "color": C_ARCANE,
        "mana_cost": 3.5,
        "cooldown": 0.24,
        "damage": 11,
        "unlock_chapter": 0,  # Available from start
        "desc": "Phóng tia ma lực cổ xưa nhanh, tiêu hao ít năng lượng.",
    },
    "fireball": {
        "id": "fireball",
        "name": "Cầu Lửa",
        "en_name": "Fireball",
        "gesture": GESTURE_FIST,
        "gesture_vi": "Nắm đấm",
        "key_hint": "Phím 2 / Chuột P",
        "color": C_FIRE,
        "mana_cost": 15.0,
        "cooldown": 0.68,
        "damage": 34,
        "unlock_chapter": 1,  # Reward from Chapter 1: Arthas
        "desc": "Bắn cầu lửa rực cháy phát nổ gây sát thương lớn và thiêu rụi đạn nhỏ.",
    },
    "ice_arrow": {
        "id": "ice_arrow",
        "name": "Mũi Tên Băng",
        "en_name": "Ice Arrow",
        "gesture": GESTURE_PEACE,
        "gesture_vi": "2 Ngón (Chữ V)",
        "key_hint": "Phím 3",
        "color": C_ICE,
        "mana_cost": 14.0,
        "cooldown": 0.56,
        "damage": 14,  # x3 arrows = 42 max
        "unlock_chapter": 2,  # Reward from Chapter 2: Sylva
        "desc": "Bắn 3 mũi tên băng hình quạt, làm chậm kẻ thù và đạn phép.",
    },
    "thunder": {
        "id": "thunder",
        "name": "Sấm Sét",
        "en_name": "Thunder",
        "gesture": GESTURE_THREE,
        "gesture_vi": "3 Ngón tay",
        "key_hint": "Phím 4",
        "color": C_THUNDER,
        "mana_cost": 26.0,
        "cooldown": 1.25,
        "damage": 62,
        "unlock_chapter": 3,  # Reward from Chapter 3: Ignar
        "desc": "Triệu hồi thiên lôi giáng thẳng xuống mục tiêu, gây sát thương cực đại.",
    },
    "shield": {
        "id": "shield",
        "name": "Khiên Ma Pháp",
        "en_name": "Magical Shield",
        "gesture": GESTURE_OPEN_PALM,
        "gesture_vi": "Xòe bàn tay",
        "key_hint": "Giữ Space / 5",
        "color": C_SHIELD,
        "mana_cost": 13.0,  # per second while held
        "cooldown": 0.08,
        "damage": 20,  # reflected projectile damage
        "unlock_chapter": 4,  # Reward from Chapter 4: Veleria
        "desc": "Dựng kết giới pha lê quanh Aether, chặn đòn và phản ngược đạn phép!",
        "upgrade_desc": "Phản ngược đòn + bắn 2 tia phản chấn tự động aim trả sát thương cho Trùm!",
    },
    "nova": {
        "id": "nova",
        "name": "Tinh Vân Hư Vô",
        "en_name": "Arcane Nova (Ẩn)",
        "gesture": GESTURE_FOUR,
        "gesture_vi": "4 Ngón tay",
        "key_hint": "Phím 6",
        "color": (226, 134, 255),
        "mana_cost": 38.0,
        "cooldown": 3.6,
        "damage": 88,
        "unlock_chapter": 99,  # Secret spell unlocked via Memory Shards / Secret Room / H menu
        "desc": "PHÉP ẨN: Xóa sạch đạn quanh sân, giáng sóng tinh vân cực đại lên Trùm & toàn bộ Quái!",
        "upgrade_desc": "Phép thuật ẩn cổ xưa đã ở trạng thái tối thượng!",
    },
}

SPELL_ORDER = ["arcane", "fireball", "ice_arrow", "thunder", "shield"]
UPGRADEABLE_SPELLS = ["fireball", "ice_arrow", "thunder", "shield"]
ALL_SPELLS_WITH_SECRET = ["arcane", "fireball", "ice_arrow", "thunder", "shield", "nova"]

# Ma Thach upgrade descriptions
SPELL_UPGRADE_INFO = {
    "fireball": ("Cầu Lửa Phân Tán", "Nổ tung thành 5 cầu lửa con tự động đuổi theo Quái & Trùm!"),
    "ice_arrow": ("Mũi Tên Vĩnh Băng", "Đóng băng cứng Quái phụ (2.2s) và làm chậm Trùm cực mạnh (55%)!"),
    "thunder": ("Thiên Lôi Liên Hoàn", "Giáng sét kép & lan sét hồ quang lên TẤT CẢ Quái phụ trên sân!"),
    "shield": ("Khiên Phản Chấn", "Chặn đòn & tự bắn 2 tia phản chấn tự động aim gây sát thương ngược!"),
}

# Ancient Relics (Side Quest collectibles in Secret Room)
RELICS = {
    "arthas_ring": {
        "name": "Nhẫn Thề Ước (Arthas)",
        "chapter": 1,
        "bonus_desc": "+20 HP tối đa & +15% Phá Giáp Trùm",
        "color": C_CRIMSON,
    },
    "sylva_dew": {
        "name": "Giọt Sương Đại Ngàn (Sylva)",
        "chapter": 2,
        "bonus_desc": "+25% tốc độ hồi Mana & +20% sát thương Băng",
        "color": C_GREEN,
    },
    "ignar_shard": {
        "name": "Mảnh Đe Khởi Nguyên (Ignar)",
        "chapter": 3,
        "bonus_desc": "+25% sát thương Phản Ứng Nguyên Tố",
        "color": C_FIRE,
    },
    "lyra_mirror": {
        "name": "Gương Ký Ức (Lyra)",
        "chapter": 4,
        "bonus_desc": "+18% sát thương Toàn bộ & hé lộ sự thật về Nox",
        "color": C_PURPLE,
    },
}

# 21-point hand skeleton connections
HAND_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),         # Thumb
    (0, 5), (5, 6), (6, 7), (7, 8),         # Index
    (0, 9), (9, 10), (10, 11), (11, 12),    # Middle
    (0, 13), (13, 14), (14, 15), (15, 16),  # Ring
    (0, 17), (17, 18), (18, 19), (19, 20),  # Pinky
    (5, 9), (9, 13), (13, 17),              # Palm ridge
]

FINGERTIP_IDS = (4, 8, 12, 16, 20)
