from sqlalchemy import text
from app.database.connection import SessionLocal
from app.knowledge.retriever import retrieve_relevant_chunks


def get_tenant_id(db, name: str) -> str:
    tid = db.execute(
        text("SELECT id FROM organizations WHERE organization_name = :name"),
        {"name": name},
    ).scalar()
    if not tid:
        raise RuntimeError(f"Organization not found: {name}. Run test_embeddings_store first.")
    return str(tid)


def print_results(title: str, results: list[dict]):
    print("=" * 60)
    print(title)
    if not results:
        print("  (no chunks returned)")
        return
    for r in results:
        preview = r["content"][:110].replace("\n", " ")
        print(f"  score={r['score']} | doc={r['document_name']} | text={preview}...")


def run():
    db = SessionLocal()
    try:
        abc_id = get_tenant_id(db, "ABC Technologies")
        xyz_id = get_tenant_id(db, "XYZ Academy")

        # 1. Normal English query for ABC
        r1 = retrieve_relevant_chunks(db, abc_id, "What services does ABC provide?", top_k=3)
        print_results("TEST 1 (ABC English):", r1)

        # 2. Tamil query for XYZ fees
        r2 = retrieve_relevant_chunks(db, xyz_id, "பைதான் கோர்ஸ் கட்டணம் எவ்வளவு?", top_k=3)
        print_results("TEST 2 (XYZ Tamil):", r2)

        # 3. Cross-tenant isolation check (ask XYZ fees using ABC's tenant_id)
        r3 = retrieve_relevant_chunks(db, abc_id, "What are XYZ Academy's Python course fees?", top_k=3)
        print_results("TEST 3 (Cross-tenant check — MUST NOT show xyz_academy.txt):", r3)

        leaked = any(r["document_name"] == "xyz_academy.txt" for r in r3)
        print("\nISOLATION CHECK:", "FAILED (LEAK!)" if leaked else "PASSED (ZERO XYZ LEAK)")
    finally:
        db.close()


if __name__ == "__main__":
    run()