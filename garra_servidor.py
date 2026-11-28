# garra_servidor.py -- PROGRAMA DO HUB DA GARRA (HubGripper). E este que se roda:
#
#     pybricksdev run ble --name "HubGripper" garra_servidor.py
#
# Usa: garra.py e sensores.py (do amigo) e garra_cores.py (calibracao das cores).
# Recebe comandos do HubDrive por Bluetooth e responde com o estado:
#   HubDrive  -> canal 1: (seq, comando)
#   HubGripper-> canal 2: (seq_atendida, estado, distancia_E, cor_confirmada, cor_F, cor_A)
# Tela: "G" = rodando. Luz: verde = pronta, amarela = executando, vermelha = falhou.

from pybricks.hubs import PrimeHub
from pybricks.parameters import Color, Port, Stop
from pybricks.pupdevices import ColorSensor
from pybricks.tools import wait, StopWatch

from garra import Garra, SENTIDO_SUBIR, VEL_ELEVADOR, SENTIDO_FECHAR, VEL_GARRA
from garra import ABERTURA_GRAUS, FORCA_ZERAR
from sensores import SensoresGarra
from garra_cores import CORES, cor_frente, cor_lado, PB_POR_REFLEXAO, REFL_BRANCO_MIN, AMB_PRETO_MAX, REFL_PRETO_MIN, REFL_PRETO_MAX
from garra_cores import PB_POR_REFLEXAO_F, REFL_BRANCO_MIN_F, REFL_PRETO_MIN_F, AMB_PRETO_MAX_F, E_PERTO_MM
CANAL_COMANDO = 41             # (iguais ao config.py do HubDrive)
CANAL_STATUS = 42
ASSINATURA_RADIO = 73            # pequena: a mensagem de radio tem tamanho maximo

# Comandos (os numeros sao os mesmos do garra_link.py, no HubDrive)
LER_COR = 2        # confirma a cor do cubo na frente (sensor A)
ERGUER = 7         # sobe a garra (vazia) acima dos cubos, para girar/andar de lado
PREPARAR = 8       # desce e abre a garra, pronta para pegar
SOLTAR_ALTO = 9    # solta o cubo EM CIMA da lixeira (nao desce)
PEGAR_DIRETO = 10  # o A ja confirmou o cubo: fecha e sobe (alto, para passar por cima de outro)
EMPILHAR = 11      # com 1 cubo, em cima de outro: desce ate encostar, solta em cima,
                   # abre o maximo, desce ate o chao, pega os 2 (pelo de baixo) e sobe
SOLTAR_PILHA = 12  # solta a pilha (2 cubos da mesma cor) em cima da lixeira
SEPARAR = 13       # solta a pilha na lixeira do cubo de baixo e pega de volta o de cima
SOLTAR_POUCO = 14  # ja tem cubo na lixeira: abre SO o minimo para o cubo cair e sobe (NAO abre toda)
ABRIR = 15         # abre a garra toda (depois do SOLTAR_POUCO, com o robo ja longe dos cubos)
ABRIR_POUCO_GRAUS = 100        # ~2 cm de abertura (a garra abre ~9 cm em 420 graus)

PRONTO, OCUPADO, FEITO, FALHOU = 0, 1, 2, 3

# Alturas do elevador, em cm acima de onde ele pega um cubo no chao (0).
# O elevador sobe ~7 cm em ~1460 graus (medida do garra.py); o maximo seguro e ~6,7 cm.
GRAUS_POR_CM = 1460 / 7
ALTURA_ERGUIDA_CM = 5.5        # solta 1 cubo na lixeira daqui (depois sobe de novo)
ALTURA_LEVAR_CM = 6.5          # garra andando (vazia ou com cubo): passa por cima dos cubos com folga
ALTURA_CUBO_CM = 5.0           # aresta do cubo (so ate medir: o EMPILHAR mede de verdade)
ALTURA_MIN_ENCOSTAR_CM = 4.0   # desceu ate aqui sem encostar: nao tem cubo embaixo
ALTURA_LEVAR_PILHA_CM = 6.7    # pilha: o mais alto que o elevador vai
FORCA_ENCOSTAR = 30            # % de forca descendo o cubo ate encostar no de baixo
ESPERA_SOLTAR_MS = 400         # depois de abrir, espera o cubo assentar
MARGEM_COM_CUBO_GRAUS = 20     # com cubo a garra para pelo menos isso antes de onde fecha vazia


def graus(cm):
    return int(cm * GRAUS_POR_CM)


ALTURA_ERGUIDA_GRAUS = graus(ALTURA_ERGUIDA_CM)
altura_cubo = [graus(ALTURA_CUBO_CM)]          # medida no EMPILHAR (graus do elevador)
LEITURAS_COR = 7               # leituras para a cor (vale a maioria)
V_TEM_ALGO = 3                 # sem cor mas com V a partir disso: tem coisa na frente
TIMEOUT_MOTOR_MS = 6000        # elevador/garra que nao chega no alvo: segura onde esta
MOSTRAR_SENSORES_MS = 500

try:
    from pybricks.messaging import BLERadio
    hub = PrimeHub()
    radio = BLERadio(broadcast_channel=CANAL_STATUS, observe_channels=[CANAL_COMANDO])
except ImportError:
    hub = PrimeHub(broadcast_channel=CANAL_STATUS, observe_channels=[CANAL_COMANDO])
    radio = hub.ble
garra = Garra()
sensores = SensoresGarra()
try:
    sensor_a = ColorSensor(Port.A)
    sensor_a.lights.on(70)
except OSError:
    sensor_a = None
    print("!! sem sensor de cor na porta A: a cor da frente vem do F")

seq_atendida = 0
estado = PRONTO
cor = 0
ultimo = [2000, "NADA", None, "NADA", None]   # E, F, hsv F, A, hsv A (para mostrar)


relogio = StopWatch()
f_pb = ["NADA", -1000]                          # ultimo preto/branco/vazio do F pela reflexao e quando
F_PB_A_CADA_MS = 150                            # mede de novo no maximo a cada isso (o radio nao atrasa)


def pb_f():
    """F: PRETO / BRANCO / NADA pela REFLEXAO e pela LUZ AMBIENTE (leituras rapidas: o F le
    andando). Branco reflete muito; o preto tapa a luz da sala (ambiente baixo)."""
    s = sensores.cor
    s.reflection()                              # troca o modo: a 1a leitura vem velha
    wait(15)
    r = s.reflection()
    s.ambient()
    wait(15)
    a = s.ambient()
    s.hsv(surface=True)                         # volta para as cores
    wait(15)
    if r >= REFL_BRANCO_MIN_F:
        return "BRANCO"
    if (REFL_PRETO_MIN_F <= 0 or r >= REFL_PRETO_MIN_F) and a <= AMB_PRETO_MAX_F:
        return "PRETO"
    return "NADA"


def ler_lado(dist=2000):
    """Cor do F. As CORES pelo HSV; o PRETO e o BRANCO (29/11, pedido) pela reflexao: so com
    alguma coisa do lado (o E perto) e pouca cor no HSV. Sem nada do lado = NADA."""
    hsv = sensores.cor.hsv(surface=True)
    cor = cor_lado(hsv, dist)
    if PB_POR_REFLEXAO_F and cor in ("NADA", "PRETO", "BRANCO"):
        if dist > E_PERTO_MM or hsv.s > 60:
            cor = "NADA"                        # longe, ou borda de uma lixeira/cubo de cor
        else:
            if relogio.time() - f_pb[1] >= F_PB_A_CADA_MS:
                f_pb[0] = pb_f()
                f_pb[1] = relogio.time()
            cor = f_pb[0]
            if cor == "BRANCO" and hsv.s > 25:  # o branco nao tem cor: borda de cor clara nao vale
                cor = "NADA"
    return cor, hsv


def ler_frente():
    if sensor_a is None:
        return ler_lado()
    hsv = sensor_a.hsv(surface=True)
    return cor_frente(hsv), hsv


def publicar():
    dist = min(sensores.distancia_mm(), 2000)
    ultimo[1], ultimo[2] = ler_lado(dist)
    ultimo[3], ultimo[4] = ler_frente()
    ultimo[0] = dist
    hf = ultimo[2]                              # HSV do F (para medir as lixeiras)
    cor_a = ultimo[3]
    if cor_a == "NADA" and ultimo[4].v >= V_TEM_ALGO:
        cor_a = "INCERTA"                       # tem coisa na frente do A (cor nao bateu)
    radio.broadcast((seq_atendida, estado, dist, cor,
                     CORES.index(ultimo[1]), CORES.index(cor_a),
                     hf.h * 128 + min(hf.s, 127), hf.v, ASSINATURA_RADIO))


def mediana_luz(ler):
    ler()                                       # troca o modo do sensor: a 1a leitura vem velha
    wait(60)
    lidas = []
    for _ in range(3):
        lidas.append(ler())
        wait(30)
    lidas.sort()
    return lidas[1]


def preto_branco_vazio():
    """Usa reflexao + luz ambiente APENAS para confirmar o cubo PRETO."""
    r = mediana_luz(sensor_a.reflection)
    a = mediana_luz(sensor_a.ambient)
    sensor_a.hsv(surface=True)                  # volta para o modo das cores
    wait(60)
    sensor_a.hsv(surface=True)                  # descarta a 1a leitura da troca de modo
    if r >= REFL_BRANCO_MIN:                    # reflete muito: BRANCO (o HSV as vezes nao ve)
        cor = "BRANCO"
    elif REFL_PRETO_MIN <= r <= REFL_PRETO_MAX and a <= AMB_PRETO_MAX:
        cor = "PRETO"
    else:
        cor = "NADA"
    print("  A teste preto: reflexao %d, ambiente %d -> %s" % (r, a, cor))
    return cor


def confirmar_cor():
    if LEITURAS_COR <= 0:
        return CORES.index("INCERTA")
    votos = {}
    brilho = 0
    tem_cor_quente = False
    for i in range(LEITURAS_COR):
        if i:
            wait(30)
        nome, hsv = ler_frente()
        votos[nome] = votos.get(nome, 0) + 1
        if hsv.v > brilho:
            brilho = hsv.v
        # Se viu qualquer indicio de vermelho/laranja/amarelo (mesmo escuro), nao e preto!
        if hsv.v >= 1 and hsv.s >= 35 and (hsv.h <= 55 or hsv.h >= 320):
            tem_cor_quente = True

    melhor = max(votos, key=lambda c: votos[c])
    sem_maioria = votos[melhor] * 2 <= LEITURAS_COR
    # sem cor clara (sem maioria, NADA ou PRETO): a reflexao decide BRANCO / PRETO
    # 29/11 (pedido): PRETO e BRANCO so pela reflexao (o HSV so diz as cores): o BRANCO do HSV
    # tambem vai para a reflexao, que decide
    if PB_POR_REFLEXAO and sensor_a is not None and not tem_cor_quente and \
            (sem_maioria or melhor in ("NADA", "PRETO", "BRANCO")):
        pb = preto_branco_vazio()
        if pb != "NADA":
            return CORES.index(pb)
        if not sem_maioria:
            melhor = pb                          # NADA: nem preto nem branco pela reflexao
    if sem_maioria:
        return CORES.index("INCERTA")
    if melhor == "NADA" and brilho >= V_TEM_ALGO:
        return CORES.index("INCERTA")
    return CORES.index(melhor)

def mover_motor(motor, vel, alvo, nome):
    """Leva o motor ate o alvo sem travar o programa (publica enquanto isso)."""
    motor.run_target(vel, alvo, wait=False)
    cron = StopWatch()
    while not motor.done():
        if cron.time() > TIMEOUT_MOTOR_MS:
            print("  !! %s nao chegou em %d (esta em %d): segura onde esta" % (
                nome, alvo, motor.angle()))
            break
        publicar()
        wait(20)
    motor.hold()


def elevador(graus):
    mover_motor(garra.elevador, VEL_ELEVADOR, SENTIDO_SUBIR * graus, "elevador")


def altura_agora():
    return SENTIDO_SUBIR * garra.elevador.angle()


def descer_ate_encostar(min_graus):
    """Desce devagar e com pouca forca ate o cubo da garra encostar no de baixo
    (o elevador para). Devolve True se encostou; False se chegou em min_graus
    sem encostar (nao tem cubo embaixo)."""
    m = garra.elevador
    m.dc(-SENTIDO_SUBIR * FORCA_ENCOSTAR)
    cron = StopWatch()
    parado = 0
    encostou = False
    while cron.time() < TIMEOUT_MOTOR_MS:
        if altura_agora() <= min_graus:
            break
        if cron.time() > 250 and abs(m.speed()) < 40:
            parado += 1
            if parado >= 3:
                encostou = True
                break
        else:
            parado = 0
        publicar()
        wait(20)
    m.hold()
    print("  elevador %s a %.1f cm" % ("ENCOSTOU" if encostou else "NAO encostou, parou",
                                       altura_agora() / GRAUS_POR_CM))
    return encostou


def abrir():
    mover_motor(garra.garra, VEL_GARRA, -SENTIDO_FECHAR * ABERTURA_GRAUS, "garra")


def abrir_tudo():
    """Abre ate o batente (o maximo que a garra abre), com pouca forca."""
    garra.garra.run_until_stalled(-SENTIDO_FECHAR * VEL_GARRA, then=Stop.HOLD,
                                  duty_limit=FORCA_ZERAR)


def zerar():
    """Abre a garra ate o batente (zero = aberta) e desce o elevador ate embaixo."""
    print("ZERANDO (garra abrindo ate o batente, elevador embaixo)...")
    garra.garra.run_until_stalled(-SENTIDO_FECHAR * VEL_GARRA, duty_limit=FORCA_ZERAR)
    garra.garra.reset_angle(-SENTIDO_FECHAR * ABERTURA_GRAUS)
    garra.garra.hold()
    garra.elevador.run_until_stalled(-SENTIDO_SUBIR * VEL_ELEVADOR, duty_limit=FORCA_ZERAR)
    garra.elevador.reset_angle(0)
    medir_garra_vazia()
    print("ZERADO: garra aberta.")


angulo_vazia = [None]          # onde a garra para fechando vazia (medido ao ligar)


def medir_garra_vazia():
    """Fecha uma vez vazia (ao ligar) e guarda onde ela para: e a referencia para
    saber depois se pegou o cubo. Depois abre de novo."""
    garra.fechar()
    angulo_vazia[0] = garra.garra.angle()
    print("  garra VAZIA fecha em %d graus" % angulo_vazia[0])
    abrir()


def fechar_no_cubo():
    """Fecha e confere: com cubo a garra para mais aberta do que quando fecha vazia."""
    garra.fechar()
    a = garra.garra.angle()
    folga = -SENTIDO_FECHAR * (a - angulo_vazia[0])   # quanto ficou mais aberta que vazia
    pegou = folga >= MARGEM_COM_CUBO_GRAUS
    print("  garra fechou em %d graus (vazia fecha em %d, folga %d): %s" % (
        a, angulo_vazia[0], folga, "PEGOU" if pegou else "VAZIA"))
    return pegou


def executar(comando):
    """Executa um comando. Devolve True (FEITO) ou False (FALHOU)."""
    global cor
    if comando == LER_COR:
        cor = confirmar_cor()
    elif comando == ERGUER:
        elevador(graus(ALTURA_LEVAR_CM))        # vazia tambem anda alta: nao raspa nos cubos
    elif comando == PREPARAR:
        abrir()                                 # abre ANTES: nunca desce segurando cubo
        elevador(0)
    elif comando == PEGAR_DIRETO:
        if not fechar_no_cubo():
            abrir()                             # fechou no vazio: abre e fica embaixo
            return False
        elevador(graus(ALTURA_LEVAR_CM))
    elif comando == SOLTAR_ALTO:
        elevador(ALTURA_ERGUIDA_GRAUS)
        abrir()
        wait(ESPERA_SOLTAR_MS)
        elevador(graus(ALTURA_LEVAR_CM))        # sobe de novo para andar
    elif comando == SOLTAR_POUCO:
        elevador(ALTURA_ERGUIDA_GRAUS)
        a = garra.garra.angle()                 # abre so um pouco: nao esbarra no cubo do lado
        mover_motor(garra.garra, VEL_GARRA, a - SENTIDO_FECHAR * ABRIR_POUCO_GRAUS, "garra")
        wait(ESPERA_SOLTAR_MS)
        elevador(graus(ALTURA_LEVAR_CM))        # sobe; so abre toda depois da re (ABRIR)
    elif comando == ABRIR:
        abrir()
    elif comando == EMPILHAR:
        if not descer_ate_encostar(graus(ALTURA_MIN_ENCOSTAR_CM)):
            elevador(graus(ALTURA_LEVAR_CM))    # nao tinha cubo embaixo: continua com o cubo
            return False
        altura_cubo[0] = altura_agora()         # encostou: essa e a altura de um cubo
        abrir_tudo()                            # solta em cima e abre o maximo
        wait(ESPERA_SOLTAR_MS)
        elevador(0)                             # desce bem aberta ate o chao, em volta da pilha
        garra.fechar()                          # pega os 2 pelo cubo de baixo
        elevador(graus(ALTURA_LEVAR_PILHA_CM))
    elif comando == SOLTAR_PILHA:
        abrir()                                 # solta os 2 daqui de cima
        wait(ESPERA_SOLTAR_MS)
        elevador(graus(ALTURA_LEVAR_CM))
    elif comando == SEPARAR:
        abrir()                                 # a pilha cai na lixeira do cubo de baixo
        wait(ESPERA_SOLTAR_MS)
        elevador(altura_cubo[0])                # o de cima fica a 1 cubo do fundo
        garra.fechar()                          # pega so o de cima
        elevador(graus(ALTURA_LEVAR_CM))
    else:
        return False
    return True


hub.display.char("G")
hub.light.on(Color.YELLOW)
zerar()
hub.light.on(Color.GREEN)
print("GARRA PRONTA: esperando comandos no canal", CANAL_COMANDO)

cron_mostrar = StopWatch()
while True:
    try:
        msg = radio.observe(CANAL_COMANDO)
    except (RuntimeError, ValueError):
        # Ignora pacote de comando danificado e continua aguardando o proximo.
        msg = None
    if isinstance(msg, tuple) and len(msg) == 3 and msg[2] == ASSINATURA_RADIO \
            and msg[0] != seq_atendida and msg[0] > 0:      # so do NOSSO HubDrive
        seq_atendida, comando = msg[0], msg[1]
        estado = OCUPADO
        hub.light.on(Color.YELLOW)
        publicar()
        print("comando", comando, "seq", seq_atendida)
        estado = FEITO if executar(comando) else FALHOU
        hub.light.on(Color.GREEN if estado == FEITO else Color.RED)
        print("  ->", "FEITO" if estado == FEITO else "FALHOU", "| cor:", CORES[cor])
    publicar()
    if cron_mostrar.time() >= MOSTRAR_SENSORES_MS:
        cron_mostrar.reset()
        h, ha = ultimo[2], ultimo[4]
        print("E = %4d mm | F = %-8s hsv %s | A (frente) = %-8s hsv %s" % (
            ultimo[0], ultimo[1], (h.h, h.s, h.v) if h is not None else "-",
            ultimo[3], (ha.h, ha.s, ha.v) if ha is not None else "-"))
    wait(50)
