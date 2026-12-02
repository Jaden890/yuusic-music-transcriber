"""Scoring: how close is a transcription to the real lyrics?

We use word error rate (WER): the number of word mistakes (wrong, missing or extra words)
divided by the number of words in the real lyrics. 0% is perfect; lower is better.
Before comparing, both texts are normalised so that capitals, punctuation and section
labels like [Chorus] or "Verse 1 (Artist)" don't count as mistakes, and stanzas the real
lyrics mark as repeated ("(2X)") are written out in full.
"""
import re
import unicodedata
from dataclasses import dataclass

import jiwer

_SECTION_TAG = re.compile(r"\[[^\]]*\]")  # [Chorus], [Verse 1: Artist], ...
_NOT_WORD = re.compile(r"[^\w']+")
# Section labels: "Verse 1 (Asong)", "Hook:", "(Chorus)", "(Hook) (x2)", "(#HOOKx2)", ...
_LABEL_START = re.compile(
    r"^[\s\[(#]*(?:\d+(?:st|nd|rd|th)\s+)?"  # optional "1st ", "2nd ", ...
    r"(verse|hook|chorus|pre-?hook|pre-?chorus|post-?chorus|intro|outro|bridge|refrain|interlude)\s*\d*",
    re.I,
)
# "(2X)", "x2", "[x3]": sung that many times.
_REPEAT = re.compile(r"[\[(]?\s*(?:x\s*(\d+)|(\d+)\s*x)\b\s*[\])]?", re.I)
_REPEAT_AT_END = re.compile(r"(?:[\[(]\s*(?:x\s*(\d+)|(\d+)\s*x)\s*[\])]|\s(?:x\s*(\d+)|(\d+)\s*x))\s*$", re.I)


def _parse_label(line: str) -> tuple[str, int] | None:
    """("hook", 2) for "(Hook) (x2)"; None for lyrics, even ones like "Hook me up"."""
    m = _LABEL_START.match(line)
    if not m:
        return None
    rest, times = line[m.end():], 1
    if r := _REPEAT.search(rest):
        times = int(r.group(1) or r.group(2))
        rest = rest[: r.start()] + rest[r.end():]
    rest = re.sub(r"\([^)]*\)|\[[^\]]*\]", "", rest)  # artist credits like "(Asong)"
    if not re.fullmatch(r"[\s\]):#.\-]*", rest):
        return None
    return m.group(1).lower().replace("-", ""), times


def expand_reference(lyrics: str) -> str:
    """Make written lyrics match what's actually sung:
    - drop section labels ("Verse 1 (Artist)", "Hook:", ...)
    - a label on its own later in the song ("(Hook)") means that section is sung again:
      fill in its text from the first time it appeared
    - write out repeats marked "(2X)" / "x3": on a stanza's last line it repeats the stanza,
      elsewhere just that line
    """
    out: list[str] = []
    seen: dict[str, list[str]] = {}
    section = {"name": None, "times": 1, "lines": []}

    def flush():
        lines, times = [], section["times"]
        for i, line in enumerate(section["lines"]):
            n = 1
            if m := _REPEAT_AT_END.search(line):
                n = int(next(g for g in m.groups() if g))
                line = line[: m.start()]
            if i == len(section["lines"]) - 1:
                lines.append(line)
                times *= n
            else:
                lines += [line] * n
        name = section["name"]
        if lines and name and name not in seen:
            seen[name] = lines
        elif not lines and name in seen:
            lines = seen[name]
        out.extend(lines * times)

    all_lines = lyrics.splitlines()
    for i, line in enumerate(all_lines):
        label = _parse_label(line)
        if label:
            flush()
            section = {"name": label[0], "times": label[1], "lines": []}
        elif not line.strip():
            # A blank line ends a stanza, but not right after a label ("Verse 1" + blank
            # line + text). Exception: a label seen before, followed only by another label
            # or the end, is a placeholder for repeating that section ("(Hook)").
            if section["lines"]:
                flush()
                section = {"name": None, "times": 1, "lines": []}
            elif section["name"] in seen:
                following = next((l for l in all_lines[i + 1:] if l.strip()), None)
                if following is None or _parse_label(following):
                    flush()
                    section = {"name": None, "times": 1, "lines": []}
        else:
            section["lines"].append(line)
    flush()
    return "\n".join(out)


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).lower()
    text = text.replace("’", "'").replace("‘", "'")
    text = _SECTION_TAG.sub(" ", text)
    text = _NOT_WORD.sub(" ", text).replace("_", " ")
    text = text.replace("'", "")  # "don't" and "dont" count as the same word
    return " ".join(text.split())


@dataclass
class Score:
    substitutions: int = 0
    deletions: int = 0
    insertions: int = 0
    ref_words: int = 0

    @property
    def errors(self) -> int:
        return self.substitutions + self.deletions + self.insertions

    @property
    def wer(self) -> float:
        return self.errors / self.ref_words if self.ref_words else 0.0

    def __add__(self, other: "Score") -> "Score":
        return Score(
            self.substitutions + other.substitutions,
            self.deletions + other.deletions,
            self.insertions + other.insertions,
            self.ref_words + other.ref_words,
        )


def score(reference: str, hypothesis: str) -> Score:
    ref, hyp = normalize(expand_reference(reference)), normalize(hypothesis)
    n = len(ref.split())
    if not hyp:
        return Score(deletions=n, ref_words=n)
    out = jiwer.process_words(ref, hyp)
    return Score(out.substitutions, out.deletions, out.insertions, n)
