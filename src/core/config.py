from pathlib import Path
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=PROJECT_ROOT / ".env", extra="ignore")

    source_type: Literal["local", "blob"] = "local"

    blob_read_write_token: SecretStr | None = None

    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    data_dir: Path = PROJECT_ROOT / "data"

    allowed_extensions: frozenset[str] = frozenset({".md", ".txt"})

    # Gemini: used for embeddings and answers
    gemini_api_key: SecretStr
    embedding_model: str
    embedding_dimensions: int

    # Postgres with pgvector
    database_url: SecretStr

    # Websites whose visitors may use the API
    allowed_origins: list[str] = []


settings = Settings()
