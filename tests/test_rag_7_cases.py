from sqlalchemy import text
from app.database.connection import SessionLocal
from app.rag.response_generator import answer_enquiry


def get_tenant_id(db, name: str) -> str:
    tid = db.execute(
        text("SELECT id FROM organizations WHERE organization_name = :name"),
        {"name": name},
    ).scalar()
    if not tid:
        raise RuntimeError(f"Organization not found: {name}")
    return str(tid)


def run():
    db = SessionLocal()
    try:
        abc_id = get_tenant_id(db, "ABC Technologies")
        xyz_id = get_tenant_id(db, "XYZ Academy")

        cases = [
            (1, abc_id, "What services does ABC provide?", "en"),
            (2, abc_id, "Does ABC offer Python training?", "en"),
            (3, xyz_id, "What courses does XYZ offer?", "en"),
            (4, xyz_id, "What are XYZ's fees?", "en"),
            (5, abc_id, "ABC என்ன சேவைகளை வழங்குகிறது?", "ta"),
            (6, xyz_id, "XYZ Academy என்ன கோர்ஸ்கள் வழங்குகிறது?", "ta"),
            (7, abc_id, "What are XYZ Academy's Python course fees?", "en"),
        ]

        for num, tid, question, lang in cases:
            result = answer_enquiry(db, tid, question, language=lang)
            print("=" * 65)
            print(f"CASE {num} | Org: {result['organization']} | Lang: {lang}")
            print(f"Q: {question}")
            print(f"A: {result['answer']}")
            print(f"Fallback: {result['used_fallback']} | Sources: {result['sources']}")
    finally:
        db.close()


if __name__ == "__main__":
    run()