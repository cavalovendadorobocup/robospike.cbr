"""Garra (motor C) e elevador (motor D) do hub da garra.

Ao ligar, zerar() leva a garra ate fechada e o elevador ate embaixo, com pouca
forca, e usa esses pontos como angulo 0. Assim nao dependemos de onde os motores
estavam quando o programa comecou.
"""

from pybricks.pupdevices import Motor
from pybricks.parameters import Port, Stop

# ---------------------------------------------------------------------------
# AJUSTAR depois do primeiro teste (teste_garra.py)
# ---------------------------------------------------------------------------
SENTIDO_FECHAR = -1     # calibracao antiga: fechar = angulo diminui (aberta 389, fechada -60)
SENTIDO_SUBIR = -1      # calibracao antiga: subir = angulo diminui (embaixo 197, em cima -1262)

VEL_GARRA = 200         # graus/s
VEL_ELEVADOR = 400      # graus/s (curso longo: ~1450 graus)
FORCA_ZERAR = 40        # % de forca ao procurar os batentes (zerar)
FORCA_APERTO = 75       # % de forca ao fechar num objeto (era 60; antes 40)

ABERTURA_GRAUS = 420    # curso total medido antes: ~450 graus (9 cm de abertura)
ALTURA_GRAUS = 1400     # curso total medido antes: ~1460 graus (0,5 cm -> 7,5 cm)
MIN_OBJETO_GRAUS = 40   # se fechar e parar antes disso do zero, tem objeto na garra


class Garra:
    def __init__(self):
        self.garra = Motor(Port.C)
        self.elevador = Motor(Port.D)

    def zerar(self):
        """Fecha a garra e desce o elevador ate os batentes; esses pontos viram 0."""
        print("ZERANDO garra e elevador...")
        self.garra.run_until_stalled(SENTIDO_FECHAR * VEL_GARRA, duty_limit=FORCA_ZERAR)
        self.garra.reset_angle(0)
        self.elevador.run_until_stalled(-SENTIDO_SUBIR * VEL_ELEVADOR, duty_limit=FORCA_ZERAR)
        self.elevador.reset_angle(0)
        print("ZERADO.")

    def abrir(self):
        self.garra.run_target(VEL_GARRA, -SENTIDO_FECHAR * ABERTURA_GRAUS)

    def fechar(self):
        """Fecha ate travar no objeto e segura. Devolve True se pegou algo."""
        self.garra.run_until_stalled(
            SENTIDO_FECHAR * VEL_GARRA, then=Stop.HOLD, duty_limit=FORCA_APERTO
        )
        # Fechou ate perto do zero = fechou no vazio.
        pegou = abs(self.garra.angle()) >= MIN_OBJETO_GRAUS
        print("GARRA FECHADA | angulo:", self.garra.angle(), "| pegou:", pegou)
        return pegou

    def subir(self):
        self.elevador.run_target(VEL_ELEVADOR, SENTIDO_SUBIR * ALTURA_GRAUS)

    def descer(self):
        self.elevador.run_target(VEL_ELEVADOR, 0)

    def angulos(self):
        return self.garra.angle(), self.elevador.angle()
