@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul && (set "PY=py -3") || (set "PY=python")
if not exist ".venv\Scripts\python.exe" %PY% -m venv .venv || exit /b 1
call ".venv\Scripts\activate.bat"
python -m pip install --upgrade pip || exit /b 1
python -m pip install -r requirements.txt || exit /b 1
if not exist .env copy .env.example .env >nul
if not exist data mkdir data
if not exist logs mkdir logs
python -m app.seed || exit /b 1
echo Setup complete. Start BBT Radar with: run.bat
