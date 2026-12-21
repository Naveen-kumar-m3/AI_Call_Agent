from fastapi import FastAPI, HTTPException
from app.api.enquiry_api import router as enquiry_router
from app.database.connection import check_system_health, settings

app = FastAPI(
    title=settings.app_name,
    version="0.5.0",
    description="Multi-tenant AI Call Agent Platform (Phase 5 Grounded RAG)",
)

app.include_router(enquiry_router)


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