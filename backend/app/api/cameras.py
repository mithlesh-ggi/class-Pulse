import re
import cv2
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database.connection import get_db
from app.models.entities import Camera

router = APIRouter(prefix="/api/cameras", tags=["cameras"])

def mask_rtsp_url(url: str) -> str:
    if not url:
        return ""
    return re.sub(r"://([^:@]+):([^@]+)@", r"://***:***@", url)

def serialize_camera(cam: Camera) -> dict:
    return {
        "id": cam.id,
        "name": cam.name,
        "rtsp_url": cam.rtsp_url,
        "masked_url": mask_rtsp_url(cam.rtsp_url),
        "classroom_id": cam.classroom_id,
        "status": cam.status or "offline",
    }

@router.get("")
def list_cameras(db: Session = Depends(get_db)):
    return [serialize_camera(c) for c in db.query(Camera).all()]

@router.post("")
def create_camera(payload: dict, db: Session = Depends(get_db)):
    cam = Camera(
        name=payload.get("name", "Camera"),
        rtsp_url=payload.get("rtsp_url", ""),
        classroom_id=payload.get("classroom_id"),
        status="online",
    )
    db.add(cam)
    db.commit()
    db.refresh(cam)
    return serialize_camera(cam)

@router.put("/{camera_id}")
def update_camera(camera_id: int, payload: dict, db: Session = Depends(get_db)):
    cam = db.query(Camera).filter(Camera.id == camera_id).first()
    if not cam:
        raise HTTPException(status_code=404, detail="Camera not found")
    if payload.get("name"):
        cam.name = payload["name"]
    if payload.get("rtsp_url"):
        cam.rtsp_url = payload["rtsp_url"]
    if "classroom_id" in payload:
        cam.classroom_id = payload["classroom_id"]
    db.commit()
    db.refresh(cam)
    return serialize_camera(cam)

@router.post("/{camera_id}/test")
def test_camera_connection(camera_id: int, db: Session = Depends(get_db)):
    cam = db.query(Camera).filter(Camera.id == camera_id).first()
    if not cam:
        raise HTTPException(status_code=404, detail="Camera not found")
    src = int(cam.rtsp_url) if str(cam.rtsp_url).isdigit() else cam.rtsp_url
    cap = cv2.VideoCapture(src, cv2.CAP_DSHOW) if isinstance(src, int) else cv2.VideoCapture(src)
    ok = cap.isOpened()
    cap.release()
    cam.status = "online" if ok else "offline"
    db.commit()
    return {"id": cam.id, "status": cam.status}
