# ClassPulse Beginner Developer Guide

## How the 4 Folders Work Together
1. **`backend/` (FastAPI + SQLite):** Stores classrooms, teachers, timetables, and attendance sessions. Applies the punctuality rules (5-min grace period, 15-min Not Attended window, 5-min Early End threshold, and 75% presence check).
2. **`frontend/` (React + Tailwind):** Displays the live classroom dashboard, confidence color badges (Green >=90%, Yellow 70-89%, Red <70%), and instant Class Start & Early End reports.
3. **`camera/` (OpenCV Stream Manager):** Connects to an RTSP CCTV camera or local `.mp4` video file and sends online/offline heartbeats to the backend.
4. **`ai/` (YOLO Detection Engine):** Detects the teacher in each frame, smooths detections across multiple frames, and sends presence observations to the backend.

## Step-by-Step Startup Order (Windows 11)
1. Run `.\scripts\setup_windows.ps1` once in PowerShell.
2. Double-click `scripts\start_backend.bat` (starts API at `http://127.0.0.1:8000`).
3. Double-click `scripts\start_frontend.bat` (starts UI at `http://localhost:5173`).
4. Log in with `admin@classpulse.edu` / `Admin@123`.
5. Double-click `scripts\start_ai.bat` to run the AI punctuality demo and watch live reports appear!
