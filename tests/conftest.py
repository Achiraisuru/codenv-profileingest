import os

# Set before any src import, so tests never use the real values in .env
os.environ.update(
    DATABASE_URL="postgresql://test:test@localhost:1/test",
    GEMINI_API_KEY="test",
    EMBEDDING_MODEL="test-model",
    EMBEDDING_DIMENSIONS="1536",
)
