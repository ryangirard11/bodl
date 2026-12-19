@echo off
rem Puts the "Play BODLS" shortcut on the desktop again (the patcher makes it; use this if it got deleted).
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0report_stats.ps1" -MakeShortcut
pause
