from fastapi import FastAPI
from fastapi.responses import JSONResponse

app = FastAPI(
    title="Lucky Languages Academy API",
    version="0.1.0",
    description="Production-oriented API foundation for language learning.",
)


@app.get("/health/live", tags=["operations"])
def liveness() -> dict[str, str]:
    return {"status": "alive"}


@app.get("/health/ready", tags=["operations"])
def readiness():
    # Readiness is intentionally not reported as healthy until infrastructure checks
    # (database, migrations, email and configured providers) are implemented.
    return JSONResponse(
        status_code=503,
        content={
            "status": "not_ready",
            "reason": "Database migration and external dependency checks are not configured yet.",
        },
    )
