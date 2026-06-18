"""
Fall Detector (V1 heuristic approach):

A person is flagged as "fallen" when their bounding box becomes
significantly wider than tall (lying-down aspect ratio) AND remains
roughly stationary for a minimum duration.

This avoids needing a pose model for V1 while still being reasonably
robust for a static-camera surveillance setup. Pose-based refinement
(YOLOv8-pose) is noted as a future upgrade.
"""
import time
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.config import FALL_ASPECT_RATIO_THRESHOLD, FALL_MOTIONLESS_SECONDS

MOTION_TOLERANCE_PX = 15  # max centroid movement (px) to be considered "motionless"


class FallDetector:
    """Maintains per-track state to detect sustained fallen posture."""

    def __init__(
        self,
        aspect_ratio_threshold: float = FALL_ASPECT_RATIO_THRESHOLD,
        motionless_seconds: float = FALL_MOTIONLESS_SECONDS,
    ):
        self.aspect_ratio_threshold = aspect_ratio_threshold
        self.motionless_seconds = motionless_seconds
        # key: track_id -> {"fallen_since": float|None, "last_centroid": (x,y), "alerted": bool}
        self._states = {}

    @staticmethod
    def _centroid(bbox):
        x1, y1, x2, y2 = bbox
        return ((x1 + x2) / 2, (y1 + y2) / 2)

    @staticmethod
    def _aspect_ratio(bbox):
        x1, y1, x2, y2 = bbox
        w = max(x2 - x1, 1e-6)
        h = max(y2 - y1, 1e-6)
        return w / h

    def update(self, track_id: int, bbox):
        """
        Call once per frame per tracked person.

        Returns an event dict if a fall is newly confirmed this call,
        else None.
        """
        now = time.time()
        ratio = self._aspect_ratio(bbox)
        centroid = self._centroid(bbox)

        state = self._states.get(track_id)
        if state is None:
            state = {"fallen_since": None, "last_centroid": centroid, "alerted": False}
            self._states[track_id] = state

        is_lying_down = ratio >= self.aspect_ratio_threshold

        # Check movement since last frame
        dx = abs(centroid[0] - state["last_centroid"][0])
        dy = abs(centroid[1] - state["last_centroid"][1])
        is_stationary = (dx < MOTION_TOLERANCE_PX) and (dy < MOTION_TOLERANCE_PX)
        state["last_centroid"] = centroid

        if not is_lying_down or not is_stationary:
            state["fallen_since"] = None
            state["alerted"] = False
            return None

        if state["fallen_since"] is None:
            state["fallen_since"] = now
            return None

        elapsed = now - state["fallen_since"]
        if elapsed >= self.motionless_seconds and not state["alerted"]:
            state["alerted"] = True
            return {
                "type": "fall",
                "track_id": track_id,
                "elapsed": elapsed,
            }

        return None

    def remove_stale(self, active_track_ids: set):
        stale = set(self._states.keys()) - active_track_ids
        for tid in stale:
            del self._states[tid]