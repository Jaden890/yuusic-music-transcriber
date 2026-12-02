# Runs find_best_model.py, showing progress here and saving it to logs\find_best.log.
$env:PYTHONUNBUFFERED = "1"
New-Item -ItemType Directory -Force logs | Out-Null
Set-Content -Path logs\find_best.log -Value "" -Encoding utf8
cmd /c ".venv\Scripts\python.exe find_best_model.py 2>&1" | ForEach-Object {
    $_
    # If another program has the log open, skip the line rather than stop.
    try { Add-Content -Path logs\find_best.log -Value $_ -Encoding utf8 -ErrorAction Stop } catch {}
}
