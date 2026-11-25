@echo off
rem calibrar_giro.bat -- mede o erro do giroscopio do HubDrive (gira em cima de uma linha preta).
rem So o HubDrive precisa estar ligado. Siga as instrucoes que aparecem na janela.
cd /d "%~dp0"
pybricksdev run ble --name "HubDrive" calibrar_giro.py
pause
