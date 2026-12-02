# Adds ~21 Creative Commons rap songs from Jamendo to data/my_songs/Rap, then scores the
# top 3 models from the main search on them. Safe to re-run: finished work is skipped.
#   powershell -ExecutionPolicy Bypass -File .\run_rap.ps1 -ClientId YOUR_JAMENDO_CLIENT_ID
param([Parameter(Mandatory = $true)][string]$ClientId)
$env:PYTHONUNBUFFERED = "1"

.venv\Scripts\python.exe fetch_jamendo_rap.py --client-id $ClientId --target 21 --count 21 --download
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

.venv\Scripts\python.exe benchmark.py --sources mine --models large-v3-turbo medium.en large-v3 --separate on --vad off
