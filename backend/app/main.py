"""Local API, account management, and database health."""

from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pymongo.errors import PyMongoError

from app.auth import router
from app.checklists import router as checklist_router
from app.config import Settings
from app.database import connect, ensure_indexes

logger = logging.getLogger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        client = connect(settings)
        app.state.database = client[settings.mongodb_database]
        app.state.settings = settings
        app.state.accounts_ready = False
        try:
            try:
                ensure_indexes(app.state.database)
                app.state.accounts_ready = True
            except PyMongoError:
                logger.warning("Account indexes unavailable; check MongoDB before using accounts")
            yield
        finally:
            client.close()

    app = FastAPI(title="BeforeSubmit API", version="0.1.0", lifespan=lifespan)
    app.include_router(router)
    app.include_router(checklist_router)

    @app.middleware("http")
    async def browser_request_guard(request: Request, call_next):
        if request.url.path.startswith(("/api/auth/", "/api/admin/", "/api/checklists")) and not request.app.state.accounts_ready:
            return JSONResponse(status_code=503, content={"detail": "Accounts are temporarily unavailable. Please try again later."})
        if request.url.path.startswith("/api/") and request.method not in {"GET", "HEAD", "OPTIONS"}:
            origin = request.headers.get("origin")
            if (origin and origin not in settings.allowed_origins) or request.headers.get("sec-fetch-site") == "cross-site":
                return JSONResponse(status_code=403, content={"detail": "Request origin not allowed."})
            # Cross-origin forms cannot set this header; cross-origin scripts
            # require a CORS preflight, which this application does not allow.
            if request.headers.get("x-requested-with") != "BeforeSubmit":
                return JSONResponse(status_code=403, content={"detail": "Request header required."})
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.exception_handler(PyMongoError)
    async def database_unavailable(request: Request, error: PyMongoError):
        logger.warning("Database operation failed")
        return JSONResponse(status_code=503, content={"detail": "Service unavailable. Please try again."})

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
