"""
Events router: retrieve event history (with filters), serve screenshots.
"""
from fastapi import APIRouter, Depends, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from sqlalchemy import desc
from typing import Optional, List
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from database.database import get_db
from database.db_models import Event
from database.schemas import EventOut
from core.config import BASE_DIR

router = APIRouter()


@router.get("/events", response_model=List[EventOut])
def list_events(
    event_type: Optional[str] = Query(None, description="Filter by event type"),
    limit: int = Query(100, le=500),
    db: Session = Depends(get_db),
):
    query = db.query(Event).order_by(desc(Event.timestamp))
    if event_type:
        query = query.filter(Event.event_type == event_type)
    return query.limit(limit).all()


@router.get("/events/{event_id}", response_model=EventOut)
def get_event(event_id: int, db: Session = Depends(get_db)):
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        return {"error": "Event not found"}
    return event


@router.get("/screenshots/{filename}")
def get_screenshot(filename: str):
    path = os.path.join(BASE_DIR, "assets", "screenshots", filename)
    if not os.path.exists(path):
        return {"error": "Screenshot not found"}
    return FileResponse(path)
