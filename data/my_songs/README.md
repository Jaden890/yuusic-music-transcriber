# Your own test songs

Put songs here to test the transcriber's accuracy on the genres you care about (rap,
experimental, ...). One folder per genre; the folder name becomes the genre in the results.
For songs with line timings (to test timing too), use `data/hard_songs/` instead.

```
data/my_songs/
  Rap/
    Song Name.mp3
    Song Name.txt      <- the correct lyrics, same name as the audio file
  Experimental/
    Another Song.mp3
    Another Song.txt
```

- Audio: mp3, wav, flac, m4a, ogg or opus.
- Lyrics: a plain text file. Section labels like `[Chorus]`, capitals and punctuation are
  ignored when scoring, so lyrics copied from a lyrics site are fine. Make sure repeated
  choruses are written out in full, since the transcriber hears every repeat.
- Repeats written as `(2X)` / `x2` at the end of a stanza, and label lines like
  `Verse 1 (Artist)` or `Hook:`, are handled automatically. But if the lyrics skip whole
  sections (e.g. "Hook > Bridge > Hook till fade"), write them out or the score will be wrong.
- Songs whose lyrics turn out to be unreliable can be moved to a folder starting with `_`
  (e.g. `_excluded/`). They're kept but not tested.
- These files are ignored by git, so copyrighted songs don't end up in the repository.
