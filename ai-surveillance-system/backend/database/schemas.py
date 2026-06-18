"""
Pydantic schemas for request/response validation.
"""
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class EventOut(BaseModel):
    id: int
    event_type: str
    interpretation: str
    track_id: Optional[int] = None
    zone_id: Optional[int] = None
    confidence: Optional[float] = None
    screenshot_path: Optional[str] = None
    timestamp: datetime
    resolved: bool

    class Config:
        from_attributes = True


class ZoneCreate(BaseModel):
    name: str
    polygon: List[List[int]]   # [[x,y], [x,y], ...]
    zone_type: str = "restricted"


class ZoneOut(BaseModel):
    id: int
    name: str
    polygon_coords: str
    zone_type: str

    class Config:
        from_attributes = True


class AlertMessage(BaseModel):
    """Schema for messages pushed over WebSocket."""
    event_type: str
    interpretation: str
    track_id: Optional[int] = None
    zone_id: Optional[int] = None
    timestamp: str
    screenshot_path: Optional[str] = None