"""Sensores da garra: cor na porta F e ultrassonico na porta E."""

from pybricks.pupdevices import ColorSensor, UltrasonicSensor
from pybricks.parameters import Port

# (H minimo, H maximo, S minimo), calibrado em 17/11 no sensor F.
HSV_GARRA = {
    "VERMELHO": (330, 5, 40),   # matiz passa pelo 0
    "AMARELO": (27, 50, 41),
    "VERDE": (170, 187, 46),
    "AZUL": (188, 210, 56),
}
BRANCO_MAX_S = 15
BRANCO_MIN_V = 60


class SensoresGarra:
    def __init__(self):
        self.cor = ColorSensor(Port.F)
        self.ultra = UltrasonicSensor(Port.E)

    def distancia_mm(self):
        return self.ultra.distance()

    def ler_cor(self):
        """Devolve (nome_da_cor, hsv). Sem objeto conhecido -> "NADA"."""
        hsv = self.cor.hsv()
        if hsv.s <= BRANCO_MAX_S and hsv.v >= BRANCO_MIN_V:
            return "BRANCO", hsv
        for nome, (h_min, h_max, s_min) in HSV_GARRA.items():
            if h_min <= h_max:
                bate = h_min <= hsv.h <= h_max
            else:  # vermelho: passa pelo 0
                bate = hsv.h >= h_min or hsv.h <= h_max
            if bate and hsv.s >= s_min:
                return nome, hsv
        return "NADA", hsv
