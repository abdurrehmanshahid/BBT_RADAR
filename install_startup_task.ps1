$ErrorActionPreference = "Stop"

$taskName = "BBT Radar"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$launcher = Join-Path $root "run_hidden.vbs"
$logs = Join-Path $root "logs"
$currentUser = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
$wscript = Join-Path $env:SystemRoot "System32\wscript.exe"

if (-not (Test-Path -LiteralPath $launcher)) {
    Write-Error "Missing launcher: $launcher"
    exit 1
}

New-Item -ItemType Directory -Path $logs -Force | Out-Null

try {
    $action = New-ScheduledTaskAction -Execute $wscript -Argument ('"{0}"' -f $launcher) -WorkingDirectory $root
    $trigger = New-ScheduledTaskTrigger -AtLogOn -User $currentUser
    $principal = New-ScheduledTaskPrincipal -UserId $currentUser -LogonType Interactive -RunLevel Limited
    $settings = New-ScheduledTaskSettingsSet -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1) -ExecutionTimeLimit (New-TimeSpan -Days 3650) -StartWhenAvailable
    Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger -Principal $principal -Settings $settings -Description "Start the local BBT Radar server when this user logs on." -Force | Out-Null
    Write-Host "Installed scheduled task '$taskName' for $currentUser."
    Write-Host "Test it with: schtasks /Run /TN `"$taskName`""
    Write-Host "Remove it with: remove_startup_task.bat"
    exit 0
}
catch [System.UnauthorizedAccessException] {
    Write-Host "Windows denied access to Task Scheduler for $currentUser." -ForegroundColor Red
    Write-Host "Right-click install_startup_task.bat, choose 'Run as administrator', and approve the UAC prompt."
    Write-Host "The installed task still runs as your normal user with LIMITED privileges."
    exit 5
}
catch {
    Write-Host "Could not install the BBT Radar task: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host "If the message says Access is denied, run install_startup_task.bat as administrator once."
    exit 1
}

