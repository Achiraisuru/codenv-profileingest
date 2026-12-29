from collections.abc import Iterator
from functools import lru_cache

from langchain_core.callbacks import BaseCallbackHandler
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel, Field

from src.core.chat_config import chat_settings
from src.core.config import settings


class LLMAnswer(BaseModel):
    """The format Gemini must reply in."""

    answer: str
    used_sections: list[int] = Field(
        description="Numbers of the sections that support the answer. Empty if none."
    )


@lru_cache
def get_client() -> ChatGoogleGenerativeAI:
    """Create the Gemini client once, on first use."""
    return ChatGoogleGenerativeAI(
        model=chat_settings.chat_model,
        api_key=settings.gemini_api_key,
        timeout=30,
        max_retries=2,
        max_output_tokens=1024,  # caps the cost of each answer
    )


def generate_answer(
    instructions: str, prompt: str, callbacks: list[BaseCallbackHandler]
) -> LLMAnswer:
    """Ask Gemini, and return its reply in a fixed format."""
    model = get_client().with_structured_output(LLMAnswer, method="json_schema")
    reply = model.invoke(
        [("system", instructions), ("human", prompt)],
        config={"callbacks": callbacks, "run_name": "generate-answer"},
    )
    return LLMAnswer.model_validate(reply)


def stream_answer(
    instructions: str, prompt: str, callbacks: list[BaseCallbackHandler]
) -> Iterator[LLMAnswer]:
    """Ask Gemini, and return its reply so far each time more of it arrives."""
    # A dict schema, because an unfinished reply cannot be a complete LLMAnswer
    schema = LLMAnswer.model_json_schema()
    model = get_client().with_structured_output(schema, method="json_schema")
    for reply in model.stream(
        [("system", instructions), ("human", prompt)],
        config={"callbacks": callbacks, "run_name": "generate-answer"},
    ):
        partial = dict(reply or {})
        yield LLMAnswer(
            answer=partial.get("answer") or "",
            used_sections=partial.get("used_sections") or [],
        )
