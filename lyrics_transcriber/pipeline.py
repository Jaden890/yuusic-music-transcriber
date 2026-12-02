"""The full pipeline: song file -> (vocal separation) -> Whisper -> lyrics."""
import json
import time
from dataclasses import dataclass
from pathlib import Path

from .asr import Segment, transcribe
from .separate import ROOT, get_vocals

# Defaults are the best settings found by find_best_model.py, if it has been run.
BEST_SETTINGS_FILE = ROOT / "results" / "best_settings.json"
_best = json.loads(BEST_SETTINGS_FILE.read_text(encoding="utf-8")) if BEST_SETTINGS_FILE.exists() else {}
DEFAULT_MODEL = _best.get("model", "large-v3-turbo")
DEFAULT_SEPARATE = _best.get("separate", True)
DEFAULT_VAD = _best.get("vad", True)


@dataclass
class SongResult:
    segments: list[Segment]
    audio_seconds: float
    separate_seconds: float
    asr_seconds: float

    @property
    def text(self) -> str:
        return "\n".join(s.text for s in self.segments)


def transcribe_song(
    song_path: Path,
    model_name: str = DEFAULT_MODEL,
    separate: bool = DEFAULT_SEPARATE,
    vad: bool = DEFAULT_VAD,
    prompt: str | None = None,
    word_timestamps: bool = False,
) -> SongResult:
    t0 = time.perf_counter()
    audio = get_vocals(song_path) if separate else Path(song_path)
    t1 = time.perf_counter()
    segments, duration = transcribe(audio, model_name, vad=vad, prompt=prompt, word_timestamps=word_timestamps)
    t2 = time.perf_counter()
    return SongResult(segments, duration, separate_seconds=t1 - t0, asr_seconds=t2 - t1)
