"""
Detector module: wraps YOLOv8 with built-in ByteTrack tracking.

Ultralytics' `model.track()` runs detection + ByteTrack association in one call,
returning boxes with persistent track IDs.
"""
from ultralytics import YOLO
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.config import YOLO_WEIGHTS, CONFIDENCE_THRESHOLD
# COCO class id for "person"
PERSON_CLASS_ID = 0


class PersonDetector:
    """Loads YOLOv8 and runs detection+tracking, filtered to 'person' class."""

    def __init__(self, weights_path: str = YOLO_WEIGHTS):
        self.model = YOLO(weights_path)

    def track(self, frame):
        """
        Run detection + ByteTrack tracking on a single frame.

        Returns a list of dicts:
            [{"track_id": int, "bbox": (x1,y1,x2,y2), "confidence": float}, ...]
        """
        results = self.model.track(
            frame,
            persist=True,
            classes=[PERSON_CLASS_ID],
            conf=CONFIDENCE_THRESHOLD,
            tracker="bytetrack.yaml",
            verbose=False,
        )

        tracked_objects = []
        if results and len(results) > 0:
            result = results[0]
            if result.boxes is not None and result.boxes.id is not None:
                boxes = result.boxes.xyxy.cpu().numpy()
                track_ids = result.boxes.id.cpu().numpy().astype(int)
                confs = result.boxes.conf.cpu().numpy()

                for box, track_id, conf in zip(boxes, track_ids, confs):
                    x1, y1, x2, y2 = box
                    tracked_objects.append({
                        "track_id": int(track_id),
                        "bbox": (float(x1), float(y1), float(x2), float(y2)),
                        "confidence": float(conf),
                    })

        return tracked_objects