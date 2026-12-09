@echo off
setlocal
cd /d "%~dp0"

set "HOST=127.0.0.1"
set "PORT=8000"
set "URL=http://%HOST%:%PORT%/"

rem --background: used by run_hidden.vbs at logon. No browser, no pauses.
set "BACKGROUND="
if /i "%~1"=="--background" set "BACKGROUND=1"

rem Use the venv's python.exe directly (activate.bat breaks if the folder is moved)
rem and make sure it can import the app's dependencies. TensorFlow env first.
set "PY="
if exist ".venv-tf\Scripts\python.exe" (
  ".venv-tf\Scripts\python.exe" -c "import fastapi, uvicorn" >nul 2>nul && set "PY=.venv-tf\Scripts\python.exe"
)
if not defined PY if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -c "import fastapi, uvicorn" >nul 2>nul && set "PY=.venv\Scripts\python.exe"
)
if not defined PY (
  echo [BBT Radar] No working Python environment found. Run setup.bat first.
  if not defined BACKGROUND pause
  exit /b 1
)

rem If the server is already running, just open it.
powershell -NoProfile -Command "try { (New-Object Net.Sockets.TcpClient('%HOST%', %PORT%)).Close(); exit 0 } catch { exit 1 }" >nul 2>nul
if not errorlevel 1 (
  echo [BBT Radar] Already running at %URL%
  if not defined BACKGROUND start "" "%URL%"
  exit /b 0
)

rem Open the browser as soon as the server accepts connections (waits up to 2 minutes).
if not defined BACKGROUND start "" /b powershell -NoProfile -WindowStyle Hidden -Command "for ($i = 0; $i -lt 240; $i++) { try { (New-Object Net.Sockets.TcpClient('%HOST%', %PORT%)).Close(); Start-Process '%URL%'; break } catch { Start-Sleep -Milliseconds 500 } }"

echo [BBT Radar] Starting at %URL%  (close this window to stop)
"%PY%" -m uvicorn app.main:app --host %HOST% --port %PORT%
if errorlevel 1 if not defined BACKGROUND pause
