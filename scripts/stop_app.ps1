param(
    [int]$Port = 8000
)

$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $PSScriptRoot
$PidPath = Join-Path $ProjectRoot "run\app_server.pid"
$FallbackPidPath = Join-Path ([System.IO.Path]::GetTempPath()) "construction-safety-system\app_server.pid"

function Get-ListeningProcessId {
    $connection = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue |
        Select-Object -First 1
    if ($connection) {
        return [int]$connection.OwningProcess
    }

    $netstatLine = netstat -ano -p TCP | Select-String -Pattern "127\.0\.0\.1:$Port\s+.*LISTENING\s+(\d+)"
    if (-not $netstatLine) {
        $netstatLine = netstat -ano -p TCP | Select-String -Pattern "0\.0\.0\.0:$Port\s+.*LISTENING\s+(\d+)"
    }
    if (-not $netstatLine) {
        $netstatLine = netstat -ano -p TCP | Select-String -Pattern "\[::\]:$Port\s+.*LISTENING\s+(\d+)"
    }
    if ($netstatLine) {
        $parts = ($netstatLine | Select-Object -First 1).ToString().Trim() -split "\s+"
        if ($parts.Length -ge 5) {
            return [int]$parts[-1]
        }
    }

    return $null
}

function Stop-ByProcessId {
    param([int]$ProcessId)

    $process = Get-Process -Id $ProcessId -ErrorAction SilentlyContinue
    if ($process) {
        Stop-Process -Id $ProcessId -Force
        Write-Host "Stopped process $ProcessId."
        return $true
    }

    return $false
}

$stopped = $false
$pidPaths = @($PidPath, $FallbackPidPath)

foreach ($path in $pidPaths) {
    if (-not $stopped -and (Test-Path $path)) {
        $pidValue = Get-Content $path | Select-Object -First 1
        if ($pidValue -and ($pidValue -as [int])) {
            $stopped = Stop-ByProcessId -ProcessId ([int]$pidValue)
        }
        Remove-Item -LiteralPath $path -ErrorAction SilentlyContinue
    }
}

if (-not $stopped) {
    $listeningPid = Get-ListeningProcessId
    if ($listeningPid) {
        $stopped = Stop-ByProcessId -ProcessId $listeningPid
    }
}

if (-not $stopped) {
    Write-Host "No running app process was found on port $Port."
}
