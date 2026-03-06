"""
Audio transcription using OpenAI Whisper (runs locally, free, no API key needed).
Supports: .mp3, .mp4, .wav, .m4a, .ogg, .flac
"""
import sys
from pathlib import Path


AUDIO_EXTENSIONS = {".mp3", ".mp4", ".wav", ".m4a", ".ogg", ".flac", ".webm"}


def is_audio_file(path: Path) -> bool:
    return path.suffix.lower() in AUDIO_EXTENSIONS


def transcribe(audio_path: Path) -> str:
    try:
        import whisper
    except ImportError:
        raise RuntimeError(
            "Whisper not installed. Run: pip install openai-whisper"
        )

    print(f"[transcribe] Loading Whisper model (base)...")
    model = whisper.load_model("base")

    print(f"[transcribe] Transcribing: {audio_path.name}")
    result = model.transcribe(str(audio_path))
    text = result["text"].strip()

    print(f"[transcribe] ✅ Transcribed {len(text)} characters")
    return text


def transcribe_and_save(audio_path: Path) -> Path:
    """Transcribe audio and save as .txt next to the audio file."""
    txt_path = audio_path.with_suffix(".txt")
    if txt_path.exists():
        print(f"[transcribe] Transcript already exists, skipping: {txt_path.name}")
        return txt_path

    text = transcribe(audio_path)
    txt_path.write_text(text, encoding="utf-8")
    print(f"[transcribe] ✅ Saved transcript to {txt_path}")
    return txt_path
