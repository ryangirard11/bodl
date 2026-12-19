@echo off
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0report_stats.ps1" -Once
pause
