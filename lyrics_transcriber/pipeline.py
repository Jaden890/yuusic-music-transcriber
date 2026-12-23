"""The full pipeline: song file -> (vocal separation) -> Whisper -> (forced alignment) -> lyrics."""
import json
import time
from dataclasses import dataclass
from pathlib import Path

from .asr import Segment, Word, transcribe
from .separate import DEMUCS_MODEL, ROOT, get_vocals

# Defaults are the best settings found by the benchmarks (results/best_settings.json).
BEST_SETTINGS_FILE = ROOT / "results" / "best_settings.json"
_best = json.loads(BEST_SETTINGS_FILE.read_text(encoding="utf-8")) if BEST_SETTINGS_FILE.exists() else {}
DEFAULT_MODEL = _best.get("model", "large-v3-turbo")
DEFAULT_SEPARATE = _best.get("separate", True)
DEFAULT_VAD = _best.get("vad", False)
DEFAULT_SEPARATOR = _best.get("separator", DEMUCS_MODEL)
# Which audio the forced aligner listens to when re-timing words: "vocals", "mix" or None (off)
DEFAULT_ALIGN = _best.get("align", "vocals")
DEFAULT_FILTERS = _best.get("filters", [])


@dataclass
class SongResult:
    segments: list[Segment]
    audio_seconds: float
    separate_seconds: float
    asr_seconds: float
    align_seconds: float = 0.0

    @property
    def text(self) -> str:
        return "\n".join(s.text for s in self.segments)


def _aligner_audio(song_path: Path, align: str, separator: str) -> Path:
    return get_vocals(song_path, separator) if align == "vocals" else Path(song_path)


def transcribe_song(
    song_path: Path,
    model_name: str = DEFAULT_MODEL,
    separate: bool = DEFAULT_SEPARATE,
    vad: bool = DEFAULT_VAD,
    prompt: str | None = None,
    word_timestamps: bool = False,
    hotwords: str | None = None,
    separator: str = DEFAULT_SEPARATOR,
    align: str | None = None,
    filters: list[str] | None = None,
) -> SongResult:
    """Transcribe a song. With `align`, word times are refined by the forced aligner, and
    `filters` (see postprocess.py) remove words heard where nobody sings."""
    t0 = time.perf_counter()
    audio = get_vocals(song_path, separator) if separate else Path(song_path)
    t1 = time.perf_counter()
    segments, duration = transcribe(audio, model_name, vad=vad, prompt=prompt,
                                    word_timestamps=word_timestamps or bool(align), hotwords=hotwords)
    t2 = time.perf_counter()
    if align or filters:
        from . import align as aligner, postprocess

        cache = {}

        def emissions(src: str):
            if src not in cache:
                cache[src] = aligner.emissions(_aligner_audio(song_path, src, separator))
            return cache[src]

        if align:
            segments = aligner.refine(segments, emissions(align))
        for name in filters or []:
            segments = postprocess.FILTERS[name](segments, _SongRef(song_path), emissions)
    t3 = time.perf_counter()
    return SongResult(segments, duration, t1 - t0, t2 - t1, t3 - t2)


@dataclass
class _SongRef:
    """The bits of a test-set Song that the clean-up filters need."""
    audio: Path


def sync_lyrics(song_path: Path, lyrics: str, align: str = "vocals", separator: str = DEFAULT_SEPARATOR,
                anchored: bool = True, model_name: str = DEFAULT_MODEL) -> list[Segment]:
    """Known lyrics in, the same lyrics with times out: one segment per sung line.
    Section labels ("[Chorus]") are dropped and repeats ("(x2)") written out first.

    With `anchored` (the default), Whisper first transcribes the song and the words it
    hears correctly pin the lyrics in place, which stops the aligner from drifting off on
    hard songs. It takes as long as a transcription; without it, syncing takes ~1 minute."""
    from . import align as aligner
    from .text import expand_reference

    lines = [line.strip() for line in expand_reference(lyrics).splitlines()]
    lines = [line for line in lines if line and not (line.startswith("[") and line.endswith("]"))]
    words = [w for line in lines for w in line.split()]
    em = aligner.emissions(_aligner_audio(song_path, align, separator))
    if anchored:
        heard, _ = transcribe(get_vocals(song_path, separator), model_name, vad=False, word_timestamps=True)
        heard = [w for s in aligner.refine(heard, em) for w in s.words]
        timed = aligner.align_lyrics_anchored(words, em, heard)
    else:
        timed = aligner.align_lyrics(words, em)
    segments, i = [], 0
    for line in lines:
        n = len(line.split())
        ws = [Word(w.start, w.end, " " + w.text) for w in timed[i : i + n]]
        segments.append(Segment(ws[0].start, ws[-1].end, line, ws))
        i += n
    return segments
