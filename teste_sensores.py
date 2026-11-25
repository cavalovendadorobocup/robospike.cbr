"""Imprime distancia (E) e cor (F) do hub da garra. So para teste; CENTER para."""

from pybricks.hubs import PrimeHub
from pybricks.pupdevices import ColorSensor, UltrasonicSensor
from pybricks.parameters import Port
from pybricks.tools import wait

hub = PrimeHub()
ultra = UltrasonicSensor(Port.E)
cor = ColorSensor(Port.F)

while True:
    print("Distancia:", ultra.distance(), "mm",
          "| HSV:", cor.hsv(),
          "| cor:", cor.color(),
          "| reflexo:", cor.reflection())
    wait(200)
