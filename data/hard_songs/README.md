# Hard songs (hand-checked test set)

A small set of hard songs, ordered from easy to hard, used to score both key metrics:

1. **Transcription accuracy**: are the words right? (word error rate)
2. **Alignment**: is each line at the right time? (how many seconds off each line starts)

One folder per category. Name each song `Artist - Title`, with a `.lrc` file next to it:

```
data/hard_songs/
  1 Pop/
    Artist - Title.mp3
    Artist - Title.lrc     <- the lyrics, with the start time of every line
  2 Hip-hop/
  3 Nightcore/
  4 Long intro/
  5 Afrobeats/
```

## Getting the .lrc files

1. Put the audio files in their folders, named `Artist - Title.mp3` (mp3, wav, flac, m4a,
   ogg or opus).
2. Run `python fetch_lrc.py`. It downloads line-synced lyrics from LRCLIB, a free
   community database, for every song that doesn't have a `.lrc` yet.
3. **Check every file by listening.** Community timings are sometimes off by a second or
   belong to a different version of the song (radio edit, sped-up version). These files are
   the answer key, so they need to be right. The format is one line per sung line:

   ```
   [00:12.50]first line of the song
   [00:15.80]second line
   ```

   A line sung twice can be written twice, or once with two times: `[00:30.00][01:30.00]chorus line`.

If LRCLIB has nothing, write the `.lrc` by hand: play the song, note when each line starts.
For songs with a lot of repeated sections, this takes about 15 minutes per song.

## Running the tests

```bash
python benchmark.py --sources hard --separate on off --words   # transcribe (WER)
python timing_benchmark.py --sources hard                       # timing
```

Results go to `results/leaderboard_hard.md` and `results/timing_hard.md`.

The audio and lyrics files here are ignored by git, so copyrighted songs and lyrics never
end up in the repository.
