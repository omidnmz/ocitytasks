# OCity watchdog: run every 5 minutes by the "OCityWatchdog" scheduled task (see install-watchdog.ps1).
# If the city does not answer on /health, it stops the bot's task, clears any stuck python process, and starts it again.
param(
    [string]$Task = "OCityBot",
    [int]$Port = 8080
)
$ErrorActionPreference = "SilentlyContinue"
$Log = Join-Path $PSScriptRoot "watchdog.log"
function Write-Log($msg) { "$(Get-Date -Format s)  $msg" | Add-Content -Path $Log -Encoding UTF8 }

$ok = $false
try {
    $r = Invoke-WebRequest -Uri "http://127.0.0.1:$Port/health" -UseBasicParsing -TimeoutSec 20
    $ok = ($r.StatusCode -eq 200)
} catch { $ok = $false }
if ($ok) { exit 0 }

$state = (Get-ScheduledTask -TaskName $Task).State
Write-Log "city not answering (task state: $state), restarting"
Stop-ScheduledTask -TaskName $Task
Start-Sleep -Seconds 5
# a python left behind by the task would keep the port busy
Get-CimInstance Win32_Process |
    Where-Object { $_.Name -like "python*" -and $_.CommandLine -like "*ocity*" } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force; Write-Log "stopped stuck process $($_.ProcessId)" }
Start-ScheduledTask -TaskName $Task
Write-Log "started $Task again"

# keep the log short
if ((Get-Item $Log).Length -gt 200KB) { Get-Content $Log -Tail 300 | Set-Content $Log -Encoding UTF8 }
