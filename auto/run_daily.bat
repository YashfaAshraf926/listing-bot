@echo off
rem Daily listings: started by Windows Task Scheduler ("Listing Bot Daily Listing", daily 3:00 PM).
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run_daily.ps1"
