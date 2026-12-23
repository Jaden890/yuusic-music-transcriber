"""Step 1: pull the vocals out of a song with Demucs, so Whisper hears the singer and not the band.

Separation is slow on a CPU (roughly two minutes per song), so each result is saved in
cache/vocals/ and reused the next time the same song is processed.

Models: "htdemucs" (default) or "htdemucs_ft", a fine-tuned version that gives slightly
cleaner vocals but is about 4x slower (it runs 4 models and combines them).
"""
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
from faster_whisper.audio import decode_audio

from .device import TORCH_DEVICE

ROOT = Path(__file__).resolve().parent.parent
CACHE_DIR = ROOT / "cache" / "vocals"
DEMUCS_MODEL = "htdemucs"

_models = {}


def _load_model(name: str):
    if name not in _models:
        from demucs.pretrained import get_model

        _models[name] = get_model(name)
        _models[name].eval()
    return _models[name]


def cached_vocals_path(song_path: Path, model_name: str = DEMUCS_MODEL) -> Path:
    # File size is part of the name so a different file with the same name isn't mixed up.
    song_path = Path(song_path)
    return CACHE_DIR / f"{song_path.stem}.{song_path.stat().st_size}.{model_name}.wav"


def get_vocals(song_path: Path, model_name: str = DEMUCS_MODEL) -> Path:
    """Return the path to a WAV file containing only the vocals of `song_path`."""
    out = cached_vocals_path(song_path, model_name)
    if out.exists():
        return out

    from demucs.apply import apply_model

    model = _load_model(model_name)
    left, right = decode_audio(str(song_path), sampling_rate=model.samplerate, split_stereo=True)
    wav = torch.from_numpy(np.stack([left, right]))

    # Demucs expects audio normalised the same way it was trained on.
    ref = wav.mean(0)
    mean, std = ref.mean(), ref.std() + 1e-8
    wav = (wav - mean) / std

    with torch.no_grad():
        sources = apply_model(model, wav[None], device=TORCH_DEVICE, split=True, overlap=0.25, progress=False)[0]
    vocals = sources[model.sources.index("vocals")].cpu() * std + mean

    out.parent.mkdir(parents=True, exist_ok=True)
    sf.write(out, vocals.T.numpy(), model.samplerate)
    return out
