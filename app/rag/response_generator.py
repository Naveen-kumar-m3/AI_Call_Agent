import httpx
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.database.connection import settings
from app.knowledge.retriever import retrieve_relevant_chunks
from app.rag.prompt_builder import build_rag_messages


FALLBACK_MESSAGES = {
    "en": "I don't have that information in our records right now. Would you like me to connect you with a human team member?",
    "ta": "தற்போது எங்கள் தகவல்களில் இதற்கான பதில் இல்லை. எங்கள் குழு உறுப்பினர் ஒருவருடன் உங்களை இணைக்கவா?",
}


def get_organization_name(db: Session, tenant_id: str) -> str:
    name = db.execute(
        text("SELECT organization_name FROM organizations WHERE id = :tid"),
        {"tid": tenant_id},
    ).scalar()
    if not name:
        raise ValueError(f"Organization not found for tenant_id={tenant_id}")
    return str(name)


def answer_enquiry(
    db: Session,
    tenant_id: str,
    question: str,
    language: str = "en",
    top_k: int = 5,
    min_score: float = 0.42,
) -> dict:
    """Run full tenant-scoped RAG pipeline and return grounded answer + sources."""
    org_name = get_organization_name(db, tenant_id)
    lang = "ta" if language.lower().startswith("ta") else "en"

    chunks = retrieve_relevant_chunks(
        db=db,
        tenant_id=tenant_id,
        query=question,
        top_k=top_k,
        min_score=min_score,
    )

    # Gate: skip LLM call if no relevant chunks pass min_score
    if not chunks:
        return {
            "organization": org_name,
            "language": lang,
            "answer": FALLBACK_MESSAGES[lang],
            "used_fallback": True,
            "sources": [],
        }

    messages = build_rag_messages(org_name, question, chunks, language=lang)
    resp = httpx.post(
        f"{settings.ollama_base_url}/api/chat",
        json={
            "model": settings.llm_model,
            "messages": messages,
            "stream": False,
            "options": {"temperature": 0.1},  # low temp = factual, less hallucination
        },
        timeout=90.0,
    )
    resp.raise_for_status()
    answer_text = resp.json()["message"]["content"].strip()

    sources = [
        {
            "document_name": ch["document_name"],
            "page": (ch.get("metadata") or {}).get("page", 1),
            "score": ch["score"],
        }
        for ch in chunks
    ]

    return {
        "organization": org_name,
        "language": lang,
        "answer": answer_text,
        "used_fallback": False,
        "sources": sources,
    }