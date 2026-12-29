from collections.abc import Generator
from contextlib import contextmanager
from functools import lru_cache

from langchain_core.callbacks import BaseCallbackHandler
from langfuse import Langfuse, LangfuseChain, LangfuseRetriever
from langfuse.langchain import CallbackHandler

from src.core.chat_config import chat_settings


@lru_cache
def get_client() -> Langfuse:
    """Create the Langfuse client once. Without keys, it records nothing."""
    public_key = chat_settings.langfuse_public_key
    secret_key = chat_settings.langfuse_secret_key
    if not public_key or not secret_key:
        return Langfuse(
            public_key="disabled",
            secret_key="disabled",  # noqa: S106
            tracing_enabled=False,
        )
    return Langfuse(
        public_key=public_key,
        secret_key=secret_key.get_secret_value(),
        base_url=chat_settings.langfuse_base_url,
        environment=chat_settings.langfuse_tracing_environment,
        timeout=3,  # seconds, so a Langfuse outage cannot hold up answers for long
    )


class QuestionTrace:
    """The record of one question in Langfuse.

    Steps are linked to the question by ID. The usual context variables get lost
    while streaming, because each part of the answer can run in another thread.
    """

    def __init__(self, root: LangfuseChain) -> None:
        self._root = root

    @contextmanager
    def search(self, question: str) -> Generator[LangfuseRetriever]:
        """Record the search for matching chunks."""
        step = self._root.start_observation(
            name="search-portfolio", as_type="retriever", input=question
        )
        try:
            yield step
        finally:
            step.end()

    def callbacks(self) -> list[BaseCallbackHandler]:
        """Let LangChain record the Gemini call, with its tokens and cost."""
        return [
            CallbackHandler(
                public_key=chat_settings.langfuse_public_key or "disabled",
                trace_context={
                    "trace_id": self._root.trace_id,
                    "parent_span_id": self._root.id,
                },
            )
        ]

    def set_answer(self, answer: str) -> None:
        self._root.update(output=answer)


@contextmanager
def trace_question(question: str) -> Generator[QuestionTrace]:
    """Record a question from start to finish, including any error."""
    client = get_client()
    root = client.start_observation(
        name="answer-question", as_type="chain", input=question
    )
    try:
        yield QuestionTrace(root)
    except Exception as exc:
        root.update(level="ERROR", status_message=type(exc).__name__)
        raise
    finally:
        root.end()
        # Send now, because Vercel can pause the process after the response
        client.flush()
