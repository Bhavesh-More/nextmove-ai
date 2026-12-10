from functools import lru_cache
from pathlib import Path

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[4]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=str(REPO_ROOT / ".env"), env_file_encoding="utf-8", extra="ignore")

    app_env: str = "development"
    app_name: str = "NextMove AI"
    api_v1_prefix: str = "/api/v1"

    database_url: str = Field(default="postgresql+asyncpg://nextmove:nextmove@localhost:5432/nextmove")
    redis_url: str = "redis://localhost:6379/0"

    groq_api_key: str = ""
    # Optional extra keys (comma separated) used for automatic rotation when a key hits its quota.
    groq_api_keys: str = ""
    groq_base_url: str = "https://api.groq.com/openai/v1"
    groq_model: str = "openai/gpt-oss-120b"
    groq_reasoning_effort: str | None = None  # gpt-oss only: low | medium | high (None = provider default)

    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    cross_encoder_model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"

    enable_rerank: bool = False
    cors_origins: str = "http://localhost:3010,http://localhost:3000"
    max_resume_size_mb: int = 10
    storage_dir: str = "./storage"
    # Development-only identity. NOT authentication; refused outside dev/test (see validator).
    demo_auth_enabled: bool = True

    @model_validator(mode="after")
    def _validate(self) -> "Settings":
        if not self.database_url.startswith("postgresql+asyncpg://"):
            raise ValueError("DATABASE_URL must use the postgresql+asyncpg:// scheme")
        if self.demo_auth_enabled and self.app_env not in {"development", "test"}:
            raise ValueError("demo auth must be disabled outside development (set DEMO_AUTH_ENABLED=false)")
        return self

    @property
    def all_groq_keys(self) -> list[str]:
        from app.llm.keys import collect_keys

        return collect_keys(self.groq_api_key, self.groq_api_keys)

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
