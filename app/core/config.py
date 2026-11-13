from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Runtime settings. Secrets are loaded from the environment, never logged."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_timeout_seconds: int = Field(default=180, ge=1, le=600)
    ollama_chat_model: str = "qwen3.5:4b"
    ollama_embedding_model: str = "nomic-embed-text:latest"
    qdrant_url: str = "http://127.0.0.1:6333"
    qdrant_api_key: str | None = None
    qdrant_collection: str = "local_knowledge"
    project_db_path: Path = PROJECT_ROOT / "data" / "local_ai_projects.sqlite3"
    project_upload_dir: Path = PROJECT_ROOT / "data" / "project_documents"
    embedding_size: int = Field(default=768, gt=0)
    chunk_size: int = Field(default=1_000, gt=0, le=10_000)
    chunk_overlap: int = Field(default=150, ge=0)
    retrieval_limit: int = Field(default=5, ge=1, le=20)
    evidence_candidate_limit: int = Field(default=3, ge=1, le=5)
    evidence_output_tokens: int = Field(default=128, ge=32, le=512)
    answer_output_tokens: int = Field(default=512, ge=64, le=2_048)
    max_document_chars: int = Field(default=200_000, gt=0, le=200_000)
    mcp_server_path: Path = PROJECT_ROOT / "mcp-servers" / "restricted-dev" / "server.py"
    local_ai_api_key: SecretStr | None = None

    @model_validator(mode="after")
    def validate_chunk_overlap(self) -> "Settings":
        if self.chunk_overlap >= self.chunk_size:
            raise ValueError("chunk_overlap must be smaller than chunk_size")
        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
