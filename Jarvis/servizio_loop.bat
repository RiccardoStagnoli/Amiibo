@echo off
chcp 65001 >nul
set PYTHONUTF8=1
set PY=py
where py >nul 2>nul || set PY=python
:ciclo
if "%1"=="whatsapp" if not exist "%~dp0whatsapp\node_modules\whatsapp-web.js" (echo Componenti WhatsApp mancanti: li installo ora, attendi... & cd /d "%~dp0whatsapp" & set PUPPETEER_SKIP_DOWNLOAD=true & call npm install)
if "%1"=="whatsapp" (cd /d "%~dp0whatsapp" & node servizio_whatsapp.js)
if "%1"=="pannello" (cd /d "%~dp0" & %PY% server.py)
if "%1"=="ascolto"  (cd /d "%~dp0" & %PY% ascolto.py)
if "%1"=="alexa" if not exist "%~dp0whatsapp\node_modules\alexa-remote2" (timeout /t 60 >nul)
if "%1"=="alexa"    (cd /d "%~dp0whatsapp" & node servizio_alexa.js)
echo Servizio %1 fermo. Riavvio tra 15 secondi...
timeout /t 15 >nul
goto ciclo
