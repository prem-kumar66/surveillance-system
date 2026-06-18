"""
Loitering Detector: tracks how long each person (track_id) has remained
inside a given zone, and flags loitering once a threshold is exceeded.
"""

import time
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.config import LOITERING_THRESHOLD_SECONDS


class LoiteringDetector:
    """
    Maintains per-track dwell timers keyed by track_id.
    A track resets its timer if it leaves the zone.
    """

    def __init__(self, threshold_seconds: float = LOITERING_THRESHOLD_SECONDS):
        self.threshold_seconds = threshold_seconds

        # track_id -> state
        self._states = {}

    def update(self, track_id: int, zone=None):
        """
        Call once per frame per tracked person.

        Returns:
            event dict if loitering is newly detected
            None otherwise
        """

        now = time.time()
        state = self._states.get(track_id)

        if zone is None:
            if state is not None:
                del self._states[track_id]
            return None

        zone_id = zone["id"]

        if state is None or state["zone_id"] != zone_id:
            self._states[track_id] = {
                "zone_id": zone_id,
                "entry_time": now,
                "alerted": False,
            }
            return None

        dwell_time = now - state["entry_time"]

        if (
            dwell_time >= self.threshold_seconds
            and not state["alerted"]
        ):
            state["alerted"] = True

            return {
                "type": "loitering",
                "track_id": track_id,
                "zone_id": zone_id,
                "dwell_time": dwell_time,
            }

        return None

    def remove_stale(self, active_track_ids):
        """
        Remove state for disappeared tracks.
        """

        stale_ids = set(self._states.keys()) - set(active_track_ids)

        for track_id in stale_ids:
            del self._states[track_id]