# calibrar_giro.py -- mede quanto o giroscopio (IMU) marca numa volta DE VERDADE.
# Roda no HubDrive (as rodas):
#   .\calibrar_giro.bat      (ou: pybricksdev run ble --name HubDrive calibrar_giro.py)
#
# 1. Coloque o robo PARADO em cima de uma LINHA PRETA reta e comprida (uma rua), com a
#    linha passando por baixo do meio do robo, entre os sensores A e B (como quando ele
#    anda na rua). Precisa ter branco dos dois lados da linha (uns 10 cm).
# 2. Aperte o botao da DIREITA. Ele gira devagar no lugar: 5 voltas para a direita e
#    5 para a esquerda. O sensor A passa pela linha preta 2 vezes por volta: contando as
#    passagens ele sabe quando deu exatamente 5 voltas, e compara com o giroscopio.
# 3. No fim imprime a linha para o config.py:  GIRO_GRAUS_POR_VOLTA = ...
# O botao do Bluetooth encerra.

from pybricks.hubs import PrimeHub
from pybricks.parameters import Button, Color
from pybricks.pupdevices import Motor, ColorSensor
from pybricks.tools import wait, StopWatch

from config import *

VOLTAS = 5
VEL_GIRO = 260                 # deg/s nas rodas (era 160)
MIN_GRAUS_ENTRE = 60           # duas passagens pela linha estao longe uma da outra

hub = PrimeHub(top_side=HUB_LADO_CIMA, front_side=HUB_LADO_FRENTE)
hub.system.set_stop_button(Button.BLUETOOTH)
sensor = ColorSensor(PORTA_SENSOR_ESQ)
esq = (Motor(PORTA_DIANT_ESQ, DIRECAO_DIANT_ESQ), Motor(PORTA_TRAS_ESQ, DIRECAO_TRAS_ESQ))
dir_ = (Motor(PORTA_DIANT_DIR, DIRECAO_DIANT_DIR), Motor(PORTA_TRAS_DIR, DIRECAO_TRAS_DIR))


def girar(vel):
    """vel > 0: gira para a direita."""
    for m in esq:
        m.run(-vel * SINAL_GIRO_DIREITA)
    for m in dir_:
        m.run(vel * SINAL_GIRO_DIREITA)


def parar():
    for m in esq + dir_:
        m.brake()


def heading():
    return SINAL_IMU_HORARIO * hub.imu.heading()


def esperar_botao():
    while not hub.buttons.pressed():
        wait(20)
    while hub.buttons.pressed():
        wait(20)


def medir(sentido, claro):
    """Gira VOLTAS voltas para um lado. Devolve quantos graus a IMU marcou entre a 1a
    passagem pela linha e a passagem que fecha VOLTAS voltas (a 2*VOLTAS+1-esima)."""
    limiar = claro * 0.55
    marcas = []
    escuro = 0
    ultimo = None
    cron = StopWatch()
    girar(VEL_GIRO * sentido)
    claros = 0
    while claros < 10:                           # comeca contando so DEPOIS de sair da linha
        claros = claros + 1 if sensor.hsv().v >= limiar else 0
        wait(5)
    while len(marcas) < 2 * VOLTAS + 1:
        if cron.time() > 90000:
            parar()
            print("!! demorou demais: a linha preta esta embaixo do robo?")
            return None
        v = sensor.hsv().v
        escuro = escuro + 1 if v < limiar else 0
        if escuro == 2:                          # entrou na linha
            h = heading()
            if ultimo is None or abs(h - ultimo) >= MIN_GRAUS_ENTRE:
                marcas.append(h)
                ultimo = h
                hub.speaker.beep(900, 30)
        wait(5)
    parar()
    wait(400)
    return abs(marcas[-1] - marcas[0])


hub.light.on(Color.BLUE)
print("CALIBRACAO DO GIROSCOPIO")
print("  robo PARADO em cima de uma linha preta reta (entre o A e o B), branco dos lados")
print("  aperte o botao da DIREITA para comecar")
while not (hub.imu.ready() and hub.imu.stationary()):
    wait(50)
esperar_botao()
hub.light.on(Color.YELLOW)
wait(500)
claro = sensor.hsv().v
print("  brilho do branco embaixo do A: %d" % claro)
if claro < 30:
    print("!! o A nao esta no branco: coloque a linha ENTRE o A e o B e rode de novo")
else:
    hub.imu.reset_heading(0)
    resultados = []
    for sentido, nome in ((1, "direita"), (-1, "esquerda")):
        print("  girando %d voltas para a %s..." % (VOLTAS, nome))
        g = medir(sentido, claro)
        if g is not None:
            por_volta = g / VOLTAS
            resultados.append(por_volta)
            print("  %s: a IMU marcou %.1f graus em %d voltas = %.2f por volta" % (nome, g, VOLTAS, por_volta))
    if resultados:
        media = sum(resultados) / len(resultados)
        hub.light.on(Color.GREEN)
        print("")
        print("===== COLE NO config.py =====")
        print("GIRO_GRAUS_POR_VOLTA = %.2f" % media)
        print("(erro do giroscopio: %+.2f%% -> %+.1f graus a cada 90 graus girados)" % (
            (media / 360 - 1) * 100, (media / 360 - 1) * 90))
        # volta para o rumo em que foi colocado, usando o valor medido: se terminar
        # alinhado com a linha como estava, a calibracao esta certa
        print("")
        print("  voltando para a posicao do comeco (com a correcao)...")
        alvo = round(heading() / media) * media  # volta inteira mais perto = rumo do comeco
        cron = StopWatch()
        while cron.time() < 15000:
            erro = alvo - heading()
            if abs(erro) <= 0.4:
                break
            v = max(70, min(VEL_GIRO, abs(erro) * 8))
            girar(v if erro > 0 else -v)
            wait(10)
        parar()
        print("  pronto: ele deve estar virado IGUAL a como voce colocou (confira com a linha)")
hub.speaker.beep(600, 300)
