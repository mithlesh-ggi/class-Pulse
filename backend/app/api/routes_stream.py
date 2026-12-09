import os
import re
import sys
import threading
import time
from datetime import datetime
from pathlib import Path
import cv2
import numpy as np
import requests
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from app.database.connection import get_db
from app.models.entities import Camera

# Ultra-low-latency FFmpeg flags (no internal packet buffering, low_delay decoding)
os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = "rtsp_transport;udp|fflags;nobuffer|flags;low_delay|framedrop;1|max_delay;0|probesize;32|analyzeduration;0"

ROOT_DIR = Path(__file__).resolve().parents[3]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from ai.detection.teacher_detector import TeacherDetector
from ai.tracking.temporal_verifier import TemporalPresenceVerifier

router = APIRouter(prefix="/api/stream", tags=["stream"])
SERVICE_API_KEY = os.getenv("SERVICE_API_KEY", "classpulse-internal-service-key-2026")
_detector = None
_workers = {}
_workers_lock = threading.Lock()

STREAM_W, STREAM_H = 480, 270
JPEG_PARAMS = [cv2.IMWRITE_JPEG_QUALITY, 65]

def get_detector():
    global _detector
    if _detector is None:
        _detector = TeacherDetector(weights_path=str(ROOT_DIR / "ai/models/teacher_yolo.pt"))
    return _detector

def resolve_stream_source(target: str) -> str:
    s = str(target).strip()
    m = re.search(r"drive\.google\.com/(?:file/d/|uc\?export=download&id=)([^/&?]+)", s)
    if m:
        file_id = m.group(1)
        cache_dir = ROOT_DIR / "storage" / "cache"
        cache_dir.mkdir(parents=True, exist_ok=True)
        local_file = cache_dir / f"{file_id}.mp4"
        if not local_file.exists() or local_file.stat().st_size < 10000:
            r = requests.get(f"https://drive.google.com/uc?export=download&id={file_id}", stream=True, timeout=30)
            with open(local_file, "wb") as f:
                for chunk in r.iter_content(chunk_size=262144):
                    if chunk:
                        f.write(chunk)
        return str(local_file)
    return s

def make_status_frame(title: str, subtitle: str, color=(0, 220, 140)) -> bytes:
    frame = np.zeros((STREAM_H, STREAM_W, 3), dtype=np.uint8)
    cv2.rectangle(frame, (10, 10), (STREAM_W - 10, STREAM_H - 10), (55, 65, 81), 2)
    cv2.putText(frame, title, (22, 125), cv2.FONT_HERSHEY_SIMPLEX, 0.62, color, 2)
    cv2.putText(frame, subtitle, (22, 160), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (203, 213, 225), 1)
    _, buf = cv2.imencode(".jpg", frame, JPEG_PARAMS)
    return buf.tobytes()

def _post_observation_async(payload: dict):
    try:
        requests.post(
            "http://127.0.0.1:8000/api/attendance/observe",
            json=payload,
            headers={"X-Service-Key": SERVICE_API_KEY},
            timeout=1.0,
        )
    except Exception:
        pass

class LowLatencyStreamWorker:
    def __init__(self, target, timetable_id: int):
        self.target = target
        self.timetable_id = timetable_id
        self.latest_jpeg = make_status_frame("Connecting (100ms Mode)...", str(target)[:42])
        self.latest_raw = None
        self.det_state = {"bbox": None, "confidence": None, "confidence_display": "N/A", "confirmed": False}
        self.frame_seq = 0
        self.cond = threading.Condition()
        self.running = True

        threading.Thread(target=self._capture_and_encode_loop, daemon=True).start()
        threading.Thread(target=self._ai_inference_loop, daemon=True).start()

    def _open_capture(self):
        resolved = resolve_stream_source(self.target)
        src = int(resolved) if resolved.isdigit() else resolved
        if isinstance(src, int):
            cap = cv2.VideoCapture(src, cv2.CAP_DSHOW)
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, STREAM_W)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, STREAM_H)
        else:
            cap = cv2.VideoCapture(src, cv2.CAP_FFMPEG)
            if not cap.isOpened():
                # Retry with TCP transport if camera rejects UDP
                os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = "rtsp_transport;tcp|fflags;nobuffer|flags;low_delay|max_delay;0"
                cap = cv2.VideoCapture(src, cv2.CAP_FFMPEG)
        if cap and cap.isOpened():
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        return cap, resolved

    def _capture_and_encode_loop(self):
        cap, resolved = self._open_capture()
        is_file = not str(resolved).startswith(("rtsp://", "http://", "https://")) and not str(resolved).isdigit()
        target_dt = (1.0 / 30.0) if is_file else 0.0

        while self.running:
            t0 = time.perf_counter()
            if not cap or not cap.isOpened():
                with self.cond:
                    self.latest_jpeg = make_status_frame("Stream Unreachable", str(self.target)[:42], (0, 140, 255))
                    self.frame_seq += 1
                    self.cond.notify_all()
                time.sleep(1.0)
                if cap:
                    cap.release()
                cap, resolved = self._open_capture()
                continue

            ok, frame = cap.read()
            if not ok:
                if is_file:
                    cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    ok, frame = cap.read()
                if not ok:
                    cap.release()
                    cap = None
                    continue

            small = cv2.resize(frame, (STREAM_W, STREAM_H), interpolation=cv2.INTER_LINEAR)
            self.latest_raw = small

            st = self.det_state
            for person in st.get("people", []):
                x1, y1, x2, y2 = person["bbox"]
                if person["is_teacher"]:
                    color = (0, 220, 0)
                    lbl = f"TEACHER ({person['stand_seconds']}s) {person['confidence_display']}"
                else:
                    color = (0, 180, 255)
                    timer_txt = f" {person['stand_seconds']}s" if person["standing"] else ""
                    lbl = f"STUDENT / GUEST{timer_txt}"
                cv2.rectangle(small, (x1, y1), (x2, y2), color, 2)
                cv2.putText(small, lbl, (x1, max(18, y1 - 6)),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.45, color, 2)

            status_text = f"TEACHER PRESENT: {'YES' if st['confirmed'] else 'NO'} ({st['confidence_display']})"
            cv2.putText(small, status_text, (10, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.55,
                        (0, 230, 0) if st["confirmed"] else (0, 80, 255), 2)

            _, buf = cv2.imencode(".jpg", small, JPEG_PARAMS)
            with self.cond:
                self.latest_jpeg = buf.tobytes()
                self.frame_seq += 1
                self.cond.notify_all()

            if target_dt > 0:
                rem = target_dt - (time.perf_counter() - t0)
                if rem > 0:
                    time.sleep(rem)

    def _ai_inference_loop(self):
        detector = get_detector()
        verifier = TemporalPresenceVerifier(window_size=4, required_hits=2)
        step = 0
        while self.running:
            frame = self.latest_raw
            if frame is None:
                time.sleep(0.02)
                continue
            det = detector.detect_frame(frame)
            confirmed = verifier.update(det["teacher_present"])
            self.det_state = {
                "bbox": det["bbox"],
                "confidence": det["confidence"],
                "confidence_display": det["confidence_display"],
                "confirmed": confirmed, "people": det.get("people", []) }
            step += 1
            if step % 15 == 0:
                payload = {
                    "timetable_id": self.timetable_id,
                    "session_date": datetime.now().strftime("%Y-%m-%d"),
                    "current_time_hhmm": datetime.now().strftime("%H:%M"),
                    "teacher_present": confirmed,
                    "confidence": det["confidence"] if confirmed else None,
                    "elapsed_minutes_step": 0.1,
                    "camera_offline": False,
                }
                threading.Thread(target=_post_observation_async, args=(payload,), daemon=True).start()
            time.sleep(0.03)

def get_worker(target, timetable_id: int) -> LowLatencyStreamWorker:
    key = f"{target}|{timetable_id}"
    with _workers_lock:
        worker = _workers.get(key)
        if worker is None or not worker.running:
            worker = LowLatencyStreamWorker(target, timetable_id)
            _workers[key] = worker
        return worker

def stream_generator(worker: LowLatencyStreamWorker):
    last_seq = -1
    while True:
        with worker.cond:
            while worker.frame_seq == last_seq:
                worker.cond.wait(timeout=0.5)
            last_seq = worker.frame_seq
            frame_bytes = worker.latest_jpeg
        yield b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + frame_bytes + b"\r\n"

@router.get("/{camera_id}")
def video_feed(camera_id: int, source: str = "", timetable_id: int = 1, db: Session = Depends(get_db)):
    cam = db.query(Camera).filter(Camera.id == camera_id).first()
    target = source if source else (cam.rtsp_url if cam and cam.rtsp_url else "")
    if not target:
        return StreamingResponse(
            iter([b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" +
                  make_status_frame("No Camera URL Configured", "Set RTSP URL or MP4 path on Cameras page") + b"\r\n"]),
            media_type="multipart/x-mixed-replace; boundary=frame",
        )
    worker = get_worker(target, timetable_id)
    return StreamingResponse(
        stream_generator(worker),
        media_type="multipart/x-mixed-replace; boundary=frame",
    )


