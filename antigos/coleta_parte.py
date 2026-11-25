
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
