from functools import lru_cache
from pathlib import Path
from typing import List
from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent.parent
DEFAULT_DEV_SECRET = "fixtrace-dev-secret-key-change-in-production-2027"


class Settings(BaseSettings):
    APP_NAME: str = "FIXTRACE API"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    DEMO_MODE: bool = False

    DATABASE_URL: str = f"sqlite:///{(BASE_DIR / 'fixtrace.db').as_posix()}"

    SECRET_KEY: str = DEFAULT_DEV_SECRET
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 720

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    STORAGE_BACKEND: str = "local"
    UPLOAD_DIR: str = str(BASE_DIR / "uploads")
    MAX_UPLOAD_SIZE_MB: int = 10

    CLOUDINARY_CLOUD_NAME: str = ""
    CLOUDINARY_API_KEY: str = ""
    CLOUDINARY_API_SECRET: str = ""

    YOLO_MODEL_PATH: str = str(BASE_DIR.parent / "ai" / "models" / "yolov8n.pt")
    CUSTOM_INDIAN_MODEL_PATH: str = str(BASE_DIR.parent / "ai" / "models" / "fixtrace_india_roads.pt")
    YOLO_CONFIDENCE_THRESHOLD: float = 0.25
    ENABLE_YOLO: bool = True

    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"

    RATE_LIMIT_REQUESTS_PER_MINUTE: int = 180

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @model_validator(mode="after")
    def validate_production_secrets(self):
        if self.ENVIRONMENT.lower() == "production" and (
            self.SECRET_KEY == DEFAULT_DEV_SECRET or len(self.SECRET_KEY) < 32
        ):
            raise ValueError(
                "In production, SECRET_KEY must be overridden with a strong random secret (>= 32 chars)."
            )
        return self

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def upload_path(self) -> Path:
        p = Path(self.UPLOAD_DIR)
        if not p.is_absolute():
            p = BASE_DIR / p
        p.mkdir(parents=True, exist_ok=True)
        return p


@lru_cache()
def get_settings() -> Settings:
    return Settings()
