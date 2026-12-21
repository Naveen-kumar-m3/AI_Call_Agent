import os
from sqlalchemy import text
from app.database.connection import SessionLocal
from app.rag.response_generator import answer_enquiry
from app.voice.stt import record_audio, speech_to_text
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
        org_name = "XYZ Academy"  # Try "ABC Technologies" too!
        tenant_id = get_tenant_id(db, org_name)
        lang = input("Language (en/ta) [en]: ").strip().lower() or "en"

        wav_path = record_audio(duration_sec=5)
        question = speech_to_text(wav_path, language=lang)
        print(f"\nCaller ({lang}) said: {question}")

        result = answer_enquiry(db, tenant_id, question, language=lang)
        print(f"Agent ({org_name}): {result['answer']}")
        print(f"Fallback: {result['used_fallback']} | Sources: {result['sources']}")

        mp3_path = text_to_speech(
            result["answer"],
            language=lang,
            output_file="uploaded_documents/live_reply.mp3",
        )
        os.startfile(mp3_path)  # Plays the spoken reply on Windows
    finally:
        db.close()


if __name__ == "__main__":
    run()