import csv
import io
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session
from app.core.permissions import get_current_user, require_roles
from app.database.connection import get_db
from app.models.entities import Classroom, Teacher, Timetable, User
from app.schemas.dto import TimetableCreate

router = APIRouter(prefix="/api/timetable", tags=["Timetable"])

def _has_overlap(db: Session, day: str, room_id: int, start_t: str, end_t: str) -> bool:
    existing = (
        db.query(Timetable)
        .filter(Timetable.day_of_week == day, Timetable.classroom_id == room_id)
        .all()
    )
    for item in existing:
        if not (end_t <= item.start_time or start_t >= item.end_time):
            return True
    return False

@router.get("")
def list_timetable(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    rows = db.query(Timetable).all()
    result = []
    for r in rows:
        result.append({
            "id": r.id,
            "day_of_week": r.day_of_week,
            "period_name": r.period_name,
            "subject": r.subject,
            "start_time": r.start_time,
            "end_time": r.end_time,
            "classroom_id": r.classroom_id,
            "classroom_name": r.classroom.name if r.classroom else "N/A",
            "teacher_id": r.teacher_id,
            "teacher_name": r.teacher.full_name if r.teacher else "N/A",
        })
    return result

@router.post("")
def create_timetable_entry(
    payload: TimetableCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("admin", "management")),
):
    if payload.end_time <= payload.start_time:
        raise HTTPException(status_code=400, detail="End time must be after start time")
    if _has_overlap(db, payload.day_of_week, payload.classroom_id, payload.start_time, payload.end_time):
        raise HTTPException(status_code=400, detail="Overlapping schedule in this classroom")
    entry = Timetable(**payload.model_dump())
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return {"id": entry.id, "created": True}

@router.post("/import-csv")
async def import_timetable_csv(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("admin", "management")),
):
    content = (await file.read()).decode("utf-8")
    reader = csv.DictReader(io.StringIO(content))
    created = 0
    for row in reader:
        room = db.query(Classroom).filter(Classroom.name == row["classroom"].strip()).first()
        teacher = db.query(Teacher).filter(Teacher.teacher_code == row["teacher_code"].strip()).first()
        if not room or not teacher:
            continue
        if _has_overlap(db, row["day_of_week"].strip(), room.id, row["start_time"].strip(), row["end_time"].strip()):
            continue
        db.add(
            Timetable(
                day_of_week=row["day_of_week"].strip(),
                period_name=row["period_name"].strip(),
                subject=row["subject"].strip(),
                start_time=row["start_time"].strip(),
                end_time=row["end_time"].strip(),
                classroom_id=room.id,
                teacher_id=teacher.id,
            )
        )
        created += 1
    db.commit()
    return {"imported": created}
