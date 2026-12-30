import json
import logging
from collections.abc import Generator, Iterator
from contextlib import contextmanager
from itertools import chain
from typing import Any

from fastapi import APIRouter, HTTPException, Request, status
from fastapi.responses import StreamingResponse

from src.api.limits import check_question_limits
from src.rag.answer import answer_question, stream_question
from src.schemas.query import QueryRequest, QueryResponse, Source

router = APIRouter(tags=["query"])

logger = logging.getLogger(__name__)

UNAVAILABLE = "The answer service is unavailable. Try again later."

ERRORS: dict[int | str, dict[str, Any]] = {
    429: {"description": "Too many questions"},
    503: {"description": "Gemini or database error"},
}


@contextmanager
def hide_error_details() -> Generator[None]:
    """Log unexpected errors, and show the visitor only a general message."""
    try:
        yield
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Could not answer a question")
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, UNAVAILABLE) from exc


@router.post("/query", responses=ERRORS)
def query(body: QueryRequest, request: Request) -> QueryResponse:
    """Answer a question about the portfolio."""
    with hide_error_details():
        check_question_limits(request)
        return answer_question(body.question, body.history)


def format_event(name: str, data: object) -> str:
    """Write one Server-Sent Event."""
    return f"event: {name}\ndata: {json.dumps(data)}\n\n"


def answer_events(parts: Iterator[str | list[Source]]) -> Iterator[str]:
    try:
        for part in parts:
            if isinstance(part, str):
                yield format_event("text", part)
            else:
                yield format_event("sources", [source.model_dump() for source in part])
    except Exception:
        # The 200 status is already sent, so the error has to be an event
        logger.exception("Could not finish an answer")
        yield format_event("error", UNAVAILABLE)


@router.post(
    "/query/stream",
    response_class=StreamingResponse,
    responses=ERRORS | {200: {"content": {"text/event-stream": {}}}},
)
def query_stream(body: QueryRequest, request: Request) -> StreamingResponse:
    """Answer a question about the portfolio, word by word.

    Sends `text` events, then one `sources` event, or an `error` event.
    """
    with hide_error_details():
        check_question_limits(request)
        parts = stream_question(body.question, body.history)
        # Wait for the first part, so that early errors still return a 503
        first = next(parts)

    return StreamingResponse(
        answer_events(chain([first], parts)),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache"},
    )
