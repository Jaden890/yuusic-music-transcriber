"""Transcribe the lyrics of one or more songs.

Examples:
  python transcribe.py song.mp3
  python transcribe.py song1.mp3 song2.mp3 --model large-v3

For each song, writes outputs/<song>.txt (plain lyrics), .lrc (synced lyrics) and
.srt (subtitles).
"""
import argparse
from pathlib import Path

from lyrics_transcriber.formats import to_lines, write_all
from lyrics_transcriber.pipeline import DEFAULT_MODEL, DEFAULT_SEPARATE, DEFAULT_VAD, transcribe_song


def main():
    parser = argparse.ArgumentParser(description="Transcribe song lyrics.")
    parser.add_argument("songs", nargs="+", type=Path, help="audio files (mp3, wav, flac, m4a, ...)")
    parser.add_argument("--model", default=DEFAULT_MODEL, help=f"Whisper model (default: {DEFAULT_MODEL})")
    parser.add_argument("--separate", action=argparse.BooleanOptionalAction, default=DEFAULT_SEPARATE,
                        help="vocal separation (default: %(default)s)")
    parser.add_argument("--vad", action=argparse.BooleanOptionalAction, default=DEFAULT_VAD,
                        help="voice activity detection (default: %(default)s)")
    parser.add_argument("--prompt", help="hint text for Whisper, e.g. artist names or slang")
    parser.add_argument("--out", type=Path, default=Path("outputs"), help="output folder (default: outputs)")
    args = parser.parse_args()

    for song in args.songs:
        print(f"Transcribing {song.name} ...")
        result = transcribe_song(
            song,
            model_name=args.model,
            separate=args.separate,
            vad=args.vad,
            prompt=args.prompt,
            word_timestamps=True,
        )
        lines = to_lines(result.segments)
        paths = write_all(lines, args.out / song.stem)
        print("\n".join(line.text for line in lines))
        print(
            f"\nDone in {result.separate_seconds + result.asr_seconds:.0f}s "
            f"(vocal separation {result.separate_seconds:.0f}s, transcription {result.asr_seconds:.0f}s)."
        )
        print("Saved:", ", ".join(str(p) for p in paths), "\n")


if __name__ == "__main__":
    main()
