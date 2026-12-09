"""Creates an initial Administrator user and optional demo classroom/teacher/timetable."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from app.core.security import get_password_hash
from app.database.base import Base
from app.database.connection import SessionLocal, engine
from app.models.entities import Camera, Classroom, Teacher, Timetable, User

def main():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        email = "admin@classpulse.edu"
        if not db.query(User).filter(User.email == email).first():
            db.add(
                User(
                    full_name="System Administrator",
                    email=email,
                    password_hash=get_password_hash("Admin@123"),
                    role="admin",
                )
            )
            print("[Setup] Created default Admin account: admin@classpulse.edu / Admin@123")

        # Seed 1 demo classroom, teacher, camera, and timetable so beginner can test immediately
        if db.query(Classroom).count() == 0:
            room = Classroom(name="CS-101", building="Academic Block A", floor="1st Floor")
            db.add(room)
            db.flush()

            teacher = Teacher(
                teacher_code="TCH-001",
                full_name="Dr. Rajiv",
                department="Computer Science",
                email="rajiv@classpulse.edu",
                model_label="teacher",
            )
            db.add(teacher)
            db.flush()

            db.add(
                Camera(
                    name="CAM-CS101-FRONT",
                    rtsp_url="rtsp://demo:demo@127.0.0.1:8554/cs101",
                    classroom_id=room.id,
                    status="offline",
                )
            )
            db.add(
                Timetable(
                    day_of_week="Tuesday",
                    period_name="Period 1",
                    subject="Machine Learning & Vision",
                    start_time="09:00",
                    end_time="10:00",
                    classroom_id=room.id,
                    teacher_id=teacher.id,
                )
            )
            print("[Setup] Seeded initial demo classroom (CS-101), teacher (Dr. Rajiv), and Period 1 timetable.")
        db.commit()
    finally:
        db.close()

if __name__ == "__main__":
    main()
