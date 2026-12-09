from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.permissions import get_current_user, require_roles
from app.database.connection import get_db
from app.models.entities import SystemSetting, User
from app.schemas.dto import SettingUpdate

router = APIRouter(prefix="/api/settings", tags=["Settings"])

DEFAULT_SETTINGS = [
    ("on_time_grace_minutes", "5", "Maximum minutes after scheduled start counted as Started on time"),
    ("late_start_max_minutes", "15", "Cutoff minutes for Late start before marking Not attended"),
    ("early_end_threshold_minutes", "5", "Minutes before scheduled end below which departure is Ended early"),
    ("required_presence_ratio", "0.75", "Minimum presence fraction required (0.75 = 75%)"),
    ("evidence_retention_days", "30", "Days to retain saved snapshot/video evidence"),
]

def seed_default_settings(db: Session):
    for key, val, desc in DEFAULT_SETTINGS:
        if not db.query(SystemSetting).filter(SystemSetting.key == key).first():
            db.add(SystemSetting(key=key, value=val, description=desc))
    db.commit()

@router.get("")
def list_settings(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    seed_default_settings(db)
    return db.query(SystemSetting).all()

@router.put("/{key}")
def update_setting(
    key: str,
    payload: SettingUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("admin")),
):
    row = db.query(SystemSetting).filter(SystemSetting.key == key).first()
    if not row:
        row = SystemSetting(key=key, value=payload.value)
        db.add(row)
    else:
        row.value = payload.value
    db.commit()
    return {"key": row.key, "value": row.value}
