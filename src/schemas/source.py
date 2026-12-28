from pydantic import BaseModel, Field


class SourceDocument(BaseModel):
    source: str
    file_type: str
    text: str
    content_hash: str


class LoadFailure(BaseModel):
    source: str
    error: str


class LoadResult(BaseModel):
    documents: list[SourceDocument] = Field(default_factory=list)
    failures: list[LoadFailure] = Field(default_factory=list)
