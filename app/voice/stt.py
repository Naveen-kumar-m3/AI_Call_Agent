from pathlib import Path
import scipy.io.wavfile as wav
import sounddevice as sd
import speech_recognition as sr


def record_audio(
    output_file: str = "uploaded_documents/caller.wav",
    duration_sec: int = 5,
    sample_rate: int = 16000,
) -> str:
    """Record mono audio from the default microphone and save as a 16kHz WAV file."""
    print(f"Listening for {duration_sec} seconds... Speak now!")
    audio = sd.rec(
        int(duration_sec * sample_rate),
        samplerate=sample_rate,
        channels=1,
        dtype="int16",
    )
    sd.wait()
    out_path = Path(output_file)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    wav.write(str(out_path), sample_rate, audio)
    print("Recording finished. Transcribing...")
    return str(out_path)


def speech_to_text(wav_path: str, language: str = "en") -> str:
    """Transcribe a WAV file into text using free Google Web Speech recognition."""
    lang_code = "ta-IN" if language.lower().startswith("ta") else "en-IN"
    recognizer = sr.Recognizer()
    with sr.AudioFile(wav_path) as source:
        audio_data = recognizer.record(source)
    return recognizer.recognize_google(audio_data, language=lang_code)