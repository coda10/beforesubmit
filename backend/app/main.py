"""API foundation. User accounts and checklist routes arrive in later phases."""

from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pymongo import MongoClient
from pymongo.errors import PyMongoError

from app.config import Settings

logger = logging.getLogger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        client = MongoClient(
            settings.mongodb_uri.get_secret_value(),
            serverSelectionTimeoutMS=settings.mongodb_timeout_ms,
            connectTimeoutMS=settings.mongodb_timeout_ms,
            socketTimeoutMS=settings.mongodb_timeout_ms,
            appname="beforesubmit",
        )
        app.state.database = client[settings.mongodb_database]
        try:
            yield
        finally:
            client.close()

    app = FastAPI(title="BeforeSubmit API", version="0.1.0", lifespan=lifespan)

    @app.get("/api/health")
    def health(request: Request):
        # A synchronous route lets FastAPI run blocking PyMongo calls in its
        # thread pool rather than blocking the event loop.
        try:
            request.app.state.database.command("ping")
        except PyMongoError:
            # Do not return connection strings or database exception details.
            logger.warning("MongoDB health check failed")
            return JSONResponse(
                status_code=503,
                content={"status": "degraded", "database": "disconnected"},
            )
        return {"status": "healthy", "database": "connected"}

    return app


app = create_app()
