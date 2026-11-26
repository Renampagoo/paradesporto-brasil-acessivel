@echo off
rem Publica o site por um tunel ngrok (veja servidor	unel-ngrok.ps1 para as opcoes)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tunel-ngrok.ps1" -ComSenha %*
pause
