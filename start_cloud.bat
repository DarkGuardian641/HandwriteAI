@echo off
title HandwriteAI - AWS Cloud Launcher & Deployer
color 0B

echo =======================================================
echo        HandwriteAI: AWS Cloud Deployment Runner
echo =======================================================
echo.

cd /d "%~dp0"

:: 1. Load AWS Credentials from .env
echo [*] Loading AWS credentials from .env file...
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0infra\load_aws_env.ps1"
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Failed to load AWS environment. Make sure .env has your credentials.
    pause
    exit /b %ERRORLEVEL%
)

echo.
echo [*] Verifying AWS Connection...
aws sts get-caller-identity --output table
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Unable to authenticate with AWS. Please check your credentials in .env.
    pause
    exit /b %ERRORLEVEL%
)

echo.
echo =======================================================
echo   Select Cloud Action:
echo   1. Deploy / Sync Frontend to S3 Website
echo   2. Open Deployed S3 Website in Browser
echo   3. Clean up S3 Storage Bucket (Delete test files)
echo   4. Exit
echo =======================================================
set /p choice="Enter choice [1-4]: "

if "%choice%"=="1" goto deploy_frontend
if "%choice%"=="2" goto open_site
if "%choice%"=="3" goto clean_storage
if "%choice%"=="4" goto finish
goto invalid_choice

:deploy_frontend
echo.
echo [*] Building and Deploying React Frontend to S3...
powershell -NoProfile -ExecutionPolicy Bypass -Command "& { cd '%~dp0frontend'; npm run build; cd '%~dp0infra'; . '%~dp0infra\load_aws_env.ps1'; aws s3 sync '..\frontend\dist' s3://handwriteai-frontend-2026 --delete; Write-Host 'Frontend deployed to S3 successfully!' -ForegroundColor Green }"
goto finish

:open_site
echo.
echo [*] Opening deployed AWS S3 website in your browser...
start http://handwriteai-frontend-2026.s3-website.ap-south-1.amazonaws.com
goto finish

:clean_storage
echo.
echo [*] Purging temporary files in S3 uploads/ and outputs/...
powershell -NoProfile -ExecutionPolicy Bypass -Command "& { . '%~dp0infra\load_aws_env.ps1'; aws s3 rm s3://handwriteai-storage-2026/uploads --recursive; aws s3 rm s3://handwriteai-storage-2026/outputs --recursive; Write-Host 'S3 storage wiped clean! Zero storage footprint.' -ForegroundColor Green }"
goto finish

:invalid_choice
echo [!] Invalid selection. Please run the script again.

:finish
echo.
echo =======================================================
echo   Done!
echo =======================================================
pause
