from datetime import datetime, date
from sqlalchemy import func, case
from sqlalchemy.orm import Session as DBSession
from app.db.models import Message, RequestLog, Session


# ── Sessions ──────────────────────────────────────────────────────────────────

def create_session(db: DBSession, session_id: str, title: str = "New Chat") -> Session:
    session = Session(id=session_id, title=title)
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


def get_session(db: DBSession, session_id: str) -> Session | None:
    return db.query(Session).filter(Session.id == session_id).first()


def list_sessions(db: DBSession, limit: int = 50) -> list[Session]:
    return (
        db.query(Session)
        .order_by(Session.last_active.desc())
        .limit(limit)
        .all()
    )


def touch_session(db: DBSession, session_id: str) -> None:
    db.query(Session).filter(Session.id == session_id).update(
        {"last_active": datetime.utcnow()}
    )
    db.commit()


def update_session_title(db: DBSession, session_id: str, title: str) -> None:
    db.query(Session).filter(Session.id == session_id).update({"title": title[:120]})
    db.commit()


# ── Messages ──────────────────────────────────────────────────────────────────

def add_message(db: DBSession, session_id: str, role: str, content: str) -> Message:
    msg = Message(session_id=session_id, role=role, content=content)
    db.add(msg)
    db.commit()
    db.refresh(msg)
    return msg


def get_recent_messages(
    db: DBSession, session_id: str, limit: int = 8
) -> list[Message]:
    """Returns the most recent `limit` messages, oldest first."""
    subq = (
        db.query(Message)
        .filter(Message.session_id == session_id)
        .order_by(Message.created_at.desc())
        .limit(limit)
        .subquery()
    )
    return (
        db.query(Message)
        .filter(Message.id.in_(db.query(subq.c.id)))
        .order_by(Message.created_at.asc())
        .all()
    )


def get_all_messages(db: DBSession, session_id: str) -> list[Message]:
    return (
        db.query(Message)
        .filter(Message.session_id == session_id)
        .order_by(Message.created_at.asc())
        .all()
    )


# ── Request Logs ──────────────────────────────────────────────────────────────

def create_request_log(db: DBSession, **kwargs) -> RequestLog:
    log = RequestLog(**kwargs)
    db.add(log)
    db.commit()
    db.refresh(log)
    return log


def get_today_stats(db: DBSession) -> dict:
    today_iso = date.today().isoformat()
    result = (
        db.query(
            func.count(RequestLog.id).label("total_requests"),
            func.coalesce(func.sum(RequestLog.estimated_cost_usd), 0).label("total_cost_usd"),
            func.coalesce(func.avg(RequestLog.total_ms), 0).label("avg_latency_ms"),
            func.sum(
                case((RequestLog.error.isnot(None), 1), else_=0)
            ).label("error_count"),
        )
        .filter(func.date(RequestLog.created_at) == today_iso)
        .first()
    )
    total = result.total_requests or 0
    errors = result.error_count or 0
    return {
        "total_requests": total,
        "total_cost_usd": round(float(result.total_cost_usd or 0), 4),
        "avg_latency_ms": round(float(result.avg_latency_ms or 0)),
        "error_count": errors,
        "error_rate": round(errors / total, 3) if total else 0.0,
    }


def get_daily_stats(db: DBSession, days: int = 7) -> list[dict]:
    # SQLite stores datetimes as ISO strings; func.date() extracts the YYYY-MM-DD
    # portion and returns it as a plain string, avoiding SQLAlchemy's Date result
    # processor (which expects fromisoformat-compatible input that the SQLite
    # cast pathway doesn't reliably produce).
    day_col = func.date(RequestLog.created_at).label("day")
    rows = (
        db.query(
            day_col,
            func.count(RequestLog.id).label("requests"),
            func.coalesce(func.sum(RequestLog.estimated_cost_usd), 0).label("cost_usd"),
            func.sum(
                case((RequestLog.error.isnot(None), 1), else_=0)
            ).label("errors"),
        )
        .group_by(day_col)
        .order_by(day_col)
        .limit(days)
        .all()
    )
    return [
        {
            "date": str(row.day),
            "requests": row.requests,
            "cost_usd": round(float(row.cost_usd), 4),
            "errors": row.errors or 0,
        }
        for row in rows
    ]


def get_latency_breakdown(db: DBSession) -> dict:
    result = (
        db.query(
            func.coalesce(func.avg(RequestLog.retrieval_ms), 0).label("avg_retrieval_ms"),
            func.coalesce(func.avg(RequestLog.rerank_ms), 0).label("avg_rerank_ms"),
            func.coalesce(func.avg(RequestLog.generation_ms), 0).label("avg_generation_ms"),
        )
        .first()
    )
    return {
        "avg_retrieval_ms": round(float(result.avg_retrieval_ms or 0)),
        "avg_rerank_ms": round(float(result.avg_rerank_ms or 0)),
        "avg_generation_ms": round(float(result.avg_generation_ms or 0)),
    }


def get_today_total_cost(db: DBSession) -> float:
    today_iso = date.today().isoformat()
    result = (
        db.query(func.coalesce(func.sum(RequestLog.estimated_cost_usd), 0))
        .filter(func.date(RequestLog.created_at) == today_iso)
        .scalar()
    )
    return float(result or 0)
