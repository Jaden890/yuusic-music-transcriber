"""Get time-synced lyrics (.lrc) for the songs in data/hard_songs/ from LRCLIB.

LRCLIB (lrclib.net) is a free, open database of synced lyrics, timed line by line by its
users. Name your audio files "Artist - Title.mp3" and run:

  python fetch_lrc.py

Each song without a .lrc file gets one next to it. Always listen through and fix the
timings that are off (any text editor works; the format is "[mm:ss.xx]lyric line"),
because these files are the answer key the transcriber is scored against.
"""
import json
import time
import urllib.parse
import urllib.request

from faster_whisper.audio import decode_audio

from lyrics_transcriber.testset import AUDIO_EXTENSIONS, HARD_SONGS_DIR

API = "https://lrclib.net/api"
HEADERS = {"User-Agent": "lyrics-transcriber-benchmark"}


def _get(url: str):
    req = urllib.request.Request(url, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


def find_synced(artist: str, title: str, duration: float) -> str | None:
    q = urllib.parse.urlencode({"artist_name": artist, "track_name": title, "duration": round(duration)})
    hit = _get(f"{API}/get?{q}")
    if hit and hit.get("syncedLyrics"):
        return hit["syncedLyrics"]
    # No exact match: search, and take the synced result closest in length to our file.
    results = _get(f"{API}/search?{urllib.parse.urlencode({'q': f'{artist} {title}'})}") or []
    results = [r for r in results if r.get("syncedLyrics") and r.get("duration")]
    results.sort(key=lambda r: abs(r["duration"] - duration))
    if results and abs(results[0]["duration"] - duration) <= 5:
        return results[0]["syncedLyrics"]
    return None


def main():
    songs = [a for a in sorted(HARD_SONGS_DIR.glob("*/*")) if a.suffix.lower() in AUDIO_EXTENSIONS]
    if not songs:
        raise SystemExit(f"No songs in {HARD_SONGS_DIR}. See data/hard_songs/README.md.")
    for audio in songs:
        lrc = audio.with_suffix(".lrc")
        if lrc.exists():
            print(f"  {audio.name}: already has lyrics")
            continue
        artist, sep, title = audio.stem.partition(" - ")
        if not sep:
            print(f"  ! {audio.name}: name it 'Artist - Title{audio.suffix}' so it can be looked up")
            continue
        duration = len(decode_audio(str(audio), sampling_rate=16000)) / 16000
        synced = find_synced(artist.strip(), title.strip(), duration)
        if synced:
            lrc.write_text(synced.strip() + "\n", encoding="utf-8")
            print(f"  {audio.name}: saved {lrc.name} (check the timings!)")
        else:
            print(f"  ! {audio.name}: no synced lyrics found; add a .lrc file by hand")
        time.sleep(1)  # be gentle with a free service


if __name__ == "__main__":
    main()
