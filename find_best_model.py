"""Run the whole model search automatically, start to finish.

Stage 1: with the fast large-v3-turbo model, try vocal separation on/off and VAD on/off.
Stage 2: with the best of those settings, compare Whisper models from small to large.
Finally the winner is saved to results/best_settings.json, which transcribe.py uses as
its default.

If two models are almost equally accurate (within MAX_WER_GAP), the faster one wins:
a model that's 4x slower for a barely noticeable gain isn't worth it.

Safe to stop and restart: finished songs are saved and skipped.
"""
import json
from datetime import datetime

from benchmark import RESULTS, build_leaderboards, config_name, config_result, run_config, separate_all
from lyrics_transcriber import testset
from lyrics_transcriber.keep_awake import keep_awake

STAGE1_MODEL = "large-v3-turbo"
# Fastest first, so results come in early and the slowest model runs last.
STAGE2_MODELS = ["small.en", "medium.en", "distil-large-v3", "large-v3-turbo", "large-v3"]
MAX_WER_GAP = 0.01  # 1 percentage point
SOURCES = ["jamendo", "mine"]


def run_and_rank(configs: list[dict], songs: list[testset.Song]) -> list[tuple[dict, float, float]]:
    for cfg in configs:
        run_config(cfg, songs, redo=False)
        build_leaderboards(SOURCES)  # keep the leaderboards current as each run finishes
    ranked = []
    for cfg in configs:
        total, seconds = config_result(cfg, songs)
        ranked.append((cfg, total.wer, seconds))
    ranked.sort(key=lambda r: r[1])
    print("\nRanking:")
    for cfg, wer, seconds in ranked:
        print(f"  {config_name(cfg):45s} WER {wer:.1%}  {seconds:.0f}s per 3-min song")
    return ranked


def pick(ranked: list[tuple[dict, float, float]]) -> tuple[dict, float, float]:
    best_wer = ranked[0][1]
    close = [r for r in ranked if r[1] - best_wer <= MAX_WER_GAP]
    return min(close, key=lambda r: r[2])


def main():
    keep_awake()  # a sleeping laptop pauses the search for hours
    songs = testset.load(SOURCES)
    print(f"{len(songs)} test songs. Started {datetime.now():%H:%M}.")
    separate_all(songs)

    print("\n##### Stage 1: which pre-processing helps?")
    stage1 = [
        {"model": STAGE1_MODEL, "separate": s, "vad": v, "prompt": None}
        for s in (True, False)
        for v in (True, False)
    ]
    # Most accurate wins here: the timings don't include separation, so "fastest" would mislead.
    best1, wer1, _ = run_and_rank(stage1, songs)[0]
    print(f"\nStage 1 winner: separation={'on' if best1['separate'] else 'off'}, "
          f"VAD={'on' if best1['vad'] else 'off'} (WER {wer1:.1%})")

    print("\n##### Stage 2: which Whisper model is best?")
    stage2 = [{**best1, "model": m} for m in STAGE2_MODELS]
    best, wer, seconds = pick(run_and_rank(stage2, songs))

    settings = {
        "model": best["model"],
        "separate": best["separate"],
        "vad": best["vad"],
        "wer": round(wer, 4),
        "seconds_per_3min_song": round(seconds),
        "test_songs": len(songs),
        "chosen_at": datetime.now().isoformat(timespec="minutes"),
    }
    # Keep settings chosen by other benchmarks (e.g. the timing steps from timing_benchmark.py).
    path = RESULTS / "best_settings.json"
    old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    path.write_text(json.dumps(old | settings, indent=2) + "\n", encoding="utf-8")
    print("\n" + build_leaderboards(SOURCES))
    print(f"\nWinner: {best['model']} (WER {wer:.1%}, {seconds:.0f}s per 3-min song). "
          f"Saved to results/best_settings.json. Finished {datetime.now():%H:%M}.")


if __name__ == "__main__":
    main()
