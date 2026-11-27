<#
.SYNOPSIS
    Loads AWS environment variables from root .env file into the current PowerShell session.
.DESCRIPTION
    Allows using AWS CLI and boto3 scripts without running 'aws configure'.
#>

$EnvFile = "$PSScriptRoot\..\.env"

if (-not (Test-Path $EnvFile)) {
    Write-Warning ".env file not found at $EnvFile. Copy from .env.example and populate your AWS credentials."
    return
}

Get-Content $EnvFile | ForEach-Object {
    $line = $_.Trim()
    if ($line -and -not $line.StartsWith("#")) {
        $key, $value = $line -split "=", 2
        if ($key -and $value) {
            $key = $key.Trim()
            $value = $value.Trim()
            [System.Environment]::SetEnvironmentVariable($key, $value, "Process")
            Write-Host "Loaded: $key" -ForegroundColor Cyan
        }
    }
}

Write-Host "AWS credentials loaded into current session from .env!" -ForegroundColor Green

# Quick validation check
try {
    $identity = aws sts get-caller-identity --output json 2>$null | ConvertFrom-Json
    if ($identity) {
        Write-Host "Authenticated as AWS Account: $($identity.Account) (User/Role: $($identity.Arn))" -ForegroundColor Green
    }
} catch {
    # If invalid or empty, user will see standard message
}
