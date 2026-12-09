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
    settings as settings_api,
    teachers,
    timetable,
    users,
)
from app.api.settings import seed_default_settings
from app.core.config import settings
from app.database.base import Base
from app.database.connection import SessionLocal, engine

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

origins = [o.strip() for o in settings.CORS_ORIGINS.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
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

@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "ClassPulse Backend"}


from app.api import routes_stream
app.include_router(routes_stream.router)


# Ensure database tables and default admin exist on startup
from app.database.connection import engine, SessionLocal
from app.models import entities
from app.core.security import get_password_hash

entities.Base.metadata.create_all(bind=engine)
_init_db = SessionLocal()
try:
    if not _init_db.query(entities.User).filter(entities.User.email == "admin@classpulse.edu").first():
        _init_db.add(entities.User(
            full_name="System Administrator",
            email="admin@classpulse.edu",
            password_hash=get_password_hash("Admin@123"),
            role="admin",
            is_active=True,
        ))
        _init_db.commit()
finally:
    _init_db.close()


