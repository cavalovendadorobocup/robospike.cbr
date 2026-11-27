# cores.py -- nomes das cores e leitura do piso pelos sensores A/B de baixo.

from config import *

VERMELHO = "VERMELHO"
AMARELO = "AMARELO"
VERDE = "VERDE"
AZUL = "AZUL"
PRETO = "PRETO"
BRANCO = "BRANCO"
TRANSICAO = "TRANSICAO"
DESCONHECIDO = "DESCONHECIDO"

REFERENCIAS = (AMARELO, AZUL, VERDE)
CORES_IMEDIATAS = (VERMELHO, PRETO, TRANSICAO)    # sem debounce
CORES_GERAIS = (VERDE, PRETO, BRANCO, TRANSICAO)  # "seguir em frente"

# Cores que o HubGripper manda (codigo = posicao na lista; igual ao garra_cores.py)
CORES_GARRA = ("NADA", "BRANCO", "VERMELHO", "AMARELO", "VERDE", "AZUL", "INCERTA", "MARROM", "PRETO")
CORES_CUBO = ("VERMELHO", "AMARELO", "VERDE", "AZUL", "MARROM", "PRETO")   # cores que a garra pega


def classificar_hsv(h, s, v):
    """Cor do piso. Ordem: preto, vermelho, amarelo, verde, azul, branco."""
    if v <= PRETO_V_MAX:
        return PRETO
    if s >= VERMELHO_S_MIN and (h >= VERMELHO_H_MIN or h <= VERMELHO_H_MAX):
        return VERMELHO
    if AMARELO_H_MIN <= h <= AMARELO_H_MAX and s >= AMARELO_S_MIN:
        return AMARELO
    if VERDE_H_MIN <= h <= VERDE_H_MAX and s >= VERDE_S_MIN:
        return VERDE
    if AZUL_H_MIN <= h <= AZUL_H_MAX and s >= AZUL_S_MIN:
        return AZUL
    if s <= BRANCO_S_MAX and v >= BRANCO_V_MIN:
        return BRANCO
    return DESCONHECIDO


def combinar(a, b):
    """Junta as leituras do A (esq) e do B (dir) numa so."""
    if a == VERMELHO or b == VERMELHO:
        return VERMELHO
    a_ref = a in REFERENCIAS
    b_ref = b in REFERENCIAS
    if a_ref and b_ref:
        return a if a == b else TRANSICAO
    if a_ref or b_ref:
        ref = a if a_ref else b
        outro = b if a_ref else a
        if outro == PRETO or outro == BRANCO:
            return ref
        if outro == DESCONHECIDO and REFERENCIA_VENCE_DESCONHECIDO:
            return ref
        return DESCONHECIDO
    if (a == PRETO and b == BRANCO) or (a == BRANCO and b == PRETO):
        return TRANSICAO
    if a == PRETO or b == PRETO:
        return PRETO
    if a == BRANCO or b == BRANCO:
        return BRANCO
    return DESCONHECIDO


class FiltroCor:
    """VERMELHO, PRETO e TRANSICAO valem na hora; as outras precisam de
    CONFIRMACOES_COR leituras iguais (amarelo: CONFIRMACOES_AMARELO)."""

    def __init__(self):
        self.reiniciar()

    def reiniciar(self):
        self.confirmada = None
        self.candidata = None
        self.contagem = 0

    def atualizar(self, bruta):
        if bruta in CORES_IMEDIATAS:
            self.confirmada = bruta
            self.candidata = None
            self.contagem = 0
        else:
            if bruta == self.candidata:
                self.contagem += 1
            else:
                self.candidata = bruta
                self.contagem = 1
            if bruta == AMARELO:
                limite = CONFIRMACOES_AMARELO
            elif bruta == AZUL:
                limite = CONFIRMACOES_AZUL
            else:
                limite = CONFIRMACOES_COR
            if self.contagem >= limite:
                self.confirmada = bruta
        return self.confirmada
