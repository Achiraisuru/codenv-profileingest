from fastapi import FastAPI
from src.api.routes import health

app = FastAPI(title="Profile Ingest")

app.include_router(health.router)


