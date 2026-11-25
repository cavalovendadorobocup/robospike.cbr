"""Testa so a garra e o elevador, um movimento por vez. Sensores nao sao usados.

Observe cada passo e confira com o que aparece no console.
CENTER interrompe a qualquer momento.
"""

from pybricks.tools import wait

from garra import Garra

g = Garra()

g.zerar()
print("1) Deveria estar: garra FECHADA, elevador EMBAIXO. Angulos:", g.angulos())
wait(2000)

g.abrir()
print("2) Deveria estar: garra ABERTA. Angulos:", g.angulos())
wait(2000)

g.subir()
print("3) Deveria estar: elevador EM CIMA. Angulos:", g.angulos())
wait(2000)

g.descer()
print("4) Deveria estar: elevador EMBAIXO. Angulos:", g.angulos())
wait(2000)

print("5) Coloque um objeto na garra; fecha em 3 s.")
wait(3000)
g.fechar()
wait(2000)

g.abrir()
print("FIM do teste.")
