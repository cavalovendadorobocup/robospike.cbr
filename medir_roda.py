# medir_roda.py -- HUB DAS RODAS. Mede o diametro EFETIVO da roda (o que vale para
# a odometria, ja contando o escorregamento das rodas mecanum).
#
# Escolha o MODO e aperte BLUETOOTH para comecar. CENTER + BLUETOOTH para.
#
# MODO "linhas" (mais preciso, automatico):
#   Cole duas fitas pretas paralelas no chao branco, a DIST_LINHAS_MM uma da outra
#   (meça com trena, de borda da frente a borda da frente). Ponha o robo antes da
#   1a fita, reto, com os sensores A/B no branco. Ele anda devagar, marca o encoder
#   quando o sensor entra na 1a fita e quando entra na 2a, e calcula o diametro.
#   Pode usar duas ruas pretas da arena, se a distancia entre elas for medida.
#
# MODO "voltas" (com trena):
#   O robo anda exatamente VOLTAS voltas de roda. Marque o chao no inicio e no fim
#   (mesmo ponto do robo) e meça. Diametro = distancia / (pi * VOLTAS).
#
# MODO "lateral" (fator do andar de lado):
#   Anda de lado o equivalente a DIST_LATERAL_MM pelo diametro atual. Meça quanto
#   andou de verdade: FATOR_LATERAL = medido / DIST_LATERAL_MM.
#
# NADA aqui foi testado no robo.

from pybricks.hubs import PrimeHub
from pybricks.pupdevices import Motor, ColorSensor
from pybricks.parameters import Port, Direction, Button, Color, Axis
from pybricks.tools import wait, StopWatch

MODO = "lateralpybricksdev run ble --name "HubGripper" garra_servidor.py"            # "voltas" | "linhas" | "lateral"
DIST_LINHAS_MM = 300       # distancia medida entre as duas fitas (borda a borda)
VOLTAS = 5
DIAMETRO_ATUAL_MM = 64.3   # medido: 5 voltas = 1010 mm
DIST_LATERAL_MM = 300
SINAL_LATERAL = 1

VEL = 150                  # deg/s (devagar = mais preciso)
PRETO_V_MAX = 20
KP = 6

# iguais ao main.py
DIRECAO_TRAS_DIR = Direction.COUNTERCLOCKWISE    # C
DIRECAO_DIANT_ESQ = Direction.CLOCKWISE          # D
DIRECAO_DIANT_DIR = Direction.COUNTERCLOCKWISE   # E
DIRECAO_TRAS_ESQ = Direction.CLOCKWISE           # F
SINAL_GIRO_DIREITA = 1
SINAL_IMU_HORARIO = 1

PI = 3.14159265

hub = PrimeHub(top_side=Axis.Z, front_side=Axis.X)
hub.system.set_stop_button((Button.CENTER, Button.BLUETOOTH))
sa = ColorSensor(Port.A)
sb = ColorSensor(Port.B)
td = Motor(Port.C, DIRECAO_TRAS_DIR)
de = Motor(Port.D, DIRECAO_DIANT_ESQ)
dd = Motor(Port.E, DIRECAO_DIANT_DIR)
te = Motor(Port.F, DIRECAO_TRAS_ESQ)
todos = (de, te, dd, td)


def media_graus(inicio):
    return sum(abs(todos[i].angle() - inicio[i]) for i in range(4)) / 4


def freiar():
    for m in todos:
        m.brake()


def rumo():
    return SINAL_IMU_HORARIO * hub.imu.heading()


def correcao(alvo):
    erro = ((alvo - rumo() + 180) % 360) - 180
    c = KP * erro
    c = max(-40, min(40, c))
    return c * SINAL_GIRO_DIREITA


def frente(alvo):
    c = correcao(alvo)
    for m in (de, te):
        m.run(-VEL - c)
    for m in (dd, td):
        m.run(-VEL + c)


def preto():
    return sa.hsv().v <= PRETO_V_MAX or sb.hsv().v <= PRETO_V_MAX


while not hub.imu.ready():
    wait(100)
print("MODO:", MODO, "| aperte BLUETOOTH para comecar")
hub.light.on(Color.ORANGE)
while Button.BLUETOOTH not in hub.buttons.pressed():
    wait(20)
while Button.BLUETOOTH in hub.buttons.pressed():
    wait(20)
hub.light.on(Color.WHITE)
alvo = rumo()
inicio = [m.angle() for m in todos]

if MODO == "linhas":
    if preto():
        print("ERRO: comece com os sensores no BRANCO, antes da 1a fita.")
    else:
        marcas = []
        estava_preto = False
        cron = StopWatch()
        while len(marcas) < 2 and cron.time() < 20000:
            p = preto()
            if p and not estava_preto:
                marcas.append(media_graus(inicio))
                print("fita %d em %.1f graus" % (len(marcas), marcas[-1]))
            estava_preto = p
            frente(alvo)
            wait(5)
        freiar()
        if len(marcas) < 2:
            print("Nao achou as duas fitas em 20 s.")
        else:
            graus = marcas[1] - marcas[0]
            d = DIST_LINHAS_MM * 360 / (PI * graus)
            print("\nGraus entre as fitas: %.1f" % graus)
            print("DIAMETRO_RODA_MM = %.2f" % d)
            print("(repita 3 vezes e use a media)")

elif MODO == "voltas":
    while media_graus(inicio) < VOLTAS * 360:
        frente(alvo)
        wait(5)
    freiar()
    print("\nAndou %d voltas (%.0f graus)." % (VOLTAS, media_graus(inicio)))
    print("Meca a distancia D em mm. DIAMETRO_RODA_MM = D / %.4f" % (PI * VOLTAS))

elif MODO == "lateral":
    graus_alvo = DIST_LATERAL_MM * 360 / (PI * DIAMETRO_ATUAL_MM)
    v = VEL * SINAL_LATERAL
    while media_graus(inicio) < graus_alvo:
        c = correcao(alvo)
        de.run(-v - c)
        te.run(v - c)
        dd.run(v + c)
        td.run(-v + c)
        wait(5)
    freiar()
    print("\nDeveria ter andado %d mm de lado." % DIST_LATERAL_MM)
    print("Meca a distancia real M. FATOR_LATERAL = M / %d" % DIST_LATERAL_MM)
    print("(se foi para a ESQUERDA, use SINAL_LATERAL = -1)")

hub.light.on(Color.GREEN)
