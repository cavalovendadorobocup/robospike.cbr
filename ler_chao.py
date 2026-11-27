# ler_chao.py -- mostra o que os sensores de baixo A (esquerda) e B (direita) do HubDrive
# estao lendo: HSV e a cor que o robo entende. Roda no HubDrive:
#   .\ler_chao.bat     (ou: pybricksdev run ble --name HubDrive ler_chao.py)
#
# Coloque o robo PARADO com os dois sensores em cima de cada cor, um de cada vez:
#   BRANCO, PRETO (linha), VERDE, AZUL, VERMELHO, AMARELO.
# Em cada cor aperte o botao da DIREITA: ele mede 2 s e imprime a media de cada sensor.
# Botao da ESQUERDA = terminar. O botao do Bluetooth encerra.

from pybricks.hubs import PrimeHub
from pybricks.parameters import Button
from pybricks.pupdevices import ColorSensor
from pybricks.tools import wait, StopWatch

from config import PORTA_SENSOR_ESQ, PORTA_SENSOR_DIR, HUB_LADO_CIMA, HUB_LADO_FRENTE, LUZ_SENSOR_A_CHAO, LUZ_SENSOR_B_CHAO
from cores import classificar_hsv

hub = PrimeHub(top_side=HUB_LADO_CIMA, front_side=HUB_LADO_FRENTE)
hub.system.set_stop_button(Button.BLUETOOTH)
sa = ColorSensor(PORTA_SENSOR_ESQ)
sb = ColorSensor(PORTA_SENSOR_DIR)
sa.lights.on(LUZ_SENSOR_A_CHAO)          # a mesma luz que o robo usa na partida
sb.lights.on(LUZ_SENSOR_B_CHAO)


def medir(sensor):
    hs, ss, vs, nomes = [], [], [], {}
    cron = StopWatch()
    while cron.time() < 2000:
        c = sensor.hsv()
        hs.append(c.h); ss.append(c.s); vs.append(c.v)
        n = classificar_hsv(c.h, c.s, c.v)
        nomes[n] = nomes.get(n, 0) + 1
        wait(20)
    hs.sort(); ss.sort(); vs.sort()
    m = len(hs) // 2
    return (hs[m], ss[m], vs[m]), (vs[0], vs[-1]), nomes


print("LEITURA DOS SENSORES DE BAIXO (A esquerda, B direita)")
print("  robo parado com os dois sensores numa cor + DIREITA (ESQUERDA = terminar)")
while True:
    print("")
    print(">> sensores numa cor e aperte DIREITA")
    while True:
        b = hub.buttons.pressed()
        if b:
            break
        wait(20)
    while hub.buttons.pressed():
        wait(10)
    if Button.LEFT in b:
        break
    hub.speaker.beep(800, 80)
    for nome, s in (("A", sa), ("B", sb)):
        hsv, (vmin, vmax), nomes = medir(s)
        print("   %s: hsv mediana %s (V de %d a %d) -> robo entende: %s" % (nome, hsv, vmin, vmax, nomes))
    hub.speaker.beep(1000, 80)
print("fim")
