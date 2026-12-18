from fastapi import FastAPI, HTTPException
from app.database.connection import check_system_health, settings

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="Multi-tenant AI Call Agent Platform (Phase 1 Foundation)",
)


@app.get("/health", tags=["System"])
def health_check() -> dict:
    try:
        services = check_system_health()
        return {
            "status": "ok",
            "environment": settings.environment,
            **services,
        }
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Health check failed: {exc}")