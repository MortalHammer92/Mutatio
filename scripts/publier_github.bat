@echo off
rem Met le projet sur GitHub et declenche la fabrication des installeurs (Windows, Mac, Linux).
rem Avant : cree un depot VIDE sur https://github.com/new (sans README, sans licence, sans .gitignore).
setlocal
cd /d "%~dp0\.."

git --version >nul 2>&1
if errorlevel 1 (
  echo Git est introuvable. Installe-le depuis https://git-scm.com puis relance ce script.
  pause
  exit /b 1
)

for /f "delims=" %%v in ('python -c "import mutatio; print(mutatio.VERSION)"') do set VERSION=%%v
if "%VERSION%"=="" set /p VERSION=Numero de version (ex. 1.0.0) :

if not exist .git (
  git init -b main || goto erreur
)

git remote get-url origin >nul 2>&1
if not errorlevel 1 goto envoyer
echo.
set /p DEPOT=Adresse du depot GitHub (ex. https://github.com/MortalHammer92/Mutatio.git) : 
git remote add origin %DEPOT% || goto erreur

:envoyer
git add . || goto erreur
git commit -m "Version %VERSION%"
git push -u origin main || goto erreur

git tag v%VERSION% 2>nul
git push origin v%VERSION% || goto erreur

echo.
echo C'est en ligne ! GitHub fabrique maintenant les installeurs (10 a 20 minutes).
echo Suis l'avancement dans l'onglet "Actions" du depot, puis recupere-les dans "Releases".
pause
exit /b 0

:erreur
echo.
echo Une etape a echoue (voir le message ci-dessus).
pause
exit /b 1
