@echo off
REM ==========================================================================
REM  Maintenance Manager - construction de l'application Windows
REM  Produit : dist\MaintenanceManager\MaintenanceManager.exe
REM  puis (si Inno Setup est installe) : dist\Setup_MaintenanceManager.exe
REM ==========================================================================
setlocal
cd /d "%~dp0\.."

echo [1/5] Creation de l'environnement virtuel...
if not exist .venv (
    python -m venv .venv || goto :erreur
)
call .venv\Scripts\activate.bat

echo [2/5] Installation des dependances...
python -m pip install --upgrade pip >nul
pip install -r requirements.txt || goto :erreur
pip install pyinstaller pywebview || goto :erreur

echo [3/5] Generation du manuel d'exemple...
python -m outils.generer_manuel_exemple

echo [4/5] Compilation de l'executable...
pyinstaller build_tools\MaintenanceManager.spec --noconfirm --clean || goto :erreur

echo [5/5] Creation de l'installateur (Inno Setup)...
set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if exist "%ISCC%" (
    "%ISCC%" build_tools\installateur.iss || goto :erreur
    echo Installateur genere : dist\Setup_MaintenanceManager.exe
) else (
    echo Inno Setup non detecte : seul l'executable a ete genere.
    echo Telechargez Inno Setup 6 sur https://jrsoftware.org/isdl.php pour produire Setup.exe
)

echo.
echo Construction terminee avec succes.
goto :fin

:erreur
echo.
echo *** ERREUR pendant la construction ***
exit /b 1

:fin
endlocal
