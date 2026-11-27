
# main.py -- Rota do Ecoponto, robo Cavalo Vendado (Pybricks MicroPython)
#
# Arquivo unico e autocontido: e o unico que precisa ir para o hub.
# NAO foi testado no robo. Tudo marcado com [PENDENTE] precisa de calibracao
# ou confirmacao fisica supervisionada antes de uma rota real.
#
# Este programa so percorre a rota (verde -> azul/amarelo/vermelho -> azul final).
# Nao controla garra/elevador, nao recolhe cubos, nao conta lixeiras e nao
# navega ruas pretas nem cruzamentos.

from pybricks.hubs import PrimeHub
from pybricks.pupdevices import Motor, ColorSensor
from pybricks.parameters import Port, Direction, Button, Color, Axis
from pybricks.tools import wait, StopWatch

# =============================================================================
# 1. CONFIGURACAO  (tudo que se ajusta fica aqui)
# =============================================================================

# ---- Portas -----------------------------------------------------------------
PORTA_SENSOR_ESQ = Port.A      # sensor de cor inferior esquerdo
PORTA_SENSOR_DIR = Port.B      # sensor de cor inferior direito
PORTA_TRAS_DIR = Port.C        # roda traseira direita
PORTA_DIANT_ESQ = Port.D       # roda dianteira esquerda
PORTA_DIANT_DIR = Port.E       # roda dianteira direita
PORTA_TRAS_ESQ = Port.F        # roda traseira esquerda

# ---- Sentido fisico de cada motor [PENDENTE: confirmar com robo suspenso] ----
# Meta: velocidade-base NEGATIVA = robo para frente. Lados espelhados.
# Teste real: com D/F=CCW e E/C=CW o robo andou de RE; por isso invertido (D/F=CW, E/C=CCW).
DIRECAO_TRAS_DIR = Direction.COUNTERCLOCKWISE            # C
DIRECAO_DIANT_ESQ = Direction.CLOCKWISE    # D
DIRECAO_DIANT_DIR = Direction.COUNTERCLOCKWISE           # E
DIRECAO_TRAS_ESQ = Direction.CLOCKWISE     # F

# Sinal do giro a direita [PENDENTE]. Com +1, um giro a direita faz os motores
# esquerdos andarem para frente (negativo) e os direitos para tras (positivo).
SINAL_GIRO_DIREITA = 1

# ---- Hub / IMU [PENDENTE: confirmar orientacao de montagem] ------------------
# Hub DEITADO sobre o robo, tela/botoes para CIMA (confirmado pela equipe).
# Para o giro (rumo) so importa o eixo vertical; a frente do hub nao muda o resultado.
HUB_LADO_CIMA = Axis.Z         # eixo do hub que aponta para cima no robo
HUB_LADO_FRENTE = Axis.X       # eixo do hub que aponta para a frente do robo
# +1 se imu.heading() AUMENTA ao girar para a direita (horario); -1 se diminui.
SINAL_IMU_HORARIO = 1

# ---- Classificacao HSV (valores iniciais; calibrar com piso e luz reais) -----
VERMELHO_H_MIN = 330           # vermelho: H >= 330 ou H <= 15, S >= 45
VERMELHO_H_MAX = 15
VERMELHO_S_MIN = 45
AMARELO_H_MIN, AMARELO_H_MAX, AMARELO_S_MIN = 35, 85, 25
VERDE_H_MIN, VERDE_H_MAX, VERDE_S_MIN = 110, 165, 20
AZUL_H_MIN, AZUL_H_MAX, AZUL_S_MIN = 190, 260, 35
PRETO_V_MAX = 20               # preto: V <= 20
BRANCO_S_MAX = 40              # branco: S <= 40 e V >= 50
BRANCO_V_MIN = 50

# Combinacao A/B: referencia (amarelo/azul/verde) + leitura DESCONHECIDA no outro
# sensor. O enunciado so diz que a referencia vence PRETO ou BRANCO; por isso o
# padrao e False (resultado DESCONHECIDO -> frear e esperar).
REFERENCIA_VENCE_DESCONHECIDO = False

# ---- Leitura / debounce -----------------------------------------------------
CICLO_MS = 25                  # intervalo entre ciclos (era 50; mais leituras por cm = vira mais cedo)
CICLO_MOVIMENTO_MS = 20        # intervalo dentro de giros/alinhamento/re
CONFIRMACOES_COR = 3           # leituras iguais para confirmar cores "lentas"
CONFIRMACOES_AMARELO = 1       # amarelo confirma na 1a leitura (vira logo); use 2 se houver falso amarelo

# ---- Velocidades (deg/s; negativo = frente) ---------------------------------
VEL_AVANCO = -260              # era -260
VEL_TRANSICAO = -260           # hoje IGUAL a VEL_AVANCO (nao e mais lenta)
VEL_SAIDA_VERMELHO = 200       # re
VEL_ALINHAMENTO = -80          # era -80
VEL_RE_AMARELO = 250           # re apos o amarelo (era 150), com rumo preso pela IMU

# ---- Saida do vermelho ------------------------------------------------------
LEITURAS_LIVRES_SAIDA = 3
RE_ADICIONAL_MS = 300          # margem SEM vermelho (reinicia se ele reaparecer)
TIMEOUT_SAIDA_VERMELHO_MS = 3500

# ---- Alinhamento no amarelo -------------------------------------------------
YELLOW_VIRA_IMEDIATO = True    # amarelo (Oeste): vira 90 na hora, SEM alinhar e SEM re
                               # (evita bater nas lixeiras). False = alinhar/recuar antes.
ALINHAR_NO_AMARELO = False     # False: NAO pivota na faixa; confia no rumo da IMU (reta)
CONFIRMACOES_ALINHAMENTO = 2   # leituras amarelo por sensor
LIMITE_PIVO_GRAUS = 360        # percurso total maximo da roda dianteira por lado
ALINHAR_BUSCA_GRAUS = 120      # tenta 120 na direcao escolhida, inverte e vai ate -120
ALINHAMENTO_FALHA_FATAL = False   # False: se nao alinhar, avisa e segue (vermelho ainda para)
TIMEOUT_ALINHAMENTO_MS = 5000  # era 3000 (a busca nos dois sentidos leva mais tempo)

# ---- Re apos alinhar (por encoder) ------------------------------------------
YELLOW_BACKOFF_DEG = 180       # [PENDENTE] media das 4 rodas; NAO e giro do robo
TIMEOUT_RE_AMARELO_MS = 3000

# ---- Giro pela IMU ----------------------------------------------------------
GIRO_NORMAL = 420              # era 300
GIRO_LENTO = 260               # era 200
GIRO_NORMAL_AMARELO = 240      # giro de 90 logo apos ver o amarelo (mais devagar)
GIRO_LENTO_AMARELO = 160
GIRO_ZONA_LENTA_GRAUS = 35     # reduz a velocidade nos ultimos 35 graus (era 25)
GIRO_TOLERANCIA_GRAUS = 3
GIRO_SENTIDO_ERRADO_GRAUS = 5
TIMEOUT_GIRO_MS = 6000
# Acerto fino depois do giro: corrige sobra/falta em baixa velocidade ate
# o rumo ficar a ACERTO_TOLERANCIA_GRAUS do alvo.
ASSENTAR_MS = 150              # espera o robo parar de rodar antes de medir
GIRO_ACERTO = 120              # velocidade do acerto fino
ACERTO_TOLERANCIA_GRAUS = 1.5
ACERTO_TIMEOUT_MS = 1500       # se nao chegar, segue (a reta ainda corrige)
ACERTO_ERRO_MAX_GRAUS = 25     # erro maior que isso depois do giro = falha

# ---- Reta com rumo (controle proporcional) ----------------------------------
KP_RETA = 14                   # era 6   [PENDENTE: ajustar no robo]
KI_RETA = 0.6                  # remove desvio constante (motores desiguais)
KD_RETA = 0.8                  # amortece oscilacao
INTEGRAL_MAX = 50              # limite da soma (graus*s)
REDIRECIONAR_ATIVO = True      # saiu do rumo numa reta: para, gira de volta ao angulo certo e segue
REDIRECIONAR_ERRO_GRAUS = 6    # erro de rumo que dispara o realinhamento (era 12; igual a coleta)
REDIRECIONAR_TIMEOUT_MS = 4000 # tempo maximo de um redirecionamento
REDIRECIONAR_MAX_SEGUIDOS = 3  # redirecionamentos em menos de 2 s => parada segura
CORRECAO_MAX = 90              # era 40 (deg/s somados/subtraidos de cada lado)

# ---- Etapas -----------------------------------------------------------------
TIMEOUT_ETAPA_MS = 30000          # 0 = sem limite (desligado)
SEM_ACAO_SEGUE_EM_FRENTE = False # cor sem regra / DESCONHECIDO: continua andando (False = frear e esperar)

DEBUG = True                   # imprime mudancas de etapa/cor no terminal
DEBUG_RETA = True              # imprime erro de rumo e correcao a cada 500 ms
LIMITE_DESVIO_RETA_GRAUS = 30  # erro maior que isso numa reta = parada segura
                               # (sinal de IMU/giro provavelmente invertido)

# Modo de execucao:
#   "rota"  = rota completa (padrao)
#   "reta"  = anda 3 s em frente segurando o rumo e imprime a telemetria
#   "giro"  = 4 giros de 90 graus a direita e imprime erro de cada um
#   "imu"   = so imprime o rumo (gire o robo a mao; nada se move)
MODO_TESTE = "rota"

# =============================================================================
# 2. CONSTANTES (nao editar)
# =============================================================================

# Cores
VERMELHO = "VERMELHO"
AMARELO = "AMARELO"
VERDE = "VERDE"
AZUL = "AZUL"
PRETO = "PRETO"
BRANCO = "BRANCO"
TRANSICAO = "TRANSICAO"
DESCONHECIDO = "DESCONHECIDO"

REFERENCIAS = (AMARELO, AZUL, VERDE)
CORES_IMEDIATAS = (VERMELHO, PRETO, TRANSICAO)   # sem debounce
CORES_GERAIS = (VERDE, PRETO, BRANCO, TRANSICAO)  # "seguir em frente"

# Etapas
BUSCANDO_REFERENCIA = "BUSCANDO_REFERENCIA"
BUSCANDO_COR = "BUSCANDO_COR"
BUSCANDO_AZUL = "BUSCANDO_AZUL"
BUSCANDO_LESTE = "BUSCANDO_LESTE"
BUSCANDO_AMARELO = "BUSCANDO_AMARELO"
BUSCANDO_OESTE = "BUSCANDO_OESTE"
BUSCANDO_AZUL_FINAL = "BUSCANDO_AZUL_FINAL"
FIM = "FIM"

# Passos de uma sequencia
P_SAIR_VERMELHO = ("sair_vermelho",)
P_ALINHAR = ("alinhar",)
P_RE_AMARELO = ("re_amarelo",)
P_ENCERRAR = ("encerrar",)
P_GIRO_90 = ("giro", 90)
P_GIRO_90_SUAVE = ("giro", 90, True)   # mais devagar (amarelo)
P_GIRO_180 = ("giro", 180)

# Tabela da rota: (etapa, cor) -> (passos, proxima_etapa)
# passos vazio = apenas continuar em frente (a etapa nao muda).
# P_ALINHAR / P_RE_AMARELO sao pulados enquanto YELLOW_VIRA_IMEDIATO = True.
# Combinacoes ausentes aqui caem nas regras gerais (VERDE/PRETO/BRANCO/TRANSICAO
# seguem em frente); o resto freia e espera.
REGRAS = {
    (BUSCANDO_REFERENCIA, AZUL): ((P_GIRO_90,), BUSCANDO_LESTE),
    (BUSCANDO_REFERENCIA, AMARELO): ((P_GIRO_180,), BUSCANDO_AZUL),
    (BUSCANDO_REFERENCIA, VERMELHO): ((P_SAIR_VERMELHO, P_GIRO_90), BUSCANDO_COR),

    (BUSCANDO_COR, AZUL): ((P_GIRO_90,), BUSCANDO_LESTE),
    (BUSCANDO_COR, AMARELO): ((P_ALINHAR, P_RE_AMARELO, P_GIRO_90_SUAVE), BUSCANDO_OESTE),
    (BUSCANDO_COR, VERMELHO): ((P_SAIR_VERMELHO, P_GIRO_90), BUSCANDO_COR),

    (BUSCANDO_AZUL, AZUL): ((P_GIRO_90,), BUSCANDO_LESTE),
    (BUSCANDO_AZUL, AMARELO): ((), BUSCANDO_AZUL),
    (BUSCANDO_AZUL, VERMELHO): ((P_SAIR_VERMELHO, P_GIRO_90), BUSCANDO_COR),

    (BUSCANDO_LESTE, AZUL): ((), BUSCANDO_LESTE),
    (BUSCANDO_LESTE, VERMELHO): ((P_SAIR_VERMELHO, P_GIRO_90), BUSCANDO_AMARELO),

    (BUSCANDO_AMARELO, AMARELO): ((P_ALINHAR, P_RE_AMARELO, P_GIRO_90_SUAVE), BUSCANDO_OESTE),
    (BUSCANDO_AMARELO, VERMELHO): ((P_SAIR_VERMELHO, P_GIRO_90), BUSCANDO_COR),

    (BUSCANDO_OESTE, AMARELO): ((), BUSCANDO_OESTE),
    (BUSCANDO_OESTE, VERMELHO): ((P_SAIR_VERMELHO, P_GIRO_90), BUSCANDO_AZUL_FINAL),

    (BUSCANDO_AZUL_FINAL, AZUL): ((P_ENCERRAR,), FIM),
    (BUSCANDO_AZUL_FINAL, AMARELO): ((), BUSCANDO_AZUL_FINAL),
    (BUSCANDO_AZUL_FINAL, VERMELHO): ((P_SAIR_VERMELHO, P_GIRO_90), BUSCANDO_COR),
}


class ParadaSegura(Exception):
    """Falha ou timeout: frear tudo e encerrar a rota."""
    pass


# =============================================================================
# 3. FUNCOES PURAS: HSV, combinacao A/B, debounce
# =============================================================================

def classificar_hsv(h, s, v):
    """Classifica uma leitura HSV de um sensor.

    Ordem de avaliacao (decisao deste codigo, o enunciado nao fixa):
    preto, vermelho, amarelo, verde, azul, branco. Cores antes de branco, pois
    amarelo (S>=25) e branco (S<=40) se sobrepoem em S 25..40.
    """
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
    """Combina as leituras ja classificadas dos sensores A (esq) e B (dir)."""
    # 1. vermelho em qualquer sensor
    if a == VERMELHO or b == VERMELHO:
        return VERMELHO
    a_ref = a in REFERENCIAS
    b_ref = b in REFERENCIAS
    # 2. duas referencias diferentes
    if a_ref and b_ref:
        return a if a == b else TRANSICAO
    # 3. uma referencia vence preto/branco no outro sensor
    if a_ref or b_ref:
        ref = a if a_ref else b
        outro = b if a_ref else a
        if outro == PRETO or outro == BRANCO:
            return ref
        if outro == DESCONHECIDO and REFERENCIA_VENCE_DESCONHECIDO:
            return ref
        return DESCONHECIDO
    # 4. preto + branco
    if (a == PRETO and b == BRANCO) or (a == BRANCO and b == PRETO):
        return TRANSICAO
    # 5. / 6. / 7.
    if a == PRETO or b == PRETO:
        return PRETO
    if a == BRANCO or b == BRANCO:
        return BRANCO
    return DESCONHECIDO


class FiltroCor:
    """VERMELHO, PRETO e TRANSICAO sao aceitos na hora; as demais cores
    (incluindo DESCONHECIDO) precisam de CONFIRMACOES_COR leituras iguais.
    Enquanto nada novo e confirmado, vale a ultima cor confirmada."""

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
            limite = CONFIRMACOES_AMARELO if bruta == AMARELO else CONFIRMACOES_COR
            if self.contagem >= limite:
                self.confirmada = bruta
        return self.confirmada


def norm180(angulo):
    """Normaliza um angulo para [-180, 180) (trata a passagem 0/360)."""
    return ((angulo + 180) % 360) - 180


def limitar(valor, minimo, maximo):
    if valor < minimo:
        return minimo
    if valor > maximo:
        return maximo
    return valor


# =============================================================================
# 4. ROBO: hardware, movimentos e maquina de estados
# =============================================================================

class Robo:
    def __init__(self):
        self.hub = PrimeHub(top_side=HUB_LADO_CIMA, front_side=HUB_LADO_FRENTE)
        # Parada de emergencia: CENTER + BLUETOOTH juntos.
        self.hub.system.set_stop_button((Button.CENTER, Button.BLUETOOTH))

        self.sensor_esq = ColorSensor(PORTA_SENSOR_ESQ)
        self.sensor_dir = ColorSensor(PORTA_SENSOR_DIR)

        self.m_tras_dir = Motor(PORTA_TRAS_DIR, DIRECAO_TRAS_DIR)
        self.m_diant_esq = Motor(PORTA_DIANT_ESQ, DIRECAO_DIANT_ESQ)
        self.m_diant_dir = Motor(PORTA_DIANT_DIR, DIRECAO_DIANT_DIR)
        self.m_tras_esq = Motor(PORTA_TRAS_ESQ, DIRECAO_TRAS_ESQ)
        self.lado_esq = (self.m_diant_esq, self.m_tras_esq)   # D, F
        self.lado_dir = (self.m_diant_dir, self.m_tras_dir)   # E, C
        self.todos = (self.m_diant_esq, self.m_tras_esq,
                      self.m_diant_dir, self.m_tras_dir)

        self.filtro = FiltroCor()
        self.cron_etapa = StopWatch()
        self.etapa = BUSCANDO_REFERENCIA
        self.alvo = 0          # rumo-alvo (referencial: positivo = direita)
        self.cron_pid = StopWatch()
        self.pid_t = 0
        self.pid_erro = None
        self.pid_integral = 0.0
        self.dbg_t = 0
        self.redir_t = -100000
        self.redir_conta = 0
        self.visto_amarelo = [False, False]   # A e B ja viram amarelo (cru)

    # ---- Motores ------------------------------------------------------------
    def freiar(self):
        for m in self.todos:
            m.brake()

    def freiar_lado_esq(self):
        for m in self.lado_esq:
            m.brake()

    def freiar_lado_dir(self):
        for m in self.lado_dir:
            m.brake()

    def rodar(self, vel_esq, vel_dir):
        for m in self.lado_esq:
            m.run(vel_esq)
        for m in self.lado_dir:
            m.run(vel_dir)

    def girar_motores(self, vel):
        """Gira para a direita no lugar com velocidade positiva 'vel'."""
        self.rodar(-vel * SINAL_GIRO_DIREITA, vel * SINAL_GIRO_DIREITA)

    # ---- Sensores -----------------------------------------------------------
    def _classificar(self, sensor):
        c = sensor.hsv()
        return classificar_hsv(c.h, c.s, c.v)

    def ler_ab(self):
        """Retorna (cor_A_esq, cor_B_dir), cada uma classificada."""
        a = self._classificar(self.sensor_esq)
        b = self._classificar(self.sensor_dir)
        if a == AMARELO:
            self.visto_amarelo[0] = True
        if b == AMARELO:
            self.visto_amarelo[1] = True
        return a, b

    def ler_combinada(self):
        a, b = self.ler_ab()
        return combinar(a, b)

    def exigir_sem_vermelho(self, onde):
        """Durante giro/alinhamento/re por encoder, vermelho = parada segura."""
        if self.ler_combinada() == VERMELHO:
            raise ParadaSegura("vermelho durante " + onde)

    # ---- IMU ----------------------------------------------------------------
    def rumo(self):
        """Rumo no referencial do robo: positivo = girou para a direita."""
        return SINAL_IMU_HORARIO * self.hub.imu.heading()

    # ---- Movimentos ---------------------------------------------------------
    def reiniciar_pid(self):
        """Zera integral/derivada (chamar ao mudar de alvo ou de manobra)."""
        self.pid_erro = None
        self.pid_integral = 0.0

    def avancar_ciclo(self, vel, redirecionar=False):
        """Um ciclo de reta (frente se vel<0, re se vel>0) mantendo o rumo-alvo
        com PID. A mesma formula serve nos dois sentidos, pois so depende da
        diferenca entre os lados. Nao altera o alvo; nao mede nem corrige
        posicao lateral."""
        agora = self.cron_pid.time()
        erro = norm180(self.alvo - self.rumo())      # >0: precisa virar a direita
        derivada = 0.0
        if self.pid_erro is not None:
            dt = (agora - self.pid_t) / 1000.0
            if 0 < dt < 0.3:
                derivada = norm180(erro - self.pid_erro) / dt
                self.pid_integral = limitar(self.pid_integral + erro * dt,
                                            -INTEGRAL_MAX, INTEGRAL_MAX)
            else:
                self.pid_integral = 0.0              # intervalo longo: recomeca
        self.pid_erro = erro
        self.pid_t = agora
        corr = KP_RETA * erro + KI_RETA * self.pid_integral + KD_RETA * derivada
        corr = limitar(corr, -CORRECAO_MAX, CORRECAO_MAX) * SINAL_GIRO_DIREITA
        if redirecionar and REDIRECIONAR_ATIVO and abs(erro) > REDIRECIONAR_ERRO_GRAUS:
            self.redirecionar()
            return
        if abs(erro) > LIMITE_DESVIO_RETA_GRAUS:
            raise ParadaSegura(
                "rumo divergindo (erro %.0f graus): confira SINAL_IMU_HORARIO, "
                "SINAL_GIRO_DIREITA e a orientacao do hub" % erro)
        if DEBUG_RETA and agora - self.dbg_t >= 500:
            self.dbg_t = agora
            print("reta: alvo %.1f rumo %.1f erro %.1f corr %.1f" % (
                self.alvo, self.rumo(), erro, corr))
        self.rodar(vel - corr, vel + corr)

    def redirecionar(self):
        """Perdeu o rumo (patinou, destracionou, bateu): freia, gira no lugar de
        volta ao rumo-alvo pela IMU e retoma. Se virar para o lado errado, nao
        convergir ou acontecer varias vezes seguidas, e parada segura. Se o
        vermelho aparecer, para e deixa o laco principal tratar."""
        agora = self.cron_pid.time()
        if agora - self.redir_t < 2000:
            self.redir_conta += 1
        else:
            self.redir_conta = 1
        self.redir_t = agora
        if self.redir_conta > REDIRECIONAR_MAX_SEGUIDOS:
            raise ParadaSegura("perdeu o rumo %d vezes seguidas" % self.redir_conta)
        self.freiar()
        wait(ASSENTAR_MS)
        cron = StopWatch()
        erro0 = norm180(self.alvo - self.rumo())
        if DEBUG:
            print("REDIRECIONANDO: erro %.1f graus (alvo %.1f)" % (erro0, self.alvo))
        while True:
            erro = norm180(self.alvo - self.rumo())
            if abs(erro) <= GIRO_ZONA_LENTA_GRAUS / 2:
                break                                      # acerto fino abaixo
            if cron.time() > REDIRECIONAR_TIMEOUT_MS:
                raise ParadaSegura("redirecionamento nao convergiu")
            if abs(erro) > abs(erro0) + GIRO_SENTIDO_ERRADO_GRAUS:
                raise ParadaSegura("redirecionamento no sentido errado")
            if self.ler_combinada() == VERMELHO:
                self.freiar()
                self.reiniciar_pid()
                return
            vel = GIRO_NORMAL if abs(erro) > GIRO_ZONA_LENTA_GRAUS else GIRO_LENTO
            self.girar_motores(vel if erro > 0 else -vel)
            wait(CICLO_MOVIMENTO_MS)
        self.freiar()
        self.acertar_rumo(erro_max=180, parar_se_vermelho=False)
        self.reiniciar_pid()

    def acertar_rumo(self, erro_max=ACERTO_ERRO_MAX_GRAUS, parar_se_vermelho=True):
        """Depois do giro: espera assentar e corrige sobra/falta em baixa
        velocidade ate ficar perto do rumo-alvo."""
        self.freiar()
        wait(ASSENTAR_MS)
        cron = StopWatch()
        while True:
            erro = norm180(self.alvo - self.rumo())
            if abs(erro) > erro_max:
                raise ParadaSegura("rumo %.0f graus fora do alvo apos giro" % erro)
            if abs(erro) <= ACERTO_TOLERANCIA_GRAUS or cron.time() > ACERTO_TIMEOUT_MS:
                break
            if self.ler_combinada() == VERMELHO:
                if parar_se_vermelho:
                    raise ParadaSegura("vermelho durante acerto de rumo")
                break                  # o laco principal trata o vermelho
            self.girar_motores(GIRO_ACERTO if erro > 0 else -GIRO_ACERTO)
            wait(CICLO_MOVIMENTO_MS)
        self.freiar()
        self.reiniciar_pid()

    def girar_direita(self, graus, suave=False):
        """Gira 'graus' (>0) para a direita usando o progresso da IMU."""
        self.freiar()
        cron = StopWatch()
        ultimo = self.rumo()
        progresso = 0.0
        while True:
            if cron.time() > TIMEOUT_GIRO_MS:
                raise ParadaSegura("timeout do giro de %d" % graus)
            self.exigir_sem_vermelho("giro")
            atual = self.rumo()
            progresso += norm180(atual - ultimo)
            ultimo = atual
            if progresso < -GIRO_SENTIDO_ERRADO_GRAUS:
                raise ParadaSegura("giro no sentido inesperado")
            restante = graus - progresso
            if restante <= GIRO_TOLERANCIA_GRAUS:
                break
            rapido = GIRO_NORMAL_AMARELO if suave else GIRO_NORMAL
            lento = GIRO_LENTO_AMARELO if suave else GIRO_LENTO
            vel = lento if restante <= GIRO_ZONA_LENTA_GRAUS else rapido
            self.girar_motores(vel)
            wait(CICLO_MOVIMENTO_MS)
        self.freiar()
        # Alvo = angulo pretendido (nao a leitura), para a reta corrigir o resto.
        self.alvo = self.alvo + graus
        self.acertar_rumo()

    def sair_do_vermelho(self):
        """Re intencional (mantendo o rumo) ate 3 leituras seguidas sem vermelho
        e mais RE_ADICIONAL_MS sem vermelho. Vermelho reaparecendo zera as
        leituras livres e reinicia a margem; o timeout vale para tudo."""
        self.freiar()
        self.reiniciar_pid()
        cron = StopWatch()
        livres = 0
        margem = None
        while True:
            if cron.time() > TIMEOUT_SAIDA_VERMELHO_MS:
                raise ParadaSegura("timeout saindo do vermelho")
            if self.ler_combinada() == VERMELHO:
                livres = 0
                margem = None
            else:
                livres += 1
                if livres >= LEITURAS_LIVRES_SAIDA and margem is None:
                    margem = StopWatch()
            if margem is not None and margem.time() >= RE_ADICIONAL_MS:
                break
            self.avancar_ciclo(VEL_SAIDA_VERMELHO)
            wait(CICLO_MOVIMENTO_MS)
        self.freiar()

    def _hsv_texto(self, sensor):
        c = sensor.hsv()
        return "(%d,%d,%d)" % (c.h, c.s, c.v)

    def _alinhamento_falhou(self, motivo):
        """Alinhamento incompleto: so e parada segura se ALINHAMENTO_FALHA_FATAL.
        Senao freia, avisa e segue com o rumo-alvo atual (mantido pela IMU)."""
        if ALINHAMENTO_FALHA_FATAL:
            raise ParadaSegura(motivo)
        self.freiar()
        print("AVISO: alinhamento incompleto, seguindo sem alinhar:", motivo)
        self.acertar_rumo(60)      # a busca girou o robo: volta ao rumo-alvo
        self.reiniciar_pid()

    def alinhar_no_amarelo(self):
        """Alinha os dois sensores na faixa amarela, lado a lado.

        Cada lado para ao confirmar amarelo. O lado que ainda nao ve amarelo
        se move devagar: de RE se o sensor dele ja tinha visto amarelo antes
        (passou da faixa), senao para FRENTE. Se nao achar em
        ALINHAR_BUSCA_GRAUS, inverte o sentido e tenta do outro lado."""
        self.freiar()
        wait(ASSENTAR_MS)          # deixa o robo parar antes de olhar os sensores
        cron = StopWatch()
        a, b = self.ler_ab()
        wait(CICLO_MOVIMENTO_MS)
        a2, b2 = self.ler_ab()
        atuais = (AMARELO in (a, a2), AMARELO in (b, b2))
        nomes = ("esq", "dir")
        motores = (self.lado_esq, self.lado_dir)
        frentes = (self.m_diant_esq, self.m_diant_dir)
        lados = []
        for i in range(2):
            if atuais[i]:
                vel = 0                                   # ja esta na faixa
            elif self.visto_amarelo[i]:
                vel = -VEL_ALINHAMENTO                    # passou: re
            else:
                vel = VEL_ALINHAMENTO                     # nao chegou: frente
            lados.append({"ok": False, "cont": 0, "vel": vel, "fase": 0,
                          "ini": frentes[i].angle(),
                          "sinal": 1 if vel > 0 else -1})
        if DEBUG:
            print("alinhando: A", a2, "B", b2, "| visto A/B", self.visto_amarelo,
                  "| vel esq/dir", lados[0]["vel"], lados[1]["vel"])
        for i in range(2):
            for m in motores[i]:
                m.run(lados[i]["vel"]) if lados[i]["vel"] != 0 else m.brake()
        dbg = 0
        while not (lados[0]["ok"] and lados[1]["ok"]):
            a, b = self.ler_ab()
            cores = (a, b)
            if a == VERMELHO or b == VERMELHO:
                raise ParadaSegura("vermelho durante alinhamento")
            if cron.time() > TIMEOUT_ALINHAMENTO_MS:
                return self._alinhamento_falhou(
                    "timeout do alinhamento (esq_ok=%s dir_ok=%s; A=%s %s B=%s %s)" % (
                        lados[0]["ok"], lados[1]["ok"], a, self._hsv_texto(self.sensor_esq),
                        b, self._hsv_texto(self.sensor_dir)))
            if DEBUG and cron.time() - dbg >= 300:
                dbg = cron.time()
                print("alinhando: A", a, "B", b, "esq_ok", lados[0]["ok"],
                      "dir_ok", lados[1]["ok"])
            for i in range(2):
                L = lados[i]
                if L["ok"]:
                    continue
                L["cont"] = L["cont"] + 1 if cores[i] == AMARELO else 0
                if L["cont"] >= CONFIRMACOES_ALINHAMENTO:
                    L["ok"] = True
                    for m in motores[i]:
                        m.brake()
                    continue
                prog = (frentes[i].angle() - L["ini"]) * L["sinal"]
                if L["fase"] == 0 and prog >= ALINHAR_BUSCA_GRAUS:
                    L["fase"] = 1
                    L["vel"] = -L["vel"]                  # inverte o sentido
                    for m in motores[i]:
                        m.run(L["vel"])
                elif L["fase"] == 1 and prog <= -ALINHAR_BUSCA_GRAUS:
                    return self._alinhamento_falhou(
                        "amarelo nao encontrado no lado " + nomes[i])
            wait(CICLO_MOVIMENTO_MS)
        self.freiar()
        self.alvo = self.rumo()    # novo alvo = rumo medido no alinhamento
        self.reiniciar_pid()

    def recuar_por_encoder(self, graus_medios):
        """Re ate a media das variacoes absolutas das 4 rodas atingir o alvo."""
        self.freiar()
        self.reiniciar_pid()
        cron = StopWatch()
        inicio = [m.angle() for m in self.todos]
        while True:
            self.exigir_sem_vermelho("re do amarelo")
            if cron.time() > TIMEOUT_RE_AMARELO_MS:
                raise ParadaSegura("timeout da re do amarelo")
            total = 0
            for i in range(4):
                total += abs(self.todos[i].angle() - inicio[i])
            if total / 4 >= graus_medios:
                break
            self.avancar_ciclo(VEL_RE_AMARELO)   # re mantendo o rumo-alvo
            wait(CICLO_MOVIMENTO_MS)
        self.freiar()

    # ---- Partida ------------------------------------------------------------
    def inicializar(self):
        self.hub.light.on(Color.BLUE)
        print("Aguardando IMU...")
        while not self.hub.imu.ready():
            wait(100)
        while not self.hub.imu.stationary():
            wait(100)
        self.hub.imu.reset_heading(0)
        self.freiar()
        for m in self.todos:
            m.reset_angle(0)

    def aguardar_partida(self):
        """Espera verde confirmado e o botao Bluetooth."""
        print("Coloque na area verde e aperte BLUETOOTH.")
        filtro = FiltroCor()
        while True:
            verde = filtro.atualizar(self.ler_combinada()) == VERDE
            self.hub.light.on(Color.GREEN if verde else Color.ORANGE)
            if verde and Button.BLUETOOTH in self.hub.buttons.pressed():
                break
            wait(CICLO_MS)
        while Button.BLUETOOTH in self.hub.buttons.pressed():
            wait(20)               # espera soltar o botao

    # ---- Maquina de estados -------------------------------------------------
    def executar_sequencia(self, passos, proxima):
        """Executa os passos em ordem; qualquer falha levanta ParadaSegura
        e os passos seguintes nao rodam."""
        self.freiar()
        for passo in passos:
            nome = passo[0]
            if DEBUG:
                print("passo:", nome, passo[1:], "| alvo %.1f rumo %.1f" % (self.alvo, self.rumo()))
            if nome == "giro":
                self.girar_direita(passo[1], len(passo) > 2 and passo[2])
            elif nome == "sair_vermelho":
                self.sair_do_vermelho()
            elif nome == "alinhar" or nome == "re_amarelo":
                if YELLOW_VIRA_IMEDIATO:
                    pass                     # vira imediatamente: sem alinhar nem recuar
                elif nome == "re_amarelo":
                    self.recuar_por_encoder(YELLOW_BACKOFF_DEG)
                elif ALINHAR_NO_AMARELO:
                    self.alinhar_no_amarelo()
                else:
                    wait(ASSENTAR_MS)        # so deixa o robo parar; rumo-alvo mantido
            elif nome == "encerrar":
                self.freiar()
        if DEBUG:
            print(self.etapa, "->", proxima)
        self.etapa = proxima
        self.visto_amarelo = [False, False]
        self.cron_etapa.reset()
        self.filtro.reiniciar()

    def executar(self):
        self.aguardar_partida()
        self.alvo = self.rumo()    # rumo inicial = alvo das retas
        self.reiniciar_pid()
        self.etapa = BUSCANDO_REFERENCIA
        self.cron_etapa.reset()
        self.filtro.reiniciar()
        self.hub.light.on(Color.WHITE)
        ultima_cor = None

        while self.etapa != FIM:
            if TIMEOUT_ETAPA_MS > 0 and self.cron_etapa.time() > TIMEOUT_ETAPA_MS:
                raise ParadaSegura("timeout da etapa " + self.etapa)

            cor = self.filtro.atualizar(self.ler_combinada())
            if DEBUG and cor != ultima_cor:
                print(self.etapa, "cor:", cor)
                ultima_cor = cor

            regra = REGRAS.get((self.etapa, cor))
            if regra is not None:
                passos, proxima = regra
                if len(passos) == 0:
                    self.avancar_ciclo(VEL_AVANCO, True)   # "continuar em frente"
                else:
                    self.executar_sequencia(passos, proxima)
                    ultima_cor = None
            elif cor == TRANSICAO:
                self.avancar_ciclo(VEL_TRANSICAO, True)
            elif cor in CORES_GERAIS:
                self.avancar_ciclo(VEL_AVANCO, True)
            else:
                # DESCONHECIDO, sem leitura confirmada ou cor sem acao
                if SEM_ACAO_SEGUE_EM_FRENTE and cor is not None:
                    self.avancar_ciclo(VEL_AVANCO, True)  # continua andando
                else:
                    self.freiar()
                    self.reiniciar_pid()
            wait(CICLO_MS)


# =============================================================================
# 5. PROGRAMA PRINCIPAL
# =============================================================================

def esperar_bluetooth(robo, msg):
    print(msg)
    robo.hub.light.on(Color.ORANGE)
    while Button.BLUETOOTH not in robo.hub.buttons.pressed():
        wait(20)
    while Button.BLUETOOTH in robo.hub.buttons.pressed():
        wait(20)


def teste_reta(robo):
    """Anda 3 s em frente segurando o rumo. Robo no chao, espaco livre."""
    esperar_bluetooth(robo, "TESTE RETA: espaco livre a frente. Aperte BLUETOOTH.")
    robo.alvo = robo.rumo()
    robo.reiniciar_pid()
    cron = StopWatch()
    while cron.time() < 3000:
        robo.avancar_ciclo(VEL_AVANCO, True)
        wait(CICLO_MS)
    robo.freiar()
    wait(300)
    print("fim da reta: erro final %.1f graus" % norm180(robo.alvo - robo.rumo()))


def teste_giro(robo):
    """4 giros de 90 a direita (volta completa). Robo no chao, espaco livre."""
    esperar_bluetooth(robo, "TESTE GIRO: robo no chao. Aperte BLUETOOTH.")
    robo.alvo = robo.rumo()
    for i in range(4):
        inicio = robo.rumo()
        robo.girar_direita(90)
        wait(300)
        print("giro %d: girou %.1f graus (alvo 90); erro ao alvo %.1f" % (
            i + 1, norm180(robo.rumo() - inicio), norm180(robo.alvo - robo.rumo())))
        wait(500)


def teste_imu(robo):
    """Nada se move. 1) deixe parado 3 s. 2) gire o robo a mao, DEVAGAR, 90 graus
    para a DIREITA (visto de cima) e segure. O rumo deve ficar ~ +90 e o giro
    acumulado deve crescer em UM eixo (o vertical)."""
    print("TESTE IMU: gire o robo a mao 90 graus para a DIREITA, devagar, e segure.")
    print("Pare com CENTER+BLUETOOTH.")
    acum = [0.0, 0.0, 0.0]
    eixos = (Axis.X, Axis.Y, Axis.Z)
    ok = True
    while True:
        for _ in range(15):                    # amostra a cada 20 ms
            try:
                for i in range(3):
                    acum[i] += robo.hub.imu.angular_velocity(eixos[i]) * 0.02
            except Exception:
                ok = False
            wait(20)
        if ok:
            print("rumo %.1f | giro acumulado: X %.0f  Y %.0f  Z %.0f" % (
                robo.rumo(), acum[0], acum[1], acum[2]))
        else:
            print("rumo %.1f | (angular_velocity indisponivel neste firmware)" % robo.rumo())


def principal():
    robo = Robo()
    try:
        robo.inicializar()
        if MODO_TESTE == "reta":
            teste_reta(robo)
        elif MODO_TESTE == "giro":
            teste_giro(robo)
        elif MODO_TESTE == "imu":
            teste_imu(robo)
        else:
            robo.executar()
            robo.freiar()
            robo.hub.light.on(Color.GREEN)
            print("Rota concluida (azul final).")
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
