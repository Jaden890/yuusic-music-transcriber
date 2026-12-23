"""Use an Nvidia GPU when there is one, otherwise the CPU.

Whisper (faster-whisper / CTranslate2) and Demucs + the aligner (PyTorch) check separately,
because they are installed separately: see GPU_GUIDE.md for setting up a GPU computer.
"""
import os
import sys
from pathlib import Path

import torch

# On Windows, Whisper's GPU engine (CTranslate2) needs CUDA 12's cuBLAS and cuDNN files.
# The CUDA 12 build of PyTorch ships them, so let Windows find them there.
_TORCH_LIB = Path(torch.__file__).parent / "lib"
if sys.platform == "win32" and torch.version.cuda and _TORCH_LIB.exists():
    os.add_dll_directory(str(_TORCH_LIB))
    os.environ["PATH"] = str(_TORCH_LIB) + os.pathsep + os.environ.get("PATH", "")


def _whisper_has_gpu() -> bool:
    try:
        import ctranslate2

        return ctranslate2.get_cuda_device_count() > 0
    except Exception:
        return False


TORCH_DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
WHISPER_DEVICE = "cuda" if _whisper_has_gpu() else "cpu"
# float16 is the GPU's fast number format; int8 is the CPU's.
WHISPER_COMPUTE_TYPE = "float16" if WHISPER_DEVICE == "cuda" else "int8"
