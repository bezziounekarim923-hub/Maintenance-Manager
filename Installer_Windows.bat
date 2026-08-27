@echo off
REM ==========================================================================
REM  Maintenance Manager - Installation et lancement (double-cliquez ce fichier)
REM  Prerequis : Python 3.11 ou plus recent installe sur le PC
REM              (https://www.python.org/downloads/  -> cocher "Add python.exe to PATH")
REM ==========================================================================
title Maintenance Manager - Installation
cd /d "%~dp0"
chcp 65001 >nul

echo ==========================================================
echo    MAINTENANCE MANAGER - Installation sur ce PC
echo ==========================================================
echo.

REM --- 1. Verification de Python -------------------------------------------
set "PY="
where py >nul 2>&1 && set "PY=py -3"
if not defined PY (
    where python >nul 2>&1 && set "PY=python"
)
if not defined PY (
    echo [ERREUR] Python n'est pas installe sur ce PC.
    echo.
    echo  1. Telechargez Python sur https://www.python.org/downloads/
    echo  2. Pendant l'installation, COCHEZ la case "Add python.exe to PATH"
    echo  3. Relancez ce fichier.
    echo.
    pause
    exit /b 1
)
echo [1/4] Python detecte.

REM --- 2. Environnement virtuel --------------------------------------------
if not exist ".venv" (
    echo [2/4] Creation de l'environnement Python ^(une seule fois^)...
    %PY% -m venv .venv || goto :erreur
) else (
    echo [2/4] Environnement Python deja present.
)

REM --- 3. Dependances -------------------------------------------------------
echo [3/4] Installation des composants ^(peut prendre 2 a 3 minutes^)...
call .venv\Scripts\python.exe -m pip install --upgrade pip --quiet
call .venv\Scripts\python.exe -m pip install -r requirements.txt --quiet || goto :erreur
call .venv\Scripts\python.exe -m pip install pywebview --quiet

REM --- 4. Raccourci sur le Bureau ------------------------------------------
echo [4/4] Creation du raccourci sur le Bureau...
set "LANCEUR=%~dp0Lancer_Maintenance_Manager.bat"
powershell -NoProfile -Command ^
  "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Desktop')+'\Maintenance Manager.lnk');" ^
  "$s.TargetPath='%LANCEUR%'; $s.WorkingDirectory='%~dp0'; $s.Description='Gestion de maintenance preventive'; $s.Save()" >nul 2>&1

echo.
echo ==========================================================
echo    INSTALLATION TERMINEE
echo ==========================================================
echo  Compte par defaut : admin / admin
echo  Un raccourci "Maintenance Manager" a ete cree sur le Bureau.
echo.
choice /C ON /N /M "Voulez-vous charger des donnees de demonstration ? (O/N) : "
if errorlevel 2 goto :lancer
call .venv\Scripts\python.exe -m outils.donnees_demo

:lancer
echo.
echo Lancement de l'application...
call .venv\Scripts\python.exe main.py
goto :fin

:erreur
echo.
echo *** ERREUR pendant l'installation ***
echo Verifiez votre connexion Internet (necessaire uniquement pour cette etape)
echo puis relancez ce fichier.
pause
exit /b 1

:fin
