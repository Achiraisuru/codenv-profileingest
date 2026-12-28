from collections.abc import Iterable
from dataclasses import dataclass

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from src.db.models import ChunkRow, DocumentRow
from src.schemas.chunk import Chunk
from src.schemas.source import SourceDocument


@dataclass(frozen=True)
class SearchResult:
    source: str
    section: str
    text: str
    score: float  # closer to 1 means more similar


def get_saved_versions(session: Session) -> dict[str, tuple[str, str]]:
    """Return {source: (content hash, embedding model)} for every saved file."""
    rows = session.execute(
        select(
            DocumentRow.source, DocumentRow.content_hash, DocumentRow.embedding_model
        )
    )
    return {source: (content_hash, model) for source, content_hash, model in rows}


def delete_documents(session: Session, sources: Iterable[str]) -> None:
    """Delete files. The database deletes their chunks too."""
    session.execute(delete(DocumentRow).where(DocumentRow.source.in_(list(sources))))


def save_document(
    session: Session,
    document: SourceDocument,
    chunks: list[Chunk],
    vectors: list[list[float]],
    embedding_model: str,
) -> None:
    """Save a file and its chunks, replacing any earlier version."""
    delete_documents(session, [document.source])
    session.add(
        DocumentRow(
            source=document.source,
            content_hash=document.content_hash,
            embedding_model=embedding_model,
            chunks=[
                ChunkRow(
                    position=chunk.position,
                    section=chunk.section,
                    text=chunk.text,
                    embedding=vector,
                )
                for chunk, vector in zip(chunks, vectors, strict=True)
            ],
        )
    )
    session.flush()


def search_chunks(
    session: Session, query_vector: list[float], limit: int = 5
) -> list[SearchResult]:
    """Find the chunks closest in meaning to the question."""
    distance = ChunkRow.embedding.cosine_distance(query_vector)
    query = (
        select(DocumentRow.source, ChunkRow.section, ChunkRow.text, 1 - distance)
        .join(ChunkRow.document)
        .order_by(distance)
        .limit(limit)
    )
    return [SearchResult(*row) for row in session.execute(query)]
