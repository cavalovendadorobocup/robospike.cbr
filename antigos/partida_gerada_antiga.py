# partida.py -- GERADO por gerar_partida.py a partir de main.py + coleta_parte.py.
# NAO edite aqui: edite main.py ou coleta_parte.py e rode: python gerar_partida.py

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
VEL_AVANCO = -260              # era -180
VEL_TRANSICAO = -260           # hoje IGUAL a VEL_AVANCO (nao e mais lenta)
VEL_SAIDA_VERMELHO = 200       # re
VEL_ALINHAMENTO = -80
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
        self.radio = None
        if USAR_GARRA:
            try:
                from pybricks.messaging import BLERadio
                self.hub = PrimeHub(top_side=HUB_LADO_CIMA, front_side=HUB_LADO_FRENTE)
                self.radio = BLERadio(broadcast_channel=CANAL_COMANDO,
                                      observe_channels=[CANAL_STATUS])
            except ImportError:
                self.hub = PrimeHub(top_side=HUB_LADO_CIMA, front_side=HUB_LADO_FRENTE,
                                    broadcast_channel=CANAL_COMANDO,
                                    observe_channels=[CANAL_STATUS])
                self.radio = self.hub.ble
        else:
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

# =============================================================================
# COLETA DA CIDADE (anexada ao main.py por gerar_partida.py; nao rodar sozinho)
#
# RODAS + GARRA. O hub da garra roda garra_servidor.py e conversa por Bluetooth.
#
# Os sensores E (distancia) e F (cor) do hub da garra ficam na LATERAL ESQUERDA.
#
# Na rota do Ecoponto, quando vira no amarelo e vai para o Oeste, passa ao lado
# das lixeiras: E ve cada uma e F le a cor -> tabela cor -> posicao.
# Depois que a rota termina no azul (rua entre o vermelho e o X4), para cada rua:
#   1. IDA: anda RETO pela rua, virado para a cidade, e para em cada casa. O sensor
#      de cor A do HubGripper (frente) le o cubo ANTES de pegar:
#      (para antes, se alinha, chega devagar, le a cor com o A fixo e, se for
#      pegar, desce a garra e pega)
#      cor com lixeira -> pega, gira 180, vai RETO ate o verde do Ecoponto, anda
#      DE LADO procurando a lixeira da cor (A), solta POR CIMA e volta; branco/sem lixeira -> sinaliza
#      e nao mexe (rua bloqueada, volta dali); nada -> casa vazia, segue.
#      Vai ate X_LIMITE (antes do Y1).
#   (Na ida E/F nao sao usados: so o A. Eles ligam no limitador, na volta.)
#   2. VOLTA: gira 180 (E/F apontam para as transversais) e volta RETO parando em
#      cada uma; se E ve cubo, gira 90, pega, leva a lixeira, volta e continua.
#   3. No verde, anda de lado ate a proxima rua e repete ate a outra ponta.
# Andar de lado SO na area verde (na cidade derruba os cubos).
# Sempre que entra na cidade, esquadra na linha azul (sensores A/B de baixo) e
# corrige o giroscopio: o erro dos giros e do andar de lado nao se acumula.
#
# Coordenadas da equipe (mapa_arena.py, estimativas +-5 mm): x cresce para dentro
# da cidade (linha azul em x = -892), y cresce para o lado do vermelho onde a
# rota do Ecoponto termina. NADA aqui foi testado no robo.
# =============================================================================

FAZER_COLETA = True                 # False: so a rota do Ecoponto

USAR_GARRA = True                   # False: testa so as rodas, com CUBOS_SIMULADOS

# Ordem das ruas: a 1a e a rua onde a rota do Ecoponto termina (perto do vermelho).
RUAS_COLETA = (600, 300, 0, -300, -600)
X_LIMITE = 150                      # ponto limitador: transversal antes do Y1 (nao passar)
CASAS_RUA_X = (-600, -300, 0)       # casas no meio de cada rua (A, B, C)
TRANSVERSAIS_X = (150, -150, -450, -750)  # ordem na volta (de X_LIMITE ate a linha azul)
SLOTS_Y = (-520, -260, 0, 260, 520)
# Cor -> y da lixeira. Preenchida pela contagem na rota (ou LIXEIRAS_SIMULADAS).
PLATAFORMA_POR_COR = {}
ENTREGAR_A_CADA_CUBO = True         # pegou um cubo: leva direto para a lixeira da cor dele
EMPILHAR_SO_MESMA_COR = True        # (so se ENTREGAR_A_CADA_CUBO = False)

PEGAR_DIRETO_COM_COR = True         # o A viu a cor: a garra fecha e sobe sem checar o angulo
RECUO_ANTES_DE_GIRAR_MM = 120       # cubo que ficou na rua: recua isso antes de girar 180
DESVIO_ESQUERDA_MM = 5              # ao entrar na cidade, fica 0,5 cm mais para a esquerda do robo
APROXIMAR_LIXEIRA_MM = 50           # ao soltar, chega 5 cm mais perto da lixeira (era 30)
ALINHAR_NA_AZUL = True              # ao entrar na cidade, esquadra na linha azul e corrige o giroscopio
FOLGA_AZUL_MM = 40                  # comeca o esquadro com os sensores A/B este tanto antes da linha
VEL_ESQUADRO = -80                  # velocidade de cada lado no esquadro (negativo = frente)
LIMITE_ESQUADRO_GRAUS = 300         # cada lado anda no maximo isso (encoder da roda) procurando o azul
TIMEOUT_ESQUADRO_MS = 4000
ESQUADRO_MAX_CORRECAO_GRAUS = 20    # correcao maior que isso = leitura estranha, nao confia
APROX_FINAL_MM = 40                 # para este tanto antes do cubo, se alinha e chega devagar
VEL_PROCURA_LIXEIRA = 180           # andando de lado na frente das lixeiras, lendo o A
LEITURAS_COR_LIXEIRA = 3            # leituras seguidas da cor para aceitar a lixeira
MARGEM_VARREDURA_MM = 100           # comeca/termina a varredura um pouco alem das pontas
PROCURAR_LIXEIRA_COM_A = True       # no verde, anda de lado lendo a cor das lixeiras com o A
FOLGA_LIXEIRA_MM = 40               # [PENDENTE] distancia para o A ler a cor da lixeira
RECUO_PEGAR_MM = 20                 # le a cor e desce a garra com o cubo 20 mm mais longe (195 mm)
AVANCO_PEGAR_MM = 20                # depois de descer, avanca devagar ate o cubo ficar a 175 mm
VEL_APROX_PEGAR = 60                # velocidade dessa aproximacao final (deg/s)
TENTATIVAS_EXTRA_PEGAR = 1          # se a garra fechar no vazio: recua e tenta de novo
RECUO_TENTATIVA_MM = 15

# Sensores E/F na lateral esquerda [PENDENTE: medir]
SENSOR_LADO_MM = 90                 # do centro do robo ate a face dos sensores E/F
SENSOR_LATERAL_X_MM = 0             # E/F a frente (+) ou atras (-) do centro do robo
GAP_COR_MM = 15                     # distancia do F ao cubo para ler a cor
DIST_CUBO_LATERAL_MM = 100          # E <= isto = tem cubo ao lado
LEITURAS_LATERAL = 5

# Contagem das lixeiras na rota (trecho Oeste) [PENDENTE: medir]
CONTAR_LIXEIRAS_NA_ROTA = True
MOSTRAR_EF_MS = 250                 # mostra E/F no terminal a cada 250 ms no trecho Oeste
DIST_LIXEIRA_MM = 120               # E <= isto indo para o Oeste = lixeira ao lado
MIN_AMOSTRAS_LIXEIRA = 3
MIN_FRACAO_COR = 0.4                # cor da lixeira so vale se o F a leu em 40% das leituras
LIXEIRAS_ACHADAS = []               # y das lixeiras que o E viu na rota
Y_VERMELHO_OESTE = 734              # borda do vermelho onde o trecho Oeste termina
TOL_SLOT_MM = 130
TIMEOUT_GARRA_MS = 8000             # espera a resposta; sem resposta, reenvia uma vez
CANAL_COMANDO = 1
CANAL_STATUS = 2

# So com USAR_GARRA = False: cor das lixeiras (y do slot) e casas (x, y) com cubo.
LIXEIRAS_SIMULADAS = {520: "AZUL", 260: "VERDE", 0: "VERMELHO", -260: "AMARELO"}
CUBOS_SIMULADOS = {(-600, 600): "AZUL", (-150, 450): "AZUL", (0, 300): "BRANCO",
                   (150, 150): "VERDE", (-300, 0): "VERMELHO", (-450, -150): "AMARELO"}

X_LINHA_AZUL = -892
X_GIRO = -960                       # onde gira 180 (entre a linha azul e a area verde)
X_LATERAL = -1044                   # centro da area verde: onde anda de lado
X_PLATAFORMA = -1328

DIAMETRO_RODA_MM = 64.3             # medido: 5 voltas = 1010 mm (efetivo, ja conta escorregamento)
DIST_CENTRO_GARRA_MM = 175         # medido: ponta da garra a 200 mm do centro; cubo de 50 mm -> meio a ~175
DIST_SENSOR_CENTRO_MM = 84          # medido: sensores A/B a 84 mm do centro do robo
BITOLA_MM = 157                     # medido: rodas do mesmo eixo (so informacao)
ENTRE_EIXOS_MM = 140                # medido: eixo dianteiro ao traseiro (so informacao)
FATOR_LATERAL = 1.0                 # [PENDENTE] mm reais de lado / mm teoricos
SINAL_LATERAL = 1                   # medido na partida: com -1 ele foi para o lado do vermelho

ALINHAR_ANTES_DE_ANDAR = True       # antes de cada reta/lateral: para e gira ate o angulo certo
REALINHAR_GRAUS = 6                 # na reta: desvio maior que isso -> para e realinha
REALINHAR_MAX = 6                   # no maximo tantas vezes por reta
ALINHAR_TOLERANCIA_GRAUS = 1.0      # alinhamento fino: aceita a menos disso do angulo certo
ALINHAR_ESTAVEL = 3                 # ...parado ali por tantas leituras seguidas
ALINHAR_KP = 25                     # velocidade do giro = KP x erro (deg/s por grau)...
ALINHAR_VEL_MIN = 120               # ...entre este minimo (era 50: devagar demais, o robo nem girava)...
ALINHAR_VEL_MAX = 200               # ...e este maximo
ALINHAR_TIMEOUT_MS = 2500           # se nao assentar nesse tempo, segue (a reta ainda corrige)
ALINHAR_ERRO_MAX_GRAUS = 45         # erro maior que isso antes de andar = parada segura
VEL_COLETA = 260
VEL_COLETA_LENTA = 120
DIST_DESACELERAR_MM = 80
VEL_LATERAL = 250
KP_LATERAL = 15                     # correcao de rumo mais forte no andar de lado
FF_GIRO_LATERAL = -0.235            # medido: andar de lado pede correcao fixa de -47 a 200 deg/s
CORRECAO_MAX_LATERAL = 250
FATOR_TRASEIRA_LATERAL = 1.0        # [PENDENTE] rodas de tras x frente (teste_lateral.py)
PAUSA_SIMULADA_MS = 1000

MM_POR_GRAU = 3.14159265 * DIAMETRO_RODA_MM / 360


class PidRumo:
    def __init__(self, robo, kp=None, corr_max=None):
        self.robo = robo
        self.kp = KP_RETA if kp is None else kp
        self.corr_max = CORRECAO_MAX if corr_max is None else corr_max
        self.cron = StopWatch()
        self.erro = None
        self.t = 0
        self.soma = 0.0

    def correcao(self):
        agora = self.cron.time()
        erro = norm180(self.robo.alvo - self.robo.rumo())
        if abs(erro) > LIMITE_DESVIO_RETA_GRAUS:
            raise ParadaSegura("coleta: rumo desviou %.0f graus" % erro)
        der = 0.0
        if self.erro is not None:
            dt = (agora - self.t) / 1000.0
            if 0 < dt < 0.3:
                der = norm180(erro - self.erro) / dt
                self.soma = limitar(self.soma + erro * dt, -INTEGRAL_MAX, INTEGRAL_MAX)
        self.erro = erro
        self.t = agora
        c = self.kp * erro + KI_RETA * self.soma + KD_RETA * der
        return limitar(c, -self.corr_max, self.corr_max) * SINAL_GIRO_DIREITA


def _percorrido_mm(robo, inicio):
    total = 0
    for i in range(4):
        total += abs(robo.todos[i].angle() - inicio[i])
    return total / 4 * MM_POR_GRAU


def alinhar_fino(robo, erro_max=None):
    """Alinhamento fino no rumo-alvo: gira no lugar cada vez mais devagar perto do
    angulo certo e so aceita quando fica a menos de ALINHAR_TOLERANCIA_GRAUS,
    parado ali por ALINHAR_ESTAVEL leituras seguidas."""
    if erro_max is None:
        erro_max = ALINHAR_ERRO_MAX_GRAUS
    robo.freiar()
    wait(ASSENTAR_MS)
    cron = StopWatch()
    dentro = 0
    while cron.time() < ALINHAR_TIMEOUT_MS:
        erro = norm180(robo.alvo - robo.rumo())
        if abs(erro) > erro_max:
            raise ParadaSegura("coleta: %.0f graus fora do rumo para alinhar" % erro)
        if abs(erro) <= ALINHAR_TOLERANCIA_GRAUS:
            robo.freiar()
            dentro += 1
            if dentro >= ALINHAR_ESTAVEL:
                break
        else:
            dentro = 0
            v = limitar(ALINHAR_KP * abs(erro), ALINHAR_VEL_MIN, ALINHAR_VEL_MAX)
            robo.girar_motores(v if erro > 0 else -v)
        wait(CICLO_MOVIMENTO_MS)
    robo.freiar()
    robo.reiniciar_pid()


def alinhar_antes(robo):
    """Antes de cada movimento: alinhamento fino, para sair reto."""
    if ALINHAR_ANTES_DE_ANDAR:
        alinhar_fino(robo)


def _avanco_mm(robo, inicio):
    """Quanto andou PARA A FRENTE (re conta negativo). Giros de correcao no lugar
    se cancelam (um lado para frente, o outro para tras) e nao contam."""
    total = 0
    for i in range(4):
        total += robo.todos[i].angle() - inicio[i]
    return -total / 4 * MM_POR_GRAU


def coleta_reta(robo, dist_mm, vel_max=None):
    """dist > 0: frente; < 0: re. Mantem o rumo-alvo pela IMU.
    vel_max: limita a velocidade (aproximacao lenta do cubo)."""
    if abs(dist_mm) < 1:
        return
    frente = dist_mm > 0
    alvo_mm = abs(dist_mm)
    robo.freiar()
    alinhar_antes(robo)
    pid = PidRumo(robo)
    inicio = [m.angle() for m in robo.todos]
    limite_ms = alvo_mm / (VEL_COLETA_LENTA * MM_POR_GRAU) * 1000 * 2 + 2000
    cron = StopWatch()
    sinal = 1 if frente else -1
    realinhamentos = 0
    while True:
        if robo.ler_combinada() == VERMELHO:
            raise ParadaSegura("coleta: vermelho na reta")
        restante = alvo_mm - sinal * _avanco_mm(robo, inicio)
        if restante <= 0:
            break
        if cron.time() > limite_ms:
            raise ParadaSegura("coleta: reta nao terminou (travou?)")
        erro = norm180(robo.alvo - robo.rumo())
        if abs(erro) > REALINHAR_GRAUS and realinhamentos < REALINHAR_MAX:
            # saiu do rumo: para, gira no lugar de volta ao angulo certo e continua
            realinhamentos += 1
            print("  (torto %.1f graus: para e realinha, faltam %d mm)" % (erro, restante))
            robo.freiar()
            alinhar_fino(robo)
            pid = PidRumo(robo)
            cron.reset()
            continue
        mag = VEL_COLETA_LENTA if restante < DIST_DESACELERAR_MM else VEL_COLETA
        if vel_max is not None and mag > vel_max:
            mag = vel_max
        vel = -mag if frente else mag
        c = pid.correcao()
        robo.rodar(vel - c, vel + c)
        wait(CICLO_MOVIMENTO_MS)
    robo.freiar()


def coleta_lateral(robo, dist_mm):
    """dist > 0: para a DIREITA do robo; < 0: esquerda. Mantem o rumo."""
    if abs(dist_mm) < 1:
        return
    sinal = (1 if dist_mm > 0 else -1) * SINAL_LATERAL
    alvo_mm = abs(dist_mm)
    robo.freiar()
    alinhar_antes(robo)
    pid = PidRumo(robo, KP_LATERAL, CORRECAO_MAX_LATERAL)
    inicio = [m.angle() for m in robo.todos]
    limite_ms = alvo_mm / (VEL_LATERAL * MM_POR_GRAU * FATOR_LATERAL) * 1000 * 3 + 2000
    cron = StopWatch()
    while True:
        if robo.ler_combinada() == VERMELHO:
            raise ParadaSegura("coleta: vermelho no lateral")
        if _percorrido_mm(robo, inicio) * FATOR_LATERAL >= alvo_mm:
            break
        if cron.time() > limite_ms:
            raise ParadaSegura("coleta: lateral nao terminou")
        v = VEL_LATERAL * sinal
        c = pid.correcao() + FF_GIRO_LATERAL * v * SINAL_GIRO_DIREITA
        # mecanum: dianteira esq e traseira dir para frente; as outras para tras
        robo.m_diant_esq.run(-v - c)
        robo.m_tras_esq.run(v * FATOR_TRASEIRA_LATERAL - c)
        robo.m_diant_dir.run(v + c)
        robo.m_tras_dir.run(-v * FATOR_TRASEIRA_LATERAL + c)
        wait(CICLO_MOVIMENTO_MS)
    robo.freiar()


def cor_a_agora(robo, y):
    """Cor que o sensor A ve agora (ao vivo, pelo radio). Simulado: a lixeira de
    LIXEIRAS_SIMULADAS que estiver a menos de 60 mm de y."""
    if not USAR_GARRA:
        for sy in LIXEIRAS_SIMULADAS:
            if abs(sy - y) < 60:
                return LIXEIRAS_SIMULADAS[sy]
        return "NADA"
    st = robo.radio.observe(CANAL_STATUS)
    if st is not None and len(st) >= 6:
        return CORES_GARRA[st[5]]
    return "NADA"


def lateral_procurando_cor(robo, dist_mm, cor, y0):
    """Anda de lado dist_mm (>0: direita do robo) lendo o A. Para quando ve 'cor'
    LEITURAS_COR_LIXEIRA vezes seguidas. Devolve os mm andados ate ver, ou None.
    Virado para o Ecoponto (OESTE), a direita do robo e +y."""
    sinal = (1 if dist_mm > 0 else -1) * SINAL_LATERAL
    dy = 1 if dist_mm > 0 else -1
    alvo_mm = abs(dist_mm)
    robo.freiar()
    alinhar_antes(robo)
    pid = PidRumo(robo, KP_LATERAL, CORRECAO_MAX_LATERAL)
    inicio = [m.angle() for m in robo.todos]
    limite_ms = alvo_mm / (VEL_PROCURA_LIXEIRA * MM_POR_GRAU * FATOR_LATERAL) * 1000 * 3 + 2000
    cron = StopWatch()
    seguidas = 0
    achou = None
    while True:
        if robo.ler_combinada() == VERMELHO:
            raise ParadaSegura("coleta: vermelho procurando a lixeira")
        feito = _percorrido_mm(robo, inicio) * FATOR_LATERAL
        if feito >= alvo_mm:
            break
        if cron.time() > limite_ms:
            raise ParadaSegura("coleta: varredura das lixeiras nao terminou")
        if cor_a_agora(robo, y0 + dy * feito) == cor:
            seguidas += 1
            if seguidas >= LEITURAS_COR_LIXEIRA:
                achou = feito
                break
        else:
            seguidas = 0
        v = VEL_PROCURA_LIXEIRA * sinal
        c = pid.correcao() + FF_GIRO_LATERAL * v * SINAL_GIRO_DIREITA
        robo.m_diant_esq.run(-v - c)
        robo.m_tras_esq.run(v * FATOR_TRASEIRA_LATERAL - c)
        robo.m_diant_dir.run(v + c)
        robo.m_tras_dir.run(-v * FATOR_TRASEIRA_LATERAL + c)
        wait(CICLO_MOVIMENTO_MS)
    robo.freiar()
    return achou


# ---- Hub da garra (garra_servidor.py) -----------------------------------------
# Protocolo: rodas -> canal 1: (seq, comando); garra -> canal 2:
# (seq_atendida, estado, distancia_mm, cor). Com USAR_GARRA = False, tudo e
# simulado com CUBOS_SIMULADOS (para testar so as rodas).

CMD = {"ABRIR": 1, "LER_COR": 2, "PEGAR": 3, "EMPILHAR": 4, "SOLTAR": 5,
       "ZERAR": 6, "ERGUER": 7, "PREPARAR": 8, "SOLTAR_ALTO": 9, "PEGAR_DIRETO": 10}
G_FEITO, G_FALHOU = 2, 3
CORES_GARRA = ("NADA", "BRANCO", "VERMELHO", "AMARELO", "VERDE", "AZUL", "INCERTA", "MARROM")
CORES_CUBO = ("VERMELHO", "AMARELO", "VERDE", "AZUL", "MARROM")   # cores que a garra sabe pegar

# Estado da garra visto pelas rodas
GARRA = {"seq": 0, "erguida": False, "carregando": 0, "cor": None}


def garra_cmd(robo, nome, casa=None):
    """Manda um comando e espera FEITO/FALHOU. Devolve (ok, status)."""
    if not USAR_GARRA:
        print("  (garra simulada)", nome)
        if nome in ("PEGAR", "PEGAR_DIRETO", "EMPILHAR", "SOLTAR"):
            wait(PAUSA_SIMULADA_MS)
        if nome in ("PEGAR", "PEGAR_DIRETO", "EMPILHAR"):
            if casa not in CUBOS_SIMULADOS:
                return False, None                 # fechou no vazio
            cor = CUBOS_SIMULADOS.pop(casa)
            codigo = CORES_GARRA.index(cor) if cor in CORES_GARRA else 6
            return True, (GARRA["seq"], G_FEITO, 2000, codigo, 0)
        return True, None
    for tentativa in range(2):
        GARRA["seq"] += 1
        robo.radio.broadcast((GARRA["seq"], CMD[nome]))
        cron = StopWatch()
        ultimo = None
        while cron.time() < TIMEOUT_GARRA_MS:
            st = robo.radio.observe(CANAL_STATUS)
            if st is not None:
                ultimo = st
                if st[0] == GARRA["seq"] and st[1] in (G_FEITO, G_FALHOU):
                    return st[1] == G_FEITO, st
            wait(30)
        print("  !! garra sem resposta ao %s (ultimo status: %s)%s" % (
            nome, ultimo, " -> reenviando" if tentativa == 0 else ""))
    raise ParadaSegura("garra nao respondeu ao comando " + nome)


def ler_cor_frente(robo, casa):
    """Cor do cubo na FRENTE da garra (sensor A do HubGripper), antes de pegar."""
    if not USAR_GARRA:
        if casa[0] == "lixeira":
            return LIXEIRAS_SIMULADAS.get(casa[1], "NADA")
        return CUBOS_SIMULADOS.get(casa, "NADA")
    ok, st = garra_cmd(robo, "LER_COR")
    cor = CORES_GARRA[st[3]] if (st is not None and len(st) > 3) else "INCERTA"
    print("  [A] frente: %s" % cor)
    return cor


def ler_lado(robo, casa):
    """Sensores da lateral ESQUERDA: (distancia do E em mm, cor do F).
    Distancia = mediana; cor = a mais lida que nao seja NADA."""
    if not USAR_GARRA:
        if casa in CUBOS_SIMULADOS:
            return 30, CUBOS_SIMULADOS[casa]
        return 2000, "NADA"
    wait(150)
    dists = []
    votos = {}
    for _ in range(LEITURAS_LATERAL):
        st = robo.radio.observe(CANAL_STATUS)
        if st is not None:
            dists.append(st[2])
            if len(st) >= 5:
                nome = CORES_GARRA[st[4]]
                votos[nome] = votos.get(nome, 0) + 1
        wait(60)
    if not dists:
        raise ParadaSegura("sem leitura dos sensores da garra")
    dists.sort()
    cor = "NADA"
    melhor = 0
    for nome in votos:
        if nome != "NADA" and votos[nome] > melhor:
            cor = nome
            melhor = votos[nome]
    if not votos:
        print("  !! a garra nao manda a cor do F: mande o garra_servidor.py novo ao HubGripper")
    print("  [E/F] E = %d mm (leituras %s) | F = %s (votos %s)" % (
        dists[len(dists) // 2], dists, cor, votos))
    return dists[len(dists) // 2], cor


def garra_segura(robo):
    """Antes de girar ou andar de lado na cidade: garra vazia sobe acima dos cubos.
    (Com cubo, ela ja esta erguida depois do PEGAR/EMPILHAR.)"""
    if GARRA["carregando"] == 0 and not GARRA["erguida"]:
        garra_cmd(robo, "ERGUER")
        GARRA["erguida"] = True


def garra_pronta(robo):
    """Antes de pegar: garra vazia desce e abre."""
    if GARRA["carregando"] == 0 and GARRA["erguida"]:
        garra_cmd(robo, "PREPARAR")
        GARRA["erguida"] = False


def nome_casa(x, y):
    """Nome da casa cinza no regulamento (lado da equipe), ou '?' se for de fora."""
    if y in (600, 300, 0, -300, -600) and x in (-600, -300):
        return ("A" if x == -600 else "B") + str((y + 600) // 300 + 1)
    if x == 0 and y in (-600, -300, 0):
        return "C" + str((y + 600) // 300 + 1)
    letras = {450: "D", 150: "E", -150: "F", -450: "G"}
    if y in letras and x in (-750, -450, -150):
        return letras[y] + str((x + 750) // 300 + 1)
    return "?"


def entregavel(cor):
    """Cores que a garra sabe pegar. A lixeira certa e procurada com o A na entrega."""
    return cor in CORES_CUBO


def slot_para(cor, y):
    """Slot da plataforma da cor; sem a tabela, o slot mais perto de y."""
    if cor in PLATAFORMA_POR_COR:
        return PLATAFORMA_POR_COR[cor]
    melhor = SLOTS_Y[0]
    for s in SLOTS_Y:
        if abs(s - y) < abs(melhor - y):
            melhor = s
    return melhor


def sinalizar_branco(robo):
    """Cubo branco ou de cor sem plataforma: sinaliza ao arbitro e NAO mexe."""
    robo.hub.light.on(Color.MAGENTA)
    try:
        robo.hub.speaker.beep(1500, 300)
    except Exception:
        pass
    wait(500)
    robo.hub.light.on(Color.WHITE)


# ---- Posicao e direcao do robo na arena --------------------------------------
LESTE, SUL, OESTE, NORTE = 0, 1, 2, 3          # LESTE = para dentro da cidade
NOMES_DIR = ("LESTE", "SUL", "OESTE", "NORTE")
_FRENTE = ((1, 0), (0, -1), (-1, 0), (0, 1))
_DIREITA = ((0, -1), (-1, 0), (0, 1), (1, 0))


class Pose:
    def __init__(self, x, y, d):
        self.x = x
        self.y = y
        self.d = d
        self.desvio = 0      # quanto ja deslizou para a esquerda ao entrar na cidade (mm)


def mover(robo, pose, x, y):
    """Vai ate (x, y) em linha reta num so eixo, sem girar: de frente/re se o
    movimento for na direcao da frente do robo, de lado se for na outra."""
    dx = x - pose.x
    dy = y - pose.y
    if abs(dx) > 0.5 and abs(dy) > 0.5:
        raise ParadaSegura("coleta: movimento em diagonal (erro do roteiro)")
    f = _FRENTE[pose.d]
    r = _DIREITA[pose.d]
    frente = dx * f[0] + dy * f[1]
    direita = dx * r[0] + dy * r[1]
    if abs(frente) > 0.5:
        coleta_reta(robo, frente)
    elif abs(direita) > 0.5:
        garra_segura(robo)
        print("  (de lado para a %s do robo, virado para %s: y %d -> %d)" % (
            "DIREITA" if direita > 0 else "ESQUERDA", NOMES_DIR[pose.d], pose.y, y))
        coleta_lateral(robo, direita)
    pose.x = x
    pose.y = y


def girar_graus(robo, graus):
    """graus > 0: direita; < 0: esquerda. Pela IMU, termina com acerto fino."""
    robo.freiar()
    sentido = 1 if graus > 0 else -1
    cron = StopWatch()
    ultimo = robo.rumo()
    prog = 0.0
    while True:
        if cron.time() > TIMEOUT_GIRO_MS:
            raise ParadaSegura("coleta: timeout do giro")
        if robo.ler_combinada() == VERMELHO:
            raise ParadaSegura("coleta: vermelho no giro")
        atual = robo.rumo()
        prog += norm180(atual - ultimo)
        ultimo = atual
        feito = prog * sentido
        if feito < -GIRO_SENTIDO_ERRADO_GRAUS:
            raise ParadaSegura("coleta: giro no sentido inesperado")
        restante = abs(graus) - feito
        if restante <= GIRO_TOLERANCIA_GRAUS:
            break
        v = GIRO_LENTO if restante <= GIRO_ZONA_LENTA_GRAUS else GIRO_NORMAL
        robo.girar_motores(v * sentido)
        wait(CICLO_MOVIMENTO_MS)
    robo.freiar()
    robo.alvo = robo.alvo + graus
    alinhar_fino(robo, 25)


def alinhar_na_azul(robo, pose):
    """Esquadro na linha azul (perpendicular as ruas). Virado para a cidade, cada lado
    anda devagar ate o seu sensor de baixo (A = esquerdo, B = direito) ver AZUL.
    Com os dois na linha, o robo esta reto com a arena: o rumo-alvo do giroscopio e
    a posicao x sao corrigidos. Devolve True se esquadrou."""
    if not ALINHAR_NA_AZUL or pose.d != LESTE:
        return False
    x_antes = X_LINHA_AZUL - DIST_SENSOR_CENTRO_MM - FOLGA_AZUL_MM
    mover(robo, pose, x_antes, pose.y)
    robo.freiar()
    wait(ASSENTAR_MS)
    frentes = (robo.m_diant_esq, robo.m_diant_dir)
    ini = [frentes[0].angle(), frentes[1].angle()]
    cont = [0, 0]
    ok = [False, False]
    robo.rodar(VEL_ESQUADRO, VEL_ESQUADRO)
    cron = StopWatch()
    while not (ok[0] and ok[1]):
        if robo.ler_combinada() == VERMELHO:
            raise ParadaSegura("coleta: vermelho no esquadro")
        a, b = robo.ler_ab()
        for i in range(2):
            if ok[i]:
                continue
            cont[i] = cont[i] + 1 if (a, b)[i] == AZUL else 0
            if cont[i] >= 2:
                ok[i] = True
                if i == 0:
                    robo.freiar_lado_esq()
                else:
                    robo.freiar_lado_dir()
            elif abs(frentes[i].angle() - ini[i]) > LIMITE_ESQUADRO_GRAUS:
                robo.freiar()
                print("  !! esquadro: o sensor %s nao achou o azul" % ("A" if i == 0 else "B"))
                alinhar_fino(robo, 25)
                return False
        if cron.time() > TIMEOUT_ESQUADRO_MS:
            robo.freiar()
            print("  !! esquadro na azul demorou demais: segue com o giroscopio")
            alinhar_fino(robo, 25)
            return False
        wait(CICLO_MOVIMENTO_MS)
    robo.freiar()
    wait(ASSENTAR_MS)
    corr = norm180(robo.rumo() - robo.alvo)
    if abs(corr) > ESQUADRO_MAX_CORRECAO_GRAUS:
        print("  !! esquadro mediu %.1f graus de diferenca: estranho, nao corrige" % corr)
        alinhar_fino(robo, 25)
        return False
    robo.alvo = robo.rumo()                   # o reto da arena, medido na linha azul
    falta = DESVIO_ESQUERDA_MM - pose.desvio
    if abs(falta) >= 1:
        # ainda no verde: desliza para a esquerda do robo (virado para a cidade)
        coleta_lateral(robo, -falta)
        pose.desvio = DESVIO_ESQUERDA_MM
    pose.x = X_LINHA_AZUL - DIST_SENSOR_CENTRO_MM
    robo.reiniciar_pid()
    print("  esquadrou na linha azul: giroscopio corrigido em %.1f graus" % corr)
    return True


def girar_para(robo, pose, d):
    delta = (d - pose.d) % 4
    if delta == 0:
        return
    garra_segura(robo)
    girar_graus(robo, (0, 90, 180, -90)[delta])
    pose.d = d


# ---- Percurso com as condicoes ------------------------------------------------

def coletar(robo):
    """Comeca com os sensores sobre a linha azul da 1a rua, virado para a cidade."""
    tempos = []

    def passo(nome, func, *args):
        print(">", nome)
        cron = StopWatch()
        r = func(*args)
        tempos.append((nome, cron.time()))
        return r

    est = {"contados": 0, "entregues": 0, "brancos": 0, "cubos": []}
    pose = Pose(X_LINHA_AZUL - DIST_SENSOR_CENTRO_MM, RUAS_COLETA[0], LESTE)
    xp = X_PLATAFORMA + DIST_CENTRO_GARRA_MM - APROXIMAR_LIXEIRA_MM   # centro do robo ao soltar

    def entregar(voltar):
        """Gira 180, vai ao verde, anda de lado ate cada lixeira, chega perto e le
        a cor com o A; na lixeira da cor do cubo, solta o cubo EM CIMA dela.
        Com voltar=True, retorna para a mesma posicao e direcao de antes."""
        volta = (pose.x, pose.y, pose.d)
        cor = GARRA["cor"]
        print("  -> ENTREGA de %d cubo(s) %s" % (GARRA["carregando"], cor))
        passo("vira para o Ecoponto", girar_para, robo, pose, OESTE)
        passo("anda ate a area verde", mover, robo, pose, X_LATERAL, pose.y)
        x_ler = X_PLATAFORMA + DIST_CENTRO_GARRA_MM + FOLGA_LIXEIRA_MM
        contada = PLATAFORMA_POR_COR.get(cor)
        # ordem: a lixeira dessa cor (se ja conhecida) primeiro, depois as mais perto
        ordem = sorted(LIXEIRAS_ACHADAS if LIXEIRAS_ACHADAS else SLOTS_Y,
                       key=lambda y: abs(y - pose.y))
        if contada is not None:
            ordem = [contada] + [y for y in ordem if y != contada]
        slot = None
        if PROCURAR_LIXEIRA_COM_A:
            for sy in ordem:
                passo("de lado ate a lixeira y=%d" % sy, mover, robo, pose, X_LATERAL, sy)
                passo("chega perto para ler", mover, robo, pose, x_ler, sy)
                lida = ler_cor_frente(robo, ("lixeira", sy))
                print("  lixeira y=%d: %s (procurando %s)" % (sy, lida, cor))
                if lida == cor:
                    slot = sy
                    PLATAFORMA_POR_COR[cor] = sy
                    break
                passo("re ate a area verde", mover, robo, pose, X_LATERAL, sy)
            if slot is None:
                print("  !! nao achei a lixeira %s com o A: uso a posicao contada/mais perto" % cor)
        if slot is None:
            slot = slot_para(cor, volta[1])
            passo("de lado ate a lixeira y=%d" % slot, mover, robo, pose, X_LATERAL, slot)
        passo("chega na lixeira", mover, robo, pose, xp, slot)
        passo("SOLTAR em cima da lixeira", garra_cmd, robo, "SOLTAR_ALTO")
        est["entregues"] += GARRA["carregando"]
        GARRA["carregando"] = 0
        GARRA["cor"] = None
        GARRA["erguida"] = True                  # SOLTAR_ALTO deixa a garra em cima
        passo("re ate a area verde", mover, robo, pose, X_LATERAL, slot)
        if not voltar:
            return
        passo("de lado de volta ate y=%d" % volta[1], mover, robo, pose, X_LATERAL, volta[1])
        passo("re ate o ponto de giro", mover, robo, pose, X_GIRO, volta[1])
        passo("vira para a cidade", girar_para, robo, pose, LESTE)
        passo("esquadra na linha azul", alinhar_na_azul, robo, pose)
        passo("volta ate x=%d" % volta[0], mover, robo, pose, volta[0], volta[1])
        passo("retoma a direcao " + NOMES_DIR[volta[2]], girar_para, robo, pose, volta[2])

    def pegar_aqui(casa, cor):
        """Robo ja na posicao de pegar, de frente para a casa. cor=None: a cor vem
        da garra (lida ao pegar). Devolve 'pegou', 'vazia' ou 'bloqueada'."""
        nome_c = nome_casa(casa[0], casa[1])
        if cor is not None and GARRA["carregando"] == 1 and EMPILHAR_SO_MESMA_COR \
                and cor != GARRA["cor"]:
            print("  cor diferente da que esta na garra: entrega antes")
            entregar(True)
        if GARRA["carregando"] >= 2:
            entregar(True)
        garra_pronta(robo)                       # desce e abre em volta do cubo
        if AVANCO_PEGAR_MM > 0:
            # aproxima levemente: o cubo entra ate o fundo da garra (175 mm do centro)
            alvo = (pose.x + _FRENTE[pose.d][0] * AVANCO_PEGAR_MM,
                    pose.y + _FRENTE[pose.d][1] * AVANCO_PEGAR_MM)
            print("> aproxima levemente (%d mm)" % AVANCO_PEGAR_MM)
            coleta_reta(robo, AVANCO_PEGAR_MM, VEL_APROX_PEGAR)
            pose.x, pose.y = alvo
        if GARRA["carregando"] > 0:
            nome = "EMPILHAR"
        elif cor is not None and PEGAR_DIRETO_COM_COR:
            nome = "PEGAR_DIRETO"                # o A ja confirmou o cubo: pega direto
        else:
            nome = "PEGAR"
        ok = False
        st = None
        for tentativa in range(1 + TENTATIVAS_EXTRA_PEGAR):
            ok, st = passo(nome, garra_cmd, robo, nome, casa)
            # so tenta de novo se o E confirmou o cubo (cor conhecida); casa da rua
            # sem cubo fecha no vazio uma vez so
            if ok or nome != "PEGAR" or cor is None or tentativa == TENTATIVAS_EXTRA_PEGAR:
                break
            print("  garra fechou no vazio: recua %d mm e tenta de novo" % RECUO_TENTATIVA_MM)
            passo("recua um pouco", mover, robo, pose,
                  pose.x - _FRENTE[pose.d][0] * RECUO_TENTATIVA_MM,
                  pose.y - _FRENTE[pose.d][1] * RECUO_TENTATIVA_MM)
        if not ok:
            if cor is None:
                print("  casa %s %s: garra fechou no vazio -> sem cubo" % (nome_c, casa))
                return "vazia"
            print("  garra nao pegou o cubo %s" % nome_c)
            return "bloqueada"
        if cor is None:
            # cor que a garra leu ao pegar (st[3])
            cor = CORES_GARRA[st[3]] if (st is not None and len(st) > 3) else "INCERTA"
            destino = PLATAFORMA_POR_COR.get(cor)
            est["contados"] += 1
            est["cubos"].append((nome_c, casa, cor, destino))
            print("  CUBO %s %s pego, cor lida pela garra: %s -> lixeira %s" % (
                nome_c, casa, cor, ("y=%d" % destino) if destino is not None else "nenhuma"))
            if not entregavel(cor):
                print("    sem lixeira dessa cor: devolve o cubo no lugar e sinaliza")
                passo("devolve o cubo", garra_cmd, robo, "SOLTAR")
                if not USAR_GARRA:
                    CUBOS_SIMULADOS[casa] = cor
                GARRA["erguida"] = False
                est["brancos"] += 1
                sinalizar_branco(robo)
                return "bloqueada"
        GARRA["carregando"] += 1
        GARRA["cor"] = cor
        GARRA["erguida"] = True
        if ENTREGAR_A_CADA_CUBO:
            entregar(True)                     # gira 180, vai ao verde, acha a lixeira, volta
        return "pegou"

    def decidir(casa, dist, cor, fonte="E"):
        """'vazia', 'pegar', 'branco' (sinalizado, fica) ou 'incerto' (fica)."""
        nome = nome_casa(casa[0], casa[1])
        if dist > DIST_CUBO_LATERAL_MM:
            print("  casa %s %s vazia (%s)" % (
                nome, casa, "sensor A: nada" if fonte == "A" else "E=%d mm" % dist))
            return "vazia"
        if cor == "NADA":
            cor = "INCERTA"                      # E viu algo, mas o F nao leu cor
        est["contados"] += 1
        destino = PLATAFORMA_POR_COR.get(cor)
        est["cubos"].append((nome, casa, cor, destino))
        print("  CUBO %s %s cor %s (%s) -> lixeira %s" % (
            nome, casa, cor, "sensor A" if fonte == "A" else "E=%d mm, F" % dist,
            ("y=%d" % destino) if destino is not None else "nenhuma"))
        if cor == "INCERTA":
            print("    cor incerta: nao mexe")
            return "incerto"
        if not entregavel(cor):
            print("    sem lixeira dessa cor: sinaliza e nao mexe")
            est["brancos"] += 1
            sinalizar_branco(robo)
            return "branco"
        return "pegar"

    def ida(rua):
        """Anda RETO pela rua, virado para a cidade, e tenta pegar em cada casa
        (sem andar de lado). Devolve o x da casa que bloqueou a rua, ou None."""
        passo("vira para a cidade", girar_para, robo, pose, LESTE)
        passo("esquadra na linha azul", alinhar_na_azul, robo, pose)
        for cx in CASAS_RUA_X:
            if cx > X_LIMITE:
                continue
            x_pegar = cx - DIST_CENTRO_GARRA_MM - RECUO_PEGAR_MM
            if x_pegar < pose.x:
                continue
            garra_segura(robo)                   # anda com a garra em cima
            passo("para antes da casa (%d, %d)" % (cx, rua), mover, robo, pose,
                  x_pegar - APROX_FINAL_MM, rua)
            passo("alinha no cubo", alinhar_fino, robo)
            passo("chega devagar", mover, robo, pose, x_pegar, rua)
            casa = (cx, rua)
            cor = ler_cor_frente(robo, casa)     # sensor A (fixo): cor antes de descer a garra
            d = decidir(casa, 0 if cor != "NADA" else 99999, cor, "A")
            if d == "vazia":
                continue
            if d != "pegar":
                return cx                        # branco/sem lixeira/incerto: fica, rua bloqueada
            if pegar_aqui(casa, cor) == "bloqueada":
                return cx
        passo("reto ate o limitador x=%d" % X_LIMITE, mover, robo, pose, X_LIMITE, rua)
        return None

    def volta(rua, prox):
        """Virado para o OESTE (sensores E/F apontam para as transversais) volta
        parando em cada transversal; se ve cubo, gira 90, pega, da re e continua."""
        passo("vira para o Ecoponto (sensores para as transversais)", girar_para, robo, pose, OESTE)
        passo("volta para a linha da rua", mover, robo, pose, pose.x, rua)
        if prox is None:
            return
        y_casa = (rua + prox) // 2
        for vx in TRANSVERSAIS_X:
            x_ler = vx + SENSOR_LATERAL_X_MM              # sensor alinhado a transversal
            if x_ler > pose.x:
                continue
            passo("olha a transversal x=%d" % vx, mover, robo, pose, x_ler, rua)
            casa = (vx, y_casa)
            dist, cor = ler_lado(robo, casa)
            if dist > DIST_CUBO_LATERAL_MM:
                print("  transversal %s %s vazia (E=%d mm)" % (nome_casa(vx, y_casa), casa, dist))
                continue
            if cor == "NADA":
                cor = None                       # F nao leu: le com o A depois de virar
            elif decidir(casa, dist, cor) != "pegar":
                continue
            passo("centraliza na transversal", mover, robo, pose, vx, rua)
            passo("gira 90 para o cubo", girar_para, robo, pose, SUL)
            passo("recua ate a distancia da garra", mover, robo, pose, vx,
                  y_casa + DIST_CENTRO_GARRA_MM + RECUO_PEGAR_MM)
            if cor is None:
                cor = ler_cor_frente(robo, casa)
                if decidir(casa, 0 if cor != "NADA" else 99999, cor, "A") != "pegar":
                    cor = None
            if cor is not None:
                pegar_aqui(casa, cor)
            passo("re ate a rua", mover, robo, pose, vx, rua)
            passo("vira para o Ecoponto", girar_para, robo, pose, OESTE)

    if USAR_GARRA:
        cron = StopWatch()
        while robo.radio.observe(CANAL_STATUS) is None:
            if cron.time() > 5000:
                raise ParadaSegura("hub da garra nao responde (garra_servidor.py rodando?)")
            wait(100)
    robo.reiniciar_pid()
    try:
        for k in range(len(RUAS_COLETA)):
            rua = RUAS_COLETA[k]
            prox = RUAS_COLETA[k + 1] if k + 1 < len(RUAS_COLETA) else None
            print("")
            print("===== RUA y = %d =====" % rua)
            bloqueio = ida(rua)
            if bloqueio is not None:
                print("  rua bloqueada pelo cubo em x=%d: volta daqui" % bloqueio)
                garra_segura(robo)
                passo("recua do cubo antes de girar", mover, robo, pose,
                      pose.x - RECUO_ANTES_DE_GIRAR_MM, rua)
            volta(rua, prox)
            passo("volta ate o ponto de giro", mover, robo, pose, X_GIRO, rua)
            if GARRA["carregando"] > 0:
                entregar(False)
                destino = prox if prox is not None else rua
                passo("de lado ate a rua y=%d" % destino, mover, robo, pose, X_LATERAL, destino)
                passo("re ate o ponto de giro", mover, robo, pose, X_GIRO, destino)
            elif prox is not None:
                passo("de lado ate a rua y=%d" % prox, mover, robo, pose, X_GIRO, prox)
    finally:
        robo.freiar()
        print("")
        print("TEMPOS DA COLETA (ms):")
        for nome, ms in tempos:
            print("  %6d  %s" % (ms, nome))
        print("Cubos vistos: %d | entregues: %d | sinalizados (sem lixeira): %d" % (
            est["contados"], est["entregues"], est["brancos"]))
        print("")
        print("LIXEIRAS (cor -> y):", PLATAFORMA_POR_COR)
        print("CUBOS ENCONTRADOS:")
        for nome, casa, cor, destino in est["cubos"]:
            print("  %-3s x=%5d y=%5d  %-9s -> %s" % (
                nome, casa[0], casa[1], cor,
                ("lixeira y=%d" % destino) if destino is not None else "sem lixeira"))
    return est["contados"], est["entregues"]


# ---- Contagem das lixeiras durante a rota do Ecoponto -------------------------

class RoboPartida(Robo):
    """O robo do main.py, mais a leitura dos sensores E/F da garra enquanto a rota
    anda para o Oeste ao lado das lixeiras."""

    def __init__(self):
        Robo.__init__(self)
        self.amostras = []
        self.cron_ef = StopWatch()
        self.avisou_garra_antiga = False

    def progresso_mm(self):
        """Quanto andou para a frente (re desconta), pelos 4 encoders."""
        return -(self.todos[0].angle() + self.todos[1].angle() +
                 self.todos[2].angle() + self.todos[3].angle()) / 4 * MM_POR_GRAU

    def avancar_ciclo(self, vel, redirecionar=False):
        Robo.avancar_ciclo(self, vel, redirecionar)
        if (USAR_GARRA and CONTAR_LIXEIRAS_NA_ROTA and vel < 0
                and self.etapa == BUSCANDO_OESTE and len(self.amostras) < 800):
            st = self.radio.observe(CANAL_STATUS)
            if st is not None and len(st) >= 5:
                self.amostras.append((self.progresso_mm(), st[2], st[4]))
                if self.cron_ef.time() >= MOSTRAR_EF_MS:
                    self.cron_ef.reset()
                    print("  [lixeiras] E = %4d mm | F = %s" % (st[2], CORES_GARRA[st[4]]))
            elif not self.avisou_garra_antiga:
                self.avisou_garra_antiga = True
                print("  !! sem E/F da garra no trecho Oeste:",
                      "garra_servidor.py antigo ou HubGripper desligado")


def contar_lixeiras(robo):
    """Transforma as leituras do trecho Oeste em lixeiras: posicao (slot) e cor."""
    a = robo.amostras
    print("")
    print("===== LIXEIRAS CONTADAS NA ROTA (%d leituras) =====" % len(a))
    if not a:
        print("  nenhuma leitura: o hub da garra estava rodando?")
        return
    p_fim = a[-1][0]                                 # onde o vermelho do Oeste apareceu
    y_centro_fim = Y_VERMELHO_OESTE - DIST_SENSOR_CENTRO_MM
    cores_vistas = {}
    grupos = []
    atual = []
    for p, d, c in a:
        if d <= DIST_LIXEIRA_MM:
            atual.append((p, c))
        elif atual:
            grupos.append(atual)
            atual = []
    if atual:
        grupos.append(atual)
    n = 0
    for g in grupos:
        if len(g) < MIN_AMOSTRAS_LIXEIRA:
            continue
        n += 1
        p_meio = (g[0][0] + g[-1][0]) / 2
        y = y_centro_fim - (p_fim - p_meio) + SENSOR_LATERAL_X_MM
        votos = {}
        for _, c in g:
            nome = CORES_GARRA[c]
            if nome not in ("NADA", "INCERTA"):
                votos[nome] = votos.get(nome, 0) + 1
        cor = "INCERTA"
        melhor = 0
        for nome in votos:
            if votos[nome] > melhor:
                cor = nome
                melhor = votos[nome]
        if melhor < MIN_FRACAO_COR * len(g):
            cor = "INCERTA"                      # o F quase nao leu nada nessa lixeira
        slot = SLOTS_Y[0]
        for sy in SLOTS_Y:
            if abs(sy - y) < abs(slot - y):
                slot = sy
        print("  lixeira %d: y~%d -> slot y=%d | cor %s (votos do F: %s de %d)" % (
            n, y, slot, cor, votos, len(g)))
        if slot not in LIXEIRAS_ACHADAS:
            LIXEIRAS_ACHADAS.append(slot)
        if abs(slot - y) > TOL_SLOT_MM:
            print("    longe do slot esperado: confira Y_VERMELHO_OESTE e SENSOR_LATERAL_X_MM")
        if cor != "INCERTA":
            if cor in cores_vistas:
                cores_vistas[cor] += 1           # mesma cor em 2 lixeiras: nao confia
            else:
                cores_vistas[cor] = 1
                PLATAFORMA_POR_COR[cor] = slot
    for cor in cores_vistas:
        if cores_vistas[cor] > 1 and cor in PLATAFORMA_POR_COR:
            print("  cor %s apareceu em %d lixeiras: descartada (o A confere na entrega)" % (
                cor, cores_vistas[cor]))
            del PLATAFORMA_POR_COR[cor]
    print("  %d lixeira(s) em y = %s. Cores confiaveis: %s" % (n, LIXEIRAS_ACHADAS, PLATAFORMA_POR_COR))


def verificar_garra(robo):
    """Antes da rota: confere que o HubGripper responde e manda E e F."""
    print("Conferindo o HubGripper (sensores E e F)...")
    cron = StopWatch()
    st = None
    while cron.time() < 5000:
        st = robo.radio.observe(CANAL_STATUS)
        if st is not None:
            break
        wait(100)
    if st is None:
        print("!! HubGripper NAO responde: rode o garra_servidor.py nele.",
              "A rota segue, mas sem contar as lixeiras.")
    elif len(st) < 5:
        print("!! HubGripper com garra_servidor.py ANTIGO (sem a cor do F).",
              "Mande o novo. E = %d mm" % st[2])
    else:
        print("HubGripper OK: E = %d mm | F = %s" % (st[2], CORES_GARRA[st[4]]))


def principal_partida():
    robo = RoboPartida()
    try:
        robo.inicializar()
        if USAR_GARRA:
            verificar_garra(robo)
        robo.executar()                       # rota do Ecoponto (main.py)
        robo.freiar()
        print("Rota do Ecoponto concluida (azul).")
        if not USAR_GARRA:
            for y in LIXEIRAS_SIMULADAS:
                PLATAFORMA_POR_COR[LIXEIRAS_SIMULADAS[y]] = y
        elif CONTAR_LIXEIRAS_NA_ROTA:
            contar_lixeiras(robo)
        if FAZER_COLETA:
            robo.hub.light.on(Color.WHITE)
            coletar(robo)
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


principal_partida()
