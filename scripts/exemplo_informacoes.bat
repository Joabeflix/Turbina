@echo off
chcp 65001 >nul
echo === Informações rápidas do computador ===
ver
echo.
echo Nome: %COMPUTERNAME%
echo Usuário: %USERNAME%
echo.
ipconfig | findstr /i "IPv4"
echo.
pause
