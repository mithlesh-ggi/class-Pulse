"""
Core Punctuality & Presence Rules Engine.
Implements:
- Started on time (<= 5 min late)
- Late start (> 5 and <= 15 min late) -> triggers Class Start Report
- Not attended (absent for entire first 15 min) -> triggers Class Start Report
- Ended on time (remains until at least 5 min before scheduled end)
- Ended early (leaves > 5 min before scheduled end) -> triggers Early End Report
- No data (camera offline) -> never marked Not attended
- 75% presence ratio calculation
"""
import base64
import os
import uuid
from datetime import datetime
from sqlalchemy.orm import Session
from app.core.config import settings
from app.models.entities import (
    AttendanceEvent,
    AttendanceSession,
    Evidence,
    SystemSetting,
    Timetable,
)

def parse_hhmm_to_minutes(hhmm: str) -> int:
    parts = hhmm.strip().split(":")
    return int(parts[0]) * 60 + int(parts[1])

def get_threshold(db: Session, key: str, default: float) -> float:
    row = db.query(SystemSetting).filter(SystemSetting.key == key).first()
    if row:
        try:
            return float(row.value)
        except ValueError:
            return default
    return default

def save_base64_evidence(
    db: Session,
    b64_data: str | None,
    session_id: int,
    report_type: str,
    caption: str,
):
    if not b64_data:
        return
    try:
        raw = base64.b64decode(b64_data.split(",")[-1])
        filename = f"{report_type}_{session_id}_{uuid.uuid4().hex[:8]}.jpg"
        filepath = os.path.join(settings.EVIDENCE_DIR, filename)
        with open(filepath, "wb") as f:
            f.write(raw)
        ev = Evidence(
            session_id=session_id,
            report_type=report_type,
            file_path=filename,
            caption=caption,
        )
        db.add(ev)
    except Exception:
        pass

def process_presence_observation(
    db: Session,
    timetable: Timetable,
    session_date: str,
    current_time_hhmm: str,
    teacher_present: bool,
    confidence: float | None,
    elapsed_minutes_step: float = 1.0,
    camera_offline: bool = False,
    snapshot_base64: str | None = None,
) -> AttendanceSession:
    on_time_grace = get_threshold(db, "on_time_grace_minutes", 5.0)
    late_max = get_threshold(db, "late_start_max_minutes", 15.0)
    early_end_margin = get_threshold(db, "early_end_threshold_minutes", 5.0)
    required_ratio = get_threshold(db, "required_presence_ratio", 0.75)

    sched_start = parse_hhmm_to_minutes(timetable.start_time)
    sched_end = parse_hhmm_to_minutes(timetable.end_time)
    scheduled_duration = max(1.0, float(sched_end - sched_start))
    now_mins = parse_hhmm_to_minutes(current_time_hhmm)
    mins_since_start = now_mins - sched_start
    mins_before_end = sched_end - now_mins

    session = (
        db.query(AttendanceSession)
        .filter(
            AttendanceSession.timetable_id == timetable.id,
            AttendanceSession.session_date == session_date,
        )
        .first()
    )
    if not session:
        session = AttendanceSession(
            timetable_id=timetable.id,
            session_date=session_date,
            scheduled_minutes=scheduled_duration,
        )
        db.add(session)
        db.flush()

    # Camera offline -> No data (never falsely mark Not attended)
    if camera_offline:
        if session.actual_start_time is None:
            session.start_status = "No data"
        session.end_status = "No data"
        session.teacher_present_now = False
        db.add(
            AttendanceEvent(
                session_id=session.id,
                event_type="no_data",
                teacher_present=False,
                confidence=None,
                notes="Camera offline or stream missing",
            )
        )
        db.commit()
        db.refresh(session)
        return session

    session.teacher_present_now = teacher_present
    session.latest_confidence = confidence if teacher_present else None

    if teacher_present:
        session.detected_minutes = min(
            scheduled_duration, session.detected_minutes + elapsed_minutes_step
        )

        # 1. First confirmed teacher arrival
        if session.actual_start_time is None:
            session.actual_start_time = current_time_hhmm
            delay = max(0.0, float(mins_since_start))
            session.minutes_late = delay

            if delay <= on_time_grace:
                session.start_status = "Started on time"
            elif delay <= late_max:
                session.start_status = "Late start"
                session.start_report_generated = True
                save_base64_evidence(
                    db,
                    snapshot_base64,
                    session.id,
                    "class_start",
                    f"Late start confirmed at {current_time_hhmm} ({delay:.0f} min late)",
                )
            else:
                # Arrived after 15 min window: already Not attended, record arrival note
                if session.start_status == "Awaiting teacher":
                    session.start_status = "Not attended"
                    session.start_report_generated = True

        # 2. If teacher had previously left early and now returned
        elif session.end_status == "Ended early" and session.return_time is None and mins_before_end > 0:
            session.return_time = current_time_hhmm

        # 3. Update end status if still present near end
        if mins_before_end <= early_end_margin:
            session.end_status = "Ended on time"
            session.actual_end_time = current_time_hhmm
        elif session.end_status == "Pending":
            session.end_status = "In progress"

    else:
        # Teacher NOT present in current frame
        if session.actual_start_time is None and mins_since_start > late_max:
            if session.start_status != "Not attended":
                session.start_status = "Not attended"
                session.start_report_generated = True
                save_base64_evidence(
                    db,
                    snapshot_base64,
                    session.id,
                    "class_start",
                    f"No teacher detected within {late_max:.0f} minutes of scheduled start",
                )

        # Confirmed departure after class had started, more than 5 mins before end
        elif session.actual_start_time is not None and mins_before_end > early_end_margin:
            if session.end_status != "Ended early":
                session.end_status = "Ended early"
                session.actual_end_time = current_time_hhmm
                session.minutes_ended_early = float(mins_before_end)
                session.early_end_report_generated = True
                save_base64_evidence(
                    db,
                    snapshot_base64,
                    session.id,
                    "early_end",
                    f"Teacher departed at {current_time_hhmm} ({mins_before_end:.0f} min early)",
                )

    session.presence_ratio = round((session.detected_minutes / scheduled_duration) * 100.0, 1)
    session.meets_75_percent = (session.detected_minutes / scheduled_duration) >= required_ratio

    db.add(
        AttendanceEvent(
            session_id=session.id,
            event_type="frame_check",
            teacher_present=teacher_present,
            confidence=confidence,
            notes=f"Start={session.start_status}, End={session.end_status}",
        )
    )
    db.commit()
    db.refresh(session)
    return session
