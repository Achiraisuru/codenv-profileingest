import logging

from fastapi import APIRouter

from src.schemas.health import HealthResponse

router = APIRouter(prefix="/health", tags=["health"])

logger = logging.getLogger(__name__)


@router.get("/live", response_model=HealthResponse, response_model_exclude_none=True)
async def live() -> HealthResponse:
    return HealthResponse(status="ok")
