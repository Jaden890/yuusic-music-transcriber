"""Find free, legally licensed rap songs with lyrics on Jamendo and add them to the test set.

Jamendo hosts independent music under Creative Commons licences, and artists can upload
their lyrics. This script finds English rap/hip-hop tracks whose lyrics look complete,
then (with --download) saves them to data/my_songs/Rap/ as <song>.mp3 + <song>.txt.

You need a free Jamendo developer key ("client_id") from https://developer.jamendo.com

Jamendo's search filters (tags, language, ...) return nothing for new apps, so instead we
page through the catalogue and filter on our side. Rap with full lyrics is rare (about 1 in
200 tracks), so the scan covers 2014-2023 uploads, where most of it is, and stops once it
has enough English candidates. Progress is saved in cache/ as it goes, so a stopped scan
resumes where it left off, and later runs reuse it.

Examples:
  python fetch_jamendo_rap.py --client-id YOUR_ID              # scan + list candidates
  python fetch_jamendo_rap.py --client-id YOUR_ID --download   # download them
"""
import argparse
import csv
import html
import json
import random
import re
import sys
import time
import urllib.parse
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from lyrics_transcriber.keep_awake import keep_awake
from lyrics_transcriber.testset import JAMENDO_DIR, MY_SONGS_DIR, ROOT

API = "https://api.jamendo.com/v3.0/tracks/"
SCAN_CACHE = ROOT / "cache" / "jamendo_rap_scan.json"
SCAN_OFFSETS = range(350_000, 600_000, 200)  # catalogue position; roughly 2014-2023 uploads
WORKERS = 6
RAP_GENRES = {"hiphop", "rap", "trap"}
MIN_WORDS = 120  # rap is dense; fewer words usually means partial lyrics
MIN_WORDS_PER_MINUTE = 60
MAX_PER_ARTIST = 2  # keep the test set varied

# Very common English words: lyrics where these are rare are probably another language.
ENGLISH_WORDS = set("the a an and or but i you he she it we they me my your our is are was were be "
                    "to of in on at for with that this what so no not do don't can i'm it's all like "
                    "just got get up down out if when love know now".split())


def api_page(client_id: str, offset: int) -> list[dict] | None:
    """One page of 200 tracks, or None if it still fails after a few tries."""
    params = {"client_id": client_id, "format": "json", "limit": 200, "offset": offset,
              "include": "lyrics musicinfo licenses", "audioformat": "mp32"}
    for attempt in range(4):
        try:
            with urllib.request.urlopen(API + "?" + urllib.parse.urlencode(params), timeout=120) as r:
                data = json.load(r)
        except Exception as e:  # dropped connections, cut-off responses, broken JSON, ...
            if attempt == 3:
                print(f"  ! skipping page at offset {offset} after 4 tries: {type(e).__name__}")
                return None
            time.sleep(5 * (attempt + 1))
            continue
        if data["headers"]["status"] != "success":
            raise SystemExit(f"Jamendo API error: {data['headers'].get('error_message')}")
        return data["results"]
    return None


def clean_lyrics(raw: str) -> str:
    text = re.sub(r"<br\s*/?>", "\n", raw or "", flags=re.I)
    text = html.unescape(re.sub(r"<[^>]+>", "", text))
    lines = [line.strip() for line in text.splitlines()]
    return "\n".join(lines).strip()


def looks_english(lyrics: str) -> bool:
    """English overall, with no real sections in another language."""
    total = english = foreign = 0
    for line in lyrics.lower().splitlines():
        words = re.findall(r"[\w']+", line)  # any alphabet, so Cyrillic etc. counts as words too
        hits = sum(w in ENGLISH_WORDS for w in words)
        total += len(words)
        english += hits
        if len(words) >= 4 and hits / len(words) < 0.1:
            foreign += len(words)
    return total > 0 and english / total >= 0.25 and foreign / total <= 0.1


def looks_like_code(lyrics: str) -> bool:
    # Some uploads have junk instead of lyrics, e.g. program code.
    return sum(c in "=$(){}<>;" for c in lyrics) / max(len(lyrics), 1) > 0.02


def safe_filename(name: str) -> str:
    return re.sub(r'[<>:"/\\|?*]+', "", name).strip().rstrip(".")[:120]


def _save_scan(state: dict) -> None:
    SCAN_CACHE.parent.mkdir(parents=True, exist_ok=True)
    tmp = SCAN_CACHE.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
    tmp.replace(SCAN_CACHE)  # replace in one step, so a crash never leaves a half-written file


def scan(client_id: str, target: int) -> list[dict]:
    """Page through the catalogue, keeping rap tracks with lyrics, until `target` English
    candidates are found. Progress is saved as it goes, so a stopped scan resumes."""
    state = {"done_offsets": [], "tracks": {}}
    if SCAN_CACHE.exists():
        state = json.loads(SCAN_CACHE.read_text(encoding="utf-8"))
    done = set(state["done_offsets"])
    # Random order spreads the pages across all years, so stopping early still gives variety.
    todo = [off for off in random.Random(0).sample(list(SCAN_OFFSETS), len(SCAN_OFFSETS)) if off not in done]

    def enough() -> bool:
        return len(pick(list(state["tracks"].values()), target)) >= target

    if not todo or enough():
        return list(state["tracks"].values())
    print(f"Scanning up to {len(todo)} pages of the Jamendo catalogue until {target} English rap songs "
          f"with lyrics are found (progress is saved; re-run to resume) ...")
    with ThreadPoolExecutor(WORKERS) as pool:
        futures = {pool.submit(api_page, client_id, off): off for off in todo}
        for i, future in enumerate(as_completed(futures), 1):
            results = future.result()
            if results is None:
                continue
            for t in results:
                lyrics = clean_lyrics(t.get("lyrics", ""))
                if RAP_GENRES & set(t["musicinfo"]["tags"]["genres"]) and len(lyrics.split()) >= MIN_WORDS:
                    state["tracks"][t["id"]] = {
                        "artist": html.unescape(t["artist_name"]), "title": html.unescape(t["name"]), "lyrics": lyrics,
                        "duration": t["duration"], "audio": t["audio"],
                        "license": t.get("license_ccurl", ""), "url": t.get("shareurl", ""),
                    }
            state["done_offsets"].append(futures[future])
            if i % 10 == 0:
                _save_scan(state)
                english = len(pick(list(state["tracks"].values()), 10**6))
                print(f"  {len(state['done_offsets'])}/{len(SCAN_OFFSETS)} pages: {len(state['tracks'])} rap "
                      f"tracks with lyrics, {english} usable English ones")
                if english >= target:
                    print("  Enough found, stopping the scan.")
                    pool.shutdown(wait=True, cancel_futures=True)
                    break
    _save_scan(state)
    return list(state["tracks"].values())


def pick(tracks: list[dict], count: int) -> list[dict]:
    existing = {p.stem.lower() for p in (JAMENDO_DIR / "mp3").glob("*.mp3")}
    candidates = []
    for t in tracks:
        words = len(t["lyrics"].split())
        t["artist"], t["title"] = html.unescape(t["artist"]), html.unescape(t["title"])
        t["name"] = safe_filename(f"{t['artist']} - {t['title']}")
        t["words"] = words
        if (
            t["duration"] >= 60  # some tracks have a missing (0) length
            and words / (t["duration"] / 60) >= MIN_WORDS_PER_MINUTE
            and looks_english(t["lyrics"])
            and not looks_like_code(t["lyrics"])
            and "instrumental" not in t["lyrics"].lower()[:200]
            and t["audio"]
            and t["name"].lower() not in existing
        ):
            candidates.append(t)
    # Most words per minute first: the densest rap is the hardest test.
    candidates.sort(key=lambda t: -t["words"] / t["duration"])
    chosen, per_artist = [], Counter()
    for t in candidates:
        if per_artist[t["artist"].lower()] < MAX_PER_ARTIST:
            chosen.append(t)
            per_artist[t["artist"].lower()] += 1
        if len(chosen) == count:
            break
    return chosen


def download(chosen: list[dict], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    credits = out_dir / "CREDITS.csv"
    credited = set()
    if credits.exists():
        with open(credits, encoding="utf-8", newline="") as f:
            credited = {row["file"] for row in csv.DictReader(f)}
    with open(credits, "a", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        if not credited:
            writer.writerow(["file", "artist", "title", "license", "url"])
        for i, t in enumerate(chosen, 1):
            mp3 = out_dir / f"{t['name']}.mp3"
            if not mp3.exists():
                part = mp3.with_suffix(".part")  # renamed when complete, so a cut-off download is redone
                urllib.request.urlretrieve(t["audio"], part)
                part.replace(mp3)
            mp3.with_suffix(".txt").write_text(t["lyrics"] + "\n", encoding="utf-8")
            if mp3.name not in credited:
                writer.writerow([mp3.name, t["artist"], t["title"], t["license"], t["url"]])
            print(f"  [{i}/{len(chosen)}] saved {mp3.name}")
    print(f"\nSaved to {out_dir}. Credits and licences are in {credits.name}.")


def main():
    parser = argparse.ArgumentParser(description="Add Creative Commons rap songs from Jamendo to the test set.")
    parser.add_argument("--client-id", required=True, help="your Jamendo developer client_id")
    parser.add_argument("--count", type=int, default=20, help="how many songs (default: 20)")
    parser.add_argument("--download", action="store_true", help="download them (otherwise just list)")
    parser.add_argument("--genre", default="Rap", help="folder name under data/my_songs (default: Rap)")
    parser.add_argument("--target", type=int, default=150,
                        help="stop scanning once this many English candidates are found (default: 150)")
    args = parser.parse_args()
    sys.stdout.reconfigure(errors="replace")  # song names can contain characters Windows can't print
    keep_awake()  # the scan and downloads can take a while

    tracks = scan(args.client_id, args.target)
    chosen = pick(tracks, args.count)
    total_min = sum(t["duration"] for t in chosen) / 60
    print(f"\n{len(tracks)} rap tracks with lyrics found; picked {len(chosen)} English ones "
          f"({total_min:.0f} minutes of audio, about {total_min:.0f} MB as mp3):\n")
    for i, t in enumerate(chosen, 1):
        print(f"{i:2d}. {t['name']}  ({t['duration'] // 60}:{t['duration'] % 60:02d}, {t['words']} words, "
              f"{t['license'].split('licenses/')[-1].strip('/')})")
    if args.download:
        download(chosen, MY_SONGS_DIR / args.genre)
    else:
        print("\nNothing downloaded. Add --download to save these songs.")


if __name__ == "__main__":
    main()
