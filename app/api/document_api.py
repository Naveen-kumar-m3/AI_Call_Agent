import shutil
from pathlib import Path
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.database.connection import get_db
from app.knowledge.chunker import chunk_blocks
from app.knowledge.document_loader import SUPPORTED_EXTENSIONS, load_document
from app.knowledge.embeddings import generate_embedding
from app.knowledge.text_cleaner import clean_blocks
from app.knowledge.vector_store import (
    create_document_record,
    get_or_create_organization,
    insert_chunk_with_embedding,
)

router = APIRouter(tags=["Admin & Knowledge"])
UPLOAD_DIR = Path("uploaded_documents")
UPLOAD_DIR.mkdir(exist_ok=True)


class OrgCreate(BaseModel):
    organization_name: str
    organization_type: str = "General"
    default_language: str = "en"


@router.get("/organizations")
def list_organizations(db: Session = Depends(get_db)) -> list[dict]:
    rows = db.execute(
        text(
            "SELECT id, organization_name, organization_type, default_language, status "
            "FROM organizations ORDER BY created_at ASC"
        )
    ).mappings().all()
    return [dict(r, id=str(r["id"])) for r in rows]


@router.post("/organizations")
def create_organization(payload: OrgCreate, db: Session = Depends(get_db)) -> dict:
    tid = get_or_create_organization(
        db,
        name=payload.organization_name.strip(),
        org_type=payload.organization_type.strip(),
        default_language=payload.default_language,
    )
    return {"id": tid, "organization_name": payload.organization_name.strip()}


@router.get("/organizations/{tenant_id}/documents")
def list_documents(tenant_id: str, db: Session = Depends(get_db)) -> list[dict]:
    rows = db.execute(
        text(
            """
            SELECT id, document_name, file_type, status, version, uploaded_at
            FROM knowledge_documents
            WHERE tenant_id = :tid
            ORDER BY uploaded_at DESC
            """
        ),
        {"tid": tenant_id},
    ).mappings().all()
    return [dict(r, id=str(r["id"]), uploaded_at=str(r["uploaded_at"])) for r in rows]


@router.post("/organizations/{tenant_id}/documents")
def upload_document(
    tenant_id: str,
    file: UploadFile = File(...),
    category: str = Form(default="general"),
    db: Session = Depends(get_db),
) -> dict:
    ext = Path(file.filename or "").suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext}'. Allowed: {sorted(SUPPORTED_EXTENSIONS)}",
        )

    tenant_dir = UPLOAD_DIR / tenant_id
    tenant_dir.mkdir(parents=True, exist_ok=True)
    save_path = tenant_dir / Path(file.filename).name
    with save_path.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    doc_id = create_document_record(
        db=db,
        tenant_id=tenant_id,
        document_name=save_path.name,
        file_type=ext.lstrip("."),
        storage_path=str(save_path),
        status="published",
    )

    cleaned = clean_blocks(load_document(save_path))
    chunks = chunk_blocks(cleaned)
    for chunk in chunks:
        vec = generate_embedding(chunk["content"])
        insert_chunk_with_embedding(
            db=db,
            tenant_id=tenant_id,
            document_id=doc_id,
            content=chunk["content"],
            embedding=vec,
            language="en-ta",
            category=category,
            metadata=chunk["metadata"],
        )

    return {
        "document_id": doc_id,
        "document_name": save_path.name,
        "chunks_stored": len(chunks),
        "status": "published",
    }


@router.delete("/organizations/{tenant_id}/documents/{doc_id}")
def delete_document(tenant_id: str, doc_id: str, db: Session = Depends(get_db)) -> dict:
    result = db.execute(
        text("DELETE FROM knowledge_documents WHERE id = :doc_id AND tenant_id = :tid"),
        {"doc_id": doc_id, "tid": tenant_id},
    )
    db.commit()
    if result.rowcount == 0:
        raise HTTPException(status_code=404, detail="Document not found for this organization.")
    return {"deleted": True, "document_id": doc_id}


@router.get("/organizations/{tenant_id}/analytics")
def get_analytics(tenant_id: str, db: Session = Depends(get_db)) -> dict:
    row = db.execute(
        text(
            """
            SELECT
                COUNT(*) AS total_calls,
                COUNT(*) FILTER (WHERE NOT used_fallback) AS ai_resolved,
                COUNT(*) FILTER (WHERE handover_needed) AS handovers,
                COALESCE(ROUND(AVG(latency_ms)), 0) AS avg_latency_ms
            FROM call_logs
            WHERE tenant_id = :tid
            """
        ),
        {"tid": tenant_id},
    ).mappings().one()

    recent = db.execute(
        text(
            """
            SELECT language, question, answer, used_fallback, handover_needed, latency_ms, created_at
            FROM call_logs
            WHERE tenant_id = :tid
            ORDER BY created_at DESC
            LIMIT 10
            """
        ),
        {"tid": tenant_id},
    ).mappings().all()

    return {
        "summary": {
            "total_calls": int(row["total_calls"]),
            "ai_resolved": int(row["ai_resolved"]),
            "handovers": int(row["handovers"]),
            "avg_latency_ms": int(row["avg_latency_ms"]),
        },
        "recent_calls": [dict(r, created_at=str(r["created_at"])) for r in recent],
    }