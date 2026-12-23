"""Scoring timing: are the words placed at the right moment in the song?

This is the second key metric next to word error rate (WER). The reference is a list of
words with human-labelled start times:
  - JamendoLyrics has a start and end time for every word (annotations/words/*.csv);
  - for your own songs, a .lrc file gives the start time of every line.

We first match the transcribed words to the real lyrics (the same word-by-word matching as
WER), then for every correctly heard word compare its start time with the labelled one.

Metrics (lower error / higher % is better):
  - mean / median onset error: how far off a word's start time is, in seconds
  - within 0.3 s / 1 s: share of words that start close enough to the right moment
    (0.3 s is the usual threshold in lyrics alignment research)
  - line start error: the same for the first word of each lyric line, which is what a
    synced-lyrics (.lrc) player shows
  - phantom words: words output where nobody is singing (intros, solos, outros), i.e.
    the model "hearing" lyrics in the instruments
  - intro words: for the long-intro test, words output during the instrumental intro
    that was added in front of the song
"""
import csv
import math
import statistics
from dataclasses import dataclass, field
from pathlib import Path

import jiwer

from .text import normalize

VOCAL_PAD = 1.0  # seconds around a labelled word that still count as "singing"
GOOD_ONSET = 0.3  # seconds


@dataclass
class TimedWord:
    text: str
    start: float | None  # None: not labelled (e.g. a word in the middle of a .lrc line)
    end: float | None = None
    line_start: bool = False  # first word of a lyric line


@dataclass
class TimingScore:
    ref_words: int = 0
    matched: int = 0
    errors: list[float] = field(default_factory=list)  # signed onset errors (hyp - ref), seconds
    line_errors: list[float] = field(default_factory=list)
    phantom_words: int = 0
    instrumental_seconds: float = 0.0
    intro_words: int = 0  # words output during an added instrumental intro (long-intro test)
    intro_seconds: float = 0.0

    def __add__(self, other: "TimingScore") -> "TimingScore":
        return TimingScore(
            self.ref_words + other.ref_words,
            self.matched + other.matched,
            self.errors + other.errors,
            self.line_errors + other.line_errors,
            self.phantom_words + other.phantom_words,
            self.instrumental_seconds + other.instrumental_seconds,
            self.intro_words + other.intro_words,
            self.intro_seconds + other.intro_seconds,
        )

    @staticmethod
    def _abs(xs):
        return [abs(x) for x in xs]

    @property
    def mean_error(self) -> float:
        return statistics.fmean(self._abs(self.errors)) if self.errors else math.nan

    @property
    def median_error(self) -> float:
        return statistics.median(self._abs(self.errors)) if self.errors else math.nan

    @property
    def within_03(self) -> float:
        return sum(abs(e) <= GOOD_ONSET for e in self.errors) / len(self.errors) if self.errors else math.nan

    @property
    def within_1(self) -> float:
        return sum(abs(e) <= 1.0 for e in self.errors) / len(self.errors) if self.errors else math.nan

    @property
    def line_median_error(self) -> float:
        return statistics.median(self._abs(self.line_errors)) if self.line_errors else math.nan

    @property
    def line_within_1(self) -> float:
        lines = self.line_errors
        return sum(abs(e) <= 1.0 for e in lines) / len(lines) if lines else math.nan

    @property
    def phantom_per_min(self) -> float:
        if self.instrumental_seconds <= 0:
            return math.nan
        return self.phantom_words / (self.instrumental_seconds / 60)


def jamendo_reference(audio: Path, time_scale: float = 1.0, offset: float = 0.0) -> list[TimedWord] | None:
    """Word timings labelled by hand in JamendoLyrics, or None if the song has none.

    time_scale: how much faster the tested audio plays (nightcore); offset: seconds of audio
    added in front of the song (long-intro test).
    """
    root = audio.parent.parent
    words_file = root / "lyrics" / f"{audio.stem}.words.txt"
    times_file = root / "annotations" / "words" / f"{audio.stem}.csv"
    if not (words_file.exists() and times_file.exists()):
        return None
    words = [w.strip() for w in words_file.read_text(encoding="utf-8").splitlines() if w.strip()]
    with open(times_file, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    if len(words) != len(rows):
        return None
    out, new_line = [], True
    for word, row in zip(words, rows):
        start = float(row["word_start"]) / time_scale + offset
        end = float(row["word_end"]) / time_scale + offset
        out.append(TimedWord(word, start, end, line_start=new_line))
        new_line = row["line_end"] not in ("", "nan")
    return out


def read_lrc(lrc_file: Path) -> list[tuple[float, str]]:
    """(start time, text) for each sung line of a .lrc file ("[01:23.45]lyric line"), in time order."""
    lines = []
    for raw in lrc_file.read_text(encoding="utf-8").splitlines():
        stamps, text = [], raw.strip()
        while text.startswith("[") and "]" in text:
            tag, text = text[1 : text.index("]")], text[text.index("]") + 1 :]
            try:
                m, s = tag.split(":")
                stamps.append(int(m) * 60 + float(s))
            except ValueError:
                pass  # metadata tags like [ar:Artist]
        if text.strip():
            lines += [(t, text.strip()) for t in stamps]  # several stamps: sung several times
    return sorted(lines, key=lambda line: line[0])


def lrc_reference(lrc_file: Path) -> list[TimedWord]:
    """Words of a .lrc file; only the first word of each line has a (start) time."""
    return [
        TimedWord(w, t if i == 0 else None, None, line_start=i == 0)
        for t, text in read_lrc(lrc_file)
        for i, w in enumerate(text.split())
    ]


def lrc_lyrics_text(lrc_file: Path) -> str:
    """Plain lyrics from a .lrc file, in sung order, for WER."""
    return "\n".join(text for _, text in read_lrc(lrc_file))


def _tokens(words: list[TimedWord]) -> tuple[list[str], list[int]]:
    """Normalised tokens, and for each token the index of the word it came from."""
    tokens, owner = [], []
    for i, w in enumerate(words):
        for tok in normalize(w.text).split():
            tokens.append(tok)
            owner.append(i)
    return tokens, owner


def _vocal_regions(ref: list[TimedWord]) -> list[tuple[float, float]] | None:
    timed = [(w.start, w.end) for w in ref if w.start is not None and w.end is not None]
    if not timed:
        return None
    spans = sorted((s - VOCAL_PAD, e + VOCAL_PAD) for s, e in timed)
    merged = [list(spans[0])]
    for s, e in spans[1:]:
        if s <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], e)
        else:
            merged.append([s, e])
    return [tuple(m) for m in merged]


def timing_score(ref: list[TimedWord], hyp: list[TimedWord], duration: float, intro: float = 0.0) -> TimingScore:
    """intro: length in seconds of an instrumental intro added in front of the song, if any."""
    ref_tok, ref_owner = _tokens(ref)
    hyp_tok, hyp_owner = _tokens(hyp)
    score = TimingScore(ref_words=len(ref_tok), intro_seconds=intro)

    # Phantom words: output where nobody sings. With line-only labels (.lrc) we only know
    # where singing starts, so only the intro counts.
    regions = _vocal_regions(ref)
    if regions:
        sung = sum(min(e, duration) - max(s, 0) for s, e in regions if e > 0 and s < duration)
        score.instrumental_seconds = max(0.0, duration - sung)
        in_region = lambda t: any(s <= t <= e for s, e in regions)  # noqa: E731
    else:
        first = next((w.start for w in ref if w.start is not None), 0.0)
        score.instrumental_seconds = max(0.0, first - VOCAL_PAD)
        in_region = lambda t: t >= first - VOCAL_PAD  # noqa: E731
    for w in hyp:
        if w.start is None:
            continue
        # A long "do-do-do-..." is one written word but many sung ones: spread them over its
        # duration, so one that runs past the end of the intro is only partly counted.
        n = len(normalize(w.text).split())
        length = (w.end or w.start) - w.start
        for k in range(n):
            t = w.start + length * (k + 0.5) / n
            score.phantom_words += not in_region(t)
            score.intro_words += t < intro

    if not ref_tok or not hyp_tok:
        return score
    chunks = jiwer.process_words(" ".join(ref_tok), " ".join(hyp_tok)).alignments[0]
    for c in chunks:
        if c.type != "equal":
            continue
        for k in range(c.ref_end_idx - c.ref_start_idx):
            ri, hi = c.ref_start_idx + k, c.hyp_start_idx + k
            rw, hw = ref[ref_owner[ri]], hyp[hyp_owner[hi]]
            score.matched += 1
            first_token_of_word = ri == 0 or ref_owner[ri - 1] != ref_owner[ri]
            if rw.start is None or hw.start is None or not first_token_of_word:
                continue
            err = hw.start - rw.start
            if rw.end is not None:  # word-level labels
                score.errors.append(err)
            if rw.line_start:
                score.line_errors.append(err)
    return score
