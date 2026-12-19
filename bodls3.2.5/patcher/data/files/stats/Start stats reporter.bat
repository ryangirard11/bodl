@echo off
title BODLS stats reporter
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0report_stats.ps1"
pause
