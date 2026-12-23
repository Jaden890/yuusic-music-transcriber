"""Step 2: turn (vocal) audio into text with a Whisper model.

We use faster-whisper, a re-implementation of OpenAI's Whisper that runs several times
faster on a CPU. Models are downloaded from Hugging Face the first time they are used.
"""
import os
from dataclasses import dataclass, field
from pathlib import Path

# Windows can't use Hugging Face's symlink cache without admin rights; it still works, so
# hide the long warning about it.
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")

from .device import WHISPER_COMPUTE_TYPE, WHISPER_DEVICE  # noqa: E402  (first: sets up GPU libraries)
from faster_whisper import WhisperModel  # noqa: E402


@dataclass
class Word:
    start: float
    end: float
    text: str


@dataclass
class Segment:
    start: float
    end: float
    text: str
    words: list[Word] = field(default_factory=list)


_models: dict[str, WhisperModel] = {}


def load_model(name: str) -> WhisperModel:
    if name not in _models:
        # On a CPU, int8 = smaller, faster weights with almost no accuracy loss.
        threads = max(1, (os.cpu_count() or 2) // 2)
        _models[name] = WhisperModel(name, device=WHISPER_DEVICE, compute_type=WHISPER_COMPUTE_TYPE,
                                     cpu_threads=threads)
    return _models[name]


def transcribe(
    audio_path: Path,
    model_name: str,
    vad: bool = True,
    prompt: str | None = None,
    word_timestamps: bool = False,
    hotwords: str | None = None,
) -> tuple[list[Segment], float]:
    """Transcribe `audio_path`. Returns the segments and the audio length in seconds."""
    model = load_model(model_name)
    segments, info = model.transcribe(
        str(audio_path),
        language="en",
        beam_size=5,
        # VAD (voice activity detection) skips parts with no singing, which is where
        # Whisper tends to invent words.
        vad_filter=vad,
        vad_parameters={"min_silence_duration_ms": 1000} if vad else None,
        # Feeding previous text back in makes Whisper prone to repeating itself on music.
        condition_on_previous_text=False,
        initial_prompt=prompt,
        # Hotwords: words to listen out for (e.g. the artist and song title), passed to
        # Whisper the same way as the prompt but kept in front of every 30 s window.
        hotwords=hotwords,
        word_timestamps=word_timestamps,
    )
    result = [
        Segment(
            start=s.start,
            end=s.end,
            text=s.text.strip(),
            words=[Word(w.start, w.end, w.word) for w in (s.words or [])],
        )
        for s in segments  # segments is a generator: the transcription runs here
    ]
    return result, info.duration
