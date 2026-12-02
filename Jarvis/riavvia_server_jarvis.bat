@echo off
chcp 65001 >nul
cd /d "%~dp0"
rem Questa finestra NON deve chiamarsi "JARVIS - ...", altrimenti si chiuderebbe da sola.
title Riavvio di Jarvis
echo Spengo Jarvis (WhatsApp e Alexa salvano la sessione)...
curl -s -m 5 -X POST http://127.0.0.1:3010/esci >nul 2>nul
curl -s -m 5 -X POST http://127.0.0.1:3011/esci >nul 2>nul
timeout /t 3 /nobreak >nul
rem chiude le finestre dei servizi (JARVIS - WhatsApp, Pannello, Ascolto, Alexa) con tutto quello che hanno aperto
taskkill /F /T /FI "WINDOWTITLE eq JARVIS - *" >nul 2>nul
rem se le finestre stanno nel Terminale di Windows il titolo non basta: chiudo anche per nome del servizio
powershell -NoProfile -Command "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*servizio_loop.bat*' } | ForEach-Object { taskkill /F /T /PID $_.ProcessId }" >nul 2>nul
timeout /t 3 /nobreak >nul
echo Riaccendo Jarvis...
call "%~dp0avvia_server_jarvis.bat"
