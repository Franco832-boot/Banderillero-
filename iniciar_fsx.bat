@echo off
setlocal
cd /d "%~dp0"
set "PYTHON=%LOCALAPPDATA%\LiteStar\Python312-x86\python.exe"
if not exist "%PYTHON%" goto fallo
"%PYTHON%" fsx.py
if errorlevel 1 goto fallo
"%PYTHON%" main.py --fsx
if errorlevel 1 goto fallo
exit /b 0
:fallo
echo Revisa el mensaje anterior y ejecuta instalar_windows.bat para verificar las dependencias.
pause
exit /b 1
