"""
Resilient RTSP and local video file reader with automatic reconnection.
Supports both live CCTV RTSP URLs and simulated .mp4 demo videos.
"""
import os
import time
import cv2

class StreamReader:
    def __init__(self, source: str, reconnect_delay: float = 2.0, max_retries: int = 5):
        self.source = source
        self.reconnect_delay = reconnect_delay
        self.max_retries = max_retries
        self.cap = None

    def connect(self) -> bool:
        if self.cap is not None:
            self.cap.release()
        if not self.source:
            return False
        if not self.source.startswith(("rtsp://", "http://", "https://")) and not os.path.exists(self.source):
            return False
        self.cap = cv2.VideoCapture(self.source)
        return bool(self.cap and self.cap.isOpened())

    def read_frame(self):
        if self.cap is None or not self.cap.isOpened():
            if not self.connect():
                return False, None
        ok, frame = self.cap.read()
        if ok:
            return True, frame
        # Loop if local MP4 demo file reached end
        if os.path.exists(self.source):
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            return self.cap.read()
        # Attempt reconnection for RTSP stream
        for _ in range(self.max_retries):
            time.sleep(self.reconnect_delay)
            if self.connect():
                ok, frame = self.cap.read()
                if ok:
                    return True, frame
        return False, None

    def release(self):
        if self.cap is not None:
            self.cap.release()
            self.cap = None
