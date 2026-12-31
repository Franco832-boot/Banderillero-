@echo off
setlocal
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0instalar_windows.ps1" %*
if errorlevel 1 (
    echo Fallo la instalacion. Revisa el mensaje anterior.
    pause
    exit /b 1
)
echo Instalacion completa. Ejecuta iniciar_fsx.bat.
pause
