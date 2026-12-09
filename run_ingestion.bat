@echo off
setlocal
cd /d "%~dp0"
if exist ".venv-tf\Scripts\activate.bat" (
    call ".venv-tf\Scripts\activate.bat" || exit /b 1
) else (
    call ".venv\Scripts\activate.bat" || exit /b 1
)
python -m app.services.ingestion_pipeline
