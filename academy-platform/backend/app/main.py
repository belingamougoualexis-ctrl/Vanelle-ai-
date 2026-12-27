from fastapi import FastAPI
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from . import models  # noqa: F401 - register ORM metadata
from .auth import router as auth_router
from .config import settings
from .db import engine

app = FastAPI(
    title="Lucky Languages Academy API",
    version="0.1.0",
    description="Production-oriented API foundation for language learning.",
)
app.include_router(auth_router)


@app.get("/health/live", tags=["operations"])
def liveness() -> dict[str, str]:
    return {"status": "alive"}


@app.get("/health/ready", tags=["operations"])
def readiness():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError:
        return JSONResponse(
            status_code=503,
            content={"status": "not_ready", "reason": "Database connection failed."},
        )

    mail_ready = all((settings.smtp_host, settings.smtp_username, settings.smtp_password, settings.mail_from))
    if not mail_ready:
        return JSONResponse(
            status_code=503,
            content={"status": "not_ready", "reason": "Transactional email is not configured."},
        )
    return {"status": "ready"}
