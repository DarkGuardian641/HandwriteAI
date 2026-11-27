@echo off
title HandwriteAI - Local Runner
color 0A

echo =======================================================
echo          HandwriteAI: Starting Local Development
echo =======================================================
echo.

set "ROOT_DIR=%~dp0"
if "%ROOT_DIR:~-1%"=="\" set "ROOT_DIR=%ROOT_DIR:~0,-1%"

:: 1. Ensure frontend has local development env configured
echo [*] Checking frontend local environment configuration...
if not exist "%ROOT_DIR%\frontend\.env.development" (
    echo VITE_API_BASE_URL=http://localhost:8000> "%ROOT_DIR%\frontend\.env.development"
    echo [*] Created frontend\.env.development pointing to http://localhost:8000
)

:: 2. Launch Backend Simulator using the absolute path to .venv python
echo [*] Starting Python backend server on http://localhost:8000 ...
start "HandwriteAI - Backend Server" cmd /k "cd /d "%ROOT_DIR%\backend" && "%ROOT_DIR%\.venv\Scripts\python.exe" dev_server.py"

:: Give backend a second to initialize
timeout /t 2 /nobreak >nul

:: 3. Launch Frontend Vite Dev Server
echo [*] Starting React + Vite frontend on http://localhost:5173 ...
start "HandwriteAI - Frontend Server" cmd /k "cd /d "%ROOT_DIR%\frontend" && npm run dev"

echo.
echo =======================================================
echo   HandwriteAI is now running locally!
echo   Frontend : http://localhost:5173
echo   Backend  : http://localhost:8000
echo =======================================================
echo.
echo Both servers have been launched in separate terminal windows.
echo Opening browser in 3 seconds...
timeout /t 3 /nobreak >nul
start http://localhost:5173
exit
