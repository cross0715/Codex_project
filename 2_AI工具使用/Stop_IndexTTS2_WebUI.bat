@echo off
setlocal
title Stop IndexTTS2 WebUI

powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0Stop_IndexTTS2_WebUI.ps1"
