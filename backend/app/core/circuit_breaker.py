"""
Simple in-memory circuit breaker.

States:
  CLOSED     — normal operation
  OPEN       — blocking all requests (too many errors or cost spike)
  HALF_OPEN  — allowing one test request after the cooldown period
"""
import time
from collections import deque
from enum import Enum

from app.config import settings


class CBState(str, Enum):
    CLOSED = "CLOSED"
    OPEN = "OPEN"
    HALF_OPEN = "HALF_OPEN"


class CircuitBreaker:
    def __init__(self) -> None:
        self._state = CBState.CLOSED
        self._outcomes: deque[bool] = deque(maxlen=settings.CB_ERROR_WINDOW)
        self._opened_at: float | None = None

    @property
    def state(self) -> CBState:
        if self._state == CBState.OPEN and self._opened_at is not None:
            elapsed = time.time() - self._opened_at
            if elapsed >= settings.CB_HALF_OPEN_SECONDS:
                self._state = CBState.HALF_OPEN
        return self._state

    def is_open(self) -> bool:
        return self.state == CBState.OPEN

    def allow_request(self) -> bool:
        s = self.state
        return s in (CBState.CLOSED, CBState.HALF_OPEN)

    def record_success(self) -> None:
        self._outcomes.append(True)
        if self._state == CBState.HALF_OPEN:
            self._state = CBState.CLOSED
            self._opened_at = None

    def record_failure(self) -> None:
        self._outcomes.append(False)
        self._maybe_open()

    def _maybe_open(self) -> None:
        if len(self._outcomes) < settings.CB_ERROR_WINDOW:
            return
        error_rate = self._outcomes.count(False) / len(self._outcomes)
        if error_rate >= settings.CB_ERROR_THRESHOLD:
            self._state = CBState.OPEN
            self._opened_at = time.time()

    def check_cost_spike(self, today_cost: float) -> bool:
        """Returns True (and opens) if today's cumulative cost exceeds the limit."""
        if today_cost >= settings.DAILY_COST_LIMIT_USD:
            self._state = CBState.OPEN
            self._opened_at = time.time()
            return True
        return False


# Module-level singleton used by the API routes
circuit_breaker = CircuitBreaker()
