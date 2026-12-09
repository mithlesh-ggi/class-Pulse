import os
os.environ["DATABASE_URL"] = "sqlite:///./test_classpulse.db"

from fastapi.testclient import TestClient
from app.core.config import settings
from app.core.security import get_password_hash
from app.database.base import Base
from app.database.connection import SessionLocal, engine
from app.main import app
from app.models.entities import User

Base.metadata.drop_all(bind=engine)
Base.metadata.create_all(bind=engine)

db = SessionLocal()
admin = User(
    full_name="Test Admin",
    email="admin@classpulse.edu",
    password_hash=get_password_hash("Admin@123"),
    role="admin",
)
db.add(admin)
db.commit()
db.close()

client = TestClient(app)

def test_full_punctuality_workflow():
    # 1. Health & Login
    assert client.get("/health").status_code == 200
    res = client.post("/api/auth/login", json={"email": "admin@classpulse.edu", "password": "Admin@123"})
    assert res.status_code == 200
    token = res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 2. Create Classroom, Teacher, Camera & Timetable
    room = client.post("/api/classrooms", json={"name": "CS-101", "building": "Block A", "floor": "1st"}, headers=headers).json()
    teacher = client.post(
        "/api/teachers",
        json={"teacher_code": "T01", "full_name": "Dr. Rajiv", "department": "CSE", "email": "rajiv@ggi.edu"},
        headers=headers,
    ).json()
    cam = client.post(
        "/api/cameras",
        json={"name": "Cam CS-101", "rtsp_url": "rtsp://admin:secret@192.168.1.50/stream1", "classroom_id": room["id"]},
        headers=headers,
    ).json()
    assert "secret" not in cam["masked_url"]

    tt = client.post(
        "/api/timetable",
        json={
            "day_of_week": "Monday",
            "period_name": "Period 1",
            "subject": "Artificial Intelligence",
            "start_time": "09:00",
            "end_time": "10:00",
            "classroom_id": room["id"],
            "teacher_id": teacher["id"],
        },
        headers=headers,
    ).json()

    # 3. Simulate Late Start (arrives at 09:08 -> 8 min late -> Late start report)
    svc_headers = {"X-Service-Key": settings.SERVICE_API_KEY}
    obs1 = client.post(
        "/api/attendance/observe",
        json={
            "timetable_id": tt["id"],
            "session_date": "2026-12-08",
            "current_time_hhmm": "09:08",
            "teacher_present": True,
            "confidence": 94.5,
            "elapsed_minutes_step": 46.0,
        },
        headers=svc_headers,
    ).json()
    assert obs1["start_status"] == "Late start"
    assert obs1["confidence_color"] == "Green"
    assert obs1["meets_75_percent"] == "YES"

    # 4. Simulate Early End (leaves at 09:45 -> 15 min before 10:00 -> Early End report)
    obs2 = client.post(
        "/api/attendance/observe",
        json={
            "timetable_id": tt["id"],
            "session_date": "2026-12-08",
            "current_time_hhmm": "09:45",
            "teacher_present": False,
            "confidence": None,
            "elapsed_minutes_step": 1.0,
        },
        headers=svc_headers,
    ).json()
    assert obs2["end_status"] == "Ended early"
    assert len(client.get("/api/reports/class-start", headers=headers).json()) == 1
    assert len(client.get("/api/reports/early-end", headers=headers).json()) == 1

    # 5. Simulate Camera Offline -> Never marked Not attended
    tt2 = client.post(
        "/api/timetable",
        json={
            "day_of_week": "Monday",
            "period_name": "Period 2",
            "subject": "Computer Vision",
            "start_time": "10:00",
            "end_time": "11:00",
            "classroom_id": room["id"],
            "teacher_id": teacher["id"],
        },
        headers=headers,
    ).json()
    obs_offline = client.post(
        "/api/attendance/observe",
        json={
            "timetable_id": tt2["id"],
            "session_date": "2026-12-08",
            "current_time_hhmm": "10:20",
            "teacher_present": False,
            "camera_offline": True,
        },
        headers=svc_headers,
    ).json()
    assert obs_offline["start_status"] == "No data"
