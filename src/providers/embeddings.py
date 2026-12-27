import math
from functools import lru_cache

from langchain_google_genai import GoogleGenerativeAIEmbeddings

from src.core.config import settings


@lru_cache
def get_client() -> GoogleGenerativeAIEmbeddings:
    """Create the Gemini client once, on first use."""
    return GoogleGenerativeAIEmbeddings(
        model=settings.embedding_model,
        api_key=settings.gemini_api_key,
        output_dimensionality=settings.embedding_dimensions,
    )


def normalize(vector: list[float]) -> list[float]:
    """Scale to length 1, which Gemini does not do below 3072 dimensions."""
    length = math.hypot(*vector)
    return [value / length for value in vector]


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Turn chunk texts into vectors, one per text, in the same order."""
    vectors = get_client().embed_documents(texts)
    if len(vectors) != len(texts):
        raise RuntimeError(f"Expected {len(texts)} vectors, got {len(vectors)}")
    return [normalize(vector) for vector in vectors]


def embed_query(text: str) -> list[float]:
    """Turn a user's question into a vector."""
    return normalize(get_client().embed_query(text))
