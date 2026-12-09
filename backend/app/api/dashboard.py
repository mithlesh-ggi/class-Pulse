from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.api.attendance import serialize_session
from app.core.permissions import get_current_user
from app.database.connection import get_db
from app.models.entities import AttendanceSession, Camera, Classroom, Teacher, Timetable, User

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])

@router.get("/overview")
def dashboard_overview(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    cameras = db.query(Camera).all()
    online_cameras = sum(1 for c in cameras if c.status == "online")
    sessions = db.query(AttendanceSession).order_by(AttendanceSession.id.desc()).all()
    teachers_present = sum(1 for s in sessions if s.teacher_present_now)
    late_starts = sum(1 for s in sessions if s.start_status == "Late start")
    not_attended = sum(1 for s in sessions if s.start_status == "Not attended")
    early_ends = sum(1 for s in sessions if s.end_status == "Ended early")

    return {
        "total_cameras": len(cameras),
        "online_cameras": online_cameras,
        "offline_cameras": len(cameras) - online_cameras,
        "total_classrooms": db.query(Classroom).count(),
        "total_teachers": db.query(Teacher).count(),
        "scheduled_classes": db.query(Timetable).count(),
        "teachers_currently_detected": teachers_present,
        "alerts_summary": {
            "late_starts": late_starts,
            "not_attended": not_attended,
            "early_ends": early_ends,
        },
        "live_sessions": [serialize_session(s) for s in sessions[:15]],
    }
