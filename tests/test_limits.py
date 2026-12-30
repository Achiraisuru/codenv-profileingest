from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from src.api import limits
from src.api.routes import query
from src.main import app
from src.schemas.query import QueryResponse

URL = "/api/v1/query"
QUESTION = {"question": "Hello?"}
SITE = "https://portfolio.example"
VISITOR = limits.hash_ip("1.2.3.4")
VISITOR_DAY = f"{VISITOR}:day"

client = TestClient(app)


@pytest.fixture
def totals(monkeypatch: pytest.MonkeyPatch) -> dict[str, int]:
    """Replace the database with fixed totals, and Gemini with a fake answer."""
    totals = {VISITOR: 10, VISITOR_DAY: 50, "all": 500}  # exactly at each limit
    monkeypatch.setattr(limits, "SessionLocal", MagicMock())
    monkeypatch.setattr(limits, "add_question", lambda session, key, start: totals[key])
    monkeypatch.setattr(
        query, "answer_question", lambda *args: QueryResponse(answer="Hi", sources=[])
    )
    return totals


@pytest.mark.parametrize(
    ("over_limit", "status_code"),
    [(None, 200), (VISITOR, 429), (VISITOR_DAY, 429), ("all", 429)],
)
def test_question_limits(
    totals: dict[str, int], over_limit: str | None, status_code: int
) -> None:
    if over_limit:
        totals[over_limit] += 1

    response = client.post(
        URL, json=QUESTION, headers={"x-forwarded-for": "1.2.3.4", "Origin": SITE}
    )

    assert response.status_code == status_code
    assert ("Retry-After" in response.headers) == (status_code == 429)
    # Without this header, the browser hides the response from the website
    assert response.headers["access-control-allow-origin"] == SITE


def test_ip_is_hidden_but_countable() -> None:
    assert "1.2.3.4" not in VISITOR
    assert limits.hash_ip("1.2.3.4") == VISITOR
    assert limits.hash_ip("1.2.3.5") != VISITOR


def test_other_websites_are_not_allowed() -> None:
    response = client.options(
        URL,
        headers={
            "Origin": "https://other.example",
            "Access-Control-Request-Method": "POST",
        },
    )

    assert "access-control-allow-origin" not in response.headers
