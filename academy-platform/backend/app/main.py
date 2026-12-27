from fastapi import FastAPI
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from . import models  # noqa: F401 - register ORM metadata
from .auth import router as auth_router
from .config import settings
from .curriculum import router as curriculum_router
from .db import engine
from .languages import router as languages_router

app = FastAPI(
    title="Lucky Languages Academy API",
    version="0.1.0",
    description="Production-oriented API foundation for language learning.",
)
app.include_router(auth_router)
app.include_router(languages_router)
app.include_router(curriculum_router)


@app.get("/health/live", tags=["operations"])
def liveness() -> dict[str, str]:
    return {"status": "alive"}


@app.get("/health/ready", tags=["operations"])
def readiness():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
            migration = connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one_or_none()
    except SQLAlchemyError:
        return JSONResponse(
            status_code=503,
            content={"status": "not_ready", "reason": "Database is unavailable or migrations have not been applied."},
        )

    if migration != "0003_curriculum":
        return JSONResponse(
            status_code=503,
            content={"status": "not_ready", "reason": "Database schema is not at the expected migration revision."},
        )

    mail_ready = all((settings.smtp_host, settings.smtp_username, settings.smtp_password, settings.mail_from))
    if not mail_ready:
        return JSONResponse(
            status_code=503,
            content={"status": "not_ready", "reason": "Transactional email is not configured."},
        )
    return {"status": "ready"}
