# Running on an Nvidia GPU

Everything in this project runs on a normal laptop CPU, but slowly: about 3 minutes per
song, and a full benchmark takes hours. An Nvidia GPU (e.g. an RTX 4060 / 5060 laptop
with 8 GB of VRAM) should make it much faster (not measured yet). The code uses the GPU automatically
when it's set up; nothing else changes.

This guide is written so that a person, or an AI coding assistant working on their
behalf, can follow it from start to finish. Each step has a check.

## What you need

- Windows 10/11 with an Nvidia GPU and an up-to-date Nvidia driver (check: `nvidia-smi`
  in a terminal prints the GPU name and a "CUDA Version" of 12.8 or higher)
- Python 3.11 or newer (built and tested with 3.13), and git
- About 15 GB free disk space (models, separated vocals, test songs)

## Setup

```bash
git clone https://github.com/Jaden890/yuusic-music-transcriber.git
cd yuusic-music-transcriber
python -m venv .venv
.venv\Scripts\activate
```

**1. Install the GPU versions of everything.**

```bash
pip install -r requirements-gpu.txt
```

This is `requirements.txt` with PyTorch swapped for its CUDA 12.8 build (about 3 GB).
That build works on RTX 50-series cards, and it includes the CUDA 12 files that Whisper's
GPU engine needs too, so nothing else from Nvidia has to be installed besides the driver.

**2. Don't also install `requirements.txt`**: it would swap PyTorch back to the CPU version.

**3. Check.**

```bash
python check_gpu.py
```

It should end with "All set: the transcriber will use the GPU." It tests the two halves
separately:

| Part | Used for | If it fails |
|---|---|---|
| PyTorch | vocal separation (Demucs), the forced aligner | `NOT USING THE GPU`: the CPU build got installed. Run `pip install --force-reinstall -r requirements-gpu.txt`. `no kernel image is available`: the PyTorch build doesn't support this GPU; it must be a CUDA 12.8 (or newer) build. |
| CTranslate2 | Whisper (faster-whisper) | `Could not load library cublas64_12.dll` or a `cudnn...64_9.dll`: PyTorch isn't the CUDA 12.8 build from `requirements-gpu.txt` (`lyrics_transcriber/device.py` points Whisper at PyTorch's CUDA files). Alternatively install NVIDIA's cuBLAS for CUDA 12 and cuDNN 9 for CUDA 12 and add their `bin` folders to `PATH`. The faster-whisper README's GPU section lists other ways. |

## Test data

The test songs aren't in the repository (copyright and size):

- **JamendoLyrics** (needed): download [github.com/f90/jamendolyrics](https://github.com/f90/jamendolyrics)
  (green "Code" button, "Download ZIP") and unzip it so that `data/jamendolyrics/JamendoLyrics.csv` exists.
- **Rap songs**: `python fetch_jamendo_rap.py --client-id YOUR_ID --target 21 --count 21 --download`
  with a free key from [developer.jamendo.com](https://developer.jamendo.com). Or copy
  `data/my_songs/` from the original computer.
- **Hard songs**: copy `data/hard_songs/` from the original computer (see its README).

## What to run

All commands skip work that's already done, so they're safe to stop and re-run.

```bash
python benchmark.py --limit 2 --words                              # 2-minute smoke test
python benchmark.py --sources jamendo mine --separate on off --words
python timing_benchmark.py --sources jamendo nightcore hard
```

Then the slower experiments that are impractical on a CPU:

```bash
# bigger model on everything
python benchmark.py --sources jamendo mine hard --models large-v3-turbo large-v3 --words
# cleaner vocal separation
python benchmark.py --sources jamendo mine hard --separator htdemucs_ft --words
```

Results land in `results/` (`leaderboard_*.md`, `timing_*.md`). Commit and push them, or
copy the `results/` folder back to the original computer.

## Optional: fine-tuning

Only worth doing if the benchmarks show Whisper has hit a ceiling that separation,
alignment and clean-up don't fix (see "Results" in the README). It's a project of its own.
This is the brief:

- **Goal**: fine-tune `large-v3-turbo` on sung lyrics so it makes fewer mistakes on
  music, without getting worse at timing.
- **Training data** (the hard part): pairs of (up to 30 s of vocals, the exact lyrics sung).
  Build them from songs with known lyrics and an open licence, e.g. Creative Commons songs
  from Jamendo (`fetch_jamendo_rap.py` shows how to find songs with lyrics; widen it to
  all genres). Separate the vocals (`get_vocals`), sync the lyrics with the forced aligner
  (`align.align_lyrics`), and cut at line boundaries into clips of 30 s or less. Aim for a
  few thousand clips. Only use songs whose licence allows it.
- **Never train on the test songs**: the 20 JamendoLyrics songs, the songs in
  `data/my_songs/` and `data/hard_songs/`, or other songs by the same artists. Otherwise
  the benchmark measures memory, not skill.
- **Method that fits in 8 GB of VRAM**: LoRA (train small adapter weights, not the whole
  model) with Hugging Face `transformers` + `peft`, float16, gradient checkpointing,
  batch size 4-8 with gradient accumulation. A few hours on an RTX 5060.
- **Use the result**: merge the LoRA weights, convert with
  `ct2-transformers-converter --model <merged> --output_dir models/turbo-lyrics --quantization float16`,
  then `python benchmark.py --models models/turbo-lyrics --words` and compare with the
  current best (23.2% WER on JamendoLyrics) using `timing_benchmark.py` too.
- **Done when**: WER is clearly lower on JamendoLyrics *and* the rap songs (more than
  1-2 points, which is within noise for 20 songs), and timing isn't worse.
