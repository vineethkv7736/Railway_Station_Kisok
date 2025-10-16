# modules/speech_module.py
import os
import numpy as np
import pyaudio
from gtts import gTTS
from faster_whisper import WhisperModel
import re
from googletrans import Translator

translator = Translator()

# Whisper model
_WHISPER_MODEL_SIZE = os.getenv("WHISPER_MODEL_SIZE", "small")
_model = WhisperModel(_WHISPER_MODEL_SIZE, compute_type="int8")

# Audio config
RATE = 16000
CHUNK = 1024
CHANNELS = 1
FORMAT = pyaudio.paInt16

def _record(seconds=6):
    """Record audio and return NumPy array (float32 PCM)."""
    pa = pyaudio.PyAudio()
    stream = pa.open(format=FORMAT, channels=CHANNELS, rate=RATE,
                     input=True, frames_per_buffer=CHUNK)
    frames = []
    for _ in range(0, int(RATE / CHUNK * seconds)):
        frames.append(stream.read(CHUNK, exception_on_overflow=False))
    stream.stop_stream()
    stream.close()
    pa.terminate()

    # Convert bytes → int16 numpy → float32 PCM normalized
    audio_bytes = b"".join(frames)
    audio_np = np.frombuffer(audio_bytes, np.int16).astype(np.float32) / 32768.0
    return audio_np

def listen_and_detect_lang(max_seconds=6):
    """Record speech, detect language, and return (text, lang_code)."""
    audio_np = _record(max_seconds)
    segments, info = _model.transcribe(audio_np, language=None, task="transcribe")

    # Whisper guess
    whisper_lang = info.language or "en"
    raw_text = "".join([seg.text for seg in segments]).strip()

    # Double-check with Google
    detected = translator.detect(raw_text)
    final_lang = detected.lang if detected and detected.lang else whisper_lang

    print(f"DEBUG: Whisper={whisper_lang}, Google={final_lang}, raw='{raw_text}'")
    return raw_text, final_lang

def speak(text, lang="en"):
    """Speak text in the target language via gTTS."""
    clean_text = re.sub(r"[*_#>-]", "", text)  # remove bullets/markdown
    try:
        tts = gTTS(text=clean_text, lang=lang if lang else "en")
    except Exception:
        tts = gTTS(text=clean_text, lang="en")  # fallback
    out = "response.mp3"
    tts.save(out)
    os.system(f"afplay {out}")