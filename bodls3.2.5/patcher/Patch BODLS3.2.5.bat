@echo off
title BODLS3.2.5 patcher
rem Everything runs as one block, from outside this folder, so it still works when the patcher
rem updates and renames the BODLS folder it sits in.
(
cd /d "%TEMP%"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0data\patch.ps1"
if errorlevel 2 (
  python -c "import zlib" >nul 2>nul
  if errorlevel 1 (
    echo.
    echo PowerShell could not run the patcher and Python is not installed.
    echo Send the message above to whoever gave you this patcher.
  ) else (
    echo.
    echo Trying the Python version...
    python "%~dp0data\patch.py"
  )
)
pause
exit /b
)
