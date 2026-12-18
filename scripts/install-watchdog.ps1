# Run once, in PowerShell opened with "Run as administrator":
#   powershell -ExecutionPolicy Bypass -File C:\ocitytasks\scripts\install-watchdog.ps1
param([string]$Task = "OCityBot", [int]$Port = 8080)

$script = Join-Path $PSScriptRoot "watchdog.ps1"

# 1. the bot's own task: no 3-day limit, and it starts again by itself if it crashes
$botSettings = New-ScheduledTaskSettingsSet -ExecutionTimeLimit ([TimeSpan]::Zero) -RestartCount 999 `
    -RestartInterval (New-TimeSpan -Minutes 1) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable
Set-ScheduledTask -TaskName $Task -Settings $botSettings | Out-Null

# 2. the watchdog: every 5 minutes, as SYSTEM, whether or not anyone is logged in
$action = New-ScheduledTaskAction -Execute "powershell.exe" `
    -Argument "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$script`" -Task $Task -Port $Port"
$trigger = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes 5) `
    -RepetitionDuration (New-TimeSpan -Days 3650)
$settings = New-ScheduledTaskSettingsSet -ExecutionTimeLimit (New-TimeSpan -Minutes 2) `
    -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -MultipleInstances IgnoreNew
Register-ScheduledTask -TaskName "OCityWatchdog" -Action $action -Trigger $trigger -Settings $settings `
    -User "SYSTEM" -RunLevel Highest -Force | Out-Null

Write-Host "OCity watchdog installed: it checks the city every 5 minutes and restarts it if needed."
Write-Host "Its log: $(Join-Path $PSScriptRoot 'watchdog.log')"
