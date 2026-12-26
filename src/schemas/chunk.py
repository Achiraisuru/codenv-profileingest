from pydantic import BaseModel


class Chunk(BaseModel):
    position: int
    section: str
    text: str
