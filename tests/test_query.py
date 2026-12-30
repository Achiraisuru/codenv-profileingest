from collections.abc import Iterator
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from src.api.routes import query
from src.db.repository import SearchResult
from src.main import app
from src.providers.llm import LLMAnswer
from src.rag import answer

URL = "/api/v1/query"
STREAM_URL = "/api/v1/query/stream"

client = TestClient(app)


@pytest.fixture
def generate(monkeypatch: pytest.MonkeyPatch) -> MagicMock:
    """Replace the database and Gemini with fakes."""
    results = [
        SearchResult("about.md", "Skills", "Python", 0.9),
        SearchResult("about.md", "Contact", "Email", 0.5),
    ]
    fake = MagicMock(return_value=LLMAnswer(answer="Python.", used_sections=[1, 99]))
    monkeypatch.setattr(query, "check_question_limits", lambda request: None)
    monkeypatch.setattr(answer, "embed_query", lambda question: [1.0])
    monkeypatch.setattr(answer, "SessionLocal", MagicMock())
    monkeypatch.setattr(answer, "search_chunks", lambda session, vector: results)
    monkeypatch.setattr(answer, "generate_answer", fake)
    return fake


def test_answer_lists_only_the_sections_it_used(generate: MagicMock) -> None:
    response = client.post(URL, json={"question": "Which languages?"})

    assert response.status_code == 200
    assert response.json() == {
        "answer": "Python.",
        "sources": [{"source": "about.md", "section": "Skills"}],
    }
    prompt = generate.call_args.args[1]
    assert '<section number="1">\nPython' in prompt
    assert "Which languages?" in prompt


def test_follow_up_uses_the_earlier_exchange(
    monkeypatch: pytest.MonkeyPatch, generate: MagicMock
) -> None:
    embed = MagicMock(return_value=[1.0])
    monkeypatch.setattr(answer, "embed_query", embed)
    history = [
        {"question": "Where did John study?", "answer": "Manchester."},
        {"question": "Which projects?", "answer": "A finance tracker."},
    ]

    response = client.post(
        URL, json={"question": "Which database does it use?", "history": history}
    )

    assert response.status_code == 200
    embed.assert_called_once_with("Which projects?\nWhich database does it use?")
    assert "A finance tracker." in generate.call_args.args[1]


@pytest.mark.parametrize(
    "history",
    [
        [{"question": "Hi", "answer": "Hello"}] * 4,
        [{"question": "Hi", "answer": "a" * 6001}],
        [{"question": "a" * 501, "answer": "Hello"}],
    ],
)
def test_long_history_is_rejected(
    generate: MagicMock, history: list[dict[str, str]]
) -> None:
    response = client.post(URL, json={"question": "Hello?", "history": history})

    assert response.status_code == 422
    generate.assert_not_called()


@pytest.mark.parametrize("question", ["", "   ", "a" * 501])
def test_invalid_questions_are_rejected(generate: MagicMock, question: str) -> None:
    response = client.post(URL, json={"question": question})

    assert response.status_code == 422
    generate.assert_not_called()


def test_errors_do_not_leak_details(generate: MagicMock) -> None:
    generate.side_effect = RuntimeError("secret detail")

    response = client.post(URL, json={"question": "Hello?"})

    assert response.status_code == 503
    assert "secret" not in response.text


def test_stream_sends_text_then_sources(
    monkeypatch: pytest.MonkeyPatch, generate: MagicMock
) -> None:
    replies = [
        LLMAnswer(answer="Pyt", used_sections=[]),
        LLMAnswer(answer="Python.", used_sections=[]),
        LLMAnswer(answer="Python.", used_sections=[1]),
    ]
    monkeypatch.setattr(answer, "stream_answer", lambda *args: iter(replies))

    response = client.post(STREAM_URL, json={"question": "Which languages?"})

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert response.text == (
        'event: text\ndata: "Pyt"\n\n'
        'event: text\ndata: "hon."\n\n'
        'event: sources\ndata: [{"source": "about.md", "section": "Skills"}]\n\n'
    )


def test_stream_reports_an_error_halfway(
    monkeypatch: pytest.MonkeyPatch, generate: MagicMock
) -> None:
    def broken_stream(*args: str) -> Iterator[LLMAnswer]:
        yield LLMAnswer(answer="Pyt", used_sections=[])
        raise RuntimeError("secret detail")

    monkeypatch.setattr(answer, "stream_answer", broken_stream)

    response = client.post(STREAM_URL, json={"question": "Which languages?"})

    assert response.text.startswith('event: text\ndata: "Pyt"\n\nevent: error\n')
    assert "secret" not in response.text
