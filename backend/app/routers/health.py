from fastapi import APIRouter, Request, Response
from pydantic import BaseModel

from app.db.driver import is_database_up

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    status: str
    database: str


@router.get("/health")
async def get_health(request: Request, response: Response) -> HealthResponse:
    if await is_database_up(request.app.state.driver):
        return HealthResponse(status="ok", database="up")
    response.status_code = 503
    return HealthResponse(status="error", database="down")
