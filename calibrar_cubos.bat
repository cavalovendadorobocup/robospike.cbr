@echo off
rem calibrar_cubos.bat -- calibra a cor dos cubos no sensor A (frente) do HubGripper.
rem So o HubGripper precisa estar ligado. Siga as instrucoes que aparecem na janela.
cd /d "%~dp0"
pybricksdev run ble --name "HubGripper" calibrar_cubos.py
pause
