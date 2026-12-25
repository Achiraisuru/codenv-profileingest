from fastapi import FastAPI

from src.api.routes import health
from src.core.logging import setup_logging

setup_logging()

app = FastAPI(title="Profile Ingest")

app.include_router(health.router)
