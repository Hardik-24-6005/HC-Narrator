@echo off
REM HC-Narrator — one-command setup & launch (Windows)
cd /d "%~dp0"
where ffmpeg >nul 2>nul || (echo FFmpeg is missing. Install it: winget install Gyan.FFmpeg & pause & exit /b 1)
if not exist .venv (
  echo Creating virtual environment...
  py -3.12 -m venv .venv 2>nul || py -3 -m venv .venv || python -m venv .venv
  .venv\Scripts\python -m pip install --upgrade pip -q
  echo Installing dependencies ^(first run only, about 2 min^)...
  .venv\Scripts\python -m pip install -r requirements.txt -q
)
echo Starting HC-Narrator at http://127.0.0.1:7860
.venv\Scripts\python app.py
pause
