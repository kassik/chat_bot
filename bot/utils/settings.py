# bot/utils/settings.py
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # --- BOT ---
    BOT_TOKEN: str
    WEBAPP_URL: str = "https://your-domain.tld"

    # --- DATABASE ---
    MYSQL_HOST: str = "localhost"
    MYSQL_PORT: int = 3306
    MYSQL_USER: str = "root"
    MYSQL_PASSWORD: str = "aa1b8rus"
    MYSQL_DB: str = "lunaai"

    # --- INFERENCE ---
    INFER_URL: str = "http://127.0.0.1:8000/predict"
    MODEL_NAME: str = "deepvk/RuModernBERT-base"
    SPAM_CKPT: str = "./models/spam"
    ADS_CKPT: str = "./models/ads"
    JOBS_CKPT: str = "./models/jobs"
    TRADE_CKPT: str = "./models/trade"

    # --- OPTIONS ---
    MUTE_DURATION_SEC: int = 3600
    WARN_DECAY_DAYS: int = 30
    LOG_LEVEL: str = "INFO"

    class Config:
        env_file = ".env"
        extra = "ignore"  # <- можно включить, чтобы игнорировать неизвестные ключи

settings = Settings()
