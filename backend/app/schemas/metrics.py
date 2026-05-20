from pydantic import BaseModel


class DailyStats(BaseModel):
    total_requests: int
    total_cost_usd: float
    avg_latency_ms: float
    error_count: int
    error_rate: float


class DayEntry(BaseModel):
    date: str
    requests: int
    cost_usd: float
    errors: int


class LatencyBreakdown(BaseModel):
    avg_retrieval_ms: float
    avg_rerank_ms: float
    avg_generation_ms: float


class MetricsResponse(BaseModel):
    today: DailyStats
    last_7_days: list[DayEntry]
    latency_breakdown: LatencyBreakdown
    circuit_breaker_status: str
