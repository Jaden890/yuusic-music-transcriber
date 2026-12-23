"""Score the two key metrics together: are the words right (WER), and are they at the right
time (timing)? Uses songs with labelled times: JamendoLyrics (every word), its nightcore
versions, and your own hard songs with .lrc files (every line).

Methods compared:
  - Whisper's own word timings, from runs made with `python benchmark.py --words`
  - the same words re-timed by the forced aligner (lyrics_transcriber/align.py), using
    either the separated vocals or the original mix
  - "known lyrics": skip transcription and just sync the real lyrics to the song
    (for when the label already has the lyrics)

Examples:
  python benchmark.py --sources jamendo --separate on off --words   # make the transcriptions first
  python timing_benchmark.py --sources jamendo

Writes results/timing_<source>.md and results/timing_per_song_<source>.csv.
"""
import argparse
import csv
import json
import math
import sys
from pathlib import Path

import torch

from benchmark import RESULTS, RUNS
from lyrics_transcriber import align, pipeline, postprocess, testset
from lyrics_transcriber.asr import Segment, Word
from lyrics_transcriber.keep_awake import keep_awake
from lyrics_transcriber.separate import DEMUCS_MODEL, ROOT, get_vocals
from lyrics_transcriber.text import Score, score
from lyrics_transcriber.timing import TimedWord, TimingScore, timing_score

EMISSIONS_DIR = ROOT / "cache" / "emissions"
# The transcription whose words anchor the known-lyrics sync (the best settings)
ANCHOR_RUN = "large-v3-turbo__vocals__novad__words"
TIMING_TITLES = {
    "jamendo": "JamendoLyrics (English), every word's time labelled by hand",
    "nightcore": "JamendoLyrics made nightcore (25% faster, higher pitch)",
    "longintro": "JamendoLyrics with a 45-second instrumental intro added in front",
    "hard": "hard songs (data/hard_songs), line start times from .lrc files",
}


def cached_emissions(audio: Path) -> torch.Tensor:
    """The aligner's letter probabilities for a song, saved so they're only computed once."""
    path = EMISSIONS_DIR / f"{audio.stem}.{audio.stat().st_size}.pt"
    if path.exists():
        return torch.load(path).float()
    em = align.emissions(audio)
    path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(em.half(), path)
    return em


def load_segments(path: Path) -> list[Segment]:
    return [Segment(s["start"], s["end"], s["text"], [Word(ws, we, wt) for wt, ws, we in s["words"]])
            for s in json.loads(path.read_text(encoding="utf-8"))]


def to_timed(words: list[Word]) -> list[TimedWord]:
    out: list[TimedWord] = []
    for w in words:
        if out and w.text and not w.text[0].isspace():  # a piece of the previous word ("y" + "'all")
            out[-1] = TimedWord(out[-1].text + w.text, out[-1].start, w.end)
        else:
            out.append(TimedWord(w.text, w.start, w.end))
    return out


def word_runs() -> list[tuple[str, dict]]:
    """Saved transcription runs that include word timings."""
    out = []
    for run_dir in sorted(RUNS.glob("*")):
        cfg_file = run_dir / "config.json"
        if cfg_file.exists():
            cfg = json.loads(cfg_file.read_text(encoding="utf-8"))
            if cfg.get("words"):
                out.append((run_dir.name, cfg))
    return out


def describe(cfg: dict) -> str:
    sep = cfg.get("separator", DEMUCS_MODEL)
    parts = [cfg["model"], ("vocals" if sep == DEMUCS_MODEL else f"vocals ({sep})") if cfg["separate"] else "full mix"]
    if cfg.get("vad"):
        parts.append("VAD")
    if cfg.get("hotwords"):
        parts.append(f"hotwords: {cfg['hotwords']}")
    if cfg.get("prompt"):
        parts.append("prompt")
    return "Whisper " + ", ".join(parts)


def evaluate(songs: list[testset.Song], aligners: list[str], filters: list[str]):
    """Yields (method, song, WER score or None if lyrics were given, TimingScore)."""
    runs = word_runs()
    for song in songs:
        ref = song.timing_reference()
        if not ref:
            continue
        emissions = {}

        def em(src: str, separator: str = DEMUCS_MODEL) -> torch.Tensor:
            if (src, separator) not in emissions:
                audio = get_vocals(song.audio, separator) if src == "vocals" else song.audio
                emissions[src, separator] = cached_emissions(audio)
            return emissions[src, separator]

        for name, cfg in runs:
            seg_file = RUNS / name / f"{song.name}.segments.json"
            if not seg_file.exists():
                continue
            segments = load_segments(seg_file)
            meta = json.loads((RUNS / name / f"{song.name}.json").read_text(encoding="utf-8"))
            duration = meta["audio_seconds"]
            variants = {"Whisper timings": segments}
            # A run on vocals from another separator is aligned on those same vocals
            sep = cfg.get("separator", DEMUCS_MODEL) if cfg["separate"] else DEMUCS_MODEL
            for src in aligners:
                variants[f"re-timed by aligner ({src})"] = align.refine(segments, em(src, sep))
            # Each filter alone, then all of them in the order the transcriber uses them
            combined = sorted(filters, key=lambda f: (pipeline.DEFAULT_FILTERS + filters).index(f))
            for label, segs in list(variants.items()):
                for flt in filters:
                    variants[f"{label} + {flt}"] = postprocess.FILTERS[flt](segs, song, em)
                if len(combined) > 1:
                    for flt in combined:
                        segs = postprocess.FILTERS[flt](segs, song, em)
                    variants[f"{label} + {' + '.join(combined)}"] = segs
            for label, segs in variants.items():
                words = [w for s in segs for w in s.words]
                # Whisper's words carry their own leading spaces ("y" + "'all" is one word)
                wer = score(song.lyrics, "".join(x.text for x in words))
                yield f"{describe(cfg)} -> {label}", song, wer, timing_score(ref, to_timed(words), duration, song.time_offset)

            if name == ANCHOR_RUN:
                heard = [w for s in align.refine(segments, em("vocals")) for w in s.words]
                words = align.align_lyrics_anchored(lyrics_words(ref), em("vocals"), heard)
                yield ("Known lyrics synced by aligner (vocals), anchored on Whisper's words", song, None,
                       timing_score(ref, [TimedWord(w.text, w.start, w.end) for w in words], duration, song.time_offset))

        for src in aligners:
            words = align.align_lyrics(lyrics_words(ref), em(src))
            duration = len(em(src)) * align.FRAME
            yield (f"Known lyrics synced by aligner ({src})", song, None,
                   timing_score(ref, [TimedWord(w.text, w.start, w.end) for w in words], duration, song.time_offset))


def lyrics_words(ref: list[TimedWord]) -> list[str]:
    return [w.text for w in ref]


def fmt(x: float, pct: bool = False, digits: int = 2) -> str:
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "-"
    return f"{x:.0%}" if pct else f"{x:.{digits}f}"


def default_method() -> str:
    """The method name of what transcribe.py does by default."""
    cfg = {"model": pipeline.DEFAULT_MODEL, "separate": pipeline.DEFAULT_SEPARATE, "vad": pipeline.DEFAULT_VAD}
    name = describe(cfg) + " -> " + (f"re-timed by aligner ({pipeline.DEFAULT_ALIGN})" if pipeline.DEFAULT_ALIGN
                                     else "Whisper timings")
    return " + ".join([name] + pipeline.DEFAULT_FILTERS)


def difficulty_table(rows: list) -> list[str]:
    """The songs from easiest to hardest, scored with the default settings."""
    method = default_method()
    mine = [(song, wer, ts) for m, song, wer, ts in rows if m == method and wer is not None]
    if not mine:
        return []
    mine.sort(key=lambda r: r[1].wer)
    md = ["", "## Songs from easy to hard", "",
          f"Scored with the default settings ({method}), easiest first by WER.", "",
          "| # | Song | Genre | WER | Median timing error | Words within 0.3 s | Line starts within 1 s | Phantom words |",
          "|---|---|---|---|---|---|---|---|"]
    for i, (song, wer, ts) in enumerate(mine, 1):
        md.append(f"| {i} | {song.artist} - {song.title} | {song.genre} | {wer.wer:.1%} | {fmt(ts.median_error)} s | "
                  f"{fmt(ts.within_03, True)} | {fmt(ts.line_within_1, True)} | {ts.phantom_words} |")
    return md


def build_report(source: str, rows: list) -> str:
    totals: dict[str, list] = {}
    for method, song, wer, ts in rows:
        t = totals.setdefault(method, [Score(), TimingScore(), 0, False])
        if wer is not None:
            t[0] += wer
            t[3] = True
        t[1] += ts
        t[2] += 1
    order = sorted(totals, key=lambda m: (fmt(totals[m][1].median_error) == "-", totals[m][1].median_error))
    word_level = any(ts.errors for _, _, _, ts in rows)
    md = [f"# Timing: {TIMING_TITLES.get(source, source)}", "",
          "How close each word's start time is to the labelled time. Only words heard correctly are "
          "timed (the WER column covers the rest). Lower error and higher % are better.", ""]
    if word_level:
        md += ["| Method | WER | Median error | Mean error | Words within 0.3 s | Within 1 s | "
               "Line starts within 1 s | Phantom words per instrumental minute | Songs |",
               "|---|---|---|---|---|---|---|---|---|"]
    else:
        md += ["| Method | WER | Median line start error | Line starts within 1 s | Phantom words in intros | Songs |",
               "|---|---|---|---|---|---|"]
    for m in order:
        wer, ts, n, has_wer = totals[m]
        wer_s = f"{wer.wer:.1%}" if has_wer else "(lyrics given)"
        if word_level:
            md.append(f"| {m} | {wer_s} | {fmt(ts.median_error)} s | {fmt(ts.mean_error)} s | {fmt(ts.within_03, True)} | "
                      f"{fmt(ts.within_1, True)} | {fmt(ts.line_within_1, True)} | {fmt(ts.phantom_per_min, digits=1)} "
                      f"({ts.phantom_words}) | {n} |")
        else:
            md.append(f"| {m} | {wer_s} | {fmt(ts.line_median_error)} s | {fmt(ts.line_within_1, True)} | "
                      f"{ts.phantom_words} | {n} |")
    md += ["", "- **Phantom words**: words output where nobody is singing (intro, solos, outro), i.e. the "
           "model hearing lyrics in the instruments. The number in brackets is the total.",
           "- **Mean error** is pulled up by a few words placed far off (e.g. in the wrong chorus); the median "
           "shows the typical word."]
    md += difficulty_table(rows)
    if any(ts.intro_seconds for _, _, _, ts in rows):
        md += ["", "## Words heard in the added instrumental intro", "",
               "Every song got the same length of intro, made from its own instrumental parts. Ideally 0.", "",
               "| Method | Words in intros | Per intro minute | Songs with any |", "|---|---|---|---|"]
        for m in sorted(totals, key=lambda m: totals[m][1].intro_words):
            ts = totals[m][1]
            songs_any = sum(1 for mm, _, _, t in rows if mm == m and t.intro_words)
            md.append(f"| {m} | {ts.intro_words} | {ts.intro_words / (ts.intro_seconds / 60):.1f} | "
                      f"{songs_any} of {totals[m][2]} |")
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / f"timing_{source}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    with open(RESULTS / f"timing_per_song_{source}.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["method", "song", "wer", "median_error", "mean_error", "within_0.3s", "within_1s",
                    "line_within_1s", "phantom_words", "instrumental_seconds"])
        for method, song, wer, ts in rows:
            w.writerow([method, song.name, f"{wer.wer:.4f}" if wer else "", fmt(ts.median_error, digits=3),
                        fmt(ts.mean_error, digits=3), fmt(ts.within_03, digits=3), fmt(ts.within_1, digits=3),
                        fmt(ts.line_within_1, digits=3), ts.phantom_words, f"{ts.instrumental_seconds:.0f}"])
    return "\n".join(md)


def main():
    sys.stdout.reconfigure(errors="replace")  # song names the console can't show
    keep_awake()
    parser = argparse.ArgumentParser(description="Score word timing on songs with labelled times.")
    parser.add_argument("--sources", nargs="+", choices=["jamendo", "nightcore", "longintro", "hard"], default=["jamendo"])
    parser.add_argument("--aligners", nargs="*", choices=["vocals", "mix"], default=["vocals", "mix"],
                        help="audio the forced aligner listens to")
    parser.add_argument("--filters", nargs="*", choices=list(postprocess.FILTERS), default=list(postprocess.FILTERS),
                        help="clean-up steps for words heard in instrumental parts")
    args = parser.parse_args()
    for source in args.sources:
        songs = testset.load([source])
        rows = []
        for i, (method, song, wer, ts) in enumerate(evaluate(songs, args.aligners, args.filters)):
            rows.append((method, song, wer, ts))
            if method.startswith("Known lyrics"):
                print(f"  {song.name}: done ({i + 1} results so far)")
        if rows:
            print("\n" + build_report(source, rows) + "\n")
        else:
            print(f"No timed results for {source} yet. Run benchmark.py with --words first.")


if __name__ == "__main__":
    main()
