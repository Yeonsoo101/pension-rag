from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session as DBSession

from app.db.database import get_db
from app.db import crud
from app.core.circuit_breaker import circuit_breaker
from app.schemas.metrics import MetricsResponse

router = APIRouter()


@router.get("/metrics", response_model=MetricsResponse)
def get_metrics(db: DBSession = Depends(get_db)):
    return MetricsResponse(
        today=crud.get_today_stats(db),
        last_7_days=crud.get_daily_stats(db, days=7),
        latency_breakdown=crud.get_latency_breakdown(db),
        circuit_breaker_status=circuit_breaker.state.value,
    )
