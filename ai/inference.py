"""
ClassPulse Real-Time AI Inference Loop.
Supports:
1) Live CCTV / Video file mode (--video path/to/classroom.mp4 --timetable-id 1)
2) Demo Simulation Mode (--demo) to verify end-to-end punctuality rules immediately.
"""
import argparse
import base64
import os
import time
from datetime import datetime
import cv2
import requests
from detection.teacher_detector import TeacherDetector
from tracking.temporal_verifier import TemporalPresenceVerifier

BACKEND_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:8000")
SERVICE_API_KEY = os.getenv("SERVICE_API_KEY", "classpulse-internal-service-key-2026")

def encode_snapshot(frame) -> str:
    ok, buf = cv2.imencode(".jpg", frame)
    if not ok:
        return ""
    return base64.b64encode(buf.tobytes()).decode("utf-8")

def send_observation(payload: dict):
    res = requests.post(
        f"{BACKEND_URL}/api/attendance/observe",
        json=payload,
        headers={"X-Service-Key": SERVICE_API_KEY},
        timeout=5,
    )
    res.raise_for_status()
    return res.json()

def run_demo_simulation(timetable_id: int, session_date: str):
    print("[AI Engine] Running Demo Classroom Punctuality Simulation...")
    steps = [
        ("09:02", False, None, 2.0, False),
        ("09:07", True, 93.4, 20.0, False),   # Late start (>5 min) -> Class Start Report
        ("09:30", True, 88.2, 26.0, False),   # Yellow confidence, >75% ratio reached
        ("09:46", False, None, 1.0, False),   # Early departure (>5 min before 10:00) -> Early End Report
    ]
    for hhmm, present, conf, step_mins, offline in steps:
        result = send_observation({
            "timetable_id": timetable_id,
            "session_date": session_date,
            "current_time_hhmm": hhmm,
            "teacher_present": present,
            "confidence": conf,
            "elapsed_minutes_step": step_mins,
            "camera_offline": offline,
        })
        print(
            f"  Time {hhmm} | TEACHER PRESENT: {result['teacher_present']} | "
            f"CONF: {result['confidence_score']} ({result['confidence_color']}) | "
            f"Start: {result['start_status']} | End: {result['end_status']} | "
            f"Ratio: {result['presence_ratio']}% (75% Met: {result['meets_75_percent']})"
        )
        time.sleep(0.5)

def run_video_inference(video_source: str, timetable_id: int, session_date: str):
    detector = TeacherDetector()
    verifier = TemporalPresenceVerifier()
    cap = cv2.VideoCapture(int(video_source), cv2.CAP_DSHOW) if str(video_source).isdigit() else cv2.VideoCapture(video_source)
    if not cap.isOpened():
        print(f"[AI Engine] Camera/Video offline: {video_source}")
        send_observation({
            "timetable_id": timetable_id,
            "session_date": session_date,
            "current_time_hhmm": datetime.now().strftime("%H:%M"),
            "teacher_present": False,
            "camera_offline": True,
        })
        return

    print(f"[AI Engine] Processing stream: {video_source}")
    frame_count = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        frame_count += 1
        if frame_count % 15 != 0:
            continue

        det = detector.detect_frame(frame)
        confirmed = verifier.update(det["teacher_present"])
        now_hhmm = datetime.now().strftime("%H:%M")
        snap = encode_snapshot(frame)
        res = send_observation({
            "timetable_id": timetable_id,
            "session_date": session_date,
            "current_time_hhmm": now_hhmm,
            "teacher_present": confirmed,
            "confidence": det["confidence"] if confirmed else None,
            "elapsed_minutes_step": 0.25,
            "camera_offline": False,
            "snapshot_base64": snap,
        })
        print(
            f"[Frame {frame_count}] TEACHER PRESENT: {'YES' if confirmed else 'NO'} | "
            f"CONFIDENCE: {det['confidence_display']} ({det['confidence_color']}) | "
            f"75% Met: {res['meets_75_percent']}"
        )
    cap.release()

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--video", type=str, default="", help="Path to classroom video or RTSP URL")
    parser.add_argument("--timetable-id", type=int, default=1)
    parser.add_argument("--date", type=str, default=datetime.now().strftime("%Y-%m-%d"))
    parser.add_argument("--demo", action="store_true", help="Run simulated classroom session")
    args = parser.parse_args()
    if args.demo:
        run_demo_simulation(args.timetable_id, args.date)
    else:
        video_src = args.video
        tt_id = args.timetable_id
        if not video_src:
            import re as _re
            import requests as _req
            login_res = _req.post(
                f"{BACKEND_URL}/api/auth/login",
                json={"email": "admin@classpulse.edu", "password": "Admin@123"},
                timeout=5,
            ).json()
            token = login_res.get("access_token", "")
            headers = {"Authorization": f"Bearer {token}", "X-Service-Key": SERVICE_API_KEY}
            cams = _req.get(f"{BACKEND_URL}/api/cameras", headers=headers, timeout=5).json()
            tts = _req.get(f"{BACKEND_URL}/api/timetables", headers=headers, timeout=5).json()
            if not isinstance(cams, list) or not cams:
                raise RuntimeError(f"Could not fetch cameras from backend: {cams}")
            video_src = cams[0]["rtsp_url"]
            m = _re.search(r"drive\.google\.com/file/d/([^/]+)", video_src)
            if m:
                video_src = f"https://drive.google.com/uc?export=download&id={m.group(1)}"
            if isinstance(tts, list) and tts:
                tt_id = tts[0]["id"]
            print(f"[AI Engine] Fetched live config -> Timetable ID: {tt_id} | Stream: {video_src}")
        run_video_inference(video_src, tt_id, args.date)




