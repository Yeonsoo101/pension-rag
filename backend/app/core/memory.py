from sqlalchemy.orm import Session as DBSession
from app.db import crud


def get_window(session_id: str, db: DBSession, window_size: int | None = None) -> list[dict]:
    """Returns the last `window_size` messages for a session, oldest first."""
    from app.config import settings

    limit = window_size if window_size is not None else settings.MEMORY_WINDOW
    messages = crud.get_recent_messages(db, session_id, limit=limit)
    return [{"role": msg.role, "content": msg.content} for msg in messages]


def format_history_for_prompt(messages: list[dict]) -> str:
    """Converts a message window to a plain-text block for prompt injection."""
    if not messages:
        return "(No prior conversation)"
    lines = []
    for m in messages:
        prefix = "User" if m["role"] == "human" else "Assistant"
        lines.append(f"{prefix}: {m['content']}")
    return "\n".join(lines)
