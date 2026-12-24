from fastapi import APIRouter
from src.schemas.health import HealthResponse

router = APIRouter(prefix="/health" ,tags=["health"])

@router.get("/live",response_model=HealthResponse,response_model_exclude_none=True)
async def live() -> HealthResponse:
    return HealthResponse(status="ok")



