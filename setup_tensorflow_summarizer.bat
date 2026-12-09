@echo off
setlocal
cd /d "%~dp0"
set "PY312=.python312\python.exe"
if not exist "%PY312%" (
  where py >nul 2>nul || (echo Python 3.12 is required. Install it from python.org.& exit /b 1)
  py -3.12 -c "import sys" >nul 2>nul || (echo Python 3.12 is required. Install it from python.org.& exit /b 1)
  set "PY312=py -3.12"
)
if not exist ".venv-tf\Scripts\python.exe" %PY312% -m venv .venv-tf || exit /b 1
call ".venv-tf\Scripts\activate.bat"
python -m pip install --upgrade pip || exit /b 1
python -m pip install -r requirements-tensorflow.txt || exit /b 1
python -m app.services.local_summarizer --download || exit /b 1
echo TensorFlow summarizer setup complete.
echo Set LOCAL_SUMMARIZER_ENABLED=true in .env, then restart with run.bat.
