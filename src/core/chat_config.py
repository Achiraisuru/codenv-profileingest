from pydantic import PositiveInt
from pydantic_settings import BaseSettings

from src.core.config import Settings


class ChatSettings(BaseSettings):
    """Needed only by the chat API"""

    model_config = Settings.model_config

    # Gemini model that writes the answers
    chat_model: str

    # Question limits, which also cap the Gemini cost
    questions_per_minute: PositiveInt = 10  # for each visitor
    questions_per_day: PositiveInt = 500  # for all visitors together


chat_settings = ChatSettings()
