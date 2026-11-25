# partida.py -- PROGRAMA DO HUB DAS RODAS (HubDrive). E este que se roda:
#
#     pybricksdev run ble --name "HubDrive" partida.py
#
# Ele usa os outros arquivos da pasta (o pybricksdev manda todos juntos):
#   config.py      tudo que se ajusta (velocidades, medidas, mapa, cores do piso)
#   comum.py       pecas pequenas (ParadaSegura, angulos)
#   cores.py       cores do piso (sensor A de baixo)
#   robo.py        hardware e movimentos (retas, giros, de lado, alinhamento)
#   rota.py        rota do Ecoponto (verde -> azul final)
#   lixeiras.py    contagem e posicao das lixeiras
#   garra_link.py  conversa com o HubGripper
#   coleta.py      coleta dos cubos na cidade
#
# Parada de emergencia: CENTER + BLUETOOTH.

from pybricks.parameters import Color

from config import *
from comum import ParadaSegura
from robo import Robo
import rota
import lixeiras
import garra_link
import coleta


def principal():
    robo = Robo()
    try:
        robo.inicializar()
        if USAR_GARRA:
            garra_link.verificar(robo)
        rota.executar(robo, lixeiras.amostrar)
        robo.freiar()
        print("Rota do Ecoponto concluida (azul).")
        if not USAR_GARRA:
            lixeiras.simular()
        elif CONTAR_LIXEIRAS_NA_ROTA:
            lixeiras.contar()
        if FAZER_COLETA:
            robo.hub.light.on(Color.WHITE)
            coleta.coletar(robo)
            print("COLETA CONCLUIDA")
        robo.hub.light.on(Color.GREEN)
    except ParadaSegura as erro:
        robo.freiar()
        robo.hub.light.on(Color.RED)
        print("PARADA SEGURA:", erro)
    except Exception as erro:
        robo.freiar()
        robo.hub.light.on(Color.RED)
        print("ERRO INESPERADO:", erro)
        raise


principal()
