@echo off
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0.codex-sync\sync-download.ps1"
pause
