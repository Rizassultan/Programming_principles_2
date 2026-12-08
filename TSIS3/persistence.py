import json
import os
from typing import Any, Dict, List

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SETTINGS_PATH = os.path.join(BASE_DIR, "settings.json")
LEADERBOARD_PATH = os.path.join(BASE_DIR, "leaderboard.json")

DEFAULT_SETTINGS: Dict[str, Any] = {
    "sound": True,
    "car_color": "Blue",
    "difficulty": "Normal",
    "last_username": "Player1",
}

CAR_COLORS: Dict[str, tuple[int, int, int]] = {
    "Blue": (30, 90, 220),
    "Cyan": (0, 180, 216),
    "Emerald": (24, 168, 96),
    "Purple": (145, 65, 210),
    "Orange": (235, 120, 25),
}

DIFFICULTY_CONFIG: Dict[str, Dict[str, float]] = {
    "Easy": {
        "base_speed": 4.2,
        "traffic_spawn_ms": 1450,
        "hazard_spawn_ms": 1750,
        "score_mult": 0.85,
    },
    "Normal": {
        "base_speed": 5.2,
        "traffic_spawn_ms": 1100,
        "hazard_spawn_ms": 1350,
        "score_mult": 1.0,
    },
    "Hard": {
        "base_speed": 6.4,
        "traffic_spawn_ms": 820,
        "hazard_spawn_ms": 1000,
        "score_mult": 1.3,
    },
}


def load_settings() -> Dict[str, Any]:
    if not os.path.exists(SETTINGS_PATH):
        save_settings(DEFAULT_SETTINGS.copy())
        return DEFAULT_SETTINGS.copy()
    try:
        with open(SETTINGS_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        merged = DEFAULT_SETTINGS.copy()
        if isinstance(data, dict):
            merged.update(data)
        if merged["car_color"] not in CAR_COLORS:
            merged["car_color"] = DEFAULT_SETTINGS["car_color"]
        if merged["difficulty"] not in DIFFICULTY_CONFIG:
            merged["difficulty"] = DEFAULT_SETTINGS["difficulty"]
        merged["sound"] = bool(merged["sound"])
        name = str(merged.get("last_username") or "Player1").strip()[:16]
        merged["last_username"] = name if name else "Player1"
        return merged
    except (OSError, json.JSONDecodeError):
        return DEFAULT_SETTINGS.copy()


def save_settings(settings: Dict[str, Any]) -> None:
    try:
        with open(SETTINGS_PATH, "w", encoding="utf-8") as f:
            json.dump(settings, f, indent=2, ensure_ascii=False)
    except OSError:
        pass


def load_leaderboard() -> List[Dict[str, Any]]:
    if not os.path.exists(LEADERBOARD_PATH):
        save_leaderboard([])
        return []
    try:
        with open(LEADERBOARD_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, list):
            return []
        cleaned = []
        for entry in data:
            if isinstance(entry, dict) and "name" in entry and "score" in entry:
                cleaned.append({
                    "name": str(entry["name"])[:16] or "Player1",
                    "score": int(entry.get("score", 0)),
                    "distance": int(entry.get("distance", 0)),
                    "coins": int(entry.get("coins", 0)),
                })
        cleaned.sort(key=lambda x: (-x["score"], -x["distance"]))
        return cleaned[:10]
    except (OSError, json.JSONDecodeError):
        return []


def save_leaderboard(entries: List[Dict[str, Any]]) -> None:
    try:
        with open(LEADERBOARD_PATH, "w", encoding="utf-8") as f:
            json.dump(entries[:10], f, indent=2, ensure_ascii=False)
    except OSError:
        pass


def record_score(name: str, score: int, distance: int, coins: int) -> List[Dict[str, Any]]:
    entries = load_leaderboard()
    clean_name = name.strip()[:16] if name and name.strip() else "Player1"
    entries.append({
        "name": clean_name,
        "score": int(score),
        "distance": int(distance),
        "coins": int(coins),
    })
    entries.sort(key=lambda x: (-x["score"], -x["distance"]))
    top10 = entries[:10]
    save_leaderboard(top10)
    return top10