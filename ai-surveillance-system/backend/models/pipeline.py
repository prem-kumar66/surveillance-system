"""
Pipeline: orchestrates per-frame processing.

For each frame:
 1. Detect + track persons (YOLOv8 + ByteTrack)
 2. For each tracked person, determine current zone (if any)
 3. Run intrusion, loitering, fall detectors
 4. Interpret raw events into alerts
 5. Pass alerts to AlertManager (screenshot, sound, DB, broadcast)
 6. Draw overlays (bboxes, track IDs, zones) for the output stream
"""

import cv2
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# FIXED IMPORTS
from models.detector import PersonDetector
from models.zone_manager import ZoneManager
from models.loitering import LoiteringDetector
from models.fall_detection import FallDetector
from models.intrusion import IntrusionDetector
from models.interpretation_engine import InterpretationEngine

from core.config import FRAME_WIDTH, FRAME_HEIGHT

ZONE_COLOR = (0, 0, 255)  # Red
BBOX_COLOR = (0, 255, 0)  # Green
TEXT_COLOR = (255, 255, 255)  # White


class SurveillancePipeline:
    def __init__(self, alert_manager, zone_manager: ZoneManager = None):
        self.detector = PersonDetector()
        self.zone_manager = zone_manager or ZoneManager()
        self.loitering_detector = LoiteringDetector()
        self.fall_detector = FallDetector()
        self.intrusion_detector = IntrusionDetector()
        self.interpretation_engine = InterpretationEngine()
        self.alert_manager = alert_manager

    def process_frame(self, frame):
        """
        Processes a single frame end-to-end.
        Returns annotated frame ready for streaming.
        """

        frame = cv2.resize(frame, (FRAME_WIDTH, FRAME_HEIGHT))

        tracked_objects = self.detector.track(frame)

        active_ids = {
            obj["track_id"]
            for obj in tracked_objects
        }

        # Cleanup stale tracks
        self.loitering_detector.remove_stale(active_ids)
        self.fall_detector.remove_stale(active_ids)
        self.intrusion_detector.remove_stale(active_ids)

        # Draw configured zones
        for zone in self.zone_manager.zones:
            pts = zone["polygon"]

            for i in range(len(pts)):
                p1 = tuple(map(int, pts[i]))
                p2 = tuple(map(int, pts[(i + 1) % len(pts)]))

                cv2.line(
                    frame,
                    p1,
                    p2,
                    ZONE_COLOR,
                    2
                )

            label_pos = tuple(map(int, pts[0]))

            cv2.putText(
                frame,
                zone["name"],
                (label_pos[0], label_pos[1] - 8),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                ZONE_COLOR,
                1
            )

        # Process each tracked object
        for obj in tracked_objects:
            track_id = obj["track_id"]
            bbox = obj["bbox"]
            confidence = obj["confidence"]

            x1, y1, x2, y2 = map(int, bbox)

            foot_point = self.zone_manager.foot_point(bbox)
            zone = self.zone_manager.get_zone_for_point(foot_point)

            raw_events = []

            intrusion_event = self.intrusion_detector.update(
                track_id,
                zone
            )

            if intrusion_event:
                raw_events.append(intrusion_event)

            loitering_event = self.loitering_detector.update(
                track_id,
                zone
            )

            if loitering_event:
                raw_events.append(loitering_event)

            fall_event = self.fall_detector.update(
                track_id,
                bbox
            )

            if fall_event:
                raw_events.append(fall_event)

            # Interpret events and generate alerts
            for raw_event in raw_events:
                alert = self.interpretation_engine.interpret(raw_event)

                alert["confidence"] = confidence

                self.alert_manager.process(
                    alert,
                    frame
                )

            # Draw tracking box
            box_color = BBOX_COLOR

            if zone and zone.get("zone_type") == "restricted":
                box_color = ZONE_COLOR

            cv2.rectangle(
                frame,
                (x1, y1),
                (x2, y2),
                box_color,
                2
            )

            label = f"ID:{track_id} {confidence:.2f}"

            cv2.putText(
                frame,
                label,
                (x1, max(y1 - 8, 10)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                TEXT_COLOR,
                1
            )

        return frame