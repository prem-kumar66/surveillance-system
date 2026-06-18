"""
Stream Manager: runs video capture + pipeline processing in a background
thread, maintaining the latest annotated frame for MJPEG streaming.

V1 uses a video file source (uploaded or default sample). Live webcam
can be swapped in later by changing the source to 0 (when run locally).
"""
import cv2
import threading
import time
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.config import DEFAULT_VIDEO_SOURCE, TARGET_FPS


class StreamManager:
    def __init__(self, pipeline):
        self.pipeline = pipeline
        self.source = DEFAULT_VIDEO_SOURCE
        self._cap = None
        self._latest_frame = None
        self._lock = threading.Lock()
        self._running = False
        self._thread = None

    def set_source(self, source):
        """Change video source (filepath or camera index). Restarts capture."""
        self.stop()
        self.source = source
        self.start()

    def start(self):
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self):
        self._running = False
        if self._thread is not None:
            self._thread.join(timeout=2)
        if self._cap is not None:
            self._cap.release()
            self._cap = None

    def _run(self):
        self._cap = cv2.VideoCapture(self.source)
        if not self._cap.isOpened():
            print(f"[StreamManager] Failed to open source: {self.source}")
            self._running = False
            return

        frame_interval = 1.0 / TARGET_FPS

        while self._running:
            start = time.time()
            ret, frame = self._cap.read()
            if not ret:
                # Loop video file for continuous demo
                self._cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                continue

            try:
                annotated = self.pipeline.process_frame(frame)
            except Exception as e:
                print(f"[StreamManager] Pipeline error: {e}")
                annotated = frame

            with self._lock:
                self._latest_frame = annotated

            elapsed = time.time() - start
            sleep_time = max(0, frame_interval - elapsed)
            time.sleep(sleep_time)

    def get_latest_jpeg(self):
        """Returns the latest annotated frame encoded as JPEG bytes, or None."""
        with self._lock:
            if self._latest_frame is None:
                return None
            frame = self._latest_frame.copy()
        ret, buffer = cv2.imencode(".jpg", frame)
        if not ret:
            return None
        return buffer.tobytes()

    def mjpeg_generator(self):
        """Generator yielding multipart MJPEG frames for streaming response."""
        while True:
            jpeg = self.get_latest_jpeg()
            if jpeg is not None:
                yield (b"--frame\r\n"
                       b"Content-Type: image/jpeg\r\n\r\n" + jpeg + b"\r\n")
            time.sleep(1.0 / TARGET_FPS)
