import os
from pymongo import MongoClient
from sqlalchemy import event
from sqlalchemy.orm import Session

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
MONGO_DB_NAME = os.getenv("MONGO_DB_NAME", "classpulse")

_client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=2000)
mongo_db = _client[MONGO_DB_NAME]

def doc_from_instance(obj) -> dict:
    data = {}
    for col in obj.__table__.columns:
        val = getattr(obj, col.name)
        data[col.name] = val.isoformat() if hasattr(val, "isoformat") else val
    data["_id"] = data.get("id")
    return data

def sync_instance(obj):
    try:
        col_name = obj.__tablename__
        doc = doc_from_instance(obj)
        if doc.get("_id") is not None:
            mongo_db[col_name].replace_one({"_id": doc["_id"]}, doc, upsert=True)
    except Exception as exc:
        print(f"[MongoSync] Warning: {exc}")

@event.listens_for(Session, "after_commit")
def after_commit_sync(session):
    for obj in list(session.identity_map.values()):
        if hasattr(obj, "__tablename__"):
            sync_instance(obj)
