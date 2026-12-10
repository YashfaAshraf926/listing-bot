# Daily listings (Task Scheduler "Listing Bot Daily Listing", daily 3:00 PM): for each listing planned last
# night whose art is complete in assets\<product>\, Claude Code builds the product + preview (thumbnail +
# 2 images) and stops for the owner's OK; notification "2 previews ready". Missing art: a notification naming
# the files, nothing built. Logs to logs\afternoon_YYYY-MM-DD.txt (the builds log there too).
$ErrorActionPreference = "Continue"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
New-Item -ItemType Directory -Force "$root\logs" | Out-Null
$log = "$root\logs\afternoon_$(Get-Date -Format yyyy-MM-dd).txt"
"=== $(Get-Date -Format s) afternoon ===" | Out-File -Append -Encoding utf8 $log
$out = & "$root\.venv\Scripts\python.exe" -m bot.daily afternoon 2>&1   # builds append to $log meanwhile
$code = $LASTEXITCODE
$out | Out-File -Append -Encoding utf8 $log
"=== $(Get-Date -Format s) end (exit $code) ===" | Out-File -Append -Encoding utf8 $log
