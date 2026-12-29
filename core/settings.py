import json
import os

from core.config import get_user_data_dir
from core.logger import get_logger

logger = get_logger("settings")


def _settings_path() -> str:
    return os.path.join(get_user_data_dir(), "settings.json")


def _load_data() -> dict:
    try:
        with open(_settings_path(), "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def load_theme() -> str:
    theme = _load_data().get("theme")
    return theme if theme in ("dark", "light") else "dark"


def save_theme(theme_name: str) -> None:
    data = _load_data()
    data["theme"] = theme_name
    try:
        path = _settings_path()
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f)
    except OSError as exc:
        logger.warning("Tema ayari kaydedilemedi: %s", exc)
