from typing import Annotated

from pydantic import BaseModel, StringConstraints

Question = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)
]


class QueryRequest(BaseModel):
    question: Question


class Source(BaseModel):
    source: str
    section: str


class QueryResponse(BaseModel):
    answer: str
    sources: list[Source]
