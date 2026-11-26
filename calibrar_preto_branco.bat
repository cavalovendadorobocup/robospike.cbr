@echo off
rem calibrar_preto_branco.bat -- mede PRETO, BRANCO e VAZIO no sensor A (frente) do HubGripper pela reflexao.
rem So o HubGripper precisa estar ligado. Siga as instrucoes que aparecem na janela.
cd /d "%~dp0"
pybricksdev run ble --name "HubGripper" calibrar_preto_branco.py
pause
