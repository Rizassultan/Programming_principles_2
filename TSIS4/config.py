import json
import os

# Grid & Window Dimensions
CELL = 20
COLS = 30
ROWS = 24
HUD_H = 45
WIDTH = COLS * CELL
HEIGHT = ROWS * CELL + HUD_H

# Gameplay Progression
FOODS_PER_LEVEL = 4
BASE_FPS = 7
FPS_STEP = 2

# Colors
BLACK = (15, 15, 20)
WHITE = (255, 255, 255)
GRAY = (35, 38, 45)
DARK_GRAY = (25, 27, 33)
LIGHT_GRAY = (130, 135, 145)
BROWN = (120, 80, 40)
RED = (220, 45, 45)
POISON_COLOR = (135, 10, 25)
GREEN = (50, 205, 50)
GOLD = (255, 215, 0)
CYAN = (0, 210, 255)
ORANGE = (255, 140, 0)
PURPLE = (170, 60, 230)

# Selectable Snake Colors in Settings
SNAKE_COLOR_PRESETS = [
    ("Neon Green", [50, 205, 50]),
    ("Electric Blue", [40, 150, 255]),
    ("Solar Gold", [255, 195, 20]),
    ("Cyber Pink", [240, 60, 160]),
    ("Arctic White", [235, 240, 245]),
]

# Weighted Food Types: weight -> (color, lifetime_ms, spawn_probability)
FOOD_TYPES = {
    1: ((220, 50, 50), 9000, 0.55),
    2: ((255, 165, 0), 6000, 0.30),
    3: ((170, 60, 230), 4000, 0.15),
}

# Power-up Configurations
POWERUP_FIELD_LIFETIME = 8000  # 8 seconds on field
POWERUP_TYPES = {
    "speed": {"color": ORANGE, "label": "S", "duration": 5000},
    "slow": {"color": CYAN, "label": "M", "duration": 5000},
    "shield": {"color": GOLD, "label": "H", "duration": 0},  # Lasts until hit
}

# PostgreSQL Connection Config (override via environment variables if desired)
DB_CONFIG = {
    "dbname": os.environ.get("SNAKE_DB_NAME", "snake_game"),
    "user": os.environ.get("SNAKE_DB_USER", "postgres"),
    "password": os.environ.get("SNAKE_DB_PASS", "postgres"),
    "host": os.environ.get("SNAKE_DB_HOST", "localhost"),
    "port": os.environ.get("SNAKE_DB_PORT", "5432"),
}

# Settings Persistence
SETTINGS_FILE = "settings.json"
DEFAULT_SETTINGS = {
    "snake_color": [50, 205, 50],
    "grid_overlay": True,
    "sound": True,
}


def load_settings():
    if not os.path.exists(SETTINGS_FILE):
        save_settings(DEFAULT_SETTINGS)
        return DEFAULT_SETTINGS.copy()
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            merged = DEFAULT_SETTINGS.copy()
            merged.update(data)
            return merged
    except (json.JSONDecodeError, OSError):
        return DEFAULT_SETTINGS.copy()


def save_settings(settings_dict):
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(settings_dict, f, indent=4) 