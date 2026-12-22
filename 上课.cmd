@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Please create .venv as described in README.md first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -B -X utf8 classroom.py
if errorlevel 1 pause
