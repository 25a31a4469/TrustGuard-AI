from pydantic_settings import BaseSettings
from pathlib import Path
import os


BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    APP_NAME: str = "TRUSTGUARD AI"
    APP_VERSION: str = "1.0.0"
    SECRET_KEY: str = os.getenv(
        "TRUSTGUARD_SECRET_KEY",
        "trustguard-ai-dev-secret-change-in-production-9f8a7b6c5d4e",
    )
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7

    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        f"sqlite:///{(BASE_DIR / 'trustguard.db').as_posix()}",
    )

    MAX_UPLOAD_BYTES: int = 25 * 1024 * 1024  # 25 MB
    MAX_VIDEO_BYTES: int = 50 * 1024 * 1024   # 50 MB
    UPLOAD_DIR: Path = BASE_DIR / "uploads"
    ML_MODELS_DIR: Path = BASE_DIR / "ml_models"

    ALLOWED_IMAGE_EXTENSIONS: tuple[str, ...] = (".png", ".jpg", ".jpeg", ".webp")
    ALLOWED_AUDIO_EXTENSIONS: tuple[str, ...] = (".wav", ".mp3", ".m4a", ".ogg", ".webm")
    ALLOWED_VIDEO_EXTENSIONS: tuple[str, ...] = (".mp4", ".mov", ".webm")

    ADMIN_EMAIL: str = os.getenv("TRUSTGUARD_ADMIN_EMAIL", "admin@trustguard.ai")
    ADMIN_PASSWORD: str = os.getenv("TRUSTGUARD_ADMIN_PASSWORD", "")

    CORS_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]

    # Simple per-IP rate limit (requests per minute for heavy scan endpoints)
    RATE_LIMIT_PER_MINUTE: int = 60

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
settings.ML_MODELS_DIR.mkdir(parents=True, exist_ok=True)
