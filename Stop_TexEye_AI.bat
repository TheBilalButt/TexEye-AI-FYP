@echo off
title TexEye AI - Stop
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\texeye.ps1" stop
if errorlevel 1 (echo. & echo Startup failed. See the message above. & pause & exit /b 1)
timeout /t 4 >nul
