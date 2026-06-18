"""
Alert Manager: takes interpreted alerts and:
 1. Deduplicates (cooldown per track_id + event_type)
 2. Saves a screenshot of the triggering frame
 3. Plays the alarm sound
 4. Persists the event to the database
 5. Broadcasts to connected WebSocket clients (via injected broadcaster callable)
"""
import time
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.config import ALERT_COOLDOWN_SECONDS
from utils.screenshot import save_screenshot
from utils.sound_player import play_alarm
from database.db_models import Event

class AlertManager:
    """
    `broadcaster`: optional async-safe callable(dict) used to push alerts
    to the dashboard (e.g. a function that schedules a WebSocket send).
    Injected from main.py to avoid circular imports.
    """

    def __init__(self, db_session_factory, broadcaster=None,
                 cooldown_seconds: float = ALERT_COOLDOWN_SECONDS):
        self.db_session_factory = db_session_factory
        self.broadcaster = broadcaster
        self.cooldown_seconds = cooldown_seconds
        # key: (track_id, event_type) -> last_alert_time
        self._last_alert_time = {}

    def _is_in_cooldown(self, track_id, event_type):
        key = (track_id, event_type)
        last_time = self._last_alert_time.get(key)
        if last_time is None:
            return False
        return (time.time() - last_time) < self.cooldown_seconds

    def _mark_alerted(self, track_id, event_type):
        self._last_alert_time[(track_id, event_type)] = time.time()

    def process(self, alert: dict, frame):
        """
        alert: dict from InterpretationEngine.interpret()
        frame: current video frame (numpy array) for screenshot

        Returns the alert dict (with screenshot_path/timestamp added)
        if it was fired, or None if suppressed by cooldown.
        """
        track_id = alert.get("track_id")
        event_type = alert["event_type"]

        if self._is_in_cooldown(track_id, event_type):
            return None

        self._mark_alerted(track_id, event_type)

        # 1. Screenshot
        screenshot_path = save_screenshot(frame, event_type)

        # 2. Alarm sound
        play_alarm()

        # 3. Persist to DB
        db = self.db_session_factory()
        try:
            db_event = Event(
                event_type=event_type,
                interpretation=alert["interpretation"],
                track_id=track_id,
                zone_id=alert.get("zone_id"),
                confidence=alert.get("confidence"),
                screenshot_path=screenshot_path,
            )
            db.add(db_event)
            db.commit()
            db.refresh(db_event)
            event_id = db_event.id
            timestamp = db_event.timestamp.isoformat()
        finally:
            db.close()

        # 4. Build outgoing message
        message = {
            "id": event_id,
            "event_type": event_type,
            "interpretation": alert["interpretation"],
            "severity": alert.get("severity", "low"),
            "track_id": track_id,
            "zone_id": alert.get("zone_id"),
            "screenshot_path": screenshot_path,
            "timestamp": timestamp,
        }

        # 5. Broadcast to dashboard
        if self.broadcaster:
            self.broadcaster(message)

        return message