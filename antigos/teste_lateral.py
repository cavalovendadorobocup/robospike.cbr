# teste_lateral.py -- HUB DAS RODAS. Andar de lado COM correcao de rumo pela IMU.
#
# Aperte BLUETOOTH. O robo anda de lado ~1,5 s para a direita e ~1,5 s para a
# esquerda, corrigindo o giro pela IMU, e imprime quanto girou e quanto precisou
# corrigir. Deixe uns 40 cm livres dos dois lados. CENTER + BLUETOOTH para.
#
# Ajuste (copie os valores bons para coleta_parte.py):
#   FATOR_TRASEIRA_LATERAL: rodas de tras giram este tanto x as da frente.
#     Se a "correcao media" der sempre do mesmo lado e grande, aumente (1.2, 1.4...).
#   SEM_CORRECAO = True repete o teste antigo (sem IMU), para comparar.

from pybricks.hubs import PrimeHub
from pybricks.pupdevices import Motor
from pybricks.parameters import Port, Direction, Button, Color, Axis
from pybricks.tools import wait, StopWatch

VEL = 200
TEMPO_MS = 1500
FATOR_TRASEIRA_LATERAL = 1.0
KP_LATERAL = 15
# compensacao fixa do giro: correcao = FF_GIRO_LATERAL * velocidade (medido: -47 a 200 -> -0.235)
FF_GIRO_LATERAL = -0.235
CORRECAO_MAX_LATERAL = 250
SEM_CORRECAO = False

DIRECAO_TRAS_DIR = Direction.COUNTERCLOCKWISE    # C
DIRECAO_DIANT_ESQ = Direction.CLOCKWISE          # D
DIRECAO_DIANT_DIR = Direction.COUNTERCLOCKWISE   # E
DIRECAO_TRAS_ESQ = Direction.CLOCKWISE           # F
SINAL_GIRO_DIREITA = 1
SINAL_IMU_HORARIO = 1

hub = PrimeHub(top_side=Axis.Z, front_side=Axis.X)
hub.system.set_stop_button((Button.CENTER, Button.BLUETOOTH))
td = Motor(Port.C, DIRECAO_TRAS_DIR)
de = Motor(Port.D, DIRECAO_DIANT_ESQ)
dd = Motor(Port.E, DIRECAO_DIANT_DIR)
te = Motor(Port.F, DIRECAO_TRAS_ESQ)
todos = (de, te, dd, td)


def rumo():
    return SINAL_IMU_HORARIO * hub.imu.heading()


def freiar():
    for m in todos:
        m.brake()


def lado(v, alvo):
    erro = ((alvo - rumo() + 180) % 360) - 180      # >0: precisa girar a direita
    c = 0 if SEM_CORRECAO else KP_LATERAL * erro + FF_GIRO_LATERAL * v
    c = max(-CORRECAO_MAX_LATERAL, min(CORRECAO_MAX_LATERAL, c)) * SINAL_GIRO_DIREITA
    f = FATOR_TRASEIRA_LATERAL
    # direita: dianteira esq e traseira dir para frente (negativo); + giro (esq -c, dir +c)
    de.run(-v - c)
    te.run(v * f - c)
    dd.run(v + c)
    td.run(-v * f + c)
    return erro, c


while not hub.imu.ready():
    wait(100)
print("Aperte BLUETOOTH (40 cm livres dos dois lados). Correcao:",
      "DESLIGADA" if SEM_CORRECAO else "LIGADA", "| fator traseira:", FATOR_TRASEIRA_LATERAL)
hub.light.on(Color.ORANGE)
while Button.BLUETOOTH not in hub.buttons.pressed():
    wait(20)
while Button.BLUETOOTH in hub.buttons.pressed():
    wait(20)
hub.light.on(Color.WHITE)

for nome, v in (("comando DIREITA", VEL), ("comando ESQUERDA", -VEL)):
    alvo = rumo()
    cron = StopWatch()
    pior = 0
    soma_c = 0
    n = 0
    while cron.time() < TEMPO_MS:
        erro, c = lado(v, alvo)
        pior = max(pior, abs(erro))
        soma_c += c
        n += 1
        wait(10)
    freiar()
    wait(300)
    final = ((rumo() - alvo + 180) % 360) - 180
    print("%s: giro final %.1f | pior desvio %.1f | correcao media %.0f" % (
        nome, final, pior, soma_c / max(n, 1)))
    wait(800)

print("\nSe o pior desvio ficou abaixo de ~5 graus e ele andou de lado: OK.")
print("Se a correcao media ficou perto de +-%d (no limite), aumente FATOR_TRASEIRA_LATERAL."
      % CORRECAO_MAX_LATERAL)
hub.light.on(Color.GREEN)
