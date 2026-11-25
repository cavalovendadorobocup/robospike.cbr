# calibrar_hsv.py -- calibra o HSV das lixeiras NA MAO (roda no HubGripper).
#
# Como usar (a garra NAO precisa do HubDrive ligado):
#   pybricksdev run ble --name HubGripper calibrar_hsv.py     (ou: .\calibrar_hsv.bat)
#   QUALQUER ORDEM: encoste em uma lixeira, aperte DIREITA e ele reconhece a cor.
#   A PRETA nao precisa: o sensor F le "nada" nela (a partida trata isso sozinha).
#   1. encoste o robo do lado de uma lixeira, na distancia da passagem (~1,5 cm),
#      com o sensor F virado para ela;
#   2. aperte o botao da DIREITA (ou do CENTRO) do hub: ele bipa e mede por 3 s. Durante esses 3 s,
#      deslize o robo devagar para frente e para tras ao longo da lixeira (pega a
#      lixeira inteira, nao so um ponto);
#   3. bipa duas vezes = reconheceu e guardou (bipe grave = nao reconheceu: encoste
#      melhor e aperte de novo). Botao da ESQUERDA = terminar e imprimir a tabela.
#   No fim ele imprime as linhas prontas para o HSV_F do garra_cores.py.
# SENSOR = "A" calibra o sensor da frente (para o HSV_A): mesma coisa, com a frente
# virada para a lixeira na distancia de soltar.

from pybricks.hubs import PrimeHub
from pybricks.parameters import Button, Color, Port
from pybricks.pupdevices import ColorSensor
from pybricks.tools import wait, StopWatch

SENSOR = "F"
ORDEM = ("VERDE", "MARROM", "AZUL", "AMARELO", "VERMELHO")   # so a ordem da tabela no fim
V_MIN_LIXEIRA = 3              # V abaixo disso = nada do lado (26/11: azul e vermelho leram V 4; o nada 0..1)
S_MARROM = 30                  # S abaixo disso = marrom (quase sem cor)
# letra no painel = 1a letra da cor (AZUL/AMARELO e VERDE/VERMELHO: a luz do hub mostra qual)
LETRA = {"MARROM": "M", "AZUL": "A", "VERMELHO": "V", "PRETO": "P", "VERDE": "V", "AMARELO": "A"}
LUZ = {"MARROM": Color.ORANGE, "AZUL": Color.BLUE, "VERMELHO": Color.RED, "PRETO": Color.WHITE,
       "VERDE": Color.GREEN, "AMARELO": Color.YELLOW}
TEMPO_MS = 3000
MARGEM_H, MARGEM_S, MARGEM_V = 8, 10, 4

hub = PrimeHub()
hub.system.set_stop_button(Button.BLUETOOTH)   # o botao do CENTRO nao para o programa
sensor = ColorSensor(Port.F if SENSOR == "F" else Port.A)


def esperar_botao():
    """Devolve 'medir' (direita) ou 'repetir' (esquerda)."""
    while True:
        b = hub.buttons.pressed()
        if Button.RIGHT in b or Button.CENTER in b or Button.LEFT in b:
            qual = "repetir" if Button.LEFT in b else "medir"
            while hub.buttons.pressed():
                wait(10)
            return qual
        wait(20)


def mediana(lista):
    l = sorted(lista)
    return l[len(l) // 2] if l else 0


def medir():
    hs, ss, vs = [], [], []
    cron = StopWatch()
    while cron.time() < TEMPO_MS:
        c = sensor.hsv()
        if c.s or c.v:
            hs.append(c.h)
            ss.append(c.s)
            vs.append(c.v)
        wait(20)
    return hs, ss, vs


def filtrar(hs, ss, vs):
    """So as leituras parecidas com a maioria; H continuo em volta do H mais comum."""
    caixas = [0] * 36
    for h in hs:
        caixas[(h // 10) % 36] += 1
    melhor = 0
    for k in range(36):
        if caixas[k - 1] + caixas[k] + caixas[(k + 1) % 36] > \
                caixas[melhor - 1] + caixas[melhor] + caixas[(melhor + 1) % 36]:
            melhor = k
    centro = melhor * 10 + 5
    h1, s1, v1 = [], [], []
    for i in range(len(hs)):
        dh = (hs[i] - centro + 180) % 360 - 180
        if abs(dh) <= 40:
            h1.append(centro + dh)
            s1.append(ss[i])
            v1.append(vs[i])
    if not h1:
        return [], [], []
    ms, mv = mediana(s1), mediana(v1)
    tol_v = max(8, mv // 2)
    h2, s2, v2 = [], [], []
    for i in range(len(h1)):
        if abs(s1[i] - ms) <= 30 and abs(v1[i] - mv) <= tol_v:
            h2.append(h1[i])
            s2.append(s1[i])
            v2.append(v1[i])
    return h2, s2, v2


def faixa(cor, hs, ss, vs):
    hs, ss, vs = sorted(hs), sorted(ss), sorted(vs)
    n = len(hs)
    a, b = n // 10, min(n - 1, (n * 9) // 10)
    h1, h2 = hs[a] - MARGEM_H, hs[b] + MARGEM_H
    if h2 - h1 >= 360:
        h1, h2 = 0, 360
    else:
        h1, h2 = h1 % 360, h2 % 360
    s1 = max(0, ss[a] - MARGEM_S)
    v1 = max(0, vs[a] - MARGEM_V)
    if cor in ("PRETO", "MARROM"):               # se separam pelo S/V baixos: com teto
        s2 = min(100, ss[b] + MARGEM_S)
        v2 = min(100, vs[b] + MARGEM_V)
    else:                                        # mais perto le mais forte: sem teto
        s2, v2 = 100, 100
    return (h1, h2, s1, s2, v1, v2), (mediana(hs) % 360, mediana(ss), mediana(vs))


def parece(h, s, v):
    """Cor que a leitura parece (para conferir se e a lixeira certa)."""
    if s < 25:
        return "SEM COR"
    if h >= 330 or h < 20:
        return "VERMELHO"
    if h < 75:
        return "AMARELO"
    if h < 185:
        return "VERDE"
    if h < 265:
        return "AZUL"
    return "?"


def qual_lixeira(h, s, v):
    """Reconhece a lixeira pela leitura (qualquer ordem)."""
    if 170 <= h <= 210 and 30 <= s <= 60 and v <= 22:
        return "PRETO"                           # lixeira preta (180, 43, 10)
    if (h <= 40 or h >= 340) and s < 50 and v >= 3:
        return "MARROM"                          # marrom escuro: (10, 20..36, 4) em 25/11; o "nada" tem H ~170..190
    if v < V_MIN_LIXEIRA:
        return "NADA"                            # nada do lado
    if s < S_MARROM:
        return "BRANCO" if v >= 40 else "MARROM"  # branco (208, 22, 57); marrom (180, 22, 13)
    return parece(h, s, v)


junta = {}                                       # cor -> [hs, ss, vs]
resultado = {}
print("CALIBRACAO DAS LIXEIRAS NO SENSOR %s - QUALQUER ORDEM" % SENSOR)
print("  encoste do lado de UMA lixeira + DIREITA (ou CENTRO) = mede e reconhece a cor")
print("  pode medir a mesma cor mais de uma vez. A PRETA nao precisa (o F le 'nada' nela).")
print("  ESQUERDA = terminar e imprimir")
hub.display.char("?")
while True:
    print("")
    print(">> encoste numa lixeira e aperte DIREITA (ESQUERDA = terminar)")
    if esperar_botao() == "repetir":
        break
    hub.speaker.beep(800, 100)
    hs, ss, vs = medir()
    total = len(hs)
    hs, ss, vs = filtrar(hs, ss, vs)
    if len(hs) < 10:
        print("   !! poucas leituras boas (%d de %d): encoste melhor e aperte de novo" % (len(hs), total))
        hub.speaker.beep(300, 400)
        continue
    mh = mediana([x % 360 for x in hs])
    ms_, mv_ = mediana(ss), mediana(vs)
    cor = qual_lixeira(mh, ms_, mv_)
    if cor in ("NADA", "SEM COR", "?"):
        print("   !! leu h=%d s=%d v=%d: nao reconheci lixeira (preta ou longe?). Encoste melhor" % (
            mh, ms_, mv_))
        hub.speaker.beep(300, 400)
        continue
    j = junta.setdefault(cor, [[], [], []])
    if j[0]:                                     # H continuo com o que ja tinha (vermelho no 0)
        ref = sorted(j[0])[len(j[0]) // 2]
        hs = [x + 360 * round((ref - x) / 360) for x in hs]
    j[0].extend(hs); j[1].extend(ss); j[2].extend(vs)
    hub.display.char(LETRA.get(cor, "?"))
    hub.light.on(LUZ.get(cor, Color.WHITE))
    hub.speaker.beep(1000, 80)
    wait(80)
    hub.speaker.beep(1000, 80)
    print("   -> %s (h=%d s=%d v=%d) | ja medidas: %s" % (cor, mh, ms_, mv_, ", ".join(sorted(junta))))

for cor in junta:
    j = junta[cor]
    resultado[cor] = faixa(cor, j[0], j[1], j[2])

hub.light.on(Color.GREEN)
hub.display.char("OK"[0])
print("")
print("===== CALIBRACAO DO %s: cole no HSV_%s do garra_cores.py =====" % (SENSOR, SENSOR))
print("#            (h1,  h2,  s1,  s2,  v1,  v2)   mediana (h, s, v)")
for cor in ORDEM:
    if cor not in resultado:
        print("    # %s: nao medido (fica o valor atual)" % cor)
        continue
    f, med = resultado[cor]
    print('    ("%s", %d, %d, %d, %d, %d, %d),   # %s' % ((cor,) + f + (med,)))
print("===== fim =====")
hub.speaker.beep(600, 300)
