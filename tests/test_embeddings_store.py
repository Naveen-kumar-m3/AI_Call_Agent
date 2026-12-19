from sqlalchemy import text
from app.database.connection import SessionLocal
from app.knowledge.document_loader import load_document
from app.knowledge.text_cleaner import clean_blocks
from app.knowledge.chunker import chunk_blocks
from app.knowledge.embeddings import generate_embedding
from app.knowledge.vector_store import (
    create_document_record,
    get_or_create_organization,
    insert_chunk_with_embedding,
)


def ingest_sample_org(db, org_name: str, org_type: str, file_path: str, doc_name: str):
    tenant_id = get_or_create_organization(db, org_name, org_type)

    # Avoid duplicate rows if you re-run this script
    db.execute(
        text("DELETE FROM knowledge_documents WHERE tenant_id = :tid AND document_name = :name"),
        {"tid": tenant_id, "name": doc_name},
    )
    db.commit()

    doc_id = create_document_record(
        db=db,
        tenant_id=tenant_id,
        document_name=doc_name,
        file_type="txt",
        storage_path=file_path,
        status="published",
    )

    cleaned = clean_blocks(load_document(file_path))
    chunks = chunk_blocks(cleaned)

    for chunk in chunks:
        vector = generate_embedding(chunk["content"])
        insert_chunk_with_embedding(
            db=db,
            tenant_id=tenant_id,
            document_id=doc_id,
            content=chunk["content"],
            embedding=vector,
            language="en-ta",
            category="overview",
            metadata=chunk["metadata"],
        )
        print(f"[{org_name}] Stored chunk #{chunk['metadata']['chunk_index']} | vector dim = {len(vector)}")

    print(f"-> {org_name} tenant_id = {tenant_id} | total chunks = {len(chunks)}\n")


def run():
    db = SessionLocal()
    try:
        ingest_sample_org(
            db,
            org_name="ABC Technologies",
            org_type="IT Company",
            file_path="uploaded_documents/abc_technologies.txt",
            doc_name="abc_technologies.txt",
        )
        ingest_sample_org(
            db,
            org_name="XYZ Academy",
            org_type="Educational Institution",
            file_path="uploaded_documents/xyz_academy.txt",
            doc_name="xyz_academy.txt",
        )
    finally:
        db.close()


if __name__ == "__main__":
    run()