"""Local configuration; real credentials belong in an untracked .env file."""

from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[1] / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    mongodb_uri: SecretStr = SecretStr("mongodb://127.0.0.1:27017")
    mongodb_database: str = "beforesubmit"
    mongodb_timeout_ms: int = Field(default=2000, ge=100, le=30000)
    session_hours: int = Field(default=12, ge=1, le=168)
    cookie_secure: bool = False  # Set true when deployed behind HTTPS.
    allowed_origins: list[str] = [
        "http://127.0.0.1:5173", "http://localhost:5173",
        "http://127.0.0.1:8000", "http://localhost:8000",
    ]
