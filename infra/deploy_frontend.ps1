<#
.SYNOPSIS
    Deploys the HandwriteAI React frontend build to AWS S3 Static Website Hosting.
.PARAMETER BucketName
    The S3 Frontend website bucket name.
#>

param (
    [Parameter(Mandatory=$true)]
    [string]$BucketName
)

$ErrorActionPreference = "Stop"

$RootDir = Resolve-Path "$PSScriptRoot\.."
$FrontendDir = "$RootDir\frontend"

Write-Host "==> Building frontend for production..." -ForegroundColor Cyan
Set-Location $FrontendDir
npm run build

Write-Host "==> Syncing build files to s3://$BucketName..." -ForegroundColor Yellow
aws s3 sync "$FrontendDir\dist" "s3://$BucketName" --delete

Write-Host "==> Frontend deployment complete!" -ForegroundColor Green
Write-Host "==> Website is live at: http://$BucketName.s3-website.amazonaws.com" -ForegroundColor Green
