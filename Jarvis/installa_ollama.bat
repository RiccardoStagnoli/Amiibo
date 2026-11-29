@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Installazione IA locale (Ollama) per Jarvis
set PY=py
where py >nul 2>nul || set PY=python
echo === IA locale per Jarvis: Ollama (gratis, gira sul tuo PC) ===
echo.
where ollama >nul 2>nul && goto modello
if exist "%LOCALAPPDATA%\Programs\Ollama\ollama.exe" goto modello
where winget >nul 2>nul || (echo winget non trovato: scarica Ollama da https://ollama.com/download , installalo e rilancia questo file. & pause & exit /b 1)
echo Installo Ollama...
winget install -e --id Ollama.Ollama --accept-source-agreements --accept-package-agreements
if errorlevel 1 (echo. & echo ERRORE: installazione di Ollama non riuscita. Scaricalo da https://ollama.com/download e rilancia questo file. & pause & exit /b 1)
:modello
set "PATH=%PATH%;%LOCALAPPDATA%\Programs\Ollama"
rem Ollama deve essere acceso (di solito parte da solo dopo l'installazione)
ollama list >nul 2>nul || (start "" /min ollama serve & timeout /t 5 >nul)
for /f %%m in ('powershell -NoProfile -Command "[math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory/1GB)"') do set RAM=%%m
set MODELLO=qwen2.5:3b
if %RAM% GEQ 15 set MODELLO=qwen2.5:7b
echo RAM del PC: %RAM% GB. Scarico il modello %MODELLO% (alcuni GB, solo la prima volta)...
ollama pull %MODELLO%
if errorlevel 1 (echo. & echo ERRORE: download del modello non riuscito. Controlla internet e lo spazio su disco. & pause & exit /b 1)
%PY% imposta_config.py MODELLO_OLLAMA %MODELLO%
%PY% imposta_config.py IA_PREFERITA ollama
echo.
choice /m "Vuoi anche il modello che guarda le foto (per 'Cos'e'?' dalla fotocamera, circa 1,7 GB)"
if errorlevel 2 goto fine
ollama pull moondream
:fine
echo.
echo Fatto. Riavvia avvia_server_jarvis.bat e prova a dire a JV: "sono stanco morto" oppure "di' a Marco che arrivo tardi".
pause
