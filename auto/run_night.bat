@echo off
rem Night plan: started by Windows Task Scheduler ("Listing Bot Night Plan", daily 9:00 PM).
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run_night.ps1"
