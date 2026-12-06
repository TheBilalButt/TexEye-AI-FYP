@echo off
title TexEye AI - Start
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\texeye.ps1" start
if errorlevel 1 (echo. & echo Startup failed. See the message above. & pause & exit /b 1)
echo. & echo You can close this window; TexEye AI keeps running in the background. & pause
