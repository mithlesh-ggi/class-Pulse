import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    APP_NAME: str = "ClassPulse API"
    DATABASE_URL: str = "sqlite:///../storage/classpulse.db"
    SECRET_KEY: str = "dev-secret-key-change-in-production-987654321"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 720
    SERVICE_API_KEY: str = "classpulse-internal-service-key-2026"
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"
    EVIDENCE_DIR: str = "../storage/evidence"

    class Config:
        env_file = ".env"
        extra = "ignore"

settings = Settings()
os.makedirs("../storage/evidence", exist_ok=True)
os.makedirs("../storage/recordings", exist_ok=True)
os.makedirs("../storage/logs", exist_ok=True)
