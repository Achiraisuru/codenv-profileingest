import hashlib
import logging
import os
from collections.abc import Callable
from functools import partial
from pathlib import PurePosixPath

from vercel.blob import sync as blob

from src.core.config import settings
from src.schemas.source import LoadFailure, LoadResult, SourceDocument

logger = logging.getLogger(__name__)

# File path -> function that reads the file's bytes
Files = dict[str, Callable[[], bytes]]


def list_local_files() -> Files:
    """List every file in the data folder, including subfolders."""
    root = settings.data_dir.resolve()
    if not root.is_dir():
        raise FileNotFoundError(f"Data folder does not exist: {root}")

    return {
        file.relative_to(root).as_posix(): file.read_bytes
        for file in root.rglob("*")
        if file.is_file() and file.resolve().is_relative_to(root)
    }


def read_blob(pathname: str) -> bytes:
    return blob.get_blob(pathname, access="private").body


def list_blob_files() -> Files:
    """List every file in the Vercel Blob store."""
    if settings.blob_read_write_token is None:
        raise ValueError("BLOB_READ_WRITE_TOKEN is not set")

    # The Vercel package reads its token from the environment, not from .env
    os.environ["BLOB_READ_WRITE_TOKEN"] = (
        settings.blob_read_write_token.get_secret_value()
    )
    return {
        item.pathname: partial(read_blob, item.pathname) for item in blob.query_blobs()
    }


def is_supported(source: str) -> bool:
    """Accept allowed file types, and skip hidden files and folders."""
    path = PurePosixPath(source)
    return path.suffix.lower() in settings.allowed_extensions and not any(
        part.startswith(".") for part in path.parts
    )


def get_source_id(path: PurePosixPath) -> str:
    """Use the top folder name, or the filename if the file is not in a folder."""
    return path.parts[0] if len(path.parts) > 1 else path.stem


def build_document(source: str, raw: bytes) -> SourceDocument:
    """Turn a file's bytes into a SourceDocument."""
    path = PurePosixPath(source)
    text = raw.decode("utf-8-sig").replace("\r\n", "\n").strip()
    if not text:
        raise ValueError("File has no text")

    return SourceDocument(
        source=source,
        source_id=get_source_id(path),
        file_type=path.suffix.lower().lstrip("."),
        text=text,
        content_hash=hashlib.sha256(raw).hexdigest(),
    )


def load_documents() -> LoadResult:
    """Load all files from the configured source. Bad files are recorded."""
    files = list_blob_files() if settings.source_type == "blob" else list_local_files()
    result = LoadResult()

    for source in sorted(filter(is_supported, files)):
        try:
            result.documents.append(build_document(source, files[source]()))
        except (OSError, ValueError, blob.BlobError) as exc:
            logger.warning("Could not load %s: %s", source, exc)
            result.failures.append(LoadFailure(source=source, error=str(exc)))

    return result
