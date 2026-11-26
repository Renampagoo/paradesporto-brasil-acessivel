@echo off
rem Inicia o servidor local do site (veja servidor\iniciar-servidor.ps1 para as opcoes)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0iniciar-servidor.ps1" -Abrir %*
pause
