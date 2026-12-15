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
    vllm_base_url: str = "http://127.0.0.1:8001/v1"
    vllm_api_key: SecretStr = SecretStr("")
    vllm_model: str = "Qwen/Qwen3-4B-Instruct-2507-FP8"
    vllm_timeout_seconds: int = Field(default=120, ge=5, le=300)
    vllm_max_input_chars: int = Field(default=12000, ge=100, le=20000)
    vllm_max_output_tokens: int = Field(default=3072, ge=256, le=4096)
    allowed_origins: list[str] = [
        "http://127.0.0.1:5173", "http://localhost:5173",
        "http://127.0.0.1:8000", "http://localhost:8000",
    ]
