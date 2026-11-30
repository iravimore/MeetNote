"""Speech-to-text using faster-whisper."""
import threading
from faster_whisper import WhisperModel
from app.config import WHISPER_MODEL

_model = None
_lock = threading.Lock()  # only one transcription at a time


def _get_model():
    global _model
    if _model is None:
        _model = WhisperModel(WHISPER_MODEL, device="cpu", compute_type="int8")
    return _model


def transcribe_file(path):
    """Return the text spoken in an audio file."""
    with _lock:
        model = _get_model()
        segments, _info = model.transcribe(path, beam_size=1, vad_filter=True)
        text = " ".join(seg.text.strip() for seg in segments)
    return text.strip()
