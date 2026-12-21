import math
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.knowledge.embeddings import generate_embedding


def cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    """Compute cosine similarity between two equal-length vectors (range: -1 to 1)."""
    if not vec_a or not vec_b or len(vec_a) != len(vec_b):
        return 0.0
    dot = sum(a * b for a, b in zip(vec_a, vec_b))
    norm_a = math.sqrt(sum(a * a for a in vec_a))
    norm_b = math.sqrt(sum(b * b for b in vec_b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def retrieve_relevant_chunks(
    db: Session,
    tenant_id: str,
    query: str,
    top_k: int = 5,
    min_score: float = 0.0,
) -> list[dict]:
    """Fetch only published chunks for tenant_id and rank by cosine similarity."""
    query_vec = generate_embedding(query)

    # Strict tenant isolation + only published documents
    rows = db.execute(
        text(
            """
            SELECT kc.id, kc.content, kc.embedding, kc.language, kc.category, kc.metadata,
                   kd.document_name
            FROM knowledge_chunks kc
            JOIN knowledge_documents kd ON kc.document_id = kd.id
            WHERE kc.tenant_id = :tenant_id
              AND kd.status = 'published'
              AND kc.embedding IS NOT NULL
            """
        ),
        {"tenant_id": tenant_id},
    ).mappings().all()

    scored: list[dict] = []
    for row in rows:
        score = cosine_similarity(query_vec, list(row["embedding"]))
        if score >= min_score:
            scored.append({
                "chunk_id": str(row["id"]),
                "document_name": row["document_name"],
                "content": row["content"],
                "language": row["language"],
                "category": row["category"],
                "metadata": row["metadata"],
                "score": round(score, 4),
            })

    scored.sort(key=lambda item: item["score"], reverse=True)
    return scored[:top_k]