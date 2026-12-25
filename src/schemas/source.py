from typing import Any

from pydantic import BaseModel, Field


class SourceDocument(BaseModel):
    source: str
    source_id: str
    file_type: str
    metadata: dict[str, Any] = Field(default_factory=dict)
    text: str
    content_hash: str


class LoadFailure(BaseModel):
    source: str
    error: str


class LoadResult(BaseModel):
    documents: list[SourceDocument] = Field(default_factory=list)
    failures: list[LoadFailure] = Field(default_factory=list)
