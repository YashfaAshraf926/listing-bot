# Night plan (Task Scheduler "Listing Bot Night Plan", daily 9:00 PM): the next 2 ideas of
# references\listing_queue.md that pass the keyword check -> references\next_day_plan.md with ready art
# prompts; notification "Tomorrow's art list is ready". Logs to logs\night_YYYY-MM-DD.txt.
$ErrorActionPreference = "Continue"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
New-Item -ItemType Directory -Force "$root\logs" | Out-Null
$log = "$root\logs\night_$(Get-Date -Format yyyy-MM-dd).txt"
"=== $(Get-Date -Format s) plan-night ===" | Out-File -Append -Encoding utf8 $log
& "$root\.venv\Scripts\python.exe" -m bot.daily plan-night 2>&1 | Out-File -Append -Encoding utf8 $log
"=== $(Get-Date -Format s) end (exit $LASTEXITCODE) ===" | Out-File -Append -Encoding utf8 $log
