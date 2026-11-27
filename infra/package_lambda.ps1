<#
.SYNOPSIS
    Automated fast packaging script for AWS Lambda backend.
.DESCRIPTION
    Creates a zip archive containing backend code and dependencies for AWS Lambda deployment.
    Uses cached build directory so pip install only runs when requirements change.
#>

$ErrorActionPreference = "Stop"

$RootDir = Resolve-Path "$PSScriptRoot\.."
$BackendDir = "$RootDir\backend"
$BuildDir = "$PSScriptRoot\build"
$ZipFile = "$PSScriptRoot\handwriteai-backend.zip"
$RequirementsFile = "$BackendDir\requirements-lambda.txt"

Write-Host "==> Packaging HandwriteAI AWS Lambda Backend..." -ForegroundColor Cyan

# Only run pip install if the build directory does not exist yet (caching for speed!)
if (-not (Test-Path "$BuildDir\boto3")) {
    Write-Host "==> Installing production dependencies (one-time setup)..." -ForegroundColor Yellow
    New-Item -ItemType Directory -Path $BuildDir -Force | Out-Null
    & "$RootDir\.venv\Scripts\python.exe" -m pip install -r "$RequirementsFile" --target "$BuildDir" --no-user --quiet
} else {
    Write-Host "==> Reusing cached dependencies (skipping pip install)..." -ForegroundColor Green
}

# Copy updated backend application files into build folder
Write-Host "==> Syncing application code..." -ForegroundColor Yellow
Copy-Item "$BackendDir\lambda_handler.py" "$BuildDir\" -Force
Copy-Item "$BackendDir\converter.py" "$BuildDir\" -Force
Copy-Item "$BackendDir\ocr.py" "$BuildDir\" -Force
Copy-Item "$BackendDir\s3_utils.py" "$BuildDir\" -Force
Copy-Item "$BackendDir\fonts" "$BuildDir\fonts" -Recurse -Force

# Create zip bundle
Write-Host "==> Creating zip deployment bundle: $ZipFile" -ForegroundColor Yellow
if (Test-Path $ZipFile) { Remove-Item $ZipFile -Force }
Compress-Archive -Path "$BuildDir\*" -DestinationPath $ZipFile -Force

$SizeMB = [math]::Round((Get-Item $ZipFile).Length / 1MB, 2)
Write-Host "==> Lambda package created successfully! Size: $SizeMB MB" -ForegroundColor Green
Write-Host "==> Ready for deployment: $ZipFile" -ForegroundColor Green
