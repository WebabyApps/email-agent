from fastapi import APIRouter

from app.core.metrics import metrics_response


router = APIRouter()


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/metrics")
async def metrics():
    return metrics_response()
