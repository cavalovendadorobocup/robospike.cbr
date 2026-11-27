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
ESQUADRA_AZUL = ("esquadrar_azul",)       # largada: borda verde;azul -> rumo da arena certo
ESQUADRA_VERMELHO_PARTIDA = ("esquadrar_partida", VERMELHO)  # comecou vendo o vermelho
ESQUADRA_AMARELO_PARTIDA = ("esquadrar_partida", AMARELO)    # comecou vendo o amarelo
AJUSTA_LIXEIRAS = ("ajustar_lixeiras",)  # fica a DIST_LIXEIRAS_MM delas, medindo com o E
GIRO_180 = ("giro", 180)
ENCERRAR = ("encerrar",)

# (etapa, cor) -> (passos, proxima etapa). Passos vazios = seguir em frente.
# Fora da tabela: VERDE/PRETO/BRANCO/TRANSICAO seguem em frente; o resto freia.
REGRAS = {
    # azul no inicio: re, gira para Leste e vai direto ao amarelo
    (BUSCANDO_REFERENCIA, AZUL): ((RE_AZUL, GIRO_90), BUSCANDO_AMARELO),   # sem esquadro (27/11)
    (BUSCANDO_REFERENCIA, AMARELO): ((ESQUADRA_AMARELO_PARTIDA, GIRO_180), BUSCANDO_AZUL),
    (BUSCANDO_REFERENCIA, VERMELHO): ((ESQUADRA_VERMELHO_PARTIDA, SAIR, GIRO_90), BUSCANDO_COR),

    (BUSCANDO_COR, AZUL): ((GIRO_90,), BUSCANDO_LESTE),
    (BUSCANDO_COR, AMARELO): ((ESQUADRA_AMARELO, GIRO_90_SUAVE, AJUSTA_LIXEIRAS), BUSCANDO_OESTE),
    (BUSCANDO_COR, VERMELHO): ((SAIR, GIRO_90), BUSCANDO_COR),

    (BUSCANDO_AZUL, AZUL): ((RE_AZUL, GIRO_90), BUSCANDO_AMARELO),         # sem esquadro (27/11)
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
    """Passagem pelas lixeiras com o E trabalhando SEM sacudir o robo:
    - o robo segue uma LINHA (posicao de lado medida pelas rodas, desde o inicio);
    - em cada lixeira guarda as leituras do E com a distancia andada; no fim dela usa
      so o MEIO da lixeira (as bordas e o vao leem errado) e mede:
        * a distancia (quanto esta longe/perto) -> corrige a linha;
        * a inclinacao (o E mudando ao longo da lixeira = robo torto) -> corrige o rumo.
    - no vao entre as lixeiras o E e ignorado."""

    def __init__(self):
        self.linha = None
        self.px = []
        self.pe = []
        self.fora = 0
        self.dalvo = 0.0                         # correcao de rumo a aplicar (graus)
        self.n = 0
        self.borda_ant = 0                       # ultima correcao pela borda (+1 se afastou, -1 chegou)
        self.borda_toques = 0
        self.borda_lado = 0
        self.borda_rumo = 0.0

    def ciclo(self, e, lado_mm, andou_mm=0.0, a=None, b=None):
        if self.linha is None:
            self.linha = lado_mm                 # PONTO PRINCIPAL: linha do comeco
            self.linha_ini = lado_mm
        if e is not None and e <= E_NA_LIXEIRA_MM:
            if len(self.pe) < 100:
                self.px.append(andou_mm)
                self.pe.append(e)
            self.fora = 0
        elif self.pe:
            self.fora += 1
            if self.fora >= 2:
                self._fim_da_lixeira()
        if a is not None:
            # segue a BORDA amarelo;verde: A (esq, lado das lixeiras) no amarelo e B no verde
            if a == VERDE and b == VERDE:              # os dois no verde: longe -> vai para as lixeiras
                self.linha = max(self.linha_ini - BORDA_MAX_PERTO_MM, self.linha - BORDA_PASSO_MM)
            elif a == AMARELO and b != VERDE:          # B saiu do verde: perto demais -> se afasta
                self.linha = min(self.linha_ini + BORDA_MAX_LONGE_MM, self.linha + BORDA_PASSO_MM)
        fora_da_linha = lado_mm - self.linha     # > 0: esta a direita da linha
        return -max(-U_MAX_LINHA_OESTE, min(U_MAX_LINHA_OESTE, K_LINHA_OESTE * fora_da_linha))

    def fechar(self, robo, rumo_ini):
        """Fim da passagem: confere se terminou na MESMA linha e no MESMO rumo do comeco
        (o ponto principal) e, se nao, volta para eles antes de seguir."""
        if self.linha is None:
            return
        robo.freiar()
        fora = robo.lado_mm() - self.linha_ini  # > 0: terminou mais a direita (longe das lixeiras)
        torto = robo.rumo() - rumo_ini
        print("  [passagem] fim: %+.0f mm da linha do comeco, rumo %+.1f graus do comeco" % (fora, torto))
        robo.alvo = rumo_ini
        robo.alinhar_fino(25, parar_no_vermelho=False)
        if abs(fora) >= FIM_PASSAGEM_TOL_MM:
            robo.lateral(-fora, VEL_CENTRALIZAR)
            print("  [passagem] voltou para a linha do comeco")
        self.linha = None

    def _fim_da_lixeira(self):
        xs, es = self.px, self.pe
        self.px, self.pe = [], []
        self.fora = 0
        n = len(es)
        if n < MIN_LEITURAS_PASSAGEM:
            return
        meio_x, meio_e = xs[n // 4: n - n // 4], es[n // 4: n - n // 4]   # sem as bordas
        if len(meio_e) < 4 or meio_x[-1] - meio_x[0] < 30:
            return
        self.n += 1
        med = sorted(meio_e)[len(meio_e) // 2]
        pares = [(meio_x[i], meio_e[i]) for i in range(len(meio_e)) if meio_e[i] <= med + 6]
        perto = med <= 40                        # o E nao mede menos: perto demais
        if perto and ALVO_E_PASSAGEM <= 40:
            # passando COLADO de proposito (alvo abaixo do que o E mede): E no minimo e o
            # esperado -> nao mexe (o E so age se o robo se afastar e ele voltar a enxergar)
            print("  [passagem] lixeira %d: E no minimo (colado, como pedido): segue" % self.n)
            return
        incl = 0.0                               # mm de E por mm andado (> 0: se afastando)
        if not perto and len(pares) >= 4:
            mx = sum([q[0] for q in pares]) / len(pares)
            me = sum([q[1] for q in pares]) / len(pares)
            sxx = sum([(q[0] - mx) ** 2 for q in pares])
            if sxx > 0:
                incl = sum([(q[0] - mx) * (q[1] - me) for q in pares]) / sxx
                incl = max(-0.06, min(0.06, incl))
        y = -AFASTA_PASSAGEM_MM if perto else med - ALVO_E_PASSAGEM
        y += incl * (xs[-1] - (meio_x[0] + meio_x[-1]) / 2)   # onde vai estar no fim
        y = max(-CORR_MAX_PASSAGEM_MM, min(CORR_MAX_PASSAGEM_MM, y))
        torto = incl * 57.3
        if abs(torto) < ZONA_MORTA_RUMO_PASSAGEM:              # pouco: e ruido do E, nao mexe
            torto = 0.0
        graus = -GANHO_RUMO_PASSAGEM * torto                  # se afastando -> vira para dentro
        if perto:
            graus = RUMO_PERTO_PASSAGEM                        # colado: vira um pouco para fora
        graus = max(-RUMO_MAX_PASSAGEM, min(RUMO_MAX_PASSAGEM, graus))
        u = -GANHO_LINHA_PASSAGEM * y            # longe (y > 0) -> linha para a esquerda
        self.linha += u
        self.dalvo += graus                      # rumo + = direita (para fora das lixeiras)
        print("  [passagem] lixeira %d: E = %d mm, torto %.1f graus -> chega %+.0f mm, rumo %+.1f" % (
            self.n, med, incl * 57.3, -u, graus))


def _executar_passos(robo, passos):
    robo.freiar()
    for passo in passos:
        if DEBUG:
            print("passo:", passo[0], passo[1:], "| alvo %.1f rumo %.1f" % (robo.alvo, robo.rumo()))
        if passo[0] == "giro":
            robo.girar(passo[1], len(passo) > 2 and passo[2])
        elif passo[0] == "esquadrar_azul":
            if ESQUADRAR_NA_LARGADA:
                robo.esquadrar_na_borda(AZUL, VERDE)
        elif passo[0] == "esquadrar_partida":
            if ESQUADRAR_NA_PARTIDA:
                robo.esquadrar_na_borda(passo[1], VERDE)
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
                print("  passagem pelas lixeiras: PONTO PRINCIPAL rumo %.1f e linha de partida" % robo.alvo)
            a_b = robo.ler_ab() if BORDA_NA_PASSAGEM else (None, None)
            lado = passagem.ciclo(robo.dist_e() if E_NA_PASSAGEM else None, robo.lado_mm(),
                                  robo.progresso_mm(), a_b[0], a_b[1])
            if passagem.dalvo:
                robo.alvo += passagem.dalvo      # corrige o rumo devagar (o PID leva)
                passagem.dalvo = 0.0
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
