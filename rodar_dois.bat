@echo off
rem rodar_dois.bat -- manda e roda os dois programas, um em cada hub.
rem Abre duas janelas: uma da garra (HubGripper) e outra das rodas (HubDrive).
rem O pybricksdev manda junto os arquivos que cada programa usa (import).

set HUB_RODAS=HubDrive
set HUB_GARRA=HubGripper

cd /d "%~dp0"

echo Iniciando o hub da GARRA (%HUB_GARRA%)...
start "GARRA - %HUB_GARRA%" cmd /k pybricksdev run ble --name "%HUB_GARRA%" garra_servidor.py

rem espera a garra conectar, zerar (abrindo) e ficar pronta antes das rodas
timeout /t 20 /nobreak >nul

echo Iniciando o hub das RODAS (%HUB_RODAS%)...
start "RODAS - %HUB_RODAS%" cmd /k pybricksdev run ble --name "%HUB_RODAS%" partida.py
