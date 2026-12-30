from collections.abc import Iterator

from src.db.repository import SearchResult, search_chunks
from src.db.session import SessionLocal
from src.providers.embeddings import embed_query
from src.providers.llm import generate_answer, stream_answer
from src.providers.tracing import QuestionTrace, trace_question
from src.rag.prompts import SYSTEM_PROMPT, build_prompt
from src.schemas.query import QueryResponse, Source


def find_chunks(question: str, trace: QuestionTrace) -> list[SearchResult]:
    """Find the chunks closest in meaning to the question."""
    with trace.search(question) as step:
        vector = embed_query(question)
        with SessionLocal() as session:
            results = search_chunks(session, vector)
        step.update(
            output=[
                {"source": r.source, "section": r.section, "score": r.score}
                for r in results
            ]
        )
    return results


def get_sources(results: list[SearchResult], used_sections: list[int]) -> list[Source]:
    """Turn the section numbers Gemini used into sources."""
    return [
        Source(source=result.source, section=result.section)
        for number, result in enumerate(results, start=1)
        if number in used_sections
    ]


def answer_question(question: str) -> QueryResponse:
    """Answer a question in one piece."""
    with trace_question(question) as trace:
        results = find_chunks(question, trace)
        reply = generate_answer(
            SYSTEM_PROMPT, build_prompt(question, results), trace.callbacks()
        )
        trace.set_answer(reply.answer)
        return QueryResponse(
            answer=reply.answer, sources=get_sources(results, reply.used_sections)
        )


def stream_question(question: str) -> Iterator[str | list[Source]]:
    """Return new pieces of the answer as they arrive, then the sources."""
    with trace_question(question) as trace:
        results = find_chunks(question, trace)
        answer = ""
        used_sections: list[int] = []
        for reply in stream_answer(
            SYSTEM_PROMPT, build_prompt(question, results), trace.callbacks()
        ):
            if len(reply.answer) > len(answer):
                yield reply.answer[len(answer) :]
                answer = reply.answer
            used_sections = reply.used_sections
        trace.set_answer(answer)
        yield get_sources(results, used_sections)
