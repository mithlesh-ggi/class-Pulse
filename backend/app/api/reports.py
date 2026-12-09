import csv
import io
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from sqlalchemy.orm import Session
from app.api.attendance import serialize_session
from app.core.permissions import get_current_user
from app.database.connection import get_db
from app.models.entities import AttendanceSession, User

router = APIRouter(prefix="/api/reports", tags=["Reports"])

@router.get("/class-start")
def get_class_start_reports(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    """Report 1: Generated immediately for every Late start or Not attended class."""
    rows = (
        db.query(AttendanceSession)
        .filter(AttendanceSession.start_status.in_(["Late start", "Not attended"]))
        .order_by(AttendanceSession.id.desc())
        .all()
    )
    return [serialize_session(r) for r in rows]

@router.get("/early-end")
def get_early_end_reports(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    """Report 2: Generated immediately for every class that Ended early."""
    rows = (
        db.query(AttendanceSession)
        .filter(AttendanceSession.end_status == "Ended early")
        .order_by(AttendanceSession.id.desc())
        .all()
    )
    return [serialize_session(r) for r in rows]

@router.get("/summary")
def get_class_summaries(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    rows = db.query(AttendanceSession).order_by(AttendanceSession.id.desc()).all()
    return [serialize_session(r) for r in rows]

@router.get("/export/csv")
def export_reports_csv(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    rows = [serialize_session(r) for r in db.query(AttendanceSession).all()]
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "Date", "Room", "Period", "Subject", "Teacher",
        "Scheduled Start", "Actual Start", "Start Status", "Minutes Late",
        "Scheduled End", "Actual End", "End Status", "Minutes Ended Early",
        "Return Time", "Detected Mins", "Presence %", "Meets 75%"
    ])
    for r in rows:
        writer.writerow([
            r["session_date"], r["classroom_name"], r["period_name"], r["subject"], r["teacher_name"],
            r["scheduled_start"], r["actual_start_time"] or "Not attended", r["start_status"], r["minutes_late"],
            r["scheduled_end"], r["actual_end_time"] or "-", r["end_status"], r["minutes_ended_early"],
            r["return_time"] or "-", r["detected_minutes"], r["presence_ratio"], r["meets_75_percent"],
        ])
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=classpulse_report.csv"},
    )

@router.get("/export/pdf")
def export_reports_pdf(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    rows = [serialize_session(r) for r in db.query(AttendanceSession).all()]
    buf = io.BytesIO()
    pdf = canvas.Canvas(buf, pagesize=letter)
    pdf.setFont("Helvetica-Bold", 14)
    pdf.drawString(40, 750, "ClassPulse - Teacher Presence & Punctuality Report")
    pdf.setFont("Helvetica", 9)
    y = 720
    for r in rows[:30]:
        line = (
            f"{r['session_date']} | {r['classroom_name']} | {r['teacher_name']} | "
            f"Start: {r['start_status']} | End: {r['end_status']} | "
            f"Presence: {r['presence_ratio']}% (75% Met: {r['meets_75_percent']})"
        )
        pdf.drawString(40, y, line)
        y -= 18
        if y < 60:
            pdf.showPage()
            y = 750
    pdf.save()
    buf.seek(0)
    return StreamingResponse(
        buf,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=classpulse_report.pdf"},
    )
