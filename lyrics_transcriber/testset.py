"""The test songs: audio files paired with their correct lyrics.

Sources:
  - jamendo:   the 20 English songs from the public JamendoLyrics dataset (data/jamendolyrics),
               with every word's start and end time labelled by hand
  - nightcore: the same 20 songs made "nightcore" (25% faster and higher pitched), with the
               labelled times scaled to match. Generated automatically in cache/nightcore/.
  - longintro: the same 20 songs with a 45-second instrumental intro added in front, built
               from the song's own parts where nobody sings. Tests whether the model "hears"
               lyrics in long intros. Generated automatically in cache/long_intro/.
  - mine:      your own songs in data/my_songs/<genre>/<song>.mp3 with <song>.txt next to it
  - hard:      hard songs with line timings, in data/hard_songs/<category>/<song>.mp3 with
               <song>.lrc next to it (see data/hard_songs/README.md)
"""
import csv
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import soundfile as sf

from . import timing

ROOT = Path(__file__).resolve().parent.parent
JAMENDO_DIR = ROOT / "data" / "jamendolyrics"
MY_SONGS_DIR = ROOT / "data" / "my_songs"
HARD_SONGS_DIR = ROOT / "data" / "hard_songs"
NIGHTCORE_DIR = ROOT / "cache" / "nightcore"
NIGHTCORE_SPEED = 1.25
LONG_INTRO_DIR = ROOT / "cache" / "long_intro"
LONG_INTRO_SECONDS = 45.0
AUDIO_EXTENSIONS = {".mp3", ".wav", ".flac", ".m4a", ".ogg", ".opus"}
SOURCES = ["jamendo", "nightcore", "longintro", "mine", "hard"]


@dataclass
class Song:
    name: str
    audio: Path
    lyrics_file: Path  # .txt, or .lrc (line-timed lyrics)
    genre: str
    source: str
    artist: str = ""
    title: str = ""
    jamendo_audio: Path | None = None  # original JamendoLyrics file, for its word timings
    time_scale: float = 1.0  # how much faster than the original (nightcore)
    time_offset: float = 0.0  # seconds of instrumental intro added in front (long-intro test)

    @property
    def lyrics(self) -> str:
        if self.lyrics_file.suffix.lower() == ".lrc":
            return timing.lrc_lyrics_text(self.lyrics_file)
        return self.lyrics_file.read_text(encoding="utf-8")

    def timing_reference(self) -> list[timing.TimedWord] | None:
        """Labelled word/line times, or None if this song has none."""
        if self.jamendo_audio:
            return timing.jamendo_reference(self.jamendo_audio, self.time_scale, self.time_offset)
        if self.lyrics_file.suffix.lower() == ".lrc":
            return timing.lrc_reference(self.lyrics_file)
        return None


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
                songs.append(Song(audio.stem, audio, lyrics, row["Genre"], "jamendo",
                                  row["Artist"], row["Title"], jamendo_audio=audio))
    return songs


def make_nightcore(audio: Path) -> Path:
    """A sped-up, pitched-up copy of a song, like nightcore edits: play the same samples faster."""
    out = NIGHTCORE_DIR / f"{audio.stem}.nightcore.wav"
    if not out.exists():
        from faster_whisper.audio import decode_audio

        left, right = decode_audio(str(audio), sampling_rate=44100, split_stereo=True)
        out.parent.mkdir(parents=True, exist_ok=True)
        sf.write(out, np.stack([left, right]).T, int(44100 * NIGHTCORE_SPEED))
    return out


def nightcore_songs() -> list[Song]:
    songs = []
    for s in jamendo_songs():
        songs.append(Song(f"{s.name} (nightcore)", make_nightcore(s.audio), s.lyrics_file, s.genre,
                          "nightcore", s.artist, s.title, jamendo_audio=s.audio, time_scale=NIGHTCORE_SPEED))
    return songs


def _instrumental_parts(ref: list[timing.TimedWord], duration: float, min_len: float = 2.0) -> list[tuple[float, float]]:
    """Stretches of the song where nobody sings (at least VOCAL_PAD away from any labelled word)."""
    parts, t = [], 0.0
    for w in sorted(ref, key=lambda w: w.start):
        s = w.start - timing.VOCAL_PAD
        if s - t >= min_len:
            parts.append((t, s))
        t = max(t, w.end + timing.VOCAL_PAD)
    if duration - t >= min_len:
        parts.append((t, duration))
    return parts


def make_long_intro(audio: Path, seconds: float = LONG_INTRO_SECONDS) -> Path | None:
    """The song with a long instrumental intro in front, made of its own vocal-free parts.

    Using the song's own instrumental parts keeps the sound realistic (same instruments, same
    mix). Parts are joined with short crossfades and repeated if needed. Returns None if the
    song has too little instrumental audio to build an intro from.
    """
    out = LONG_INTRO_DIR / f"{audio.stem}.longintro.wav"
    if out.exists():
        return out
    from faster_whisper.audio import decode_audio

    sr = 44100
    left, right = decode_audio(str(audio), sampling_rate=sr, split_stereo=True)
    song = np.stack([left, right]).T
    ref = timing.jamendo_reference(audio)
    parts = _instrumental_parts(ref, len(song) / sr) if ref else []
    if sum(e - s for s, e in parts) < 4.0:
        return None
    fade = int(0.05 * sr)
    ramp = np.linspace(0, 1, fade)[:, None]
    intro = np.zeros((0, 2), dtype=np.float32)
    while len(intro) < seconds * sr:
        for s, e in parts:
            piece = song[int(s * sr):int(e * sr)]
            if len(intro) >= fade:
                intro[-fade:] = intro[-fade:] * (1 - ramp) + piece[:fade] * ramp
                piece = piece[fade:]
            intro = np.concatenate([intro, piece])
    intro = intro[:int(seconds * sr)]
    intro[:sr] *= np.linspace(0, 1, sr)[:, None]  # fade in over the first second
    out.parent.mkdir(parents=True, exist_ok=True)
    sf.write(out, np.concatenate([intro, song]), sr)
    return out


def long_intro_songs() -> list[Song]:
    songs = []
    for s in jamendo_songs():
        audio = make_long_intro(s.audio)
        if audio:
            songs.append(Song(f"{s.name} (long intro)", audio, s.lyrics_file, s.genre, "longintro",
                              s.artist, s.title, jamendo_audio=s.audio, time_offset=LONG_INTRO_SECONDS))
    return songs


def _songs_in(folder: Path, source: str, lyrics_suffixes: tuple[str, ...]) -> list[Song]:
    songs = []
    for audio in sorted(folder.glob("*/*")):
        # Folders starting with "_" (like _excluded) are kept but not tested.
        if audio.suffix.lower() not in AUDIO_EXTENSIONS or audio.parent.name.startswith("_"):
            continue
        lyrics = next((audio.with_suffix(s) for s in lyrics_suffixes if audio.with_suffix(s).exists()), None)
        if lyrics is None:
            print(f"  ! skipping {audio.name}: no lyrics file ({' or '.join(lyrics_suffixes)}) next to it")
            continue
        artist, _, title = audio.stem.partition(" - ")
        songs.append(Song(audio.stem, audio, lyrics, audio.parent.name, source,
                          artist.strip() if title else "", (title or artist).strip()))
    return songs


def my_songs() -> list[Song]:
    return _songs_in(MY_SONGS_DIR, "mine", (".txt",))


def hard_songs() -> list[Song]:
    return _songs_in(HARD_SONGS_DIR, "hard", (".lrc", ".txt"))


def load(sources: list[str]) -> list[Song]:
    loaders = {"jamendo": jamendo_songs, "nightcore": nightcore_songs, "longintro": long_intro_songs,
               "mine": my_songs, "hard": hard_songs}
    return [song for source in sources for song in loaders[source]()]
