"""
Screenshot utility: saves a frame to disk with a timestamped filename.
"""
import cv2
import os
import time
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.config import SCREENSHOT_DIR

os.makedirs(SCREENSHOT_DIR, exist_ok=True)


def save_screenshot(frame, event_type: str) -> str:
    """
    Saves `frame` as a JPEG. Returns the relative path (for DB storage).
    """
    timestamp = int(time.time() * 1000)
    filename = f"{event_type}_{timestamp}.jpg"
    filepath = os.path.join(SCREENSHOT_DIR, filename)
    cv2.imwrite(filepath, frame)
    return os.path.join("assets", "screenshots", filename)
