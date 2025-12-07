import json
from pathlib import Path

DEFAULTS_PATH = Path(__file__).resolve().parent.parent / "config" / "default_settings.json"

def load_default_settings():
    """Загружает дефолтные настройки из JSON-файла."""
    with open(DEFAULTS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)
