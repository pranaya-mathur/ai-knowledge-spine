from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

_REPO_ENV = Path(__file__).resolve().parents[4] / ".env"


class Settings(BaseSettings):
    app_name: str = "AI Knowledge Spine Memory API"
    environment: str = "local"
    database_url: str = Field(
        default="sqlite+pysqlite:///:memory:",
        description="SQLAlchemy database URL for the memory API.",
    )

    # Ollama — read directly from the bare OLLAMA_* keys in .env
    ollama_enabled: bool = Field(default=True, validation_alias="OLLAMA_ENABLED")
    ollama_base_url: str = Field(default="http://127.0.0.1:11434", validation_alias="OLLAMA_BASE_URL")
    ollama_embedding_model: str = Field(default="qwen3-embedding:8b", validation_alias="OLLAMA_EMBEDDING_MODEL")
    ollama_generation_model: str = Field(default="qwen3.5:9b", validation_alias="OLLAMA_GENERATION_MODEL")
    ollama_timeout_seconds: float = Field(default=120.0, validation_alias="OLLAMA_TIMEOUT_SECONDS")

    model_config = SettingsConfigDict(
        env_prefix="AKS_",
        env_file=str(_REPO_ENV),
        extra="ignore",
        populate_by_name=True,
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
