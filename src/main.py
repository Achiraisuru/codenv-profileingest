from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.routes import health, query
from src.core.config import settings
from src.core.logging import setup_logging

setup_logging()

app = FastAPI(title="Profile Ingest")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
    expose_headers=["Retry-After"],
)

app.include_router(health.router)
app.include_router(query.router, prefix="/api/v1")
