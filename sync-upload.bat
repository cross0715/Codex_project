@echo off
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0.codex-sync\sync-upload.ps1"
pause
