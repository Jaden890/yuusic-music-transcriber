"""Step 1: pull the vocals out of a song with Demucs, so Whisper hears the singer and not the band.

Separation is slow on a CPU (roughly a minute per song), so each result is saved in
cache/vocals/ and reused the next time the same song is processed.
"""
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
from faster_whisper.audio import decode_audio

ROOT = Path(__file__).resolve().parent.parent
CACHE_DIR = ROOT / "cache" / "vocals"
DEMUCS_MODEL = "htdemucs"

_model = None


def _load_model():
    global _model
    if _model is None:
        from demucs.pretrained import get_model

        _model = get_model(DEMUCS_MODEL)
        _model.eval()
    return _model


def cached_vocals_path(song_path: Path) -> Path:
    # File size is part of the name so a different file with the same name isn't mixed up.
    song_path = Path(song_path)
    return CACHE_DIR / f"{song_path.stem}.{song_path.stat().st_size}.{DEMUCS_MODEL}.wav"


def get_vocals(song_path: Path) -> Path:
    """Return the path to a WAV file containing only the vocals of `song_path`."""
    out = cached_vocals_path(song_path)
    if out.exists():
        return out

    from demucs.apply import apply_model

    model = _load_model()
    left, right = decode_audio(str(song_path), sampling_rate=model.samplerate, split_stereo=True)
    wav = torch.from_numpy(np.stack([left, right]))

    # Demucs expects audio normalised the same way it was trained on.
    ref = wav.mean(0)
    mean, std = ref.mean(), ref.std() + 1e-8
    wav = (wav - mean) / std

    with torch.no_grad():
        sources = apply_model(model, wav[None], device="cpu", split=True, overlap=0.25, progress=False)[0]
    vocals = sources[model.sources.index("vocals")] * std + mean

    out.parent.mkdir(parents=True, exist_ok=True)
    sf.write(out, vocals.T.numpy(), model.samplerate)
    return out
