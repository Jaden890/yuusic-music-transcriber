# Lyrics Transcriber

Turns a song into its lyrics: plain text, synced lyrics (`.lrc`) and subtitles (`.srt`).
The goal is high accuracy across many genres, including hard ones like rap and mumble rap.

## How it works (the simple version)

```
 song.mp3 ──► 1. Vocal separation ──► 2. Whisper large-v3-turbo ──► lyrics (.txt / .lrc / .srt)
              (Demucs: remove the       (speech-to-text model)
               drums, bass, etc.)
```

1. **Vocal separation (Demucs).** Speech recognition models were trained mostly on people
   talking, not singing over loud music. Demucs is a model that splits a song into vocals,
   drums, bass and other instruments. We keep only the vocals, so Whisper hears the singer
   without the band.
2. **Whisper.** OpenAI's Whisper is a speech recognition (ASR) model: audio in, text out.
   It comes in several sizes. Bigger models are usually more accurate but slower. We run
   them with [faster-whisper](https://github.com/SYSTRAN/faster-whisper), which is several
   times faster than the original on a normal laptop CPU.

There's also an optional step, **voice activity detection (VAD)**: a small model that
finds where someone is speaking and skips the rest, to stop Whisper from inventing words
during instrumentals. It's **off by default**, because the benchmark showed it hurts on music:
it was trained on speech, so it often doesn't recognise singing and cuts it out
(see [Results](#results)).

## How we pick the best model

You can't improve what you don't measure, so the project has a **benchmark**:

- A **test set** of songs where we know the correct lyrics.
- Each model/setting transcribes every test song.
- We score each transcription with **word error rate (WER)**: the number of wrong, missing
  or extra words, divided by the number of words in the real lyrics.
  **0% is perfect, lower is better.** 20% WER means roughly 1 in 5 words is wrong.
- The results go into a ranked table for each test set:
  [results/leaderboard_jamendo.md](results/leaderboard_jamendo.md) and
  [results/leaderboard_mine.md](results/leaderboard_mine.md) (your own songs).

Before scoring, both texts are cleaned up (lowercase, no punctuation, no `[Chorus]` labels)
so that only real word mistakes count. Written lyrics often don't match what's sung word for
word, so the real lyrics are also expanded to what's actually sung:

- label lines like `Verse 1 (Artist)`, `Hook:` or `(Chorus)` are dropped;
- a label on its own later in the song (e.g. `(Hook)`) means "sing the hook again", so the
  hook's text is filled in;
- repeats like `(2X)` or `x3` are written out.

Without this, a model that correctly transcribed a repeated chorus would be penalised for
"extra words" (one rap song went from 65% to 16% WER once its `(#HOOKx2)` markers were expanded).

### Test songs

- **JamendoLyrics** (in `data/jamendolyrics/`): a public research dataset of songs with
  checked lyrics, released under Creative Commons licences. We use its 20 English songs,
  which cover pop, rock, hip-hop, R&B, reggae, metal, electronic, blues and indie.
  Downloaded from [github.com/f90/jamendolyrics](https://github.com/f90/jamendolyrics).
- **Rap** (in `data/my_songs/Rap/`): 19 English rap songs from Jamendo, with lyrics
  uploaded by the artists and Creative Commons licences (credits in `CREDITS.csv`).
  Fetched with `fetch_jamendo_rap.py`, which scans Jamendo's catalogue for English rap with
  complete-looking lyrics (needs a free [Jamendo developer](https://developer.jamendo.com)
  key). 2 more were excluded because their lyrics end with "Hook till fade", so what's really
  sung can't be known (see `data/my_songs/_excluded/`).
- **Your own songs** (in `data/my_songs/<genre>/`): add anything else, especially mumble
  rap and experimental music. See [data/my_songs/README.md](data/my_songs/README.md).

## Results

Tested on the 20 English JamendoLyrics songs (5,693 words) on a laptop CPU
(Intel Core Ultra 7 155H, no GPU). Full table: [results/leaderboard_jamendo.md](results/leaderboard_jamendo.md).

**Winner: `large-v3-turbo` + vocal separation, no VAD: 23.2% WER**, i.e. about 23 word
mistakes per 100 words of real lyrics. It takes about 66 s to transcribe a 3-minute song,
plus ~2 min of vocal separation the first time.

**Stage 1: which pre-processing helps?** (all with `large-v3-turbo`)

| Vocal separation | VAD | WER | Missing words | What happened |
|---|---|---|---|---|
| **yes** | **no** | **23.2%** | 290 | best |
| no | no | 28.5% | 406 | the band drowns out some words |
| yes | yes | 30.5% | 1,041 | VAD cut out sung parts |
| no | yes | 80.1% | 4,306 | VAD didn't recognise singing over the music at all |

**Stage 2: which model is best?** (all with vocal separation, no VAD)

| Model | Size | WER | Time per 3-min song |
|---|---|---|---|
| **large-v3-turbo** | 809M parameters | **23.2%** | 66 s |
| large-v3 | 1.55B | 25.5% | 125 s |
| medium.en | 769M | 26.2% | 85 s |
| small.en | 244M | 31.2% | 38 s |
| distil-large-v3 | 756M | 32.6% | 69 s |

**What we learned**

- **Vocal separation is worth it**: 28.5% → 23.2% WER.
- **VAD hurts on music.** It's built for speech, so it skips singing. Turned off.
- **Bigger isn't always better.** `large-v3-turbo` beat the larger `large-v3` while being
  twice as fast. `distil-large-v3` invented the most words that weren't there (710 extra words).
- **Hardest songs:** rock, metal and reggae (31-36% WER), especially strongly accented
  singing over distorted guitars. Electronic and pop were easiest (14-18%).
  With only 1-3 songs per genre, these are hints rather than conclusions.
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

- **`large-v3-turbo` stays the winner.** It ties `large-v3` on rap (23.0% vs 22.7% on
  reliable songs, within noise) while being 3x faster.
- **Rap with clear lyrics is about as hard as other music** (23% vs 23.2% on JamendoLyrics),
  for this kind of independent rap: clearly delivered, dense verses.
- **Still not tested: mumble rap.** These songs are clearly enunciated; real mumble rap
  will be harder. It needs commercial songs that you add yourself.

## Next steps

1. **Add mumble rap and experimental songs** to `data/my_songs/` (5-10 each; see
   [data/my_songs/README.md](data/my_songs/README.md)), then run
   `python benchmark.py --sources mine` to score the winner on them.
2. **Try a better vocal separator**, e.g. Demucs `htdemucs_ft` (slower, cleaner vocals).
3. **Try prompts** with artist names and slang: `python benchmark.py --prompt "..."`.
4. **LLM post-correction**: have a language model fix obvious mishearings.
5. **Fine-tuning** `large-v3-turbo` on lyrics data, on a cloud GPU (e.g. Google Colab).
   The benchmark gives a fair before/after comparison.

## Setup

Needs Python 3.11+ (built with 3.13) on Windows, macOS or Linux. No GPU needed.

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows. On macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

Models download automatically the first time they're used (from about 0.5 GB for small
models up to 3 GB for `large-v3`).

## Usage

**Transcribe a song:**

```bash
python transcribe.py "path/to/song.mp3"
```

This prints the lyrics and saves `outputs/<song>.txt`, `.lrc` and `.srt`.
Useful options:

| Option | What it does |
|---|---|
| `--model large-v3` | use a different Whisper model |
| `--prompt "Travis Scott, La Flame"` | give Whisper hints such as names or slang |
| `--no-separate` | skip vocal separation (faster, less accurate) |
| `--vad` | turn on voice detection (off by default; it hurt accuracy in testing) |

Vocal separation takes about 2 minutes per song on a laptop CPU the first time; the
separated vocals are saved in `cache/vocals/`, so the same song is instant afterwards.

**Find the best model automatically:**

```bash
python find_best_model.py
```

Runs everything in two stages with no input needed (about 3-5 hours on a laptop CPU):

1. With the fast `large-v3-turbo` model, it tries vocal separation on/off and voice
   detection on/off, and keeps the most accurate combination.
2. With those settings, it compares Whisper models from `small.en` up to `large-v3`.

The winner is saved to `results/best_settings.json`, and `transcribe.py` uses it as its
default from then on. If two models are within 1 percentage point of WER of each other, the
faster one wins, because a model that's 4x slower for a barely noticeable gain isn't worth it.
On Windows, `run_search.ps1` runs the same thing and also saves the progress to
`logs/find_best.log`.

**Run the benchmark by hand** (to try specific settings):

```bash
python benchmark.py --limit 2                    # quick check that everything works
python benchmark.py --models large-v3-turbo --separate on off --vad on off
python benchmark.py --models small.en medium.en distil-large-v3 large-v3-turbo large-v3
```

Every transcription is saved in `results/runs/`, so re-running only does new work.
The leaderboard is rebuilt from all saved runs each time.

## Project layout

```
transcribe.py              command: transcribe songs
find_best_model.py         command: run the full model search automatically
benchmark.py               command: score chosen models/settings on the test songs
fetch_jamendo_rap.py       command: find and download Creative Commons rap songs with lyrics
run_rap.ps1                Windows: fetch the rap songs, then benchmark the top 3 models on them
lyrics_transcriber/
  separate.py              step 1: vocal separation (Demucs), cached in cache/vocals/
  asr.py                   steps 2+3: VAD + Whisper
  pipeline.py              joins the steps; holds the default (best) settings
  formats.py               writes .txt / .lrc / .srt
  text.py                  text clean-up and word error rate
  testset.py               loads the test songs
  keep_awake.py            stops the laptop sleeping during long runs
data/                      test songs
results/                   leaderboard and saved transcriptions
```

## Glossary

- **ASR**: automatic speech recognition, turning speech audio into text.
- **Whisper**: OpenAI's open-source ASR model family.
- **WER**: word error rate, the main accuracy score. Lower is better.
- **Vocal separation / source separation**: splitting a mixed song into its parts.
- **VAD**: voice activity detection, finding where someone is singing or speaking.
- **Hallucination**: the model outputs words that aren't in the audio.
- **Fine-tuning**: continuing to train an existing model on new data (for example, rap
  lyrics) so it gets better at that kind of audio.
