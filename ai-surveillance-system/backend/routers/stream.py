"""
Stream router: serves the live annotated MJPEG feed and allows
switching the video source (uploaded file).
"""
from fastapi import APIRouter, UploadFile, File
from fastapi.responses import StreamingResponse, JSONResponse
import os
import sys
import shutil

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.config import BASE_DIR

router = APIRouter()

UPLOAD_DIR = os.path.join(BASE_DIR, "sample_videos", "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

# stream_manager is injected from main.py at app startup
stream_manager = None


def init_router(sm):
    global stream_manager
    stream_manager = sm


@router.get("/video_feed")
def video_feed():
    if stream_manager is None:
        return JSONResponse({"error": "Stream not initialized"}, status_code=503)
    return StreamingResponse(
        stream_manager.mjpeg_generator(),
        media_type="multipart/x-mixed-replace; boundary=frame",
    )


@router.post("/upload_video")
async def upload_video(file: UploadFile = File(...)):
    """Upload a video file and switch the pipeline to use it as source."""
    dest_path = os.path.join(UPLOAD_DIR, file.filename)
    with open(dest_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    if stream_manager is not None:
        stream_manager.set_source(dest_path)

    return {"status": "ok", "source": dest_path}


@router.get("/status")
def status():
    return {
        "running": stream_manager._running if stream_manager else False,
        "source": stream_manager.source if stream_manager else None,
    }
