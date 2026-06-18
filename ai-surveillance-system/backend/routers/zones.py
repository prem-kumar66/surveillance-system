"""
Zones router: CRUD for restricted/monitored zone definitions.
Updating zones also refreshes the in-memory ZoneManager used by the pipeline.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List
import json
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from database.database import get_db
from database.db_models import Zone
from database.schemas import ZoneCreate, ZoneOut

router = APIRouter()

# zone_manager is injected from main.py at app startup
zone_manager = None


def init_router(zm):
    global zone_manager
    zone_manager = zm


def _refresh_zone_manager(db: Session):
    if zone_manager is not None:
        db_zones = db.query(Zone).all()
        zone_manager.reload_from_db(db_zones)


@router.get("/zones", response_model=List[ZoneOut])
def list_zones(db: Session = Depends(get_db)):
    return db.query(Zone).all()


@router.post("/zones", response_model=ZoneOut)
def create_zone(zone: ZoneCreate, db: Session = Depends(get_db)):
    db_zone = Zone(
        name=zone.name,
        polygon_coords=json.dumps(zone.polygon),
        zone_type=zone.zone_type,
    )
    db.add(db_zone)
    db.commit()
    db.refresh(db_zone)
    _refresh_zone_manager(db)
    return db_zone


@router.delete("/zones/{zone_id}")
def delete_zone(zone_id: int, db: Session = Depends(get_db)):
    db_zone = db.query(Zone).filter(Zone.id == zone_id).first()
    if db_zone:
        db.delete(db_zone)
        db.commit()
        _refresh_zone_manager(db)
        return {"status": "deleted"}
    return {"error": "Zone not found"}
