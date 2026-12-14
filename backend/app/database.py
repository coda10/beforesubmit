"""Shared MongoDB connection and account indexes."""

from pymongo import ASCENDING, MongoClient

from app.config import Settings


def connect(settings: Settings) -> MongoClient:
    return MongoClient(
        settings.mongodb_uri.get_secret_value(),
        serverSelectionTimeoutMS=settings.mongodb_timeout_ms,
        connectTimeoutMS=settings.mongodb_timeout_ms,
        socketTimeoutMS=settings.mongodb_timeout_ms,
        tz_aware=True,
        appname="beforesubmit",
    )


def ensure_indexes(database):
    database.users.create_index("username", unique=True)
    # Concurrent setup commands cannot create a second administrator.
    database.users.create_index("role", unique=True, partialFilterExpression={"role": "admin"})
    database.sessions.create_index("expires_at", expireAfterSeconds=0)
    database.sessions.create_index([("user_id", ASCENDING)])
    database.login_attempts.create_index("expires_at", expireAfterSeconds=0)
    database.checklists.create_index([("owner_id", ASCENDING), ("updated_at", -1), ("_id", -1)])
