"""The test songs: audio files paired with their correct lyrics.

Two sources:
  - jamendo: the 20 English songs from the public JamendoLyrics dataset (data/jamendolyrics)
  - mine:    your own songs in data/my_songs/<genre>/<song>.mp3 with <song>.txt next to it
"""
import csv
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JAMENDO_DIR = ROOT / "data" / "jamendolyrics"
MY_SONGS_DIR = ROOT / "data" / "my_songs"
AUDIO_EXTENSIONS = {".mp3", ".wav", ".flac", ".m4a", ".ogg", ".opus"}


@dataclass
class Song:
    name: str
    audio: Path
    lyrics_file: Path
    genre: str
    source: str

    @property
    def lyrics(self) -> str:
        return self.lyrics_file.read_text(encoding="utf-8")


def jamendo_songs() -> list[Song]:
    csv_path = JAMENDO_DIR / "JamendoLyrics.csv"
    if not csv_path.exists():
        return []
    songs = []
    with open(csv_path, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            if row["Language"] != "English":
                continue
            audio = JAMENDO_DIR / "mp3" / row["Filepath"]
            lyrics = JAMENDO_DIR / "lyrics" / f"{audio.stem}.txt"
            if audio.exists() and lyrics.exists():
                songs.append(Song(audio.stem, audio, lyrics, row["Genre"], "jamendo"))
    return songs


def my_songs() -> list[Song]:
    songs = []
    for audio in sorted(MY_SONGS_DIR.glob("*/*")):
        # Folders starting with "_" (like _excluded) are kept but not tested.
        if audio.suffix.lower() not in AUDIO_EXTENSIONS or audio.parent.name.startswith("_"):
            continue
        lyrics = audio.with_suffix(".txt")
        if not lyrics.exists():
            print(f"  ! skipping {audio.name}: no lyrics file {lyrics.name} next to it")
            continue
        songs.append(Song(audio.stem, audio, lyrics, audio.parent.name, "mine"))
    return songs


def load(sources: list[str]) -> list[Song]:
    songs = []
    if "jamendo" in sources:
        songs += jamendo_songs()
    if "mine" in sources:
        songs += my_songs()
    return songs
