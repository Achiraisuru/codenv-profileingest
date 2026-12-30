import os

# Set before any src import, so tests never use the real values in .env
os.environ.update(
    DATABASE_URL="postgresql://test:test@localhost:1/test",
    GEMINI_API_KEY="test",
    CHAT_MODEL="test-model",
    EMBEDDING_MODEL="test-model",
    EMBEDDING_DIMENSIONS="1536",
    ALLOWED_ORIGINS='["https://portfolio.example"]',
    QUESTIONS_PER_MINUTE="10",
    QUESTIONS_PER_VISITOR_PER_DAY="50",
    QUESTIONS_PER_DAY="500",
    IP_HASH_KEY="test-key-with-at-least-32-characters",
    LANGFUSE_PUBLIC_KEY="",
    LANGFUSE_SECRET_KEY="",
)
