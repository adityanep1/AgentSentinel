from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from backend.app.api.routes import router
from backend.app.api.stream import router as streams
from backend.workers.celery_app import app as queue
from backend.app.auth import router as auth
from backend.app.database.session import engine
from backend.app.limits import BodyLimit
from backend.app.telemetry import Observe, metrics


def create_app() -> FastAPI:
    app = FastAPI(title="AgentSentinel", version="1.0")
    app.add_middleware(BodyLimit)
    app.add_middleware(Observe)
    app.get("/metrics", include_in_schema=False)(metrics)
    app.include_router(auth, prefix="/api/v1")
    app.include_router(router, prefix="/api/v1")
    app.include_router(streams, prefix="/api/v1")

    @app.exception_handler(SQLAlchemyError)
    async def unavailable(request, exc):
        return JSONResponse({"detail": "Storage unavailable"}, status_code=503)

    @app.exception_handler(RequestValidationError)
    async def invalid(request, exc):
        return JSONResponse({"detail": "Invalid request"}, status_code=422)

    @app.get("/api/v1/health")
    def health() -> dict[str, bool]:
        return {"healthy": True}

    @app.get("/api/v1/ready")
    def ready() -> dict[str, bool]:
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT id FROM experiments LIMIT 0"))
        except Exception:
            raise HTTPException(503, "Database unavailable") from None
        try:
            with queue.connection_for_write() as broker:
                broker.ensure_connection(max_retries=0)
        except Exception:
            raise HTTPException(503, "Broker unavailable") from None
        return {"ready": True}

    return app


app = create_app()
