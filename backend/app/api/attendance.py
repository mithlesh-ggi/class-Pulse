from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.permissions import get_current_user, verify_service_or_user
from app.database.connection import get_db
from app.models.entities import AttendanceSession, Timetable, User
from app.schemas.dto import AIFrameEventIn
from app.services.punctuality_service import process_presence_observation

router = APIRouter(prefix="/api/attendance", tags=["Attendance & AI Ingestion"])

def get_confidence_color(conf: float | None) -> str:
    if conf is None:
        return "Gray"
    if conf >= 90.0:
        return "Green"
    if conf >= 70.0:
        return "Yellow"
    return "Red"

def serialize_session(s: AttendanceSession) -> dict:
    tt = s.timetable
    return {
        "id": s.id,
        "timetable_id": s.timetable_id,
        "session_date": s.session_date,
        "period_name": tt.period_name if tt else "",
        "subject": tt.subject if tt else "",
        "classroom_name": tt.classroom.name if (tt and tt.classroom) else "",
        "teacher_name": tt.teacher.full_name if (tt and tt.teacher) else "",
        "scheduled_start": tt.start_time if tt else "",
        "scheduled_end": tt.end_time if tt else "",
        "actual_start_time": s.actual_start_time,
        "actual_end_time": s.actual_end_time,
        "return_time": s.return_time,
        "minutes_late": s.minutes_late,
        "minutes_ended_early": s.minutes_ended_early,
        "start_status": s.start_status,
        "end_status": s.end_status,
        "teacher_present": "YES" if s.teacher_present_now else "NO",
        "confidence_score": f"{s.latest_confidence:.1f}%" if s.latest_confidence is not None else "N/A",
        "confidence_color": get_confidence_color(s.latest_confidence),
        "detected_minutes": round(s.detected_minutes, 1),
        "scheduled_minutes": round(s.scheduled_minutes, 1),
        "presence_ratio": s.presence_ratio,
        "meets_75_percent": "YES" if s.meets_75_percent else "NO",
    }

@router.get("")
def list_attendance_sessions(
    session_date: str | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    q = db.query(AttendanceSession)
    if session_date:
        q = q.filter(AttendanceSession.session_date == session_date)
    return [serialize_session(s) for s in q.order_by(AttendanceSession.id.desc()).all()]

@router.post("/observe")
def ingest_ai_observation(
    payload: AIFrameEventIn,
    db: Session = Depends(get_db),
    _=Depends(verify_service_or_user),
):
    tt = db.query(Timetable).filter(Timetable.id == payload.timetable_id).first()
    if not tt:
        raise HTTPException(status_code=404, detail="Timetable entry not found")
    session = process_presence_observation(
        db=db,
        timetable=tt,
        session_date=payload.session_date,
        current_time_hhmm=payload.current_time_hhmm,
        teacher_present=payload.teacher_present,
        confidence=payload.confidence,
        elapsed_minutes_step=payload.elapsed_minutes_step,
        camera_offline=payload.camera_offline,
        snapshot_base64=payload.snapshot_base64,
    )
    return serialize_session(session)
