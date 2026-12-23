# Lyrics Transcriber

Turns a song into time-synced lyrics: plain text, synced lyrics (`.lrc`) and subtitles (`.srt`).
It does two jobs:

1. **Transcribe**: work out the lyrics of a song nobody has written down, with timings.
2. **Sync**: if the lyrics are already known (e.g. from the label), just add exact timings.

Both are measured on the two things that matter for synced lyrics: **are the words right**
(accuracy) and **are they at the right moment** (timing).

## How it works (the simple version)

```
             1. Vocal separation    2. Whisper           3. Forced aligner     4. Clean-up
 song.mp3 ──► (Demucs: keep only ──► (speech-to-text: ──► (fix each word's  ──► (drop words heard ──► lyrics
               the vocals)            what is sung)        timing)               in silent parts)     .txt/.lrc/.srt
```

1. **Vocal separation (Demucs).** Speech recognition models were trained mostly on people
   talking, not singing over loud music. Demucs splits a song into vocals, drums, bass and
   other instruments. We keep only the vocals, so Whisper hears the singer without the band.
2. **Whisper** (OpenAI's speech recognition model) turns the vocals into words. It comes in
   several sizes; bigger is usually more accurate but slower. We run it with
   [faster-whisper](https://github.com/SYSTRAN/faster-whisper), which is several times
   faster than the original on a normal laptop CPU.
3. **Forced aligner.** Whisper is good at *what* is sung but only roughly knows *when*.
   A forced aligner answers a narrower question: "these are the words, exactly where are
   they in the audio?" It uses a second model (MMS_FA, a wav2vec2 model from Meta) that
   listens for individual letter sounds every 20 ms, close to listening for phonemes, and
   lines the words up with them. This roughly halves the timing error (see [Results](#results)).
4. **Clean-up.** Whisper always wants to output text, so during intros, solos and outros it
   sometimes "hears" words in the instruments. Words where the separated vocals are almost
   silent are dropped.

**Syncing known lyrics** skips the guessing: Whisper still transcribes the song, and every
stretch of 3+ words it hears exactly as in the lyrics pins those lyrics to that moment.
The aligner then places the remaining lyrics between the pins. Without the pins, the aligner
occasionally loses its place on a hard song and everything after is seconds off.

There's also an optional step that's **off by default**: **voice activity detection (VAD)**,
a small model that skips the parts with no voice. It was built for speech and often doesn't
recognise singing, so it cuts out real lyrics (see [Results](#results)).

## How we measure

You can't improve what you don't measure, so the project has two benchmarks, run on test
songs where the correct answer is known.

**1. Accuracy: word error rate (WER)** (`benchmark.py`). The number of wrong, missing or
extra words, divided by the number of words in the real lyrics. **0% is perfect, lower is
better.** 20% WER means roughly 1 in 5 words is wrong.

Before scoring, both texts are cleaned up (lowercase, no punctuation, no `[Chorus]` labels)
so only real word mistakes count. Written lyrics often don't match what's sung word for word,
so the real lyrics are also expanded to what's actually sung: label lines like
`Verse 1 (Artist)` or `Hook:` are dropped, a label on its own later in the song (`(Hook)`)
is replaced by that section's text, and repeats like `(2X)` are written out. Without this,
a model that correctly transcribed a repeated chorus would be penalised (one rap song went
from 65% to 16% WER once its `(#HOOKx2)` markers were expanded).

**2. Timing** (`timing_benchmark.py`). For every word heard correctly, how far its start
time is from the start time labelled by a person:

- **median error**: the typical word's error, in seconds
- **within 0.3 s**: share of words close enough to look right on screen (0.3 s is the usual
  threshold in lyrics-alignment research)
- **line starts within 1 s**: what a synced-lyrics player shows
- **phantom words**: words output where nobody is singing (intros, solos, outros), per
  minute of instrumental

### Test songs

- **JamendoLyrics** (`data/jamendolyrics/`): a public research dataset of Creative Commons
  songs whose lyrics, *and the start and end time of every word*, were checked by hand. We
  use its 20 English songs: pop, rock, hip-hop, R&B, reggae, metal, electronic, blues and
  indie. From [github.com/f90/jamendolyrics](https://github.com/f90/jamendolyrics).
- **Nightcore** (generated in `cache/nightcore/`): the same 20 songs made "nightcore",
  25% faster and higher pitched, with the labelled times scaled to match.
- **Long intro** (generated in `cache/long_intro/`): the same 20 songs with a 45-second
  instrumental intro added in front, built from each song's own parts where nobody sings.
  Tests whether Whisper "hears" lyrics in long intros.
- **Rap** (`data/my_songs/Rap/`): 19 English rap songs from Jamendo, with lyrics uploaded by
  the artists and Creative Commons licences (credits in `CREDITS.csv`). Fetched with
  `fetch_jamendo_rap.py` (needs a free [Jamendo developer](https://developer.jamendo.com) key).
  2 more were excluded because their lyrics end with "Hook till fade", so what's really sung
  can't be known (`data/my_songs/_excluded/`).
- **Hard songs** (`data/hard_songs/`): a hand-checked set of commercial songs ordered from
  easy to hard (pop, hip-hop, nightcore, long intros, Afrobeats), with line timings in
  `.lrc` files. See [data/hard_songs/README.md](data/hard_songs/README.md).
- **Your own songs** (`data/my_songs/<genre>/`): any other songs with lyrics, scored on
  accuracy only. See [data/my_songs/README.md](data/my_songs/README.md).

Mumble rap is out of scope: it's too niche to be worth optimising for.

## Results

All tested on a laptop CPU (Intel Core Ultra 7 155H, no Nvidia GPU).

### Accuracy: which model and settings?

On the 20 English JamendoLyrics songs (5,693 words).
Full table: [results/leaderboard_jamendo.md](results/leaderboard_jamendo.md).

**Winner: `large-v3-turbo` + vocal separation, no VAD: 23.2% WER**, about 23 word mistakes
per 100 words of real lyrics, in about 66 s per 3-minute song (plus ~2 min of vocal
separation the first time).

**Which pre-processing helps?** (all with `large-v3-turbo`)

| Vocal separation | VAD | WER | Missing words | What happened |
|---|---|---|---|---|
| **yes** | **no** | **23.2%** | 290 | best |
| no | no | 28.5% (25.4% with word timings on) | 406 | the band drowns out some words |
| yes | yes | 30.5% | 1,041 | VAD cut out sung parts |
| no | yes | 80.1% | 4,306 | VAD didn't recognise singing over the music at all |

**Which model?** (all with vocal separation, no VAD)

| Model | Size | WER | Time per 3-min song |
|---|---|---|---|
| **large-v3-turbo** | 809M parameters | **23.2%** | 66 s |
| large-v3 | 1.55B | 25.5% | 125 s |
| medium.en | 769M | 26.2% | 85 s |
| small.en | 244M | 31.2% | 38 s |
| distil-large-v3 | 756M | 32.6% | 69 s |

### Timing

On the same 20 songs, against the hand-labelled time of every word.
Full table: [results/timing_jamendo.md](results/timing_jamendo.md).

| Method | WER | Median error | Words within 0.3 s | Line starts within 1 s | Phantom words per instrumental min |
|---|---|---|---|---|---|
| Whisper on the full mix, its own timings | 25.4% | 0.09 s | 83% | 90% | 4.7 |
| Whisper on the vocals, its own timings | 23.3% | 0.10 s | 82% | 85% | 3.6 |
| Whisper on the vocals + forced aligner | 23.3% | **0.04 s** | **92%** | **93%** | 3.2 |
| **+ quiet-word clean-up (the default)** | **22.8%** | **0.04 s** | **92%** | **93%** | **1.6** |
| Known lyrics, synced in one go | (given) | 0.04 s | 82% | 85% | 12.8 |
| **Known lyrics, pinned to Whisper's words** | (given) | 0.04 s | **88%** | **91%** | 5.2 |

**Songs from easy to hard** (default settings). These 20 hand-labelled songs already cover
easy to hard: from 4% WER on a clearly sung pop song to 67% on a rock song. Timing stays good even on the hard ones: on every song, at least 79% of
correctly heard words start within 0.3 s, so the hard part is *hearing* the words, not
placing them. Per-song details: [results/timing_per_song_jamendo.csv](results/timing_per_song_jamendo.csv).

| # | Song | Genre | WER | Words within 0.3 s |
|---|---|---|---|---|
| 1 | Explosive ear candy - Like The Sun | Pop | 3.8% | 94% |
| 2 | Slingshot miracle - Whistler | Blues | 9.9% | 99% |
| 3 | Cortez - Feel (Stripped) | Pop | 11.0% | 91% |
| 4 | Jason Miller - Crowdpleaser | Hip-Hop | 11.9% | 97% |
| 5 | Lower Loveday - Is It Right? | Indie | 12.3% | 91% |
| 6 | LUNABLIND - Vision | Pop | 12.8% | 94% |
| 7 | The.Madpix.Project - One Way Street | Electronic | 13.7% | 93% |
| 8 | Quentin Hannappe - Keep On | Pop | 13.7% | 97% |
| 9 | KINEMATIC - Peyote | Rock | 18.4% | 94% |
| 10 | Tom Orlando - The One (feat Tina G) | RNB | 19.3% | 93% |
| 11 | Colour Out - Falling Star | Rock | 19.6% | 98% |
| 12 | HILA - Give Me The Same | Pop | 19.9% | 97% |
| 13 | Rxbyn - Bad Side | RNB | 23.4% | 92% |
| 14 | Ridgway - Fire Inside | Reggae | 24.3% | 80% |
| 15 | Pure Mids - The Leader | Indie | 28.9% | 87% |
| 16 | The RINN - Voices | Metal | 36.5% | 99% |
| 17 | Wordsmith - The statement | Hip-Hop | 37.2% | 79% |
| 18 | Moon I mean - Wrong Concept | Reggae | 38.2% | 91% |
| 19 | Songwriterz - Back In Time | Pop | 41.2% | 83% |
| 20 | Avercage - Embers | Rock | 67.2% | 89% |

**Nightcore** (the same 20 songs, 25% faster and higher pitched).
Full table: [results/timing_nightcore.md](results/timing_nightcore.md).

| Method | WER | Median error | Words within 0.3 s | Line starts within 1 s | Phantom words per instrumental min |
|---|---|---|---|---|---|
| Whisper on the full mix, its own timings | 28.7% | 0.07 s | 85% | 94% | 4.6 |
| Whisper on the vocals, its own timings | 28.8% | 0.07 s | 85% | 94% | 6.4 |
| **Whisper on the vocals + forced aligner + quiet-word clean-up (the default)** | **28.3%** | **0.03 s** | **87%** | 93% | **3.3** |
| Known lyrics, pinned to Whisper's words | (given) | 0.04 s | 80% | 88% | 6.4 |

Nightcore costs about 5 points of WER (23% → 28%): Whisper mishears more of the sped-up,
high-pitched singing. Timing holds up well. The forced aligner helps less than on normal
songs, probably because it was trained on speech at normal speed, but it still gives the
most precise word times.

**Long intros** (the same 20 songs with 45 seconds of instrumental added in front, built from
each song's own parts where nobody sings). Does Whisper "hear" lyrics in a long intro?
Full table: [results/timing_longintro.md](results/timing_longintro.md).

| Method | Songs with words in the intro | Words in all 20 intros | WER |
|---|---|---|---|
| Whisper on the full mix, no clean-up | 20 of 20 | 180 | 29.1% |
| Whisper on the vocals, no clean-up | 19 of 20 | 128 | 25.9% |
| **+ forced aligner + quiet-word clean-up (the default)** | **5 of 20** | **63** | **24.4%** |
| Known lyrics, pinned to Whisper's words | 6 of 20 | 21 | (given) |

Without clean-up, Whisper writes something in almost every long intro, 6-7 words on average.
The clean-up leaves words in 5 songs. About three quarters of those words are one song's long
"do-do-do ...", which could be real backing vocals that the dataset doesn't label, or Whisper
looping: we haven't confirmed which by ear. In two other songs ("oh, oh, oh" and "the time of
day") Whisper hears vocals in the same parts of the original song too, so those may be real.
The last two are a lone "Thank you", a phrase Whisper is known to invent. The phrase clean-up
drops "thank you for listening", but keeps a lone "thank you" because it could be a real
lyric. With the long intro, WER goes from 22.8% to 24.4%, and timing is nearly as good (90%
of words within 0.3 s instead of 92%).

### Rap

The top 3 models on 19 English rap songs (10,000+ words), with vocal separation and no VAD.
Full table: [results/leaderboard_mine.md](results/leaderboard_mine.md).

| Model | WER, all 19 songs | WER, 14 songs with reliable lyrics | Time per 3-min song |
|---|---|---|---|
| **large-v3-turbo** | **31.4%** | **23.0%** | 72 s |
| large-v3 | 32.2% | 22.7% | 216 s |
| medium.en | 39.0% | 30.3% | 155 s |

**"Reliable lyrics"** means songs where what the models hear is about as long as the
written lyrics (80-125%). For the other 5 songs, all three models transcribed 25-55% more
words than the lyrics contain, which almost always means the written lyrics leave out
repeated parts. Those scores say more about the lyrics than about the models.

With word timings on, `large-v3-turbo` gets 32.7% on all 19 songs.

### Experiments that didn't help

- **Hotwords** (giving Whisper the artist and song title as likely words): **32.7% WER vs
  23.3% without**, mostly from extra words (639 vs 267). On one song Whisper got stuck
  repeating a syllable over and over ("doo doo doo ..."), and it wrote the artist and
  title into the lyrics where they aren't sung. Hotwords are left off.
- **A cleaner vocal separator** (`htdemucs_ft`, a fine-tuned Demucs that runs 4 models
  instead of 1): **23.7% WER vs 23.3%** with the normal `htdemucs`, and separation took
  about 4x as long (≈8 minutes per song instead of ≈2 on this laptop). Cleaner-sounding
  vocals didn't make Whisper hear more words. The normal separator stays the default.
  Timing was the same too (92% of words within 0.3 s, 94% vs 93% of lines within 1 s).

### What we learned

- **Vocal separation helps accuracy, but how much depends on the setup**: 25.4% → 23.3% WER
  with word timings on (what `transcribe.py` uses), 28.5% → 23.2% with them off. That swing
  also means differences of a point or two between settings shouldn't be over-read.
- **Vocal separation and timing: it depends what does the timing.** Whisper's *own* line
  timings are a bit better on the full mix (90% vs 85% of lines within 1 s), so "Whisper +
  Demucs aligns worse than Whisper alone" is true for Whisper's built-in timings. With the
  forced aligner doing the timing, the vocals win on both metrics (93% of lines, 23.3% vs
  25.4% WER).
- **A forced aligner fixes timing.** It more than halves the typical error (0.10 s → 0.04 s) and
  puts 92% of correctly heard words within 0.3 s, at a cost of about 1 minute per song.
- **Whisper does hear words in the instruments**, about 3-5 per minute of instrumental.
  Dropping words where the separated vocals are silent halves that and also slightly
  improves WER (23.3% → 22.8%), so it's on by default.
- **Known lyrics sync best when pinned to what Whisper hears.** Syncing in one go is
  extremely precise on most songs (median 0.04 s) but drifts badly on a few (reggae, rock
  with long instrumentals). Pinning fixes most of that drift (lines within 1 s: 85% → 91%).
- **Long intros:** without clean-up Whisper writes something in 19 of 20 long intros; with
  it, 5 of 20, and some of what's left may be real backing vocals.
- **Hard songs are hard to *hear*, not to time.** WER ranges from 4% to 67% across the 20
  songs, but on every song at least 79% of correctly heard words are within 0.3 s.
- **Nightcore** costs about 5 points of WER (23% → 28%); timing holds up.
- **Giving Whisper the artist and title (hotwords) backfires** (23.3% → 32.7% WER): it
  loops and writes the title into the lyrics.
- **A cleaner but 4x slower vocal separator (`htdemucs_ft`) doesn't help** (23.7% vs 23.3%).
- **VAD hurts on music.** It's built for speech, so it skips singing. Turned off.
- **Bigger isn't always better.** `large-v3-turbo` beat the larger `large-v3` while being
  twice as fast. `distil-large-v3` invented the most words that weren't there.
- **Hardest genres:** rock, metal and reggae (31-36% WER), especially strongly accented
  singing over distorted guitars. With only 1-3 songs per genre, these are hints.

## Next steps

1. **Fill the hard-song test set** in `data/hard_songs/` (about 15 songs, easy to hard) and
   run both benchmarks on it: it's the closest thing to the songs Yuusic actually handles.
2. **LLM post-correction**: have a language model fix obvious mishearings using the context
   of the whole song.
3. **Fine-tuning** `large-v3-turbo` on sung lyrics, on an Nvidia GPU. See the brief in
   [GPU_GUIDE.md](GPU_GUIDE.md#optional-fine-tuning). Only worth it if the hard songs show a
   ceiling that the steps above don't fix.

## Setup

Needs Python 3.11+ (built with 3.13) on Windows, macOS or Linux. No GPU needed; an Nvidia
GPU should be much faster (not measured yet): see [GPU_GUIDE.md](GPU_GUIDE.md).

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows. On macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

Models download automatically the first time they're used (about 1.6 GB for
`large-v3-turbo`, 1.2 GB for the aligner, 80 MB for Demucs).

## Usage

**Transcribe a song:**

```bash
python transcribe.py "path/to/song.mp3"
```

This prints the lyrics and saves `outputs/<song>.txt`, `.lrc` and `.srt`. It takes about
4-5 minutes per song on a laptop CPU the first time (vocal separation is saved in
`cache/vocals/`, so repeats are faster). Useful options:

| Option | What it does |
|---|---|
| `--model large-v3` | use a different Whisper model |
| `--prompt "Travis Scott, La Flame"` | give Whisper hints such as names or slang |
| `--align off` | skip the forced aligner (faster, less precise timing) |
| `--filters` | turn off the clean-up (or list the filters to use) |
| `--no-separate` | skip vocal separation (faster, less accurate) |
| `--vad` | turn on voice detection (off by default; it hurt accuracy in testing) |

**Sync lyrics you already have:**

```bash
python transcribe.py "path/to/song.mp3" --lyrics "path/to/lyrics.txt"
```

The lyrics file is plain text, one line per sung line. Section labels like `[Chorus]` and
repeats like `(x2)` are handled. Add `--no-anchor` to skip the transcription and sync in
one go (about 1 minute instead of 3, but it can drift on hard songs).

**Run the benchmarks:**

```bash
python benchmark.py --limit 2                       # quick check that everything works
python benchmark.py --sources jamendo --words       # accuracy (WER), saving word timings
python timing_benchmark.py --sources jamendo        # timing, incl. aligner and clean-up
python find_best_model.py                           # full model search (3-5 hours on a CPU)
python -m unittest discover tests                   # check the scoring code (a few seconds)
```

`benchmark.py` options: `--models`, `--separate on off`, `--vad on off`, `--prompt`,
`--hotwords title` (give Whisper the artist and title), `--separator htdemucs_ft`
(cleaner, slower vocal separation) and `--sources jamendo nightcore longintro mine hard`.
Every transcription is saved in `results/runs/`, so re-running only does new work, and the
tables in `results/` are rebuilt from all saved runs each time. On Windows,
`run_timing.ps1` runs all the timing experiments in a row and logs to `logs/timing.log`.

**Add hard songs:** put the audio in `data/hard_songs/<category>/Artist - Title.mp3`, then
`python fetch_lrc.py` downloads line-synced lyrics for them. Check the timings by ear; see
[data/hard_songs/README.md](data/hard_songs/README.md).

## Project layout

```
transcribe.py              command: transcribe songs, or sync known lyrics
benchmark.py               command: accuracy (WER) of chosen models/settings on the test songs
timing_benchmark.py        command: timing of words on songs with labelled times
find_best_model.py         command: run the full model search automatically
fetch_jamendo_rap.py       command: find and download Creative Commons rap songs with lyrics
fetch_lrc.py               command: download line-synced lyrics for data/hard_songs/
check_gpu.py               command: check that an Nvidia GPU is set up (see GPU_GUIDE.md)
run_timing.ps1             Windows: run all timing experiments in a row
lyrics_transcriber/
  separate.py              step 1: vocal separation (Demucs), cached in cache/vocals/
  asr.py                   step 2: Whisper (and optional VAD)
  align.py                 step 3: forced aligner; also syncs known lyrics
  postprocess.py           step 4: clean-up filters
  pipeline.py              joins the steps; holds the default (best) settings
  formats.py               writes .txt / .lrc / .srt
  text.py                  text clean-up, lyrics expansion and word error rate
  timing.py                timing scores
  testset.py               loads the test songs
  device.py                uses an Nvidia GPU if there is one
  keep_awake.py            stops the laptop sleeping during long runs
data/                      test songs
results/                   leaderboards, timing tables and saved transcriptions
tests/                     checks that the scoring code gives the right answers
```

## Glossary

- **ASR**: automatic speech recognition, turning speech audio into text.
- **Whisper**: OpenAI's open-source ASR model family.
- **WER**: word error rate, the main accuracy score. Lower is better.
- **Vocal separation / source separation**: splitting a mixed song into its parts.
- **Forced alignment**: given audio and its words, finding when each word is said or sung.
- **Phoneme**: the smallest unit of sound in speech (the "k" in "cat"). The aligner listens
  for letters, which works much the same way.
- **Onset error**: how far a word's predicted start time is from the real one.
- **VAD**: voice activity detection, finding where someone is singing or speaking.
- **Hallucination / phantom words**: the model outputs words that aren't in the audio.
- **Hotwords**: words given to Whisper in advance to listen out for (e.g. the artist name).
- **Nightcore**: a song sped up and pitched up, popular on streaming platforms.
- **Fine-tuning**: continuing to train an existing model on new data (for example, sung
  lyrics) so it gets better at that kind of audio.
