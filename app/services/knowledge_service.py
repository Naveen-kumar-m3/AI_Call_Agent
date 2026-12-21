from pathlib import Path
from sqlalchemy import text
from app.database.connection import SessionLocal
from app.knowledge.chunker import chunk_blocks
from app.knowledge.document_loader import load_document
from app.knowledge.embeddings import generate_embedding
from app.knowledge.text_cleaner import clean_blocks
from app.knowledge.vector_store import insert_chunk_with_embedding


def create_ingestion_job(db, tenant_id: str, document_id: str) -> str:
    job_id = db.execute(
        text(
            """
            INSERT INTO knowledge_ingestion_jobs (tenant_id, document_id, processing_status)
            VALUES (:tid, :did, 'pending')
            RETURNING id
            """
        ),
        {"tid": tenant_id, "did": document_id},
    ).scalar()
    db.commit()
    return str(job_id)


def run_ingestion_job(
    job_id: str,
    tenant_id: str,
    document_id: str,
    file_path: str,
    category: str = "general",
) -> None:
    """Background worker: extract, clean, chunk, embed, and publish a document."""
    db = SessionLocal()
    try:
        db.execute(
            text("UPDATE knowledge_ingestion_jobs SET processing_status = 'processing' WHERE id = :jid"),
            {"jid": job_id},
        )
        db.commit()

        cleaned = clean_blocks(load_document(Path(file_path)))
        chunks = chunk_blocks(cleaned)

        for chunk in chunks:
            vec = generate_embedding(chunk["content"])
            insert_chunk_with_embedding(
                db=db,
                tenant_id=tenant_id,
                document_id=document_id,
                content=chunk["content"],
                embedding=vec,
                language="en-ta",
                category=category,
                metadata=chunk["metadata"],
            )

        db.execute(
            text("UPDATE knowledge_documents SET status = 'published' WHERE id = :did AND tenant_id = :tid"),
            {"did": document_id, "tid": tenant_id},
        )
        db.execute(
            text("UPDATE knowledge_ingestion_jobs SET processing_status = 'completed' WHERE id = :jid"),
            {"jid": job_id},
        )
        db.commit()
    except Exception as exc:
        db.execute(
            text(
                """
                UPDATE knowledge_ingestion_jobs
                SET processing_status = 'failed', error_message = :err
                WHERE id = :jid
                """
            ),
            {"jid": job_id, "err": str(exc)},
        )
        db.commit()
    finally:
        db.close()