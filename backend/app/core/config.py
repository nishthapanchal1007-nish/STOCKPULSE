from functools import lru_cache
from pathlib import Path
<<<<<<< HEAD
from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_DEV_JWT_SECRET = "stockpulse-dev-secret-change-in-production-min-32-chars"
_DEV_ENVS = {"development", "dev", "local"}

=======
from pydantic_settings import BaseSettings, SettingsConfigDict

>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "STOCKPULSE AI API"
    APP_ENV: str = "development"
    DEBUG: bool = True
    API_PREFIX: str = "/api"

<<<<<<< HEAD
    JWT_SECRET_KEY: str = DEFAULT_DEV_JWT_SECRET
=======
    JWT_SECRET_KEY: str = "stockpulse-dev-secret-change-in-production-min-32-chars"
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    PASSWORD_RESET_EXPIRE_MINUTES: int = 30

    DATABASE_URL: str = "sqlite:///./stockpulse.db"

    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"
    UPLOAD_DIR: str = "uploads"
    MAX_UPLOAD_SIZE_MB: int = 10

    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    EMAIL_FROM: str = "noreply@stockpulse.local"

<<<<<<< HEAD
    @model_validator(mode="after")
    def validate_production_security(self) -> "Settings":
        env = self.APP_ENV.strip().lower()
        if env not in _DEV_ENVS:
            if self.DEBUG:
                raise ValueError("DEBUG must be False when APP_ENV is outside development.")
            secret = self.JWT_SECRET_KEY.strip()
            lower_secret = secret.lower()
            weak_markers = ("change-in-production", "changeme", "default", "dev-secret")
            if (
                len(secret) < 32
                or secret == DEFAULT_DEV_JWT_SECRET
                or any(marker in lower_secret for marker in weak_markers)
                or len(set(secret)) < 10
            ):
                raise ValueError(
                    "JWT_SECRET_KEY must be a strong, non-default secret (at least 32 characters with sufficient entropy) outside development."
                )
        return self

=======
>>>>>>> fb2013280605010b786eeea5dc4a8fc9599f4477
    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def upload_path(self) -> Path:
        p = Path(self.UPLOAD_DIR)
        p.mkdir(parents=True, exist_ok=True)
        return p


@lru_cache
def get_settings() -> Settings:
    return Settings()
