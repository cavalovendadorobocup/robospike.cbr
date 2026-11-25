@echo off
rem calibrar_hsv.bat -- calibra o HSV das lixeiras na mao, no HubGripper (garra).
rem So o HubGripper precisa estar ligado. Siga as instrucoes que aparecem na janela.
cd /d "%~dp0"
pybricksdev run ble --name "HubGripper" calibrar_hsv.py
pause
