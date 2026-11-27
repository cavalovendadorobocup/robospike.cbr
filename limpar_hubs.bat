@echo off
rem limpar_hubs.bat -- APAGA o programa salvo nos dois hubs (grava o vazio.py por cima).
rem O hub guarda so um programa: gravar outro (gravar_nos_hubs.bat) tambem apaga o antigo.

set HUB_RODAS=HubDrive
set HUB_GARRA=HubGripper

cd /d "%~dp0"

echo Apagando o programa do hub da GARRA (%HUB_GARRA%)...
pybricksdev run ble --name "%HUB_GARRA%" --no-start vazio.py
echo Apagando o programa do hub das RODAS (%HUB_RODAS%)...
pybricksdev run ble --name "%HUB_RODAS%" --no-start vazio.py

echo.
echo Pronto: o botao do centro nao roda mais nada nos hubs (ate gravar de novo).
pause
