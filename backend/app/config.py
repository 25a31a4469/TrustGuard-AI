from pydantic_settings import BaseSettings
from pathlib import Path
from urllib.parse import urlparse
import json
import os


BASE_DIR = Path(__file__).resolve().parent.parent

DEFAULT_DEV_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:5174",
    "http://127.0.0.1:5174",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "https://trustguard-frontend-jvdp.onrender.com",
    "https://25a31a4469.github.io",
]


def _parse_origins(raw_cors: str, frontend_url: str) -> list[str]:
    origins: list[str] = list(DEFAULT_DEV_ORIGINS)

    def _add(url: str) -> None:
        cleaned = (url or "").strip().rstrip("/")
        if not cleaned:
            return
        # Browsers send Origin without URL subpaths (e.g. https://user.github.io for /TrustGuard-AI/)
        parsed = urlparse(cleaned)
        origin = f"{parsed.scheme}://{parsed.netloc}" if parsed.scheme and parsed.netloc else cleaned
        if origin and origin not in origins:
            origins.append(origin)

    if frontend_url:
        for item in frontend_url.split(","):
            _add(item)

    raw = (raw_cors or "").strip()
    if raw:
        if raw.startswith("["):
            try:
                parsed = json.loads(raw)
                if isinstance(parsed, list):
                    for item in parsed:
                        _add(str(item))
                    return origins
            except Exception:
                pass
        for item in raw.split(","):
            _add(item)

    return origins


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
    ALLOWED_DOCUMENT_EXTENSIONS: tuple[str, ...] = (".png", ".jpg", ".jpeg", ".webp", ".pdf")
    ALLOWED_AUDIO_EXTENSIONS: tuple[str, ...] = (".wav", ".mp3", ".m4a", ".ogg", ".webm")
    ALLOWED_VIDEO_EXTENSIONS: tuple[str, ...] = (".mp4", ".mov", ".webm")

    ADMIN_EMAIL: str = os.getenv("TRUSTGUARD_ADMIN_EMAIL", "admin@trustguard.ai")
    ADMIN_PASSWORD: str = os.getenv("TRUSTGUARD_ADMIN_PASSWORD", "")

    FRONTEND_URL: str = os.getenv("FRONTEND_URL", "")
    CORS_ORIGINS: str = os.getenv("CORS_ORIGINS", "")

    @property
    def cors_origins_list(self) -> list[str]:
        return _parse_origins(self.CORS_ORIGINS, self.FRONTEND_URL)

    # Simple per-IP rate limit (requests per minute for heavy scan endpoints)
    RATE_LIMIT_PER_MINUTE: int = 60

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
settings.ML_MODELS_DIR.mkdir(parents=True, exist_ok=True)
