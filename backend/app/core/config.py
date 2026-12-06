from typing import Optional, List
from pydantic_settings import BaseSettings, SettingsConfigDict
import json


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # === Основные настройки проекта ===
    PROJECT_NAME: str = "Makeup Service"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"
    ENVIRONMENT: str = "development"

    # === База данных ===
    POSTGRES_SERVER: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = ""
    POSTGRES_DB: str = "postgres"
    DATABASE_URL: Optional[str] = None

    # === JWT аутентификация ===
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Почта. ADMIN_EMAIL — Сергей, ANASTASIA_EMAIL — Анастасия.
    RESEND_API_KEY: Optional[str] = None
    RESEND_FROM: str = "noreply@resend.dev"
    ADMIN_EMAIL: str = "georgio1997@mail.ru"
    ANASTASIA_EMAIL: str = "romancha.96@list.ru"
    SITE_URL: str = "https://anastasia-romancha.ru"
    # Фоновый утренний отчёт. В тестах выключается, чтобы не слать письма.
    DIGEST_ENABLED: bool = True

    # === Rate limiting ===
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_DEFAULT: str = "100/minute"
    RATE_LIMIT_AUTH: str = "5/minute"
    RATE_LIMIT_REVIEW: str = "3/hour"
    RATE_LIMIT_BOOKING: str = "10/hour"
    RATE_LIMIT_VISITS: str = "30/hour"

    # === Логирование ===
    DEBUG: bool = False

    # Telegram
    TELEGRAM_BOT_TOKEN: str = ""
    TELEGRAM_ADMIN_CHAT_ID: str = ""

    # === CORS ===
    BACKEND_CORS_ORIGINS: List[str] = ["http://localhost:5173", "http://localhost:3000"]

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if not self.DATABASE_URL:
            self.DATABASE_URL = (
                f"postgresql://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
                f"@{self.POSTGRES_SERVER}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
            )

        if isinstance(self.BACKEND_CORS_ORIGINS, str):
            self.BACKEND_CORS_ORIGINS = json.loads(self.BACKEND_CORS_ORIGINS)


settings = Settings()
