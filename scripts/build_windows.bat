@echo off
rem Builds the Windows installer on your PC.
rem Requires Python 3.10+ (python.org or uv). Result: dist\Mutatio-Setup-Windows.exe
setlocal
cd /d "%~dp0\.."

rem The fake Microsoft Store python.exe answers "where python": really test Python.
python -c "import sys" >nul 2>&1
if errorlevel 1 (
  echo Python was not found. Install it from https://www.python.org then run this script again.
  pause
  exit /b 1
)

if not exist .venv\Scripts\python.exe (
  echo Creating the .venv environment...
  python -m venv .venv || goto failed
)
rem Use the environment's own python.exe (not "activate"): it keeps working if the folder was moved.
set "PY=.venv\Scripts\python.exe"
"%PY%" -m pip install --upgrade pip >nul
"%PY%" -m pip install -r requirements-dev.txt || goto failed

if not exist tools\typst.exe (
  powershell -NoProfile -ExecutionPolicy Bypass -File scripts\download_tools.ps1 || goto failed
)

"%PY%" -m pytest -q || goto failed
"%PY%" scripts\build.py || goto failed
echo.
echo Done! Look in the dist\ folder.
pause
exit /b 0

:failed
echo.
echo A step failed (see the message above).
pause
exit /b 1
