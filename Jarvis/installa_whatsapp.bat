@echo off
chcp 65001 >nul
cd /d "%~dp0whatsapp"
title Installazione WhatsApp e Alexa per Jarvis
where npm >nul 2>nul || (echo ERRORE: Node.js non installato. Segui DA_FARE, passaggio 2. & pause & exit /b 1)
rem Niente browser interno da 200 MB: Jarvis usa Chrome o Edge gia installati sul PC.
set PUPPETEER_SKIP_DOWNLOAD=true
rem Pulizia di eventuali installazioni rimaste a meta (cartella del browser rovinata, file bloccati).
if exist "%USERPROFILE%\.cache\puppeteer" rmdir /s /q "%USERPROFILE%\.cache\puppeteer"
if exist node_modules (echo Tolgo l'installazione precedente... & rmdir /s /q node_modules)
if exist node_modules (echo. & echo ERRORE: alcuni file sono bloccati. Chiudi tutte le finestre nere di Jarvis, riavvia il PC e rilancia questo file. & pause & exit /b 1)
echo Installo WhatsApp e Alexa (qualche minuto)...
call npm install
if errorlevel 1 (echo. & echo ERRORE: installazione non riuscita. Manda una foto di questa finestra.) else (echo. & echo Installazione completata. Ora avvia avvia_server_jarvis.bat)
pause
