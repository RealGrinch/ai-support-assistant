"""Application settings loaded from environment variables and .env."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

LLMProviderName = Literal["openai", "gigachat", "yandexgpt", "fake"]
EmbeddingProviderName = Literal["fastembed", "fake"]
VectorStoreName = Literal["chroma", "faiss", "memory"]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "Cedar Lane Support"
    log_level: str = "INFO"
    data_dir: Path = Path("./data")
    kb_dir: Path = Path("./examples/kb")

    chunk_size: int = Field(default=800, ge=100)
    chunk_overlap: int = Field(default=120, ge=0)
    retrieval_top_k: int = Field(default=4, ge=1, le=20)
    confidence_threshold: float = Field(default=0.35, ge=0.0, le=1.0)
    max_history_messages: int = Field(default=8, ge=0, le=40)
    agent_max_steps: int = Field(default=4, ge=1, le=8)

    embedding_provider: EmbeddingProviderName = "fastembed"
    embedding_model: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    embedding_cache_dir: Path = Path("./data/models")
    fake_embedding_dim: int = Field(default=64, ge=8)

    vector_store: VectorStoreName = "chroma"
    chroma_dir: Path = Path("./data/chroma")
    faiss_dir: Path = Path("./data/faiss")
    collection_name: str = "knowledge_base"

    llm_provider: LLMProviderName = "openai"
    llm_temperature: float = Field(default=0.2, ge=0.0, le=2.0)
    llm_max_tokens: int = Field(default=800, ge=32)
    llm_timeout_seconds: float = Field(default=60.0, gt=0)

    openai_base_url: str = "http://localhost:11434/v1"
    openai_api_key: str = "ollama"
    openai_model: str = "llama3.1"

    gigachat_credentials: str = ""
    gigachat_scope: str = "GIGACHAT_API_PERS"
    gigachat_model: str = "GigaChat"
    gigachat_auth_url: str = "https://ngw.devices.sberbank.ru:9443/api/v2/oauth"
    gigachat_base_url: str = "https://api.giga.chat"
    gigachat_verify_ssl: bool = True

    yandex_api_key: str = ""
    yandex_folder_id: str = ""
    yandex_model: str = "yandexgpt-lite"
    yandex_base_url: str = "https://llm.api.cloud.yandex.net"

    telegram_bot_token: str = ""
    telegram_admin_ids: Annotated[list[int], NoDecode] = Field(default_factory=list)

    api_host: str = "0.0.0.0"
    api_port: int = 8000
    sqlite_path: Path = Path("./data/assistant.db")

    @field_validator("telegram_admin_ids", mode="before")
    @classmethod
    def parse_admin_ids(cls, value: object) -> list[int]:
        if value is None or value == "":
            return []
        if isinstance(value, list):
            return [int(item) for item in value]
        if isinstance(value, int):
            return [value]
        text = str(value).strip()
        if not text:
            return []
        return [int(part.strip()) for part in text.split(",") if part.strip()]

    @field_validator("chunk_overlap")
    @classmethod
    def overlap_smaller_than_chunk(cls, value: int, info: object) -> int:
        data = getattr(info, "data", {})
        chunk_size = data.get("chunk_size", 800)
        if value >= chunk_size:
            raise ValueError("chunk_overlap must be smaller than chunk_size")
        return value

    def ensure_data_dirs(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.sqlite_path.parent.mkdir(parents=True, exist_ok=True)
        self.chroma_dir.mkdir(parents=True, exist_ok=True)
        self.faiss_dir.mkdir(parents=True, exist_ok=True)
        self.embedding_cache_dir.mkdir(parents=True, exist_ok=True)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
