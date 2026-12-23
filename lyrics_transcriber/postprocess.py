"""Clean-up after Whisper: remove words "heard" where nobody is singing.

Whisper was trained to always produce text, so during a long intro, a guitar solo or an
outro it sometimes invents words (or YouTube-style phrases like "Thanks for watching!").
Each filter below drops words that probably aren't sung:

  - phrase-filter: known Whisper inventions ("thanks for watching", "subtitles by ...")
  - quiet-filter:  words where the separated vocals are almost silent

(We also tried dropping words where the forced aligner hears no letters being sung. It
removed too many real words, because the aligner is often unsure on singing.)
"""
import re
from functools import lru_cache
from pathlib import Path

import numpy as np
from faster_whisper.audio import decode_audio

from .asr import Segment
from .separate import get_vocals
from .text import normalize

SAMPLE_RATE = 16000
QUIET_DB = -30.0  # word is "silent" if the vocals are this much quieter than the song's loud singing

_INVENTED = re.compile(
    r"thanks? (you )?for (watching|listening)|please subscribe|like and subscribe|subtitles? by|captions? by|"
    r"transcribed by|amara org|see you in the next video|www |\.com"
)


def _keep_words(segments: list[Segment], keep) -> list[Segment]:
    out = []
    for seg in segments:
        words = [w for w in seg.words if keep(w)]
        if words:
            out.append(Segment(words[0].start, words[-1].end, "".join(w.text for w in words).strip(), words))
    return out


def phrase_filter(segments: list[Segment], song=None, emissions=None) -> list[Segment]:
    return [s for s in segments if not _INVENTED.search(normalize(s.text) + " ")]


@lru_cache(maxsize=4)
def _vocal_loudness(vocals: Path) -> tuple[np.ndarray, float]:
    """Loudness (dB) of the vocals every 20 ms, and the level of the song's loud singing."""
    wave = decode_audio(str(vocals), sampling_rate=SAMPLE_RATE)
    hop = SAMPLE_RATE // 50
    frames = wave[: len(wave) // hop * hop].reshape(-1, hop)
    db = 20 * np.log10(np.sqrt((frames**2).mean(1)) + 1e-9)
    return db, float(np.percentile(db, 95))


def quiet_filter(segments: list[Segment], song, emissions=None) -> list[Segment]:
    db, loud = _vocal_loudness(get_vocals(song.audio))

    def keep(w):
        a, b = int(w.start * 50), max(int(w.start * 50) + 1, int(w.end * 50))
        span = db[a:b]
        return len(span) == 0 or span.max() >= loud + QUIET_DB

    return _keep_words(segments, keep)


FILTERS = {"phrase-filter": phrase_filter, "quiet-filter": quiet_filter}
