$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $PSScriptRoot
$PythonExe = "D:\anaconda3\envs\site-safety\python.exe"
$RunName = "gpu_helmet_person_fast512"
$RunDir = Join-Path $ProjectRoot "runs\$RunName"
$LogDir = Join-Path $ProjectRoot "logs"
$OutLogPath = Join-Path $LogDir "$RunName.out.log"
$ErrLogPath = Join-Path $LogDir "$RunName.err.log"
$ProjectWeight = Join-Path $ProjectRoot "yolov8n.pt"
$ModelWeight = Join-Path $ProjectRoot "models\yolov8n.pt"
$DatasetYaml = Join-Path $ProjectRoot "datasets\sfchd\sfchd_helmet_person.yaml"

New-Item -ItemType Directory -Force -Path $LogDir | Out-Null

if ((-not (Test-Path $ProjectWeight)) -and (Test-Path $ModelWeight)) {
    Copy-Item -LiteralPath $ModelWeight -Destination $ProjectWeight -Force
}

$trainArgs = @(
    (Join-Path $ProjectRoot "scripts\train_yolo.py"),
    "--data", $DatasetYaml,
    "--model", "yolov8n.pt",
    "--preset", "fast",
    "--device", "0",
    "--name", $RunName,
    "--project", "runs",
    "--exist-ok", "true"
)

$trainProcess = Start-Process `
    -FilePath $PythonExe `
    -ArgumentList $trainArgs `
    -WorkingDirectory $ProjectRoot `
    -RedirectStandardOutput $OutLogPath `
    -RedirectStandardError $ErrLogPath `
    -PassThru `
    -WindowStyle Hidden

Wait-Process -Id $trainProcess.Id

if ($trainProcess.ExitCode -eq 0) {
    & $PythonExe (Join-Path $ProjectRoot "scripts\finalize_training.py") `
        --run-dir $RunDir `
        --target (Join-Path $ProjectRoot "models\ppe_yolo.pt") *>> $OutLogPath
}

exit $trainProcess.ExitCode
