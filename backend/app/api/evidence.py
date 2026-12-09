import os
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.permissions import get_current_user
from app.database.connection import get_db
from app.models.entities import Evidence, User

router = APIRouter(prefix="/api/evidence", tags=["Evidence"])

@router.get("")
def list_evidence(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    items = db.query(Evidence).order_by(Evidence.id.desc()).all()
    return [
        {
            "id": e.id,
            "session_id": e.session_id,
            "report_type": e.report_type,
            "caption": e.caption,
            "created_at": e.created_at,
        }
        for e in items
    ]

@router.get("/{evidence_id}/file")
def get_evidence_file(
    evidence_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    ev = db.query(Evidence).filter(Evidence.id == evidence_id).first()
    if not ev:
        raise HTTPException(status_code=404, detail="Evidence record not found")
    safe_name = os.path.basename(ev.file_path)
    full_path = os.path.join(settings.EVIDENCE_DIR, safe_name)
    if not os.path.exists(full_path):
        raise HTTPException(status_code=404, detail="Evidence file missing on disk")
    return FileResponse(full_path)
