"""Transcribe the lyrics of one or more songs, or sync lyrics you already have.

Examples:
  python transcribe.py song.mp3
  python transcribe.py song1.mp3 song2.mp3 --model large-v3
  python transcribe.py song.mp3 --lyrics song_lyrics.txt     (known lyrics: just add timings)

For each song, writes outputs/<song>.txt (plain lyrics), .lrc (synced lyrics) and
.srt (subtitles).
"""
import argparse
from pathlib import Path

from lyrics_transcriber.formats import Line, to_lines, write_all
from lyrics_transcriber.pipeline import (
    DEFAULT_ALIGN,
    DEFAULT_FILTERS,
    DEFAULT_MODEL,
    DEFAULT_SEPARATE,
    DEFAULT_VAD,
    sync_lyrics,
    transcribe_song,
)
from lyrics_transcriber.postprocess import FILTERS


def main():
    parser = argparse.ArgumentParser(description="Transcribe song lyrics.")
    parser.add_argument("songs", nargs="+", type=Path, help="audio files (mp3, wav, flac, m4a, ...)")
    parser.add_argument("--model", default=DEFAULT_MODEL, help=f"Whisper model (default: {DEFAULT_MODEL})")
    parser.add_argument("--separate", action=argparse.BooleanOptionalAction, default=DEFAULT_SEPARATE,
                        help="vocal separation (default: %(default)s)")
    parser.add_argument("--vad", action=argparse.BooleanOptionalAction, default=DEFAULT_VAD,
                        help="voice activity detection (default: %(default)s)")
    parser.add_argument("--align", choices=["vocals", "mix", "off"], default=DEFAULT_ALIGN or "off",
                        help="re-time words with the forced aligner, listening to the separated vocals "
                             "or the full mix (default: %(default)s)")
    parser.add_argument("--filters", nargs="*", choices=list(FILTERS), default=DEFAULT_FILTERS,
                        help="remove words heard where nobody sings (default: %(default)s)")
    parser.add_argument("--prompt", help="hint text for Whisper, e.g. artist names or slang")
    parser.add_argument("--lyrics", type=Path,
                        help="a .txt file with the song's known lyrics: skip transcription, only add timings")
    parser.add_argument("--anchor", action=argparse.BooleanOptionalAction, default=True,
                        help="with --lyrics: transcribe first and pin the lyrics to the words Whisper hears "
                             "(more reliable, slower; default: %(default)s)")
    parser.add_argument("--out", type=Path, default=Path("outputs"), help="output folder (default: outputs)")
    args = parser.parse_args()
    if args.lyrics and len(args.songs) != 1:
        parser.error("--lyrics works with one song at a time")
    align = None if args.align == "off" else args.align

    for song in args.songs:
        if args.lyrics:
            print(f"Syncing {args.lyrics.name} to {song.name} ...")
            segments = sync_lyrics(song, args.lyrics.read_text(encoding="utf-8"), align=align or "vocals",
                                   anchored=args.anchor, model_name=args.model)
            lines = [Line(s.start, s.end, s.text) for s in segments]
        else:
            print(f"Transcribing {song.name} ...")
            result = transcribe_song(song, model_name=args.model, separate=args.separate, vad=args.vad,
                                     prompt=args.prompt, word_timestamps=True, align=align,
                                     filters=args.filters)
            lines = to_lines(result.segments)
        paths = write_all(lines, args.out / song.stem)
        print("\n".join(line.text for line in lines))
        if not args.lyrics:
            print(
                f"\nDone in {result.separate_seconds + result.asr_seconds + result.align_seconds:.0f}s "
                f"(vocal separation {result.separate_seconds:.0f}s, transcription {result.asr_seconds:.0f}s, "
                f"timing {result.align_seconds:.0f}s)."
            )
        print("Saved:", ", ".join(str(p) for p in paths), "\n")


if __name__ == "__main__":
    main()
