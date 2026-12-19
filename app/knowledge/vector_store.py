import json
from sqlalchemy import text
from sqlalchemy.orm import Session


def get_or_create_organization(
    db: Session,
    name: str,
    org_type: str,
    default_language: str = "en",
) -> str:
    """Return existing organization UUID by name, or create a new one."""
    existing = db.execute(
        text("SELECT id FROM organizations WHERE organization_name = :name"),
        {"name": name},
    ).scalar()
    if existing:
        return str(existing)

    new_id = db.execute(
        text(
            """
            INSERT INTO organizations (organization_name, organization_type, default_language)
            VALUES (:name, :org_type, :lang)
            RETURNING id
            """
        ),
        {"name": name, "org_type": org_type, "lang": default_language},
    ).scalar()
    db.commit()
    return str(new_id)


def create_document_record(
    db: Session,
    tenant_id: str,
    document_name: str,
    file_type: str,
    storage_path: str,
    status: str = "published",
) -> str:
    """Create a document row owned by tenant_id and return its UUID."""
    doc_id = db.execute(
        text(
            """
            INSERT INTO knowledge_documents (tenant_id, document_name, file_type, storage_path, status)
            VALUES (:tenant_id, :doc_name, :file_type, :storage_path, :status)
            RETURNING id
            """
        ),
        {
            "tenant_id": tenant_id,
            "doc_name": document_name,
            "file_type": file_type,
            "storage_path": storage_path,
            "status": status,
        },
    ).scalar()
    db.commit()
    return str(doc_id)


def insert_chunk_with_embedding(
    db: Session,
    tenant_id: str,
    document_id: str,
    content: str,
    embedding: list[float],
    language: str = "mixed",
    category: str = "general",
    metadata: dict | None = None,
) -> None:
    """Insert a single text chunk and its 1024-dim vector tied to tenant_id."""
    db.execute(
        text(
            """
            INSERT INTO knowledge_chunks
                (tenant_id, document_id, content, embedding, language, category, metadata)
            VALUES
                (:tenant_id, :document_id, :content, :embedding, :language, :category, CAST(:metadata AS jsonb))
            """
        ),
        {
            "tenant_id": tenant_id,
            "document_id": document_id,
            "content": content,
            "embedding": embedding,
            "language": language,
            "category": category,
            "metadata": json.dumps(metadata or {}),
        },
    )
    db.commit()