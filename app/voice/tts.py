import asyncio
from pathlib import Path
import edge_tts

# Natural free Microsoft neural voices for India
VOICES = {
    "en": "en-IN-NeerjaNeural",
    "ta": "ta-IN-PallaviNeural",
}


async def _synthesize_async(text: str, output_path: Path, voice: str) -> Path:
    communicate = edge_tts.Communicate(text=text, voice=voice)
    await communicate.save(str(output_path))
    return output_path


def text_to_speech(text: str, language: str = "en", output_file: str = "uploaded_documents/reply.mp3") -> str:
    """Convert text into an MP3 file in English (en-IN) or Tamil (ta-IN)."""
    lang = "ta" if language.lower().startswith("ta") else "en"
    voice = VOICES[lang]
    out_path = Path(output_file)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    asyncio.run(_synthesize_async(text, out_path, voice))
    return str(out_path)