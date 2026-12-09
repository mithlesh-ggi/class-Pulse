from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.permissions import get_current_user, require_roles
from app.database.connection import get_db
from app.models.entities import Teacher, User
from app.schemas.dto import TeacherCreate, TeacherResponse

router = APIRouter(prefix="/api/teachers", tags=["Teachers"])

@router.get("", response_model=list[TeacherResponse])
def list_teachers(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return db.query(Teacher).all()

@router.post("", response_model=TeacherResponse)
def create_teacher(
    payload: TeacherCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("admin", "management")),
):
    if db.query(Teacher).filter(Teacher.teacher_code == payload.teacher_code).first():
        raise HTTPException(status_code=400, detail="Teacher code already exists")
    teacher = Teacher(**payload.model_dump())
    db.add(teacher)
    db.commit()
    db.refresh(teacher)
    return teacher

@router.delete("/{teacher_id}")
def delete_teacher(
    teacher_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("admin")),
):
    teacher = db.query(Teacher).filter(Teacher.id == teacher_id).first()
    if not teacher:
        raise HTTPException(status_code=404, detail="Teacher not found")
    db.delete(teacher)
    db.commit()
    return {"deleted": True}
