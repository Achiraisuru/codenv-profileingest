from typing import Self

from pydantic import Field, PositiveInt, SecretStr, model_validator
from pydantic_settings import BaseSettings

from src.core.config import Settings


class ChatSettings(BaseSettings):
    """Needed only by the chat API"""

    model_config = Settings.model_config

    # Gemini model that writes the answers
    chat_model: str

    # Question limits, which also cap the Gemini cost
    questions_per_minute: PositiveInt = 10  # for each visitor
    questions_per_visitor_per_day: PositiveInt = 50
    questions_per_day: PositiveInt = 500  # for all visitors together

    # Hides visitor IPs in the database. Required, so real IPs are never stored
    ip_hash_key: SecretStr = Field(min_length=32)

    # Langfuse records each question when both keys are set
    langfuse_public_key: str | None = None
    langfuse_secret_key: SecretStr | None = None
    langfuse_base_url: str = "https://cloud.langfuse.com"
    langfuse_tracing_environment: str = "development"

    @model_validator(mode="after")
    def check_langfuse_keys(self) -> Self:
        if bool(self.langfuse_public_key) != bool(self.langfuse_secret_key):
            raise ValueError("Set both Langfuse keys, or neither")
        return self


chat_settings = ChatSettings()
