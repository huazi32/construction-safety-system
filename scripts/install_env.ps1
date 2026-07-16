param(
    [string]$EnvName = "site-safety",
    [switch]$IncludeML = $false
)

$ErrorActionPreference = "Stop"

Write-Host "Creating or updating conda environment: $EnvName"
conda create -n $EnvName python=3.11 -y

Write-Host "Installing base dependencies"
conda run -n $EnvName python -m pip install --upgrade pip
conda run -n $EnvName python -m pip install -r requirements.txt

if ($IncludeML) {
    Write-Host "Installing ML dependencies"
    conda run -n $EnvName python -m pip install -r requirements-ml.txt
}

Write-Host ""
Write-Host "Environment ready. Start with:"
Write-Host "conda activate $EnvName"
Write-Host "uvicorn app.main:app --reload"
