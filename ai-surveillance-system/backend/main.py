"""
Main FastAPI application entrypoint.

Wires together:
 - Database initialization
 - ZoneManager (loaded from DB, falls back to config defaults)
 - AlertManager (DB persistence + WebSocket broadcast)
 - SurveillancePipeline (YOLOv8 + ByteTrack + event detectors)
 - StreamManager (background capture/processing thread)
 - Routers: stream, events, zones, websocket
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import sys
import os

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database.database import init_db, SessionLocal
from database.db_models import Zone

from models.zone_manager import ZoneManager
from models.pipeline import SurveillancePipeline

from utils.alert_manager import AlertManager
from core.stream_manager import StreamManager

from routers import stream, events, zones, websocket as ws_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # ---- Startup ----
    init_db()

    # Load zones from DB (or defaults if empty)
    db = SessionLocal()
    db_zones = db.query(Zone).all()
    zone_manager = ZoneManager()
    if db_zones:
        zone_manager.reload_from_db(db_zones)
    db.close()

    alert_manager = AlertManager(
        db_session_factory=SessionLocal,
        broadcaster=ws_router.manager.broadcast_sync,
    )

    pipeline = SurveillancePipeline(alert_manager=alert_manager, zone_manager=zone_manager)
    stream_manager = StreamManager(pipeline=pipeline)

    # Inject dependencies into routers
    stream.init_router(stream_manager)
    zones.init_router(zone_manager)

    stream_manager.start()

    app.state.stream_manager = stream_manager
    app.state.zone_manager = zone_manager

    yield

    # ---- Shutdown ----
    stream_manager.stop()


app = FastAPI(title="AI Surveillance System", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(stream.router, tags=["stream"])
app.include_router(events.router, tags=["events"])
app.include_router(zones.router, tags=["zones"])
app.include_router(ws_router.router, tags=["websocket"])


@app.get("/")
def root():
    return {"status": "ok", "message": "AI Surveillance System backend running"}