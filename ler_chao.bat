@echo off
rem ler_chao.bat -- mostra o que os sensores de baixo A e B do HubDrive leem em cada cor.
rem So o HubDrive precisa estar ligado. Siga as instrucoes que aparecem na janela.
cd /d "%~dp0"
pybricksdev run ble --name "HubDrive" ler_chao.py
pause
