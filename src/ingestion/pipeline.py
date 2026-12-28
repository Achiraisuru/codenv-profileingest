import logging
import sys
from pathlib import PurePosixPath

from src.core.config import settings
from src.core.logging import setup_logging
from src.db import repository
from src.db.session import SessionLocal
from src.ingestion.chunker import chunk_text
from src.ingestion.cleaner import clean_text
from src.ingestion.loader import load_documents
from src.providers.embeddings import embed_texts
from src.schemas.source import SourceDocument

logger = logging.getLogger(__name__)


def ingest_document(document: SourceDocument) -> bool:
    """Clean, chunk, embed and save one file. Return False if it has no text."""
    title = PurePosixPath(document.source).stem
    chunks = chunk_text(clean_text(document.text), title)
    if not chunks:
        logger.warning("No text to save in %s", document.source)
        return False

    vectors = embed_texts([chunk.text for chunk in chunks])
    with SessionLocal.begin() as session:
        repository.save_document(
            session, document, chunks, vectors, settings.embedding_model
        )
    logger.info("Saved %s (%d chunks)", document.source, len(chunks))
    return True


def run() -> bool:
    """Make the database match the source files. Return False if any file failed."""
    loaded = load_documents()
    failed = {failure.source for failure in loaded.failures}
    found = {document.source for document in loaded.documents} | failed
    if not found:
        raise RuntimeError("No files found, so the database was left unchanged")

    with SessionLocal() as session:
        saved = repository.get_saved_versions(session)

    skipped = 0
    for document in loaded.documents:
        version = (document.content_hash, settings.embedding_model)
        if saved.get(document.source) == version:
            skipped += 1
        elif not ingest_document(document):
            failed.add(document.source)

    # Files that failed still exist, so their earlier version is kept
    removed = saved.keys() - found
    if removed:
        with SessionLocal.begin() as session:
            repository.delete_documents(session, removed)

    logger.info(
        "Done: %d saved, %d unchanged, %d removed, %d failed",
        len(found) - skipped - len(failed),
        skipped,
        len(removed),
        len(failed),
    )
    return not failed


if __name__ == "__main__":
    setup_logging()
    sys.exit(0 if run() else 1)
