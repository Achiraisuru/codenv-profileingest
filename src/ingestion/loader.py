import hashlib
import logging
from pathlib import Path

from src.core.config import settings
from src.schemas.source import LoadFailure, LoadResult, SourceDocument

logger = logging.getLogger(__name__)


def find_files(path: Path, root: Path) -> list[Path]:
    """Return the supported files at path, which may be a file or a folder."""
    root = root.resolve()
    path = path.resolve()

    if not path.is_relative_to(root):
        raise ValueError("Path is outside the data folder")
    if not path.exists():
        raise FileNotFoundError(f"Path does not exist: {path}")

    if path.is_file():
        if path.suffix.lower() not in settings.allowed_extensions:
            raise ValueError(f"Unsupported file type: {path.suffix}")
        return [path]

    return sorted(
        file
        for file in path.rglob("*")
        if file.is_file()
        and file.suffix.lower() in settings.allowed_extensions
        and file.resolve().is_relative_to(root)  # skip links pointing outside
        and not any(part.startswith(".") for part in file.relative_to(root).parts)
    )


def get_source_id(relative_path: Path) -> str:
    """Use the top folder name, or the filename if the file is not in a folder."""
    if len(relative_path.parts) > 1:
        return relative_path.parts[0]
    return relative_path.stem


def load_file(file: Path, root: Path) -> SourceDocument:
    """Read one file and turn it into a SourceDocument."""
    relative_path = file.relative_to(root)

    raw = file.read_bytes()
    text = raw.decode("utf-8-sig").replace("\r\n", "\n").strip()
    if not text:
        raise ValueError("File has no text")

    return SourceDocument(
        source=relative_path.as_posix(),
        source_id=get_source_id(relative_path),
        file_type=file.suffix.lower().lstrip("."),
        text=text,
        content_hash=hashlib.sha256(raw).hexdigest(),
    )


def load_documents(path: Path | None = None, root: Path | None = None) -> LoadResult:
    """Load one file or a whole folder. Bad files are recorded, not raised."""
    root = (root or settings.data_dir).resolve()
    result = LoadResult()

    for file in find_files(path or root, root):
        try:
            result.documents.append(load_file(file, root))
        except (OSError, ValueError) as exc:
            source = file.relative_to(root).as_posix()
            logger.warning("Could not load %s: %s", source, exc)
            result.failures.append(LoadFailure(source=source, error=str(exc)))

    return result
