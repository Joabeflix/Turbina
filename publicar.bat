@echo off
rem Publica uma nova versao no GitHub. Uso: publicar.bat [versao]
cd /d "%~dp0"
if not exist "venv\Scripts\python.exe" (
    py -3 -m venv venv || python -m venv venv || goto :erro
)
venv\Scripts\python.exe -c "import PySide6" >nul 2>&1 || venv\Scripts\python.exe -m pip install -r requirements.txt || goto :erro
venv\Scripts\python.exe publicar.py %*
set "CODE=%errorlevel%"
pause
exit /b %CODE%

:erro
echo.
echo Nao foi possivel preparar o ambiente. Instale o Python 3.12 ou superior em https://www.python.org
pause
exit /b 1
