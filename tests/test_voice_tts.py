from sqlalchemy import text
from app.database.connection import SessionLocal
from app.rag.response_generator import answer_enquiry
from app.voice.tts import text_to_speech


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
        xyz_id = get_tenant_id(db, "XYZ Academy")

        # 1. English voice reply
        en_res = answer_enquiry(db, xyz_id, "What are XYZ's fees?", language="en")
        en_file = text_to_speech(en_res["answer"], language="en", output_file="uploaded_documents/reply_en.mp3")
        print(f"EN A: {en_res['answer']}\n   Saved -> {en_file}")

        # 2. Tamil voice reply
        ta_res = answer_enquiry(db, xyz_id, "XYZ Academy என்ன கோர்ஸ்கள் வழங்குகிறது?", language="ta")
        ta_file = text_to_speech(ta_res["answer"], language="ta", output_file="uploaded_documents/reply_ta.mp3")
        print(f"TA A: {ta_res['answer']}\n   Saved -> {ta_file}")
    finally:
        db.close()


if __name__ == "__main__":
    run()