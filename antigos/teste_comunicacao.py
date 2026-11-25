# teste_comunicacao.py -- roda no HUB DAS RODAS. Nao move as rodas.
#
# Testa a conversa com o hub da garra (garra_servidor.py rodando nele).
# Cada aperto do botao ESQUERDA envia o proximo comando da lista e mostra a
# resposta. Enquanto espera, imprime a distancia e a cor que a garra envia.
# CENTER para o programa.
#
# NADA aqui foi testado no robo.

from pybricks.hubs import PrimeHub
from pybricks.parameters import Button
from pybricks.tools import wait, StopWatch

CANAL_COMANDO = 1
CANAL_STATUS = 2

NADA, ABRIR, LER_COR, PEGAR, EMPILHAR, SOLTAR, ZERAR = 0, 1, 2, 3, 4, 5, 6
NOMES_CMD = ("NADA", "ABRIR", "LER_COR", "PEGAR", "EMPILHAR", "SOLTAR", "ZERAR")
PRONTO, OCUPADO, FEITO, FALHOU = 0, 1, 2, 3
NOMES_ESTADO = ("PRONTO", "OCUPADO", "FEITO", "FALHOU")
CORES = ("NADA", "BRANCO", "VERMELHO", "AMARELO", "VERDE", "AZUL", "INCERTA")

TIMEOUT_COMANDO_MS = 15000


class LinkGarra:
    """Conversa com o hub da garra. Reutilizavel depois no programa da cidade."""

    def __init__(self, radio):
        self.radio = radio
        self.seq = 0
        self.radio.broadcast((0, NADA))

    def status(self):
        """(seq, estado, distancia_mm, cor) ou None se nada chegou."""
        return self.radio.observe(CANAL_STATUS)

    def distancia_mm(self):
        st = self.status()
        return None if st is None else st[2]

    def enviar(self, comando, timeout_ms=TIMEOUT_COMANDO_MS):
        """Envia e espera FEITO/FALHOU. Devolve o status final ou None (timeout)."""
        self.seq += 1
        self.radio.broadcast((self.seq, comando))
        cron = StopWatch()
        while cron.time() < timeout_ms:
            st = self.status()
            if st is not None and st[0] == self.seq and st[1] in (FEITO, FALHOU):
                return st
            wait(30)
        return None


def mostrar(st):
    if st is None:
        return "sem resposta da garra"
    return "estado %s | distancia %d mm | cor %s" % (
        NOMES_ESTADO[st[1]], st[2], CORES[st[3]])


try:
    from pybricks.messaging import BLERadio
    hub = PrimeHub()
    radio = BLERadio(broadcast_channel=CANAL_COMANDO, observe_channels=[CANAL_STATUS])
except ImportError:
    hub = PrimeHub(broadcast_channel=CANAL_COMANDO, observe_channels=[CANAL_STATUS])
    radio = hub.ble
link = LinkGarra(radio)

# Sequencia de teste do empilhamento (coloque os cubos a mao):
PASSOS = (
    (ABRIR, "garra deve abrir"),
    (LER_COR, "ponha o CUBO 1 na frente da garra"),
    (PEGAR, "garra fecha no cubo 1 e sobe"),
    (LER_COR, "ponha o CUBO 2 embaixo do cubo 1 (a cor lida e do cubo 2?)"),
    (EMPILHAR, "solta o cubo 1 em cima do 2, desce e pega os dois"),
    (SOLTAR, "desce e abre: os dois cubos ficam no chao"),
)

print("Aperte ESQUERDA para cada passo. CENTER para.")
for comando, explicacao in PASSOS:
    print("\nPROXIMO:", NOMES_CMD[comando], "-", explicacao)
    t = 0
    while Button.LEFT not in hub.buttons.pressed():
        if t % 20 == 0:
            print("  agora:", mostrar(link.status()))
        t += 1
        wait(25)
    while Button.LEFT in hub.buttons.pressed():
        wait(20)
    cron = StopWatch()
    st = link.enviar(comando)
    print("RESPOSTA em %d ms:" % cron.time(), mostrar(st))

print("\nFim do teste.")
