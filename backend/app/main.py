from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import (
    attendance,
    auth,
    cameras,
    classrooms,
    dashboard,
    evidence,
    reports,
    routes_stream,
    settings as settings_api,
    teachers,
    timetable,
    users,
)
from app.api.settings import seed_default_settings
from app.core.config import settings
from app.core.security import get_password_hash
from app.database.base import Base
from app.database.connection import SessionLocal, engine
from app.models import entities


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_default_settings(db)
    finally:
        db.close()
    yield


app = FastAPI(title=settings.APP_NAME, version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(classrooms.router)
app.include_router(teachers.router)
app.include_router(cameras.router)
app.include_router(timetable.router)
app.include_router(attendance.router)
app.include_router(reports.router)
app.include_router(evidence.router)
app.include_router(dashboard.router)
app.include_router(settings_api.router)
app.include_router(routes_stream.router)


@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "ClassPulse Backend"}


entities.Base.metadata.create_all(bind=engine)
_init_db = SessionLocal()
try:
    if not _init_db.query(entities.User).filter(entities.User.email == "admin@classpulse.edu").first():
        _init_db.add(
            entities.User(
                full_name="System Administrator",
                email="admin@classpulse.edu",
                password_hash=get_password_hash("Admin@123"),
                role="admin",
                is_active=True,
            )
        )
        _init_db.commit()
finally:
    _init_db.close()