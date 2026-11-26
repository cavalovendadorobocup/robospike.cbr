@echo off
rem calibrar_preto_branco_F.bat -- mede PRETO, BRANCO e VAZIO no sensor F (frente) do HubGripper pela reflexao.
rem So o HubGripper precisa estar ligado. Siga as instrucoes que aparecem na janela.
cd /d "%~dp0"
python atualizar_calibracao_pb.py F
pause
