@echo off
title TexEye AI - Mobile
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\texeye.ps1" mobile
if errorlevel 1 (echo. & echo Startup failed. See the message above. & pause & exit /b 1)
pause
