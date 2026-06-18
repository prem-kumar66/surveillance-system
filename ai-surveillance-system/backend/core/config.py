"""
Central configuration for the AI Surveillance System.
All thresholds, paths, and tunable parameters live here.
"""
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# ---------- Model paths ----------
YOLO_WEIGHTS = os.path.join(BASE_DIR, "weights", "yolov8n.pt")
YOLO_POSE_WEIGHTS = os.path.join(BASE_DIR, "weights", "yolov8n-pose.pt")

# ---------- Video source ----------
# For V1: path to a video file. Set via API/config at runtime, or default sample.
DEFAULT_VIDEO_SOURCE = os.path.join(BASE_DIR, "sample_videos", "demo.mp4")

# ---------- Performance ----------
FRAME_WIDTH = 640
FRAME_HEIGHT = 480
DETECTION_FRAME_SKIP = 2          # run YOLO every Nth frame, track in between
CONFIDENCE_THRESHOLD = 0.4
TARGET_FPS = 15                   # throttle processing loop

# ---------- Event thresholds ----------
LOITERING_THRESHOLD_SECONDS = 30
FALL_MOTIONLESS_SECONDS = 3
FALL_ASPECT_RATIO_THRESHOLD = 1.4   # width/height > this => likely lying down

# ---------- Alerting ----------
ALERT_COOLDOWN_SECONDS = 15        # don't re-fire same alert for same track within this window
ALARM_SOUND_PATH = os.path.join(BASE_DIR, "assets", "alarm.wav")
SCREENSHOT_DIR = os.path.join(BASE_DIR, "assets", "screenshots")

# ---------- Database ----------
DATABASE_URL = f"sqlite:///{os.path.join(BASE_DIR, 'database', 'surveillance.db')}"

# ---------- Zones ----------
# Default restricted zone (polygon points) - editable via API/dashboard later
DEFAULT_ZONES = [
    {
        "name": "Restricted Area 1",
        "zone_type": "restricted",
        "polygon": [[100, 100], [400, 100], [400, 350], [100, 350]],
    }
]