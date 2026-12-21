from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.database.connection import get_db
from app.rag.response_generator import answer_enquiry

router = APIRouter(prefix="/telephony", tags=["Telephony Webhooks"])

HANDOVER_KEYWORDS = ("human", "agent", "manager", "complaint", "escalate", "மனிதர்", "புகார்")


class IncomingCallPayload(BaseModel):
    to_number: str
    from_number: str = ""
    language: str = "en"


class CallerSpeechPayload(BaseModel):
    to_number: str
    speech_text: str
    language: str = "en"
    consent_given: bool = True


def resolve_tenant_by_phone(db: Session, phone_number: str) -> dict:
    row = db.execute(
        text(
            """
            SELECT p.tenant_id, p.handover_number, p.recording_consent_required,
                   o.organization_name, o.default_language
            FROM phone_numbers p
            JOIN organizations o ON p.tenant_id = o.id
            WHERE p.phone_number = :num
            """
        ),
        {"num": phone_number.strip()},
    ).mappings().first()
    if not row:
        raise HTTPException(status_code=404, detail=f"No organization configured for number {phone_number}")
    return dict(row)


@router.post("/incoming")
def handle_incoming_call(payload: IncomingCallPayload, db: Session = Depends(get_db)) -> dict:
    """Resolve organization from dialed number and return greeting + consent prompt."""
    tenant = resolve_tenant_by_phone(db, payload.to_number)
    lang = "ta" if payload.language.lower().startswith("ta") else tenant["default_language"]

    greeting = (
        f"வணக்கம்! {tenant['organization_name']} அழைப்பிற்கு நன்றி. நான் உங்கள் AI உதவியாளர்."
        if lang == "ta"
        else f"Hello! Thank you for calling {tenant['organization_name']}. I am your AI assistant."
    )
    if tenant["recording_consent_required"]:
        consent_note = (
            " தரத்திற்காக இந்த அழைப்பு பதிவு செய்யப்படலாம்."
            if lang == "ta"
            else " Please note this call may be recorded for quality purposes."
        )
        greeting += consent_note

    return {
        "action": "speak",
        "organization": tenant["organization_name"],
        "language": lang,
        "text": greeting,
        "recording_consent_required": tenant["recording_consent_required"],
    }


@router.post("/respond")
def handle_caller_speech(payload: CallerSpeechPayload, db: Session = Depends(get_db)) -> dict:
    """Answer caller speech via tenant RAG or trigger human handover."""
    tenant = resolve_tenant_by_phone(db, payload.to_number)
    tenant_id = str(tenant["tenant_id"])

    result = answer_enquiry(
        db=db,
        tenant_id=tenant_id,
        question=payload.speech_text,
        language=payload.language,
    )

    q_lower = payload.speech_text.lower()
    needs_handover = result["used_fallback"] or any(k in q_lower for k in HANDOVER_KEYWORDS)

    if needs_handover and tenant["handover_number"]:
        return {
            "action": "transfer",
            "organization": tenant["organization_name"],
            "target_number": tenant["handover_number"],
            "text": result["answer"],
            "reason": "fallback" if result["used_fallback"] else "caller_request",
        }

    return {
        "action": "speak",
        "organization": tenant["organization_name"],
        "text": result["answer"],
        "used_fallback": result["used_fallback"],
        "sources": result["sources"],
    }