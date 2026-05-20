import time
import uuid
import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session as DBSession

from app.db.database import get_db
from app.db import crud
from app.core import retrieval, generation, memory
from app.core.circuit_breaker import circuit_breaker
from app.schemas.chat import ChatRequest, ChatResponse, SourceItem

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest, db: DBSession = Depends(get_db)):
    t_start = time.perf_counter()

    # ── Circuit breaker guard ────────────────────────────────────────────────
    today_cost = crud.get_today_total_cost(db)
    circuit_breaker.check_cost_spike(today_cost)

    if not circuit_breaker.allow_request():
        crud.create_request_log(
            db,
            session_id=request.session_id or "unknown",
            circuit_breaker_triggered=True,
            error="Circuit breaker OPEN",
        )
        raise HTTPException(
            status_code=503,
            detail={
                "error": "Service temporarily unavailable",
                "reason": f"Circuit breaker is {circuit_breaker.state.value}. "
                          "Too many errors or daily cost limit reached.",
            },
        )

    # ── Session management ───────────────────────────────────────────────────
    session_id = request.session_id or str(uuid.uuid4())
    session = crud.get_session(db, session_id)
    if session is None:
        session = crud.create_session(db, session_id)

    # ── Conversation history ─────────────────────────────────────────────────
    history_messages = memory.get_window(session_id, db)
    history_text = memory.format_history_for_prompt(history_messages)

    # ── Retrieval ────────────────────────────────────────────────────────────
    error_msg: str | None = None
    retrieval_ms = rerank_ms = generation_ms = 0
    prompt_tokens = completion_tokens = 0
    estimated_cost = 0.0
    answer = ""
    sources: list[SourceItem] = []

    try:
        retrieval_result = retrieval.retrieve(request.message)
        retrieval_ms = retrieval_result["retrieval_ms"]
        rerank_ms = retrieval_result["rerank_ms"]
        docs = retrieval_result["docs"]

        # ── Generation ───────────────────────────────────────────────────────
        gen_result = generation.generate_answer(docs, request.message, history_text)
        answer = gen_result["answer"]
        sources = [SourceItem(**s) for s in gen_result["sources"]]
        prompt_tokens = gen_result["prompt_tokens"]
        completion_tokens = gen_result["completion_tokens"]
        estimated_cost = gen_result["estimated_cost_usd"]
        generation_ms = gen_result["generation_ms"]

        circuit_breaker.record_success()

    except Exception as exc:
        logger.exception("RAG pipeline error")
        error_msg = type(exc).__name__  # don't leak full str(exc) to clients
        circuit_breaker.record_failure()
        # Generic public message; the real traceback is in the server logs.
        raise HTTPException(
            status_code=500,
            detail={"error": "Internal error while generating answer"},
        ) from exc

    finally:
        total_ms = int((time.perf_counter() - t_start) * 1000)
        # Request-log write must not itself raise — logging a failure shouldn't
        # mask the real error or 500 a successful request.
        try:
            crud.create_request_log(
                db,
                session_id=session_id,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                estimated_cost_usd=estimated_cost,
                retrieval_ms=retrieval_ms,
                rerank_ms=rerank_ms,
                generation_ms=generation_ms,
                total_ms=total_ms,
                error=error_msg,
                circuit_breaker_triggered=False,
            )
        except Exception:
            logger.exception("Failed to write request_log for session %s", session_id)

    # ── Persist messages (best-effort; we already have the answer) ──────────
    # If any of these fail (DB locked, race), log and continue — the user still
    # gets their answer; the next request will re-create state as needed.
    try:
        crud.add_message(db, session_id, "human", request.message)
        crud.add_message(db, session_id, "ai", answer)
        crud.touch_session(db, session_id)

        if session.title == "New Chat":
            crud.update_session_title(db, session_id, request.message[:80])
    except Exception:
        logger.exception("Failed to persist message history for session %s", session_id)

    return ChatResponse(
        session_id=session_id,
        answer=answer,
        sources=sources,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        estimated_cost_usd=estimated_cost,
        retrieval_ms=retrieval_ms,
        rerank_ms=rerank_ms,
        generation_ms=generation_ms,
        total_ms=total_ms,
    )
