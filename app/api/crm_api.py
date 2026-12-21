from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.database.connection import get_db

router = APIRouter(prefix="/crm", tags=["CRM & Compliance"])


class TicketCreate(BaseModel):
    tenant_id: str
    caller_phone: str = ""
    language: str = "en"
    summary: str
    priority: str = "normal"


class TicketStatusUpdate(BaseModel):
    status: str  # open, in_progress, resolved


class ConsentLog(BaseModel):
    tenant_id: str
    caller_phone: str = ""
    consent_type: str = "call_recording"
    consent_granted: bool


@router.post("/tickets")
def create_ticket(payload: TicketCreate, db: Session = Depends(get_db)) -> dict:
    tid = db.execute(
        text(
            """
            INSERT INTO enquiry_tickets (tenant_id, caller_phone, language, summary, priority)
            VALUES (:tenant_id, :phone, :lang, :summary, :priority)
            RETURNING id
            """
        ),
        {
            "tenant_id": payload.tenant_id,
            "phone": payload.caller_phone,
            "lang": payload.language,
            "summary": payload.summary,
            "priority": payload.priority,
        },
    ).scalar()
    db.commit()
    return {"ticket_id": str(tid), "status": "open"}


@router.get("/tickets/{tenant_id}")
def list_tickets(tenant_id: str, db: Session = Depends(get_db)) -> list[dict]:
    rows = db.execute(
        text(
            """
            SELECT id, caller_phone, language, summary, priority, status, created_at
            FROM enquiry_tickets
            WHERE tenant_id = :tid
            ORDER BY created_at DESC
            """
        ),
        {"tid": tenant_id},
    ).mappings().all()
    return [dict(r, id=str(r["id"]), created_at=str(r["created_at"])) for r in rows]


@router.patch("/tickets/{tenant_id}/{ticket_id}")
def update_ticket_status(
    tenant_id: str,
    ticket_id: str,
    payload: TicketStatusUpdate,
    db: Session = Depends(get_db),
) -> dict:
    res = db.execute(
        text("UPDATE enquiry_tickets SET status = :st WHERE id = :id AND tenant_id = :tid"),
        {"st": payload.status, "id": ticket_id, "tid": tenant_id},
    )
    db.commit()
    if res.rowcount == 0:
        raise HTTPException(status_code=404, detail="Ticket not found for this organization.")
    return {"ticket_id": ticket_id, "status": payload.status}


@router.post("/consent")
def log_consent(payload: ConsentLog, db: Session = Depends(get_db)) -> dict:
    cid = db.execute(
        text(
            """
            INSERT INTO consent_audit_logs (tenant_id, caller_phone, consent_type, consent_granted)
            VALUES (:tid, :phone, :ctype, :granted)
            RETURNING id
            """
        ),
        {
            "tid": payload.tenant_id,
            "phone": payload.caller_phone,
            "ctype": payload.consent_type,
            "granted": payload.consent_granted,
        },
    ).scalar()
    db.commit()
    return {"consent_id": str(cid), "consent_granted": payload.consent_granted}