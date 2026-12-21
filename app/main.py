from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from app.api.document_api import router as document_router
from app.api.enquiry_api import router as enquiry_router
from app.database.connection import check_system_health, settings
import app.api.auth_api
app.include_router(app.api.auth_api.router)
from app.api.telephony_api import router as telephony_router
...
app.include_router(telephony_router)
from app.api.crm_api import router as crm_router
...
app.include_router(crm_router)

app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="Multi-tenant AI Call Agent Platform (Admin Dashboard + Grounded RAG)",
)

app.include_router(document_router)
app.include_router(enquiry_router)


@app.get("/", include_in_schema=False)
def serve_dashboard():
    return FileResponse("app/static/index.html")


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