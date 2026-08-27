@echo off
REM Lance Maintenance Manager (apres avoir execute Installer_Windows.bat une fois)
title Maintenance Manager
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Le logiciel n'est pas encore installe.
    echo Double-cliquez d'abord sur "Installer_Windows.bat".
    pause
    exit /b 1
)
start "" .venv\Scripts\pythonw.exe main.py
