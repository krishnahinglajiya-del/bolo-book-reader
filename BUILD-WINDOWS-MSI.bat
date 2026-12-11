@echo off
title Building Bolo Book Reader for Windows
cd /d "%~dp0"
where node >nul 2>nul
if errorlevel 1 (
  echo.
  echo Node.js is not installed. Download the LTS version from https://nodejs.org
  echo Install it, then double-click this file again.
  pause
  exit /b 1
)
echo Installing (first time takes a few minutes)...
call npm install --omit=optional || goto :fail
echo Building the Windows MSI installer...
call npm run dist:msi || goto :fail
echo.
echo DONE! Your installer is in the "dist" folder:
echo   Bolo Book Reader Setup 1.1.0.exe   (installer)
echo   Bolo-Book-Reader-1.1.0.msi          (MSI installer)
echo   Bolo-Book-Reader-Portable-1.1.0.exe (no install needed)
start "" "%~dp0dist"
pause
exit /b 0
:fail
echo.
echo Something went wrong. Check your internet connection and try again.
pause
exit /b 1