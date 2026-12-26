from langchain_text_splitters import (
    MarkdownHeaderTextSplitter,
    RecursiveCharacterTextSplitter,
)

from src.schemas.chunk import Chunk

CHUNK_SIZE = 2000  # characters, roughly 500 tokens of English text
CHUNK_OVERLAP = 200

HEADERS = [("#", "h1"), ("##", "h2"), ("###", "h3")]

header_splitter = MarkdownHeaderTextSplitter(headers_to_split_on=HEADERS)
size_splitter = RecursiveCharacterTextSplitter(
    chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP
)


def chunk_text(text: str, title: str) -> list[Chunk]:
    """Split cleaned text into chunks. title is used when there are no headings."""
    sections = header_splitter.split_text(text)
    pieces = size_splitter.split_documents(sections)

    chunks: list[Chunk] = []
    for position, piece in enumerate(pieces):
        headings = [piece.metadata[key] for _, key in HEADERS if key in piece.metadata]
        section = " > ".join(headings) or title
        chunks.append(
            Chunk(
                position=position,
                section=section,
                text=f"{section}\n\n{piece.page_content}",
            )
        )

    return chunks
