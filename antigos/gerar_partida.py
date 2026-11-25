#!/usr/bin/env python3
"""gerar_partida.py -- roda NO COMPUTADOR. Monta partida.py = main.py + coleta_parte.py.

partida.py e o arquivo unico que vai ao hub das rodas: rota do Ecoponto e, ao
terminar no azul, a coleta da cidade. Rode de novo sempre que mudar main.py ou
coleta_parte.py:

    python gerar_partida.py
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
main = open(os.path.join(AQUI, "main.py"), encoding="utf-8").read().rstrip()
coleta = open(os.path.join(AQUI, "coleta_parte.py"), encoding="utf-8").read()

# 1. tira a chamada final do main.py (a partida chama principal_partida()).
if not main.endswith("\nprincipal()"):
    raise SystemExit("main.py nao termina com 'principal()': nao sei onde cortar.")
main = main[: -len("principal()")].rstrip() + "\n"

# 2. hub + radio para a garra (so se USAR_GARRA = True). Usa BLERadio (Pybricks novo);
#    se nao existir, usa o jeito antigo (canais no PrimeHub).
velho = "        self.hub = PrimeHub(top_side=HUB_LADO_CIMA, front_side=HUB_LADO_FRENTE)\n"
novo = (
    "        self.radio = None\n"
    "        if USAR_GARRA:\n"
    "            try:\n"
    "                from pybricks.messaging import BLERadio\n"
    "                self.hub = PrimeHub(top_side=HUB_LADO_CIMA, front_side=HUB_LADO_FRENTE)\n"
    "                self.radio = BLERadio(broadcast_channel=CANAL_COMANDO,\n"
    "                                      observe_channels=[CANAL_STATUS])\n"
    "            except ImportError:\n"
    "                self.hub = PrimeHub(top_side=HUB_LADO_CIMA, front_side=HUB_LADO_FRENTE,\n"
    "                                    broadcast_channel=CANAL_COMANDO,\n"
    "                                    observe_channels=[CANAL_STATUS])\n"
    "                self.radio = self.hub.ble\n"
    "        else:\n"
    "            self.hub = PrimeHub(top_side=HUB_LADO_CIMA, front_side=HUB_LADO_FRENTE)\n"
)
if main.count(velho) != 1:
    raise SystemExit("Nao achei a criacao do PrimeHub em main.py.")
main = main.replace(velho, novo)

cabecalho = (
    "# partida.py -- GERADO por gerar_partida.py a partir de main.py + coleta_parte.py.\n"
    "# NAO edite aqui: edite main.py ou coleta_parte.py e rode: python gerar_partida.py\n\n"
)
saida = os.path.join(AQUI, "partida.py")
open(saida, "w", encoding="utf-8").write(cabecalho + main + coleta)
print("partida.py gerado (%d linhas)." % (cabecalho + main + coleta).count("\n"))
