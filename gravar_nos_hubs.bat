@echo off
rem gravar_nos_hubs.bat -- GRAVA os dois programas nos hubs, sem rodar (--no-start).
rem Depois disso o notebook nao e mais necessario: o programa fica salvo no hub, mesmo
rem desligando, ate gravar outro. Para rodar, no proprio hub:
rem   1. liga o HubGripper (garra) e aperta o botao do CENTRO -> roda o garra_servidor.py
rem   2. liga o HubDrive (rodas) e aperta o botao do CENTRO  -> roda o partida.py
rem   3. espera o HubDrive ficar pronto e aperta BLUETOOTH no HubDrive (largada)
rem Sem o notebook nao aparece o log: para ver o log, use o rodar_dois.bat.

set HUB_RODAS=HubDrive
set HUB_GARRA=HubGripper

cd /d "%~dp0"

echo Gravando no hub da GARRA (%HUB_GARRA%)...
pybricksdev run ble --name "%HUB_GARRA%" --no-start garra_servidor.py
if errorlevel 1 (
    echo !! nao gravou na GARRA: o hub esta ligado e perto? Feche outras janelas do pybricksdev.
    pause
    exit /b 1
)

echo Gravando no hub das RODAS (%HUB_RODAS%)...
pybricksdev run ble --name "%HUB_RODAS%" --no-start partida.py
if errorlevel 1 (
    echo !! nao gravou nas RODAS: o hub esta ligado e perto? Feche outras janelas do pybricksdev.
    pause
    exit /b 1
)

echo.
echo Pronto: os dois programas estao gravados nos hubs.
echo Para rodar sem o notebook: botao do CENTRO na GARRA, depois botao do CENTRO nas RODAS.
pause
