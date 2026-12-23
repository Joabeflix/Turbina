@echo off
rem Compila o Turbina em dist\Turbina.exe: prepara o ambiente, testa, compila e valida o .exe.
cd /d "%~dp0"
if not exist "venv\Scripts\python.exe" (
    echo Criando o ambiente virtual...
    py -3 -m venv venv || python -m venv venv || goto :erro
)
set "PY=venv\Scripts\python.exe"

echo [1/4] Instalando dependencias...
%PY% -m pip install --disable-pip-version-check -q -r requirements-dev.txt || goto :erro
echo [2/4] Rodando os testes...
%PY% -m unittest discover -s tests -t . || goto :erro
echo [3/4] Compilando...
%PY% build.py || goto :erro
echo [4/4] Testando o executavel...
start "" /wait "dist\Turbina.exe" --selftest
if not "%errorlevel%"=="0" goto :erro

echo.
echo Pronto: %~dp0dist\Turbina.exe
if /i not "%~1"=="/sem-pausa" pause
exit /b 0

:erro
echo.
echo A compilacao falhou. Veja as mensagens acima.
if /i not "%~1"=="/sem-pausa" pause
exit /b 1
