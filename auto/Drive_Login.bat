@echo off
title Listing Bot - Google Drive login
rem One-click Google sign-in for Listing Bot (Google Testing mode: every 7 days).
rem Opens the browser; click your account and Allow. Saves a fresh token and the sign-in date.
cd /d "%~dp0.."
.venv\Scripts\python -m bot.auth_google --force
echo.
echo Done. The next daily run uploads anything that was waiting for Drive.
pause
