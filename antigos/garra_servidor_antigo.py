# garra_servidor.py -- roda no HUB DA GARRA. Recebe comandos do hub das rodas
# por Bluetooth (broadcast/observe do Pybricks) e responde com o estado.
#
# Usa o codigo do amigo SEM alterar: garra.py (Garra) e sensores.py (SensoresGarra).
# Enviar junto ao hub: garra_servidor.py, garra.py, sensores.py.
#
# NADA aqui foi testado no robo. Itens [PENDENTE] precisam ser medidos.
#
# PROTOCOLO (so numeros inteiros, para caber no pacote Bluetooth):
#   hub das rodas  -> canal 1: (seq, comando)
#   hub da garra   -> canal 2: (seq_atendida, estado, distancia_mm, cor, cor_F, cor_A)
#   cor   = cor confirmada no ultimo LER_COR/PEGAR (sensor A da frente)
#   cor_F = cor lida agora pelo F (lateral esquerda); cor_A = lida agora pelo A (frente)
# Um comando novo e reconhecido porque o seq muda. O hub das rodas espera
# receber de volta o mesmo seq com estado FEITO ou FALHOU.

from pybricks.hubs import PrimeHub
from pybricks.parameters import Color, Port
from pybricks.pupdevices import ColorSensor
from pybricks.tools import wait, StopWatch

from garra import Garra, SENTIDO_SUBIR, VEL_ELEVADOR, SENTIDO_FECHAR, VEL_GARRA, ABERTURA_GRAUS
from garra import FORCA_ZERAR
from sensores import SensoresGarra, HSV_GARRA, BRANCO_MAX_S, BRANCO_MIN_V

# ---- Canais (o hub das rodas usa os mesmos numeros, invertidos) -------------
CANAL_COMANDO = 1
CANAL_STATUS = 2

# ---- Comandos ----------------------------------------------------------------
NADA = 0
ABRIR = 1          # abre a garra
LER_COR = 2        # so le a cor do que esta na frente
PEGAR = 3          # le a cor, fecha; se pegou, sobe ate ALTURA_EMPILHAR
EMPILHAR = 4       # solta o 1o cubo em cima do 2o, desce, fecha nos 2, sobe um pouco
SOLTAR = 5         # desce e abre (entrega)
ZERAR = 6          # refaz o zero da garra e do elevador
ERGUER = 7         # sobe a garra (vazia) acima dos cubos, para girar/andar de lado na cidade
PREPARAR = 8       # desce e abre a garra, pronta para pegar
SOLTAR_ALTO = 9    # solta o cubo EM CIMA da lixeira: nao desce ate o chao
PEGAR_DIRETO = 10  # o A ja confirmou a cor: fecha e sobe, sem checar o angulo

# ---- Estados -----------------------------------------------------------------
PRONTO = 0
OCUPADO = 1
FEITO = 2
FALHOU = 3

# ---- Cores (codigo = posicao na lista) ---------------------------------------
CORES = ("NADA", "BRANCO", "VERMELHO", "AMARELO", "VERDE", "AZUL", "INCERTA", "MARROM")

# ---- Alturas [PENDENTE: medir] -----------------------------------------------
# O elevador vai de ~0,5 cm (0 graus) a ~7,5 cm (1400 graus).
# Altura em cm acima da posicao mais baixa. Medida do garra.py: o elevador sobe
# ~7 cm (0,5 -> 7,5 cm) em ~1460 graus -> ~208,6 graus por cm.
GRAUS_POR_CM = 1460 / 7
ALTURA_ERGUIDA_CM = 5.5           # garra erguida (com cubo ou para andar/girar) - era ~5,3 cm
ALTURA_EMPILHAR_GRAUS = int(ALTURA_ERGUIDA_CM * GRAUS_POR_CM)   # ~1147 graus (era 1100)
ALTURA_CARREGAR_GRAUS = 150    # pilha de 2 levemente erguida para andar
LEITURAS_COR = 5               # leituras iguais para confirmar a cor
ALTURA_SOLTAR_GRAUS = ALTURA_EMPILHAR_GRAUS   # solta o cubo sobre a lixeira nessa mesma altura

try:
    from pybricks.messaging import BLERadio      # Pybricks novo
    hub = PrimeHub()
    radio = BLERadio(broadcast_channel=CANAL_STATUS, observe_channels=[CANAL_COMANDO])
except ImportError:                              # Pybricks antigo
    hub = PrimeHub(broadcast_channel=CANAL_STATUS, observe_channels=[CANAL_COMANDO])
    radio = hub.ble
garra = Garra()
sensores = SensoresGarra()

# Sensor de cor da FRENTE (porta A), olhando o cubo na frente da garra. Le a cor
# antes de pegar. Sem ele, LER_COR/PEGAR usam o F (lateral), como antes.
PORTA_COR_FRENTE = Port.A
try:
    cor_frente = ColorSensor(PORTA_COR_FRENTE)
except OSError:
    cor_frente = None
    print("!! sem sensor de cor na porta A do HubGripper: a cor do cubo vem do F (lateral)")


# ---- Calibracao das cores ----------------------------------------------------
# A (frente): medida em 22/11 com os 5 cubos na frente da garra. Leituras escuras:
#   nada     (10,0,0) (60,100,0) (180,100,0)          V = 0
#   branco   (10,0,10) (10,7,11) (300,7,11)           S <= 7, V 10..11
#   verde    (120,55,1) (150,75,1) (180,55,1)         V 1
#   azul     (218..225, 88..92, 4..5)
#   amarelo  (42..45, 75..79, 8..24)
#   vermelho (340..356 e 0..10, 55..94, 1..11)
# Refeita em 22/11 na posicao de pegar:
#   verde (150,75,1)  azul (220..223, 88..91, 4)  amarelo (43..46, 76..77, 22..24)
#   vermelho (348..354, 94..95, 10)  marrom (10, 75, 4)
# O marrom (H 10) caia no vermelho: agora vermelho e H >= 330 ou <= 5, marrom 6..20.
# (h_min, h_max, s_min); o vermelho passa pelo 0.
HSV_FRENTE = {
    "VERMELHO": (330, 5, 50),
    "MARROM": (6, 19, 50),
    "AMARELO": (20, 70, 60),
    "VERDE": (90, 189, 40),
    "AZUL": (190, 250, 60),
}
V_MIN_FRENTE = 1               # V abaixo disso = nada na frente
BRANCO_FRENTE_S_MAX = 20       # branco: pouca saturacao (medido S <= 7)...
BRANCO_FRENTE_V_MIN = 8        # ...e mais claro que o fundo (medido V 10..11)
# F (lateral): medida em 22/11 com objeto a 40 mm (E = 40):
#   amarelo (33..34, 66..67, 39)   verde (156, 76, 18)   vermelho (350, 71..72, 20)
#   azul (204, 71, 11)             sem nada: (168..180, 51..66, 7)
HSV_LADO = {
    "VERMELHO": (330, 15, 40),
    "AMARELO": (20, 60, 40),
    "VERDE": (130, 187, 46),
    "AZUL": (188, 250, 56),
}
V_MIN_LATERAL = 9              # sem nada o F le V = 7; o azul real da V = 11


def classificar(hsv, tabela=None, v_min=0, branco_s=BRANCO_MAX_S, branco_v=BRANCO_MIN_V):
    """Classifica um HSV. tabela: {nome: (h_min, h_max, s_min)}; padrao = sensores.py."""
    if tabela is None:
        tabela = HSV_GARRA
    if hsv.s <= branco_s and hsv.v >= branco_v:
        return "BRANCO"
    if hsv.v < v_min:
        return "NADA"
    for nome in tabela:
        h_min, h_max, s_min = tabela[nome]
        if h_min <= h_max:
            bate = h_min <= hsv.h <= h_max
        else:
            bate = hsv.h >= h_min or hsv.h <= h_max
        if bate and hsv.s >= s_min:
            return nome
    return "NADA"


def ler_cor_lado():
    """(nome, hsv) do F (lateral), ignorando o fundo escuro."""
    hsv = sensores.cor.hsv()
    return classificar(hsv, HSV_LADO, V_MIN_LATERAL), hsv


def ler_cor_frente():
    """(nome, hsv) do sensor A da frente; sem ele, do F."""
    if cor_frente is None:
        return ler_cor_lado()
    hsv = cor_frente.hsv()
    return classificar(hsv, HSV_FRENTE, V_MIN_FRENTE,
                       BRANCO_FRENTE_S_MAX, BRANCO_FRENTE_V_MIN), hsv

seq_atendida = 0
estado = PRONTO
cor = 0
ultimo = [2000, "NADA", None, "NADA", None]   # ultima leitura de E, F e A (para mostrar)
MOSTRAR_SENSORES_MS = 500        # imprime E e F a cada meio segundo


def publicar():
    dist = sensores.distancia_mm()
    if dist > 2000:
        dist = 2000
    viva, hsv = ler_cor_lado()                 # cor lida agora pelo F (lateral)
    frente, hsv_a = ler_cor_frente()           # cor lida agora pelo A (frente)
    ultimo[0] = dist
    ultimo[1] = viva
    ultimo[2] = hsv
    ultimo[3] = frente
    ultimo[4] = hsv_a
    radio.broadcast((seq_atendida, estado, dist, cor, CORES.index(viva), CORES.index(frente)))


def confirmar_cor():
    """Cor do cubo na FRENTE da garra (sensor A), confirmada em varias leituras."""
    primeira, _ = ler_cor_frente()
    for _ in range(LEITURAS_COR - 1):
        wait(30)
        nome, _ = ler_cor_frente()
        if nome != primeira:
            return CORES.index("INCERTA")
    return CORES.index(primeira)


TIMEOUT_ELEVADOR_MS = 4000      # se o elevador nao chegar em 4 s, segura onde esta


def mover_elevador(graus):
    """Leva o elevador ate 'graus' sem travar o programa: se nao chegar (bateu no
    fim, travou), segura onde esta e segue. Enquanto isso continua publicando."""
    m = garra.elevador
    m.run_target(VEL_ELEVADOR, SENTIDO_SUBIR * graus, wait=False)
    cron = StopWatch()
    while not m.done():
        if cron.time() > TIMEOUT_ELEVADOR_MS:
            print("  !! elevador nao chegou em %d graus (esta em %d): segura onde esta" % (
                graus, m.angle()))
            break
        publicar()
        wait(20)
    m.hold()


def subir_ate(graus):
    mover_elevador(graus)


TIMEOUT_GARRA_MS = 3000         # se a garra nao abrir toda em 3 s, para onde esta


ZERAR_ABERTA = True     # acha o zero ABRINDO ate o batente: a garra comeca e fica aberta


def zerar_aberta():
    """Abre a garra ate o batente e marca ali a abertura total (ABERTURA_GRAUS);
    desce o elevador ate embaixo (0). A garra nunca fecha ao ligar, entao nada
    preso nela desloca o zero."""
    print("ZERANDO (garra abrindo ate o batente, elevador embaixo)...")
    garra.garra.run_until_stalled(-SENTIDO_FECHAR * VEL_GARRA, duty_limit=FORCA_ZERAR)
    garra.garra.reset_angle(-SENTIDO_FECHAR * ABERTURA_GRAUS)
    garra.garra.hold()
    garra.elevador.run_until_stalled(-SENTIDO_SUBIR * VEL_ELEVADOR, duty_limit=FORCA_ZERAR)
    garra.elevador.reset_angle(0)
    print("ZERADO: garra aberta.")


def zerar():
    if ZERAR_ABERTA:
        zerar_aberta()
    else:
        garra.zerar()
        abrir_garra()


def abrir_garra():
    """Abre a garra sem travar o programa: se bater no batente antes do angulo de
    abertura (zero deslocado, algo preso), para onde esta e segue."""
    m = garra.garra
    m.run_target(VEL_GARRA, -SENTIDO_FECHAR * ABERTURA_GRAUS, wait=False)
    cron = StopWatch()
    while not m.done():
        if cron.time() > TIMEOUT_GARRA_MS:
            print("  !! garra nao abriu toda (esta em %d): para onde esta" % m.angle())
            break
        publicar()
        wait(20)
    m.hold()


def executar(comando):
    """Executa um comando. Devolve True (FEITO) ou False (FALHOU)."""
    global cor
    if comando == ABRIR:
        abrir_garra()
        return True
    if comando == LER_COR:
        cor = confirmar_cor()
        return True
    if comando == PEGAR:
        cor = confirmar_cor()
        if not garra.fechar():
            abrir_garra()
            return False
        subir_ate(ALTURA_EMPILHAR_GRAUS)
        return True
    if comando == EMPILHAR:
        abrir_garra()              # cubo 1 cai em cima do cubo 2
        wait(300)
        mover_elevador(0)          # garra aberta desce em volta da pilha
        if not garra.fechar():     # fecha nos dois cubos
            abrir_garra()
            return False
        subir_ate(ALTURA_CARREGAR_GRAUS)
        return True
    if comando == SOLTAR:
        mover_elevador(0)
        abrir_garra()
        return True
    if comando == ZERAR:
        zerar()
        return True
    if comando == ERGUER:
        subir_ate(ALTURA_EMPILHAR_GRAUS)
        return True
    if comando == PREPARAR:
        mover_elevador(0)
        abrir_garra()
        return True
    if comando == PEGAR_DIRETO:
        garra.fechar()                    # so para mostrar o angulo no terminal
        subir_ate(ALTURA_EMPILHAR_GRAUS)
        return True
    if comando == SOLTAR_ALTO:
        subir_ate(ALTURA_SOLTAR_GRAUS)    # fica acima da lixeira
        abrir_garra()                     # o cubo cai em cima dela
        return True
    return False


# Sinal no hub da garra: tela mostra "G" (programa rodando) e a luz o estado:
# VERDE = pronta/esperando, AMARELO = executando comando, VERMELHO = falhou.
hub.display.char("G")
hub.light.on(Color.YELLOW)
zerar()                      # comeca com a garra ABERTA
hub.light.on(Color.GREEN)
print("GARRA PRONTA: esperando comandos no canal", CANAL_COMANDO)

cron_mostrar = StopWatch()
while True:
    msg = radio.observe(CANAL_COMANDO)
    if msg is not None and len(msg) == 2:
        seq, comando = msg
        if seq != seq_atendida and seq > 0 and comando != NADA:
            estado = OCUPADO
            seq_atendida = seq
            hub.light.on(Color.YELLOW)
            publicar()
            print("comando", comando, "seq", seq)
            estado = FEITO if executar(comando) else FALHOU
            hub.light.on(Color.GREEN if estado == FEITO else Color.RED)
            print("  ->", "FEITO" if estado == FEITO else "FALHOU", "| cor:", CORES[cor])
    publicar()
    if cron_mostrar.time() >= MOSTRAR_SENSORES_MS:
        cron_mostrar.reset()
        h = ultimo[2]
        ha = ultimo[4]
        print("E = %4d mm | F = %-8s hsv %s | A (frente) = %-8s hsv %s" % (
            ultimo[0], ultimo[1], (h.h, h.s, h.v) if h is not None else "-",
            ultimo[3], (ha.h, ha.s, ha.v) if ha is not None else "-"))
    wait(50)
