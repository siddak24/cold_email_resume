# backend/app/config.py
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional

class Settings(BaseSettings):
    # SMTP settings (matching the .env keys shown earlier)
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_user: Optional[str] = None
    smtp_pass: Optional[str] = None
    from_email: Optional[str] = None

    # app settings (optional)
    app_host: str = "127.0.0.1"
    app_port: int = 8000

    # <-- ADD THIS:
    # local path where tailored resumes / static files are saved
    storage_path: str = "./backend/app/static_storage"

    # Redis URL for RQ queue
    redis_url: str = "redis://localhost:6379"

    # Database settings for MySQL (if not using SQLite)
    database_user: str = "user"
    database_password: str = "password"
    database_host: str = "localhost"
    database_port: int = 3306
    database_name: str = "cold_email_resume"

    # tell pydantic-settings where to load env vars from
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"   # ignore any unexpected env keys instead of raising
    )

# instantiate global settings
settings = Settings()
