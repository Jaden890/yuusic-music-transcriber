"""Check that this computer's Nvidia GPU is set up for the transcriber.

  python check_gpu.py

Checks the two halves separately, because they're installed separately:
  - PyTorch (vocal separation with Demucs, the forced aligner)
  - CTranslate2 (Whisper, via faster-whisper)
"""
import time

import lyrics_transcriber.device  # noqa: F401  (lets Whisper find PyTorch's CUDA libraries)

ok = True

print("PyTorch (Demucs, aligner)")
try:
    import torch

    print(f"  version {torch.__version__}, built for CUDA {torch.version.cuda}")
    if torch.cuda.is_available():
        name = torch.cuda.get_device_name(0)
        vram = torch.cuda.get_device_properties(0).total_memory / 2**30
        x = torch.randn(2048, 2048, device="cuda")
        torch.cuda.synchronize()
        _ = (x @ x).sum().item()
        print(f"  OK: {name}, {vram:.1f} GB VRAM")
    else:
        ok = False
        print("  NOT USING THE GPU: install a CUDA build of PyTorch (see GPU_GUIDE.md)")
except Exception as e:  # e.g. "no kernel image is available": PyTorch too old for this GPU
    ok = False
    print(f"  FAILED: {e}")

print("CTranslate2 (Whisper)")
try:
    import ctranslate2

    n = ctranslate2.get_cuda_device_count()
    print(f"  version {ctranslate2.__version__}, sees {n} GPU(s)")
    if n:
        import numpy as np
        from faster_whisper import WhisperModel

        t = time.perf_counter()
        model = WhisperModel("tiny.en", device="cuda", compute_type="float16")
        segments, _ = model.transcribe(np.zeros(16000 * 5, dtype=np.float32))
        list(segments)  # this is where missing cuBLAS/cuDNN files show up
        print(f"  OK: Whisper ran on the GPU ({time.perf_counter() - t:.1f}s incl. download)")
    else:
        ok = False
        print("  NOT USING THE GPU (see GPU_GUIDE.md)")
except Exception as e:  # e.g. "Could not load library cudnn_ops64_9.dll"
    ok = False
    print(f"  FAILED: {e}")

print("\nAll set: the transcriber will use the GPU." if ok else "\nNot ready yet: see GPU_GUIDE.md.")
