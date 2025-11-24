import os
from datetime import datetime, timezone as dt_timezone
from pymongo import MongoClient
from django.conf import settings

_client = None
_db = None

def _get_uri_db():
    # Prefer env vars; fall back to settings.py
    uri = os.getenv('MONGO_URI', getattr(settings, 'MONGO_URI', ''))
    db = os.getenv('MONGO_DB', getattr(settings, 'MONGO_DB', ''))
    return uri, db

def get_db():
    global _client, _db
    if _db is not None:
        return _db
    uri, dbname = _get_uri_db()
    if not uri or not dbname:
        return None
    _client = MongoClient(uri, serverSelectionTimeoutMS=2000)
    _db = _client[dbname]
    return _db

def log_event(event, user_id=None, note_id=None, payload=None):
    db = get_db()
    if not db:
        return
    try:
        db.events.insert_one({
            'event': event,
            'user_id': user_id,
            'note_id': note_id,
            'payload': payload or {},
            'ts': datetime.now(dt_timezone.utc)
        })
    except Exception:
        # Never break the app if Mongo is unavailable
        pass