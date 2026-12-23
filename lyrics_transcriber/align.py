"""Forced alignment: find exactly when each word is sung, given the words.

Whisper is good at *what* is sung but only roughly knows *when*: its word times come from
where its attention happens to look, and can be off by a second or more. A forced aligner
answers a narrower question: "these are the words, where in the audio are they?"

We use MMS_FA (Meta's Massively Multilingual Speech forced-alignment model, via torchaudio).
It's a wav2vec2 model that, every 20 ms, outputs how likely each letter (a sound unit, a
close cousin of a phoneme) is being pronounced. Forced alignment then finds the most likely
path through the letters of the known words, which gives each word a start and end time.

Two uses:
  - refine(): keep Whisper's words, fix their timing (like WhisperX does)
  - align_lyrics(): the lyrics are already known (e.g. from the label); just sync them
"""
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

import torch
import torchaudio.functional as F
from faster_whisper.audio import decode_audio

from .asr import Segment, Word
from .device import TORCH_DEVICE

SAMPLE_RATE = 16000
FRAME = 320 / SAMPLE_RATE  # seconds per output frame (20 ms)
CHUNK_S, CONTEXT_S = 20, 2  # the model runs on 20 s pieces with 2 s of context each side

_ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen " \
        "sixteen seventeen eighteen nineteen".split()
_TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()


def _number_words(n: int) -> str:
    if n < 20:
        return _ONES[n]
    if n < 100:
        return _TENS[n // 10] + ("" if n % 10 == 0 else " " + _ONES[n % 10])
    if n < 1000:
        return _ONES[n // 100] + " hundred" + ("" if n % 100 == 0 else " " + _number_words(n % 100))
    return " ".join(_ONES[int(d)] for d in str(n))


@lru_cache(maxsize=1)
def _model():
    from torchaudio.pipelines import MMS_FA

    model = MMS_FA.get_model(with_star=False).to(TORCH_DEVICE)
    model.eval()
    return model, MMS_FA.get_dict(star=None)


def _spell(word: str, vocab: dict[str, int]) -> list[int]:
    """Letters of a word as model tokens: lowercase, no accents, numbers spelled out."""
    text = unicodedata.normalize("NFKD", word.lower())
    text = text.replace("’", "'").replace("‘", "'")
    text = re.sub(r"\d+", lambda m: " " + _number_words(int(m.group())) + " ", text)
    return [vocab[c] for c in text if c in vocab and c not in ("-", "*")]


def emissions(audio: Path) -> torch.Tensor:
    """Letter log-probabilities for every 20 ms frame of the song: (frames, letters)."""
    model, _ = _model()
    wave = torch.from_numpy(decode_audio(str(audio), sampling_rate=SAMPLE_RATE))
    n, chunk, ctx = len(wave), CHUNK_S * SAMPLE_RATE, CONTEXT_S * SAMPLE_RATE
    hop = round(FRAME * SAMPLE_RATE)
    out = []
    with torch.inference_mode():
        for start in range(0, n, chunk):
            a, b = max(0, start - ctx), min(n, start + chunk + ctx)
            em = model(wave[a:b][None].to(TORCH_DEVICE))[0][0].log_softmax(-1).cpu()
            k0 = (start - a) // hop
            k1 = k0 + (min(start + chunk, n) - start) // hop
            out.append(em[k0:k1])
    return torch.cat(out)


def _align(em: torch.Tensor, words: list[str], offset: float) -> list[tuple[float, float] | None]:
    """Start/end time of each word within `em` (None for words with no letters)."""
    _, vocab = _model()
    spelled = [_spell(w, vocab) for w in words]
    targets = [t for s in spelled for t in s]
    if not targets or len(targets) > len(em):
        return [None] * len(words)
    path, scores = F.forced_align(em[None], torch.tensor([targets], dtype=torch.int32), blank=0)
    spans = F.merge_tokens(path[0], scores[0].exp())
    out, i = [], 0
    for s in spelled:
        if not s:
            out.append(None)
            continue
        first, last = spans[i], spans[i + len(s) - 1]
        out.append((offset + first.start * FRAME, offset + last.end * FRAME))
        i += len(s)
    return out


def _fill_gaps(times: list[tuple[float, float] | None], fallback: list[tuple[float, float]]):
    return [t if t is not None else f for t, f in zip(times, fallback)]


def refine(segments: list[Segment], em: torch.Tensor, pad: float = 0.5) -> list[Segment]:
    """Re-time Whisper's words with the forced aligner, one Whisper segment at a time."""
    out = []
    for seg in segments:
        if not seg.words:
            out.append(seg)
            continue
        a = max(0, int((seg.start - pad) / FRAME))
        b = min(len(em), int((seg.end + pad) / FRAME) + 1)
        times = _align(em[a:b], [w.text for w in seg.words], a * FRAME)
        times = _fill_gaps(times, [(w.start, w.end) for w in seg.words])
        words = [Word(s, e, w.text) for (s, e), w in zip(times, seg.words)]
        out.append(Segment(words[0].start, words[-1].end, seg.text, words))
    return out


def _fill_missing(words: list[str], times: list, t0: float, t1: float) -> list[Word]:
    """Words the aligner couldn't place (no letters, or no room) are spread out between
    the neighbouring placed words."""
    out, i = [], 0
    while i < len(words):
        if times[i] is not None:
            out.append(Word(times[i][0], times[i][1], words[i]))
            i += 1
            continue
        j = i
        while j < len(words) and times[j] is None:
            j += 1
        a = out[-1].end if out else t0
        b = times[j][0] if j < len(words) else t1
        step = max(0.0, b - a) / (j - i)
        out += [Word(a + k * step, a + (k + 1) * step, words[i + k]) for k in range(j - i)]
        i = j
    return out


def align_lyrics(lyrics_words: list[str], em: torch.Tensor) -> list[Word]:
    """Sync known lyrics to the whole song in one go. Very precise on most songs, but if the
    aligner loses its place (a long instrumental, a part sung differently from the written
    lyrics), every word after it can end up in the wrong place: see align_lyrics_anchored."""
    return _fill_missing(lyrics_words, _align(em, lyrics_words, 0.0), 0.0, len(em) * FRAME)


def _word_tokens(words: list[str]) -> tuple[list[str], list[int]]:
    from .text import normalize

    tokens, owner = [], []
    for i, w in enumerate(words):
        for tok in normalize(w).split():
            tokens.append(tok)
            owner.append(i)
    return tokens, owner


def align_lyrics_anchored(lyrics_words: list[str], em: torch.Tensor, heard: list[Word],
                          min_run: int = 3, pad: float = 0.3) -> list[Word]:
    """Sync known lyrics using Whisper's transcription as anchors.

    Wherever Whisper heard at least `min_run` words in a row exactly as in the lyrics, those
    words are pinned to Whisper's (re-timed) times. The aligner then only places the lyrics
    *between* two pins, within the audio between them, so a mistake can't spread through
    the rest of the song.
    """
    import jiwer

    lyr_tok, lyr_own = _word_tokens(lyrics_words)
    hrd_tok, hrd_own = _word_tokens([w.text for w in heard])
    pins: dict[int, tuple[float, float]] = {}
    if lyr_tok and hrd_tok:
        for c in jiwer.process_words(" ".join(lyr_tok), " ".join(hrd_tok)).alignments[0]:
            if c.type == "equal" and c.ref_end_idx - c.ref_start_idx >= min_run:
                for k in range(c.ref_end_idx - c.ref_start_idx):
                    h = heard[hrd_own[c.hyp_start_idx + k]]
                    pins.setdefault(lyr_own[c.ref_start_idx + k], (h.start, h.end))

    # Pins must move forward in time; drop any that would go backwards.
    kept, last_end = [], -1.0
    for i in sorted(pins):
        if pins[i][0] >= last_end - 0.1:
            kept.append(i)
            last_end = pins[i][1]

    total = len(em) * FRAME
    times: list = [None] * len(lyrics_words)
    for i in kept:
        times[i] = pins[i]
    bounds = [(-1, 0.0)] + [(i, pins[i][1]) for i in kept]
    nexts = [(i, pins[i][0]) for i in kept] + [(len(lyrics_words), total)]
    for (prev_i, prev_end), (next_i, next_start) in zip(bounds, nexts):
        gap = list(range(prev_i + 1, next_i))
        if not gap:
            continue
        a = max(0, int((prev_end - pad) / FRAME))
        b = min(len(em), int((next_start + pad) / FRAME) + 1)
        if b > a:
            for i, t in zip(gap, _align(em[a:b], [lyrics_words[i] for i in gap], a * FRAME)):
                times[i] = t
    return _fill_missing(lyrics_words, times, 0.0, total)
