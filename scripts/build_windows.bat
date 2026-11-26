@echo off
rem Fabrique l'installeur Windows sur ton PC.
rem Prerequis : Python 3.10+ (python.org ou uv). Resultat : dist\Mutatio-Setup-Windows.exe
setlocal
cd /d "%~dp0\.."

rem Le faux python.exe du Microsoft Store repond a "where python" : on teste vraiment Python.
python -c "import sys" >nul 2>&1
if errorlevel 1 (
  echo Python est introuvable. Installe-le depuis https://www.python.org puis relance ce script.
  pause
  exit /b 1
)

if not exist .venv (
  echo Creation de l'environnement .venv...
  python -m venv .venv || goto erreur
)
call .venv\Scripts\activate.bat || goto erreur
python -m pip install --upgrade pip >nul
python -m pip install -r requirements-dev.txt || goto erreur

if not exist outils\typst.exe (
  powershell -NoProfile -ExecutionPolicy Bypass -File scripts\telecharger_outils.ps1 || goto erreur
)

python -m pytest -q || goto erreur
python scripts\construire.py || goto erreur
echo.
echo Termine ! Regarde dans le dossier dist\
pause
exit /b 0

:erreur
echo.
echo Une etape a echoue (voir le message ci-dessus).
pause
exit /b 1
