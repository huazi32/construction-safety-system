param(
    [string]$EnvName = "site-safety",
    [string]$BindHost = "127.0.0.1",
    [int]$Port = 8000
)

$ErrorActionPreference = "Stop"

& (Join-Path $PSScriptRoot "start_app.ps1") `
    -EnvName $EnvName `
    -BindHost $BindHost `
    -Port $Port `
    -Reload
