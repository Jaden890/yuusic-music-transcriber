"""Find the best model and settings by scoring them on the test songs.

Examples:
  python benchmark.py --limit 2
      quick check that everything works (2 songs, default model)
  python benchmark.py --models large-v3-turbo --separate on off --vad on off
      does vocal separation / VAD help?
  python benchmark.py --models small.en medium.en distil-large-v3 large-v3-turbo large-v3
      which model is best?

Every transcription is saved in results/runs/<settings>/, so re-running skips work that
is already done. Each test set gets its own leaderboard (results/leaderboard_jamendo.md and
results/leaderboard_mine.md), rebuilt from all saved runs each time.
"""
import argparse
import csv
import hashlib
import itertools
import json
import time
from collections import defaultdict
from pathlib import Path

from lyrics_transcriber import testset
from lyrics_transcriber.keep_awake import keep_awake
from lyrics_transcriber.pipeline import DEFAULT_MODEL, DEFAULT_SEPARATE, DEFAULT_VAD, transcribe_song
from lyrics_transcriber.separate import DEMUCS_MODEL, cached_vocals_path, get_vocals
from lyrics_transcriber.text import Score, score

RESULTS = Path(__file__).resolve().parent / "results"
RUNS = RESULTS / "runs"
LEADERBOARD_TITLES = {
    "jamendo": "JamendoLyrics (English)",
    "nightcore": "JamendoLyrics made nightcore (25% faster, higher pitch)",
    "longintro": "JamendoLyrics with a 45-second instrumental intro added in front",
    "mine": "your own songs (data/my_songs)",
    "hard": "hard songs (data/hard_songs)",
}


def separation(cfg: dict) -> str:
    """Leaderboard text for the vocal separation column."""
    sep = cfg.get("separator", DEMUCS_MODEL)
    if not cfg["separate"]:
        return "no"
    return "yes" if sep == DEMUCS_MODEL else f"yes ({sep})"


def config_name(cfg: dict) -> str:
    sep = cfg.get("separator", DEMUCS_MODEL)
    vocals = "vocals" if sep == DEMUCS_MODEL else f"vocals-{sep}"
    parts = [cfg["model"].replace("/", "--"), vocals if cfg["separate"] else "mix", "vad" if cfg["vad"] else "novad"]
    if cfg["prompt"]:
        parts.append("prompt-" + hashlib.sha1(cfg["prompt"].encode()).hexdigest()[:6])
    if cfg.get("hotwords"):
        parts.append("hotwords-" + cfg["hotwords"])
    if cfg.get("words"):
        parts.append("words")  # also saved Whisper's word timings
    return "__".join(parts)


def song_hotwords(cfg: dict, song: testset.Song) -> str | None:
    """'title' gives Whisper the song's artist and title as hotwords."""
    if cfg.get("hotwords") == "title":
        return f"{song.artist} {song.title}".strip() or None
    return None


def save_segments(path: Path, segments) -> None:
    data = [{"start": s.start, "end": s.end, "text": s.text,
             "words": [[w.text, w.start, w.end] for w in s.words]} for s in segments]
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def separate_all(songs: list[testset.Song], separator: str = DEMUCS_MODEL) -> None:
    todo = [s for s in songs if not cached_vocals_path(s.audio, separator).exists()]
    if not todo:
        return
    print(f"Separating vocals with {separator} for {len(todo)} songs (saved, so this only happens once) ...")
    for i, song in enumerate(todo, 1):
        t = time.perf_counter()
        get_vocals(song.audio, separator)
        print(f"  [{i}/{len(todo)}] {song.name}: {time.perf_counter() - t:.0f}s")


def run_config(cfg: dict, songs: list[testset.Song], redo: bool) -> None:
    name = config_name(cfg)
    run_dir = RUNS / name
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "config.json").write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    print(f"\n== {name}")
    for i, song in enumerate(songs, 1):
        hyp_file = run_dir / f"{song.name}.txt"
        meta_file = run_dir / f"{song.name}.json"
        if hyp_file.exists() and meta_file.exists() and not redo:
            print(f"  [{i}/{len(songs)}] {song.name}: already done")
            continue
        r = transcribe_song(song.audio, cfg["model"], cfg["separate"], cfg["vad"], cfg["prompt"],
                            word_timestamps=cfg.get("words", False), hotwords=song_hotwords(cfg, song),
                            separator=cfg.get("separator", DEMUCS_MODEL))
        hyp_file.write_text(r.text, encoding="utf-8")
        if cfg.get("words"):
            save_segments(run_dir / f"{song.name}.segments.json", r.segments)
        meta_file.write_text(
            json.dumps({"audio_seconds": r.audio_seconds, "asr_seconds": r.asr_seconds}), encoding="utf-8"
        )
        s = score(song.lyrics, r.text)
        print(
            f"  [{i}/{len(songs)}] {song.name}: WER {s.wer:.1%} "
            f"({r.asr_seconds:.0f}s to transcribe {r.audio_seconds:.0f}s of audio)"
        )


def config_result(cfg: dict, songs: list[testset.Song]) -> tuple[Score, float]:
    """Total score and transcription seconds per 3-minute song for one finished run."""
    run_dir = RUNS / config_name(cfg)
    total, audio_s, asr_s = Score(), 0.0, 0.0
    for song in songs:
        total += score(song.lyrics, (run_dir / f"{song.name}.txt").read_text(encoding="utf-8"))
        meta = json.loads((run_dir / f"{song.name}.json").read_text(encoding="utf-8"))
        audio_s += meta["audio_seconds"]
        asr_s += meta["asr_seconds"]
    return total, asr_s / audio_s * 180


def build_leaderboard(songs: list[testset.Song], source: str) -> str:
    genres = sorted({s.genre for s in songs})
    rows, song_rows = [], []
    for run_dir in sorted(p for p in RUNS.glob("*") if (p / "config.json").exists()):
        cfg = json.loads((run_dir / "config.json").read_text(encoding="utf-8"))
        total, by_genre = Score(), defaultdict(Score)
        audio_s = asr_s = 0.0
        done = 0
        for song in songs:
            hyp_file, meta_file = run_dir / f"{song.name}.txt", run_dir / f"{song.name}.json"
            if not (hyp_file.exists() and meta_file.exists()):
                continue
            s = score(song.lyrics, hyp_file.read_text(encoding="utf-8"))
            meta = json.loads(meta_file.read_text(encoding="utf-8"))
            total += s
            by_genre[song.genre] += s
            audio_s += meta["audio_seconds"]
            asr_s += meta["asr_seconds"]
            done += 1
            song_rows.append([run_dir.name, song.name, song.genre, f"{s.wer:.4f}", s.substitutions, s.deletions,
                              s.insertions, s.ref_words])
        if done:
            rows.append((done == len(songs), total, run_dir.name, cfg, done, by_genre, asr_s / audio_s * 180))

    # Complete runs first, then by WER: runs on fewer songs aren't directly comparable.
    rows.sort(key=lambda r: (not r[0], r[1].wer))

    md = [f"# Leaderboard: {LEADERBOARD_TITLES[source]}", "",
          f"Word error rate (WER) on {len(songs)} test songs. Lower is better. "
          "Time is transcription time for a 3-minute song on this computer (vocal separation adds about 2 minutes "
          "the first time a song is processed).", "",
          "| # | Model | Vocal separation | VAD | Prompt / hotwords | WER | Wrong / missing / extra words | Time per 3-min song | Songs |",
          "|---|---|---|---|---|---|---|---|---|"]
    for i, (_, total, _, cfg, done, _, t) in enumerate(rows, 1):
        md.append(f"| {i} | {cfg['model']} | {separation(cfg)} | {'yes' if cfg['vad'] else 'no'} | "
                  f"{'prompt' if cfg['prompt'] else 'hotwords: ' + cfg['hotwords'] if cfg.get('hotwords') else 'no'}"
                  f"{' (+word times)' if cfg.get('words') else ''} | **{total.wer:.1%}** | "
                  f"{total.substitutions} / {total.deletions} / {total.insertions} | {t:.0f}s | {done}/{len(songs)} |")
    md += ["", "## WER by genre", "",
           "Most genres only have 1-3 songs, so treat these as hints, not conclusions.", "",
           "| # | Settings | " + " | ".join(genres) + " |",
           "|---|---|" + "---|" * len(genres)]
    for i, (_, _, name, _, _, by_genre, _) in enumerate(rows, 1):
        cells = [f"{by_genre[g].wer:.0%}" if by_genre[g].ref_words else "-" for g in genres]
        md.append(f"| {i} | {name} | " + " | ".join(cells) + " |")

    RESULTS.mkdir(exist_ok=True)
    (RESULTS / f"leaderboard_{source}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    with open(RESULTS / f"per_song_{source}.csv", "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["settings", "song", "genre", "wer", "substitutions", "deletions", "insertions", "ref_words"])
        writer.writerows(song_rows)
    return "\n".join(md)


def build_leaderboards(sources: list[str]) -> str:
    """One leaderboard per test set, so results on different songs aren't mixed together."""
    boards = []
    for source in sources:
        songs = testset.load([source])
        if songs:
            boards.append(build_leaderboard(songs, source))
    return "\n\n".join(boards)


def main():
    keep_awake()
    parser = argparse.ArgumentParser(description="Score models and settings on the test songs.")
    parser.add_argument("--models", nargs="+", default=[DEFAULT_MODEL])
    parser.add_argument("--separate", nargs="+", choices=["on", "off"], default=["on" if DEFAULT_SEPARATE else "off"])
    parser.add_argument("--vad", nargs="+", choices=["on", "off"], default=["on" if DEFAULT_VAD else "off"])
    parser.add_argument("--prompt", help="hint text passed to Whisper for every song")
    parser.add_argument("--hotwords", choices=["title"], help="'title': give Whisper each song's artist and title")
    parser.add_argument("--separator", default=DEMUCS_MODEL, choices=["htdemucs", "htdemucs_ft"],
                        help="vocal separation model (htdemucs_ft: cleaner, ~4x slower)")
    parser.add_argument("--words", action="store_true", help="also save word timings (for timing_benchmark.py)")
    parser.add_argument("--sources", nargs="+", choices=testset.SOURCES, default=["jamendo", "mine"])
    parser.add_argument("--limit", type=int, help="only use the first N songs (for quick tests)")
    parser.add_argument("--redo", action="store_true", help="re-transcribe songs that are already done")
    args = parser.parse_args()

    songs = testset.load(args.sources)
    if args.limit:
        songs = songs[: args.limit]
    if not songs:
        raise SystemExit("No test songs found. See the README for how to add them.")
    print(f"{len(songs)} test songs")

    configs = [
        {"model": m, "separate": s == "on", "vad": v == "on", "prompt": args.prompt,
         "hotwords": args.hotwords, "words": args.words}
        | ({"separator": args.separator} if args.separator != DEMUCS_MODEL else {})
        for m, s, v in itertools.product(args.models, args.separate, args.vad)
    ]
    if any(c["separate"] for c in configs):
        separate_all(songs, args.separator)
    for cfg in configs:
        run_config(cfg, songs, args.redo)

    print("\n" + build_leaderboards(args.sources))


if __name__ == "__main__":
    main()
