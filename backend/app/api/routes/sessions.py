from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session as DBSession

from app.db.database import get_db
from app.db import crud
from app.schemas.chat import MessageOut, SessionOut

router = APIRouter()


@router.get("/sessions", response_model=list[SessionOut])
def list_sessions(db: DBSession = Depends(get_db)):
    return crud.list_sessions(db)


@router.get("/sessions/{session_id}/history", response_model=list[MessageOut])
def get_history(session_id: str, db: DBSession = Depends(get_db)):
    return crud.get_all_messages(db, session_id)
