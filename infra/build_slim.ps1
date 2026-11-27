$progressPreference = 'SilentlyContinue'
$RootDir = (Resolve-Path "$PSScriptRoot\..").Path
$BackendDir = "$RootDir\backend"
$BuildDir = "$RootDir\infra\build"
$ZipFile = "$RootDir\infra\handwriteai-backend.zip"

if (Test-Path $BuildDir) { Remove-Item $BuildDir -Recurse -Force }
New-Item -ItemType Directory -Path $BuildDir -Force | Out-Null

Write-Host "==> Installing Linux x86_64 wheels for AWS Lambda..." -ForegroundColor Yellow
& "$RootDir\.venv\Scripts\python.exe" -m pip install -r "$BackendDir\requirements-lambda.txt" `
    --platform manylinux2014_x86_64 `
    --target "$BuildDir" `
    --implementation cp `
    --python-version 3.11 `
    --only-binary=:all: `
    --upgrade `
    --quiet

Write-Host "==> Copying application source code..." -ForegroundColor Yellow
Copy-Item "$BackendDir\lambda_handler.py" "$BuildDir" -Force
Copy-Item "$BackendDir\converter.py" "$BuildDir" -Force
Copy-Item "$BackendDir\ocr.py" "$BuildDir" -Force
Copy-Item "$BackendDir\s3_utils.py" "$BuildDir" -Force
Copy-Item "$BackendDir\fonts" "$BuildDir\fonts" -Recurse -Force

Write-Host "==> Compressing bundle..." -ForegroundColor Yellow
if (Test-Path $ZipFile) { Remove-Item $ZipFile -Force }
Compress-Archive -Path "$BuildDir\*" -DestinationPath $ZipFile -Force

$SizeMB = [math]::Round((Get-Item $ZipFile).Length / 1MB, 2)
Write-Host "==> Linux-compatible Lambda package created: $SizeMB MB" -ForegroundColor Green
