from pydantic import BaseModel, Field, field_validator
from datetime import datetime


class ChatRequest(BaseModel):
    session_id: str | None = None  # None → create new session
    message: str = Field(min_length=1, max_length=2000)

    @field_validator("message")
    @classmethod
    def message_not_whitespace(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("message must contain non-whitespace text")
        return v


class SourceItem(BaseModel):
    source: str
    section: str


class ChatResponse(BaseModel):
    session_id: str
    answer: str
    sources: list[SourceItem]
    prompt_tokens: int
    completion_tokens: int
    estimated_cost_usd: float
    retrieval_ms: int
    rerank_ms: int
    generation_ms: int
    total_ms: int


class MessageOut(BaseModel):
    id: int
    role: str
    content: str
    created_at: datetime

    model_config = {"from_attributes": True}


class SessionOut(BaseModel):
    id: str
    title: str
    created_at: datetime
    last_active: datetime

    model_config = {"from_attributes": True}
