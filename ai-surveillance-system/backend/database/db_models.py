"""
SQLAlchemy ORM models: Event, Zone.
"""
from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, Text
from sqlalchemy.sql import func
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from database.database import Base


class Event(Base):
    __tablename__ = "events"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    event_type = Column(String, nullable=False, index=True)   # intrusion | loitering | fall
    interpretation = Column(String, nullable=False)
    track_id = Column(Integer, nullable=True)
    zone_id = Column(Integer, nullable=True)
    confidence = Column(Float, nullable=True)
    screenshot_path = Column(String, nullable=True)
    timestamp = Column(DateTime, server_default=func.now(), index=True)
    resolved = Column(Boolean, default=False)


class Zone(Base):
    __tablename__ = "zones"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String, nullable=False)
    polygon_coords = Column(Text, nullable=False)   # JSON string: [[x,y], ...]
    zone_type = Column(String, default="restricted")
    created_at = Column(DateTime, server_default=func.now())