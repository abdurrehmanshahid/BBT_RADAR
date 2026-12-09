@echo off
setlocal
cd /d "%~dp0"
set "PY="
if exist ".venv-tf\Scripts\python.exe" (
  ".venv-tf\Scripts\python.exe" -c "import fastapi" >nul 2>nul && set "PY=.venv-tf\Scripts\python.exe"
)
if not defined PY if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -c "import fastapi" >nul 2>nul && set "PY=.venv\Scripts\python.exe"
)
if not defined PY (
  echo [BBT Radar] No working Python environment found. Run setup.bat first.
  exit /b 1
)
"%PY%" -m app.services.ingestion_pipeline
