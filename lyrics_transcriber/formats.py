"""Writing results: plain lyrics (.txt), synced lyrics (.lrc) and subtitles (.srt)."""
from dataclasses import dataclass
from pathlib import Path

from .asr import Segment, Word

MAX_WORDS_PER_LINE = 10
LINE_BREAK_GAP = 0.6  # seconds of silence that start a new line


@dataclass
class Line:
    start: float
    end: float
    text: str


def _make_line(words: list[Word]) -> Line:
    return Line(words[0].start, words[-1].end, "".join(w.text for w in words).strip())


def to_lines(segments: list[Segment]) -> list[Line]:
    """Split Whisper's segments into short lyric lines using word timings."""
    lines = []
    for seg in segments:
        if not seg.words:
            lines.append(Line(seg.start, seg.end, seg.text))
            continue
        current: list[Word] = []
        for word in seg.words:
            if current and (word.start - current[-1].end > LINE_BREAK_GAP or len(current) >= MAX_WORDS_PER_LINE):
                lines.append(_make_line(current))
                current = []
            current.append(word)
            if len(current) >= 4 and word.text.rstrip().endswith((",", ".", "?", "!")):
                lines.append(_make_line(current))
                current = []
        if current:
            lines.append(_make_line(current))
    return [line for line in lines if line.text]


def _lrc_time(t: float) -> str:
    return f"{int(t // 60):02d}:{t % 60:05.2f}"


def _srt_time(t: float) -> str:
    ms = round(t * 1000)
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def write_all(lines: list[Line], out_stem: Path) -> list[Path]:
    """Write <out_stem>.txt, .lrc and .srt. Returns the paths written."""
    out_stem.parent.mkdir(parents=True, exist_ok=True)
    txt = out_stem.with_suffix(".txt")
    lrc = out_stem.with_suffix(".lrc")
    srt = out_stem.with_suffix(".srt")
    txt.write_text("\n".join(line.text for line in lines) + "\n", encoding="utf-8")
    lrc.write_text("".join(f"[{_lrc_time(line.start)}]{line.text}\n" for line in lines), encoding="utf-8")
    srt.write_text(
        "".join(
            f"{i}\n{_srt_time(line.start)} --> {_srt_time(line.end)}\n{line.text}\n\n"
            for i, line in enumerate(lines, 1)
        ),
        encoding="utf-8",
    )
    return [txt, lrc, srt]
