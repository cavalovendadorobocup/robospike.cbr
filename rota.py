# rota.py -- rota do Ecoponto: da area verde ate o azul final, guiada pelas cores
# do piso (azul = Norte, amarelo = Sul, vermelho = limite).

from pybricks.parameters import Color
from pybricks.tools import wait, StopWatch

from config import *
from comum import ParadaSegura
from cores import *

BUSCANDO_REFERENCIA = "BUSCANDO_REFERENCIA"
BUSCANDO_COR = "BUSCANDO_COR"
BUSCANDO_AZUL = "BUSCANDO_AZUL"
BUSCANDO_LESTE = "BUSCANDO_LESTE"
BUSCANDO_AMARELO = "BUSCANDO_AMARELO"
BUSCANDO_OESTE = "BUSCANDO_OESTE"
BUSCANDO_AZUL_FINAL = "BUSCANDO_AZUL_FINAL"
FIM = "FIM"

SAIR = ("sair_vermelho",)
RE_AZUL = ("re", RE_AZUL_MM)          # viu o azul no inicio: da uma re
GIRO_90 = ("giro", 90)
GIRO_90_SUAVE = ("giro", 90, True)     # logo apos o amarelo: mais devagar
ESQUADRA_AMARELO = ("esquadrar", AMARELO)  # borda verde/amarelo e paralela as lixeiras
ESQUADRA_AZUL = ("esquadrar_azul",)       # largada: enquadra na linha azul (1a linha) antes de girar
ESQUADRA_VERMELHO_PARTIDA = ("esquadrar_partida", VERMELHO)  # comecou vendo o vermelho
ESQUADRA_AMARELO_PARTIDA = ("esquadrar_partida", AMARELO)    # comecou vendo o amarelo
AJUSTA_LIXEIRAS = ("ajustar_lixeiras",)  # chega perto delas pelo E e alinha na borda amarelo;verde
GIRO_180 = ("giro", 180)
ENCERRAR = ("encerrar",)

# (etapa, cor) -> (passos, proxima etapa). Passos vazios = seguir em frente.
# Fora da tabela: VERDE/PRETO/BRANCO/TRANSICAO seguem em frente; o resto freia.
REGRAS = {
    # azul no inicio: re, gira para Leste e vai direto ao amarelo
    # 28/11 (pedido): enquadra na 1a linha (azul), da a re e gira para ir as lixeiras
    (BUSCANDO_REFERENCIA, AZUL): ((ESQUADRA_AZUL, RE_AZUL, GIRO_90), BUSCANDO_AMARELO),
    (BUSCANDO_REFERENCIA, AMARELO): ((ESQUADRA_AMARELO_PARTIDA, GIRO_180), BUSCANDO_AZUL),
    (BUSCANDO_REFERENCIA, VERMELHO): ((ESQUADRA_VERMELHO_PARTIDA, SAIR, GIRO_90), BUSCANDO_COR),

    (BUSCANDO_COR, AZUL): ((GIRO_90,), BUSCANDO_LESTE),
    (BUSCANDO_COR, AMARELO): ((ESQUADRA_AMARELO, GIRO_90_SUAVE, AJUSTA_LIXEIRAS), BUSCANDO_OESTE),
    (BUSCANDO_COR, VERMELHO): ((SAIR, GIRO_90), BUSCANDO_COR),

    (BUSCANDO_AZUL, AZUL): ((ESQUADRA_AZUL, RE_AZUL, GIRO_90), BUSCANDO_AMARELO),
    (BUSCANDO_AZUL, AMARELO): ((), BUSCANDO_AZUL),
    (BUSCANDO_AZUL, VERMELHO): ((SAIR, GIRO_90), BUSCANDO_COR),

    (BUSCANDO_LESTE, AZUL): ((), BUSCANDO_LESTE),
    (BUSCANDO_LESTE, VERMELHO): ((SAIR, GIRO_90), BUSCANDO_AMARELO),

    (BUSCANDO_AMARELO, AMARELO): ((ESQUADRA_AMARELO, GIRO_90_SUAVE, AJUSTA_LIXEIRAS), BUSCANDO_OESTE),
    (BUSCANDO_AMARELO, VERMELHO): ((SAIR, GIRO_90), BUSCANDO_COR),

    (BUSCANDO_OESTE, AMARELO): ((), BUSCANDO_OESTE),
    (BUSCANDO_OESTE, VERMELHO): ((SAIR, GIRO_90), BUSCANDO_AZUL_FINAL),

    (BUSCANDO_AZUL_FINAL, AZUL): ((ENCERRAR,), FIM),
    (BUSCANDO_AZUL_FINAL, AMARELO): ((), BUSCANDO_AZUL_FINAL),
    (BUSCANDO_AZUL_FINAL, VERMELHO): ((SAIR, GIRO_90), BUSCANDO_COR),
}




class PassagemLixeiras:
    """Passagem pelas lixeiras (o E e o F so CONTAM as lixeiras, em lixeiras.py):
    - o robo segue uma LINHA (posicao de lado medida pelas rodas, desde o inicio);
    - SEGUE A BORDA amarelo;verde ate o fim (BORDA_NA_PASSAGEM): o A no AMARELO e o B no
      VERDE. Saiu da borda -> a linha anda de volta para ela (so desliza, nao gira).
    (28/11: o E corrigindo a linha e o rumo em cada lixeira entortava: removido em 29/11.)"""

    def __init__(self):
        self.linha = None

    def ciclo(self, lado_mm, a=None, b=None, e=None):
        if self.linha is None:
            self.linha = lado_mm                 # PONTO PRINCIPAL: linha do comeco
            self.linha_ini = lado_mm
            self.longe = 0
            self.perto = 0
            self.voltas = [0, 0]                 # vezes que voltou para a borda (de fora, de dentro)
            # so segue a borda para DENTRO se comecou nela (o alinhamento parado achou o A no
            # amarelo e o B no verde). Comecou fora: o amarelo nao chega onde o A passa, e ir
            # para dentro levaria o robo para as lixeiras -> passa reto (so se afasta se precisar)
            self.borda_ok = a == AMARELO and b == VERDE
            if a is not None:
                print("  [passagem] %s" % ("segue a borda: A no amarelo, B no verde" if self.borda_ok
                                           else "!! nao comecou na borda: passa reto"))
        if a is not None:
            # 29/11 (pedido): o percurso inteiro na borda amarelo;verde (paralela as lixeiras),
            # nao so no comeco. Antes passava reto pelo rumo do esquadro: um erro de 1..2 graus
            # dava 2..3 cm no fim e a partir da 3a lixeira o robo ia se afastando.
            # - os DOIS no verde = o A saiu do amarelo (longe): a linha anda para as lixeiras;
            # - o B no amarelo (ele satura: le BRANCO) = perto demais: a linha anda para fora.
            # 2 leituras seguidas. A linha anda aos poucos e o robo so DESLIZA (o rumo nao muda);
            # limites pelas rodas a partir do ponto principal (nao bate nas lixeiras).
            # 29/11: para DENTRO so ao lado de uma lixeira com o E marcando MAIS que o minimo
            # (E_PARAR_MM < E <= BORDA_E_MAX_MM): com o E no minimo ele ja esta colado nela, e no
            # vao (E longe) nao sabe onde esta a proxima -> nao vai para dentro (atropelava). O E
            # so PROIBE ir para dentro: nunca empurra o robo para as lixeiras
            pode_dentro = self.borda_ok and e is not None and E_PARAR_MM < e <= BORDA_E_MAX_MM
            self.longe = self.longe + 1 if (a == VERDE and b == VERDE) else 0
            self.perto = self.perto + 1 if (a == AMARELO and b in (BRANCO, AMARELO)) else 0
            if self.longe >= 2 and pode_dentro:
                if self.longe == 2:              # (no log so a 1a vez; o total sai no fim)
                    self.voltas[0] += 1
                    if self.voltas[0] == 1:
                        print("  [passagem] o A saiu do amarelo: volta para a borda")
                self.linha = max(self.linha_ini - BORDA_DENTRO_MAX_MM, self.linha - BORDA_PASSO_MM)
            elif self.perto >= 2:
                if self.perto == 2:
                    self.voltas[1] += 1
                    if self.voltas[1] == 1:
                        print("  [passagem] o B entrou no amarelo: afasta um pouco")
                self.linha = min(self.linha_ini + BORDA_FORA_MAX_MM, self.linha + BORDA_PASSO_MM)
        fora_da_linha = lado_mm - self.linha     # > 0: esta a direita da linha
        return -max(-U_MAX_LINHA_OESTE, min(U_MAX_LINHA_OESTE, K_LINHA_OESTE * fora_da_linha))

    def fechar(self, robo, rumo_ini):
        """Fim da passagem: confere se terminou na MESMA linha e no MESMO rumo do comeco
        (o ponto principal) e, se nao, volta para eles antes de seguir."""
        if self.linha is None:
            return
        robo.freiar()
        # seguindo a borda, o lugar certo no fim e a BORDA (a linha corrigida), nao a linha das
        # rodas do comeco (as rodas escorregam: voltar para ela afastaria o robo da borda)
        ref = self.linha if BORDA_NA_PASSAGEM else self.linha_ini
        fora = robo.lado_mm() - ref             # > 0: terminou mais a direita (longe das lixeiras)
        torto = robo.rumo() - rumo_ini
        print("  [passagem] fim: %+.0f mm, rumo %+.1f do comeco | borda: linha %+.0f mm, voltou %dx de fora e %dx de dentro" % (
            fora, torto, self.linha - self.linha_ini, self.voltas[0], self.voltas[1]))
        robo.alvo = rumo_ini
        robo.alinhar_fino(25, parar_no_vermelho=False)
        if abs(fora) >= FIM_PASSAGEM_TOL_MM:
            robo.lateral(-fora, VEL_CENTRALIZAR)
            print("  [passagem] voltou para a linha")
        self.linha = None


def _executar_passos(robo, passos):
    robo.freiar()
    for passo in passos:
        if DEBUG:
            print("passo:", passo[0], passo[1:], "| alvo %.1f rumo %.1f" % (robo.alvo, robo.rumo()))
        if passo[0] == "giro":
            robo.girar(passo[1], len(passo) > 2 and passo[2])
        elif passo[0] == "esquadrar_azul":
            robo.esquadrar_na_borda(AZUL, VERDE, None, ESQUADRO_MAX_LARGADA_GRAUS)
        elif passo[0] == "esquadrar_partida":
            if ESQUADRAR_NA_PARTIDA:
                robo.esquadrar_na_borda(passo[1], VERDE, None, ESQUADRO_MAX_LARGADA_GRAUS)
        elif passo[0] == "esquadrar":
            if ESQUADRAR_NO_AMARELO:
                robo.esquadrar_na_borda(passo[1])
        elif passo[0] == "ajustar_lixeiras":
            robo.ajustar_lixeiras()
        elif passo[0] == "lateral":
            robo.lateral(passo[1], VEL_CENTRALIZAR)       # curto e devagar: gira menos
        elif passo[0] == "re":
            robo.reta(-passo[1])
        elif passo[0] == "sair_vermelho":
            robo.sair_do_vermelho()
        elif passo[0] == "encerrar":
            robo.freiar()


def executar(robo, ao_avancar=None):
    """Espera o verde + Bluetooth e faz a rota ate o azul final.
    ao_avancar(robo, etapa, vel): chamado a cada ciclo andando (contar lixeiras)."""
    robo.aguardar_partida()
    robo.alvo = robo.rumo()            # rumo inicial = alvo das retas
    robo.reiniciar_pid()
    robo.hub.light.on(Color.WHITE)
    etapa = BUSCANDO_REFERENCIA
    filtro = FiltroCor()
    cron_etapa = StopWatch()
    ultima_cor = None

    passagem = PassagemLixeiras()
    rumo_passagem = [0.0]

    def avancar(vel):
        lado = 0
        if MANTER_LINHA_OESTE and etapa == BUSCANDO_OESTE:
            vel = max(vel, VEL_PASSAGEM_LIXEIRAS)   # mais devagar ao lado das lixeiras (vel < 0 = frente)
            if passagem.linha is None:
                rumo_passagem[0] = robo.alvo     # PONTO PRINCIPAL: rumo do comeco
                print("  passagem: PONTO PRINCIPAL rumo %.1f" % robo.alvo)
            a, b = robo.ler_ab() if BORDA_NA_PASSAGEM else (None, None)
            lado = passagem.ciclo(robo.lado_mm(), a, b, robo.dist_e() if BORDA_NA_PASSAGEM else None)
        robo.avancar_ciclo(vel, True, lado)
        if ao_avancar is not None:
            ao_avancar(robo, etapa, vel)

    while etapa != FIM:
        if TIMEOUT_ETAPA_MS > 0 and cron_etapa.time() > TIMEOUT_ETAPA_MS:
            raise ParadaSegura("timeout da etapa " + etapa)
        cor = filtro.atualizar(robo.ler_chao())
        if DEBUG and cor != ultima_cor:
            print(etapa, "cor:", cor)
            ultima_cor = cor
        regra = REGRAS.get((etapa, cor))
        if regra is not None:
            passos, proxima = regra
            if len(passos) == 0:
                avancar(VEL_AVANCO)
            else:
                if etapa == BUSCANDO_OESTE and passagem.linha is not None:
                    passagem.fechar(robo, rumo_passagem[0])   # termina igual ao comeco
                _executar_passos(robo, passos)
                if DEBUG:
                    print(etapa, "->", proxima)
                etapa = proxima
                cron_etapa.reset()
                filtro.reiniciar()
                ultima_cor = None
        elif cor == TRANSICAO:
            avancar(VEL_TRANSICAO)
        elif cor in CORES_GERAIS or (SEM_ACAO_SEGUE_EM_FRENTE and cor is not None):
            avancar(VEL_AVANCO)
        else:
            robo.freiar()                # desconhecido / cor sem acao: espera
            robo.reiniciar_pid()
        wait(CICLO_MS)
