# Runs the timing experiments one after another, showing progress here and saving it to
# logs\timing.log. Safe to re-run: finished work is skipped.
#   powershell -ExecutionPolicy Bypass -File .\run_timing.ps1
$env:PYTHONUNBUFFERED = "1"
New-Item -ItemType Directory -Force logs | Out-Null

function Invoke-Step([string]$Title, [string]$Arguments) {
    $line = "`n===== $(Get-Date -Format 'yyyy-MM-dd HH:mm') $Title"
    $line
    try { Add-Content -Path logs\timing.log -Value $line -Encoding utf8 -ErrorAction Stop } catch {}
    cmd /c ".venv\Scripts\python.exe $Arguments 2>&1" | ForEach-Object {
        $_
        # If another program has the log open, skip the line rather than stop.
        try { Add-Content -Path logs\timing.log -Value $_ -Encoding utf8 -ErrorAction Stop } catch {}
    }
}

# 1. Whisper with word timings, on the separated vocals and on the full mix
Invoke-Step "Whisper word timings (JamendoLyrics)" "benchmark.py --sources jamendo --separate on off --words"
# 2. Timing scores, incl. the forced aligner and the clean-up filters
Invoke-Step "Timing scores (JamendoLyrics)" "timing_benchmark.py --sources jamendo"
# 3. Nightcore versions of the same songs
Invoke-Step "Whisper word timings (nightcore)" "benchmark.py --sources nightcore --separate on off --words"
Invoke-Step "Timing scores (nightcore)" "timing_benchmark.py --sources nightcore"
# 4. Hotwords: give Whisper the artist and song title
Invoke-Step "Hotwords (JamendoLyrics)" "benchmark.py --sources jamendo --separate on --words --hotwords title"
# 5. Cleaner but slower vocal separation
Invoke-Step "htdemucs_ft separation (JamendoLyrics)" "benchmark.py --sources jamendo --separate on --words --separator htdemucs_ft"
# 6. Long instrumental intros: do words get "heard" in them?
Invoke-Step "Whisper word timings (long intro)" "benchmark.py --sources longintro --separate on off --words"
Invoke-Step "Timing scores (long intro)" "timing_benchmark.py --sources longintro --aligners vocals"
# 7. Final timing tables with everything above
Invoke-Step "Final timing scores" "timing_benchmark.py --sources jamendo nightcore"
Invoke-Step "Final leaderboards" "benchmark.py --sources jamendo nightcore mine --models large-v3-turbo --separate on --words"
"`nAll done."
