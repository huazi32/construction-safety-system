param(
    [string]$EnvName = "site-safety",
    [string]$BindHost = "127.0.0.1",
    [int]$Port = 8000,
    [switch]$Background = $false,
    [switch]$OpenBrowser = $false,
    [switch]$Reload = $false,
    [switch]$ForceRestart = $false
)

$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $PSScriptRoot
$LogDir = Join-Path $ProjectRoot "logs"
$PidDir = Join-Path $ProjectRoot "run"
$OutLogPath = Join-Path $LogDir "app_server.out.log"
$ErrLogPath = Join-Path $LogDir "app_server.err.log"
$PidPath = Join-Path $PidDir "app_server.pid"
$FallbackPidDir = Join-Path ([System.IO.Path]::GetTempPath()) "construction-safety-system"
$FallbackPidPath = Join-Path $FallbackPidDir "app_server.pid"
$FallbackLogDir = Join-Path $FallbackPidDir "logs"
$StopScriptPath = Join-Path $PSScriptRoot "stop_app.ps1"

New-Item -ItemType Directory -Force -Path $LogDir | Out-Null
New-Item -ItemType Directory -Force -Path $PidDir -ErrorAction SilentlyContinue | Out-Null
New-Item -ItemType Directory -Force -Path $FallbackPidDir | Out-Null
New-Item -ItemType Directory -Force -Path $FallbackLogDir | Out-Null

function Save-PidFile {
    param([int]$ProcessId)

    try {
        Set-Content -LiteralPath $PidPath -Value $ProcessId -Encoding ascii
        return $PidPath
    } catch {
        Set-Content -LiteralPath $FallbackPidPath -Value $ProcessId -Encoding ascii
        return $FallbackPidPath
    }
}

function Initialize-LogPaths {
    try {
        Set-Content -LiteralPath $OutLogPath -Value "" -Encoding utf8
        Set-Content -LiteralPath $ErrLogPath -Value "" -Encoding utf8
        return
    } catch {
        $script:OutLogPath = Join-Path $FallbackLogDir "app_server.out.log"
        $script:ErrLogPath = Join-Path $FallbackLogDir "app_server.err.log"
        Set-Content -LiteralPath $script:OutLogPath -Value "" -Encoding utf8
        Set-Content -LiteralPath $script:ErrLogPath -Value "" -Encoding utf8
    }
}

function Get-CondaBase {
    if ($env:CONDA_EXE) {
        $condaExe = $env:CONDA_EXE
    } else {
        $condaCommand = Get-Command conda -ErrorAction SilentlyContinue
        if (-not $condaCommand) {
            throw "Conda was not found. Please install Conda or update the script."
        }
        $condaExe = $condaCommand.Source
    }

    $condaBase = & $condaExe info --base
    if ($LASTEXITCODE -ne 0 -or -not $condaBase) {
        throw "Unable to locate Conda base directory."
    }

    return $condaBase.Trim()
}

function Get-EnvPython {
    $condaBase = Get-CondaBase
    $pythonExe = Join-Path $condaBase "envs\$EnvName\python.exe"

    if (-not (Test-Path $pythonExe)) {
        throw "Python for Conda env '$EnvName' was not found: $pythonExe"
    }

    return $pythonExe
}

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

function Wait-ForHealth {
    param(
        [string]$Url,
        [int]$TimeoutSeconds = 20
    )

    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    do {
        Start-Sleep -Milliseconds 500
        try {
            $response = Invoke-WebRequest -UseBasicParsing $Url -TimeoutSec 2
            if ($response.StatusCode -eq 200) {
                return $true
            }
        } catch {
        }
    } while ((Get-Date) -lt $deadline)

    return $false
}

$healthUrl = "http://$BindHost`:$Port/health"
$existingPid = Get-ListeningProcessId
if ($existingPid) {
    if (-not $ForceRestart) {
        if (Wait-ForHealth -Url $healthUrl -TimeoutSeconds 3) {
            Write-Host "App is already running."
            Write-Host "URL: http://$BindHost`:$Port"
            Write-Host "PID: $existingPid"
            Write-Host "If you want to restart it, re-run with -ForceRestart."
            if ($OpenBrowser) {
                Start-Process "http://$BindHost`:$Port"
            }
            exit 0
        }
        throw "Port $Port is already in use by process $existingPid. Re-run with -ForceRestart or choose another port."
    }

    & $StopScriptPath -Port $Port
    Start-Sleep -Seconds 1

    $existingPid = Get-ListeningProcessId
    if ($existingPid) {
        throw "Failed to stop the existing app process on port $Port (PID $existingPid)."
    }
}

$pythonExe = Get-EnvPython
$uvicornArgs = @(
    "-m",
    "uvicorn",
    "app.main:app",
    "--host",
    $BindHost,
    "--port",
    "$Port"
)

if ($Reload) {
    $uvicornArgs += "--reload"
}

if ($Background) {
    Initialize-LogPaths

    $process = Start-Process `
        -FilePath $pythonExe `
        -ArgumentList $uvicornArgs `
        -WorkingDirectory $ProjectRoot `
        -RedirectStandardOutput $OutLogPath `
        -RedirectStandardError $ErrLogPath `
        -WindowStyle Hidden `
        -PassThru

    $activePidPath = Save-PidFile -ProcessId $process.Id

    if (-not (Wait-ForHealth -Url $healthUrl)) {
        $errTail = ""
        if (Test-Path $ErrLogPath) {
            $errTail = (Get-Content $ErrLogPath -Tail 20) -join [Environment]::NewLine
        }
        throw "Service failed to start. Check logs:`n$ErrLogPath`n$OutLogPath`n$errTail"
    }

    Write-Host "App started in background."
    Write-Host "URL: http://$BindHost`:$Port"
    Write-Host "PID: $($process.Id)"
    Write-Host "Logs:"
    Write-Host "  $OutLogPath"
    Write-Host "  $ErrLogPath"
    Write-Host "PID file: $activePidPath"
    Write-Host "Stop command:"
    Write-Host "  powershell -ExecutionPolicy Bypass -File .\scripts\stop_app.ps1"

    if ($OpenBrowser) {
        Start-Process "http://$BindHost`:$Port"
    }

    exit 0
}

if ($OpenBrowser) {
    Start-Job -ScriptBlock {
        param($Url)
        Start-Sleep -Seconds 2
        Start-Process $Url
    } -ArgumentList "http://$BindHost`:$Port" | Out-Null
}

Write-Host "Starting app in foreground..."
Write-Host "URL: http://$BindHost`:$Port"
Write-Host "Press Ctrl+C to stop."

Push-Location $ProjectRoot
try {
    & $pythonExe @uvicornArgs
    exit $LASTEXITCODE
} finally {
    Pop-Location
}
