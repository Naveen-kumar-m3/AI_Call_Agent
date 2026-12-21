from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.database.connection import get_db
from app.knowledge.retriever import retrieve_relevant_chunks
from app.rag.response_generator import answer_enquiry

router = APIRouter(tags=["RAG & Enquiries"])


class SearchRequest(BaseModel):
    tenant_id: str
    query: str
    top_k: int = Field(default=5, ge=1, le=20)
    min_score: float = Field(default=0.0, ge=0.0, le=1.0)


class AskRequest(BaseModel):
    tenant_id: str
    question: str
    language: str = Field(default="en", description="'en' or 'ta'")
    top_k: int = Field(default=5, ge=1, le=20)


@router.post("/knowledge/search")
def search_knowledge(payload: SearchRequest, db: Session = Depends(get_db)) -> dict:
    results = retrieve_relevant_chunks(
        db=db,
        tenant_id=payload.tenant_id,
        query=payload.query,
        top_k=payload.top_k,
        min_score=payload.min_score,
    )
    return {"tenant_id": payload.tenant_id, "count": len(results), "results": results}


@router.post("/enquiries/ask")
def ask_enquiry(payload: AskRequest, db: Session = Depends(get_db)) -> dict:
    try:
        return answer_enquiry(
            db=db,
            tenant_id=payload.tenant_id,
            question=payload.question,
            language=payload.language,
            top_k=payload.top_k,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"RAG pipeline error: {exc}")