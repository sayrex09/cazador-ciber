@echo off
setlocal
cd /d "%~dp0"
set "PYTHONIOENCODING=utf-8"
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -c "import requests, bs4, pypdf" >nul 2>&1
  if not errorlevel 1 goto ejecutar
)
where uv >nul 2>&1
if not errorlevel 1 (
  uv sync --no-dev --python 3.13
) else if exist "%USERPROFILE%\.local\bin\uv.exe" (
  "%USERPROFILE%\.local\bin\uv.exe" sync --no-dev --python 3.13
) else (
  echo Falta uv para preparar Python. Instala uv desde https://docs.astral.sh/uv/getting-started/installation/
  pause
  exit /b 1
)
if errorlevel 1 (
  echo No se pudo instalar el entorno. Revisa la conexion a Internet.
  pause
  exit /b 1
)
:ejecutar
if "%~1"=="" (
  ".venv\Scripts\python.exe" -m cazador web
) else (
  ".venv\Scripts\python.exe" -m cazador %*
)
if errorlevel 1 pause
