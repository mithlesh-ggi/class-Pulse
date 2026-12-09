from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship
from app.database.base import Base

def utcnow():
    return datetime.now(timezone.utc)

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(120), nullable=False)
    email = Column(String(150), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(40), nullable=False, default="admin")  # admin, management, operator, teacher
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=utcnow)

class Classroom(Base):
    __tablename__ = "classrooms"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(80), unique=True, nullable=False)
    building = Column(String(100), nullable=False)
    floor = Column(String(40), nullable=False)
    capacity = Column(Integer, default=60)
    created_at = Column(DateTime, default=utcnow)

    cameras = relationship("Camera", back_populates="classroom")
    timetables = relationship("Timetable", back_populates="classroom")

class Teacher(Base):
    __tablename__ = "teachers"
    id = Column(Integer, primary_key=True, index=True)
    teacher_code = Column(String(50), unique=True, index=True, nullable=False)
    full_name = Column(String(120), nullable=False)
    department = Column(String(100), nullable=False)
    email = Column(String(150), unique=True, nullable=False)
    phone = Column(String(30), nullable=True)
    model_label = Column(String(100), nullable=True)  # Class label in trained YOLO dataset
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=utcnow)

    timetables = relationship("Timetable", back_populates="teacher")

class Camera(Base):
    __tablename__ = "cameras"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    rtsp_url = Column(String(500), nullable=False)  # Never returned raw with password
    classroom_id = Column(Integer, ForeignKey("classrooms.id"), nullable=True)
    is_enabled = Column(Boolean, default=True)
    status = Column(String(30), default="offline")  # online, offline
    resolution = Column(String(40), default="1280x720")
    fps = Column(Float, default=15.0)
    last_heartbeat = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=utcnow)

    classroom = relationship("Classroom", back_populates="cameras")

class Timetable(Base):
    __tablename__ = "timetables"
    id = Column(Integer, primary_key=True, index=True)
    day_of_week = Column(String(20), nullable=False)  # Monday..Saturday
    period_name = Column(String(50), nullable=False)
    subject = Column(String(120), nullable=False)
    start_time = Column(String(10), nullable=False)   # HH:MM (24-hour)
    end_time = Column(String(10), nullable=False)     # HH:MM (24-hour)
    classroom_id = Column(Integer, ForeignKey("classrooms.id"), nullable=False)
    teacher_id = Column(Integer, ForeignKey("teachers.id"), nullable=False)
    created_at = Column(DateTime, default=utcnow)

    classroom = relationship("Classroom", back_populates="timetables")
    teacher = relationship("Teacher", back_populates="timetables")

class AttendanceSession(Base):
    __tablename__ = "attendance_sessions"
    __table_args__ = (
        UniqueConstraint("timetable_id", "session_date", name="uq_timetable_date"),
    )
    id = Column(Integer, primary_key=True, index=True)
    timetable_id = Column(Integer, ForeignKey("timetables.id"), nullable=False)
    session_date = Column(String(20), nullable=False)  # YYYY-MM-DD
    start_status = Column(String(40), default="Awaiting teacher")
    end_status = Column(String(40), default="Pending")
    actual_start_time = Column(String(20), nullable=True)
    actual_end_time = Column(String(20), nullable=True)
    return_time = Column(String(20), nullable=True)
    minutes_late = Column(Float, default=0.0)
    minutes_ended_early = Column(Float, default=0.0)
    detected_minutes = Column(Float, default=0.0)
    scheduled_minutes = Column(Float, default=60.0)
    presence_ratio = Column(Float, default=0.0)
    meets_75_percent = Column(Boolean, default=False)
    latest_confidence = Column(Float, nullable=True)
    teacher_present_now = Column(Boolean, default=False)
    start_report_generated = Column(Boolean, default=False)
    early_end_report_generated = Column(Boolean, default=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    timetable = relationship("Timetable")

class AttendanceEvent(Base):
    __tablename__ = "attendance_events"
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("attendance_sessions.id"), nullable=False)
    event_type = Column(String(50), nullable=False)  # frame_check, arrived, departed, returned, no_data
    teacher_present = Column(Boolean, default=False)
    confidence = Column(Float, nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utcnow)

class CameraHeartbeat(Base):
    __tablename__ = "camera_heartbeats"
    id = Column(Integer, primary_key=True, index=True)
    camera_id = Column(Integer, ForeignKey("cameras.id"), nullable=False)
    status = Column(String(30), nullable=False)
    fps = Column(Float, default=0.0)
    message = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=utcnow)

class Evidence(Base):
    __tablename__ = "evidence"
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("attendance_sessions.id"), nullable=True)
    camera_id = Column(Integer, ForeignKey("cameras.id"), nullable=True)
    report_type = Column(String(50), nullable=False)  # class_start, early_end, snapshot
    file_path = Column(String(300), nullable=False)
    caption = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=utcnow)

class SystemSetting(Base):
    __tablename__ = "system_settings"
    id = Column(Integer, primary_key=True, index=True)
    key = Column(String(80), unique=True, nullable=False)
    value = Column(String(255), nullable=False)
    description = Column(String(255), nullable=True)

class AuditLog(Base):
    __tablename__ = "audit_logs"
    id = Column(Integer, primary_key=True, index=True)
    actor = Column(String(120), nullable=False)
    action = Column(String(120), nullable=False)
    details = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utcnow)
