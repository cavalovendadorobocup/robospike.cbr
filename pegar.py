"""Integra os sensores da frente (E distancia, F cor) com a garra.

Fluxo:
  ESPERANDO  -> ultrassonico ve algo perto -> confirma a cor
  cor e alvo -> fecha a garra -> se pegou, sobe -> SEGURANDO
  cor nao e alvo ou fechou no vazio -> IGNORANDO
  IGNORANDO  -> objeto sai da frente (> DIST_SAIU_MM) -> ESPERANDO
  SEGURANDO  -> botao ESQUERDA: desce, abre -> IGNORANDO

O robo nao anda neste programa; so a garra e o elevador se mexem.
CENTER interrompe.
"""

from pybricks.hubs import PrimeHub
from pybricks.parameters import Button
from pybricks.tools import wait

from garra import Garra
from sensores import SensoresGarra

# ---------------------------------------------------------------------------
# AJUSTAR
# ---------------------------------------------------------------------------
CORES_ALVO = ("VERMELHO", "AMARELO", "VERDE", "AZUL")  # cores que a garra pega
DIST_PEGAR_MM = 60        # objeto a esta distancia ou menos = na posicao de pegar
DIST_SAIU_MM = 100        # objeto mais longe que isto = saiu da frente
LEITURAS_COR = 5          # leituras seguidas iguais para confirmar a cor

hub = PrimeHub()
sensores = SensoresGarra()
garra = Garra()


def confirmar_cor():
    """Le a cor varias vezes; so devolve uma cor se todas as leituras baterem."""
    primeira, _ = sensores.ler_cor()
    for _ in range(LEITURAS_COR - 1):
        wait(30)
        nome, _ = sensores.ler_cor()
        if nome != primeira:
            return "INCERTA"
    return primeira


garra.zerar()
garra.abrir()
estado = "ESPERANDO"
print("PRONTO: garra aberta, esperando objeto.")

while True:
    distancia = sensores.distancia_mm()

    if estado == "ESPERANDO":
        if distancia <= DIST_PEGAR_MM:
            cor = confirmar_cor()
            print("OBJETO a", distancia, "mm | cor:", cor)
            if cor in CORES_ALVO:
                if garra.fechar():
                    garra.subir()
                    estado = "SEGURANDO"
                    print("SEGURANDO objeto", cor, "| ESQUERDA solta.")
                else:
                    print("Fechou no vazio; abrindo de novo.")
                    garra.abrir()
                    estado = "IGNORANDO"
            else:
                print("Cor", cor, "nao e alvo; ignorando ate sair da frente.")
                estado = "IGNORANDO"

    elif estado == "IGNORANDO":
        if distancia > DIST_SAIU_MM:
            estado = "ESPERANDO"
            print("Frente livre; esperando objeto.")

    elif estado == "SEGURANDO":
        if Button.LEFT in hub.buttons.pressed():
            garra.descer()
            garra.abrir()
            estado = "IGNORANDO"
            print("SOLTOU.")

    wait(50)
