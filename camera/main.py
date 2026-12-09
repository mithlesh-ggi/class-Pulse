"""
ClassPulse Camera Service Entry Point.
Monitors camera health, sends heartbeats to the Backend API, and handles missing config cleanly.
"""
import os
import sys
import time
import requests
from capture.stream_reader import StreamReader

BACKEND_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:8000")
SERVICE_API_KEY = os.getenv("SERVICE_API_KEY", "classpulse-internal-service-key-2026")
CAMERA_ID = int(os.getenv("CAMERA_ID", "1"))
STREAM_SOURCE = os.getenv("STREAM_SOURCE", "")

def send_heartbeat(status: str, fps: float, message: str):
    try:
        requests.post(
            f"{BACKEND_URL}/api/cameras/{CAMERA_ID}/heartbeat",
            params={"status": status, "fps": fps, "message": message},
            headers={"X-Service-Key": SERVICE_API_KEY},
            timeout=3,
        )
    except Exception as exc:
        print(f"[Camera Service] Backend heartbeat unreachable: {exc}")

def main():
    if not STREAM_SOURCE:
        print("[Camera Service] INFO: STREAM_SOURCE is not configured in environment.")
        print("[Camera Service] Set STREAM_SOURCE=rtsp://... or path to sample .mp4 video to start streaming.")
        send_heartbeat("offline", 0.0, "No STREAM_SOURCE configured")
        return

    reader = StreamReader(STREAM_SOURCE)
    print(f"[Camera Service] Connecting to source: {STREAM_SOURCE}")
    try:
        while True:
            ok, frame = reader.read_frame()
            if ok and frame is not None:
                send_heartbeat("online", 15.0, "Receiving frames")
            else:
                send_heartbeat("offline", 0.0, "Stream offline / No data")
            time.sleep(5)
    except KeyboardInterrupt:
        print("[Camera Service] Shutting down gracefully...")
    finally:
        reader.release()

if __name__ == "__main__":
    main()
