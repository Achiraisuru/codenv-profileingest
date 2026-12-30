from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

Question = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)
]


# Long enough for any answer that max_output_tokens allows in practice
PastAnswer = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=6000)
]


class Exchange(BaseModel):
    """An earlier question and its answer, sent back by the website."""

    question: Question
    answer: PastAnswer


class QueryRequest(BaseModel):
    question: Question
    history: list[Exchange] = Field(
        default=[], max_length=3, description="Earlier exchanges, oldest first."
    )


class Source(BaseModel):
    source: str
    section: str


class QueryResponse(BaseModel):
    answer: str
    sources: list[Source]
