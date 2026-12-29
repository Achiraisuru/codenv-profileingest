import json
from unittest.mock import MagicMock
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from langchain_core.language_models import FakeMessagesListChatModel
from langchain_core.messages import AIMessage
from langchain_core.output_parsers import JsonOutputParser
from langfuse import Langfuse
from opentelemetry.sdk.trace import ReadableSpan, TracerProvider
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from pydantic import ValidationError

from src.api.routes import query
from src.core.chat_config import ChatSettings, chat_settings
from src.db.repository import SearchResult
from src.main import app
from src.providers import llm, tracing
from src.rag import answer

URL = "/api/v1/query"
STREAM_URL = "/api/v1/query/stream"
QUESTION = {"question": "Which languages?"}

client = TestClient(app)


@pytest.fixture
def exporter(monkeypatch: pytest.MonkeyPatch) -> InMemorySpanExporter:
    """Replace the database and Gemini with fakes, and keep traces in memory."""
    reply = AIMessage(
        json.dumps({"answer": "Python.", "used_sections": [1]}),
        usage_metadata={"input_tokens": 7, "output_tokens": 3, "total_tokens": 10},
    )
    gemini = MagicMock()
    gemini.with_structured_output.return_value = (
        FakeMessagesListChatModel(responses=[reply]) | JsonOutputParser()
    )
    monkeypatch.setattr(llm, "get_client", lambda: gemini)
    monkeypatch.setattr(query, "check_question_limits", lambda request: None)
    monkeypatch.setattr(answer, "embed_query", lambda question: [1.0])
    monkeypatch.setattr(answer, "SessionLocal", MagicMock())
    results = [SearchResult("about.md", "Skills", "Python", 0.9)]
    monkeypatch.setattr(answer, "search_chunks", lambda session, vector: results)

    spans = InMemorySpanExporter()
    public_key = str(uuid4())  # Langfuse keeps one client for each key
    langfuse = Langfuse(
        public_key=public_key,
        secret_key="test",
        span_exporter=spans,
        tracer_provider=TracerProvider(),
    )
    monkeypatch.setattr(tracing, "get_client", lambda: langfuse)
    monkeypatch.setattr(chat_settings, "langfuse_public_key", public_key)
    return spans


def spans_by_name(exporter: InMemorySpanExporter) -> dict[str, ReadableSpan]:
    return {span.name: span for span in exporter.get_finished_spans()}


def attribute(span: ReadableSpan, name: str) -> object:
    return (span.attributes or {}).get(f"langfuse.observation.{name}")


@pytest.mark.parametrize("url", [URL, STREAM_URL])
def test_question_is_recorded_as_one_trace(
    exporter: InMemorySpanExporter, url: str
) -> None:
    assert client.post(url, json=QUESTION).status_code == 200

    spans = spans_by_name(exporter)
    root = spans["answer-question"]
    assert root.parent is None
    assert attribute(root, "input") == "Which languages?"
    assert attribute(root, "output") == "Python."
    assert {span.context.trace_id for span in spans.values()} == {root.context.trace_id}
    for name in ("search-portfolio", "generate-answer"):
        parent = spans[name].parent
        assert parent is not None
        assert parent.span_id == root.context.span_id

    usage = [attribute(span, "usage_details") for span in spans.values()]
    assert any('"input": 7' in str(value) for value in usage)


@pytest.mark.parametrize("url", [URL, STREAM_URL])
def test_errors_are_recorded(
    monkeypatch: pytest.MonkeyPatch, exporter: InMemorySpanExporter, url: str
) -> None:
    failing = MagicMock(side_effect=RuntimeError("secret detail"))
    monkeypatch.setattr(answer, "search_chunks", failing)

    assert client.post(url, json=QUESTION).status_code == 503

    root = spans_by_name(exporter)["answer-question"]
    assert attribute(root, "level") == "ERROR"
    assert attribute(root, "status_message") == "RuntimeError"


def test_nothing_is_recorded_without_keys() -> None:
    root = tracing.get_client().start_observation(name="test")

    assert int(root.trace_id, 16) == 0


def test_one_key_without_the_other_is_rejected() -> None:
    with pytest.raises(ValidationError, match="both Langfuse keys"):
        ChatSettings(langfuse_public_key="pk-test", langfuse_secret_key=None)
