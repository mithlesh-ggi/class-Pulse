from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field

class LoginRequest(BaseModel):
    email: str
    password: str

class UserCreate(BaseModel):
    full_name: str
    email: str
    password: str = Field(min_length=6)
    role: str = "teacher"

class UserResponse(BaseModel):
    id: int
    full_name: str
    email: str
    role: str
    is_active: bool
    class Config:
        from_attributes = True

class ClassroomCreate(BaseModel):
    name: str
    building: str
    floor: str
    capacity: int = 60

class ClassroomResponse(ClassroomCreate):
    id: int
    class Config:
        from_attributes = True

class TeacherCreate(BaseModel):
    teacher_code: str
    full_name: str
    department: str
    email: str
    phone: Optional[str] = None
    model_label: Optional[str] = None

class TeacherResponse(TeacherCreate):
    id: int
    is_active: bool
    class Config:
        from_attributes = True

class CameraCreate(BaseModel):
    name: str
    rtsp_url: str
    classroom_id: Optional[int] = None
    is_enabled: bool = True
    resolution: str = "1280x720"
    fps: float = 15.0

class CameraResponse(BaseModel):
    id: int
    name: str
    masked_url: str
    classroom_id: Optional[int]
    is_enabled: bool
    status: str
    resolution: str
    fps: float
    last_heartbeat: Optional[datetime]

class TimetableCreate(BaseModel):
    day_of_week: str
    period_name: str
    subject: str
    start_time: str
    end_time: str
    classroom_id: int
    teacher_id: int

class AIFrameEventIn(BaseModel):
    timetable_id: int
    session_date: str
    current_time_hhmm: str
    teacher_present: bool
    confidence: Optional[float] = None
    elapsed_minutes_step: float = 1.0
    camera_offline: bool = False
    snapshot_base64: Optional[str] = None

class SettingUpdate(BaseModel):
    value: str
