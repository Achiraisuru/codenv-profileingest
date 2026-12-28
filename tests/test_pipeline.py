from unittest.mock import MagicMock

import pytest

from src.ingestion import pipeline
from src.schemas.source import LoadFailure, LoadResult, SourceDocument

MODEL = "test-model"


def document(source: str, content_hash: str, text: str = "Hello") -> SourceDocument:
    return SourceDocument(
        source=source, file_type="md", text=text, content_hash=content_hash
    )


@pytest.fixture
def repository(monkeypatch: pytest.MonkeyPatch) -> MagicMock:
    """Replace the database and Gemini with fakes."""
    fake = MagicMock()
    monkeypatch.setattr(pipeline, "repository", fake)
    monkeypatch.setattr(pipeline, "SessionLocal", MagicMock())
    monkeypatch.setattr(pipeline, "embed_texts", lambda texts: [[1.0] for _ in texts])
    return fake


def set_files(monkeypatch: pytest.MonkeyPatch, result: LoadResult) -> None:
    monkeypatch.setattr(pipeline, "load_documents", lambda: result)


def test_only_new_and_changed_files_are_saved(
    monkeypatch: pytest.MonkeyPatch, repository: MagicMock
) -> None:
    files = [
        document("same.md", "1"),
        document("edited.md", "2"),
        document("new.md", "3"),
    ]
    set_files(monkeypatch, LoadResult(documents=files))
    repository.get_saved_versions.return_value = {
        "same.md": ("1", MODEL),
        "edited.md": ("old", MODEL),
    }

    assert pipeline.run() is True

    saved = [call.args[1].source for call in repository.save_document.call_args_list]
    assert saved == ["edited.md", "new.md"]
    repository.delete_documents.assert_not_called()


def test_removed_files_are_deleted_but_failed_files_are_kept(
    monkeypatch: pytest.MonkeyPatch, repository: MagicMock
) -> None:
    set_files(
        monkeypatch,
        LoadResult(
            documents=[document("empty.md", "2", text="<!-- hidden -->")],
            failures=[LoadFailure(source="broken.md", error="unreadable")],
        ),
    )
    repository.get_saved_versions.return_value = {
        "empty.md": ("1", MODEL),
        "broken.md": ("1", MODEL),
        "removed.md": ("1", MODEL),
    }

    assert pipeline.run() is False

    repository.save_document.assert_not_called()
    assert repository.delete_documents.call_args.args[1] == {"removed.md"}


def test_nothing_is_deleted_when_no_files_are_found(
    monkeypatch: pytest.MonkeyPatch, repository: MagicMock
) -> None:
    set_files(monkeypatch, LoadResult())

    with pytest.raises(RuntimeError, match="No files found"):
        pipeline.run()

    repository.delete_documents.assert_not_called()
