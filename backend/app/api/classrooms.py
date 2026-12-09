from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.permissions import get_current_user, require_roles
from app.database.connection import get_db
from app.models.entities import Classroom, User
from app.schemas.dto import ClassroomCreate, ClassroomResponse

router = APIRouter(prefix="/api/classrooms", tags=["Classrooms"])

@router.get("", response_model=list[ClassroomResponse])
def list_classrooms(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return db.query(Classroom).all()

@router.post("", response_model=ClassroomResponse)
def create_classroom(
    payload: ClassroomCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("admin", "management")),
):
    if db.query(Classroom).filter(Classroom.name == payload.name).first():
        raise HTTPException(status_code=400, detail="Classroom name already exists")
    room = Classroom(**payload.model_dump())
    db.add(room)
    db.commit()
    db.refresh(room)
    return room

@router.delete("/{classroom_id}")
def delete_classroom(
    classroom_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("admin")),
):
    room = db.query(Classroom).filter(Classroom.id == classroom_id).first()
    if not room:
        raise HTTPException(status_code=404, detail="Classroom not found")
    db.delete(room)
    db.commit()
    return {"deleted": True}
