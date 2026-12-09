@echo off
setlocal
cd /d "%~dp0"
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -Command "try { Unregister-ScheduledTask -TaskName 'BBT Radar' -Confirm:$false -ErrorAction Stop; Write-Host 'Removed scheduled task BBT Radar.' } catch [Microsoft.Management.Infrastructure.CimException] { Write-Host ('Could not remove task: ' + $_.Exception.Message); exit 1 }"
exit /b %errorlevel%
