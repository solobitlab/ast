@echo off
rem Double-click to install ast on Windows (runs install.ps1 next to this file).
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1" %*
echo.
echo Feche e abra o terminal e digite: ast
pause
