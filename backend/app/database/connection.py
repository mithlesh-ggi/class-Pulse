from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.core.config import settings

connect_args = {"check_same_thread": False} if settings.DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(settings.DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

from app.database import mongo  # noqa: F401
from app.models import entities  # noqa: E402
from app.core.security import get_password_hash  # noqa: E402

entities.Base.metadata.create_all(bind=engine)
_db = SessionLocal()
try:
    if not _db.query(entities.User).filter(entities.User.email == "admin@classpulse.edu").first():
        _db.add(entities.User(
            full_name="System Administrator",
            email="admin@classpulse.edu",
            password_hash=get_password_hash("Admin@123"),
            role="admin",
            is_active=True,
        ))
        _db.commit()
finally:
    _db.close()
