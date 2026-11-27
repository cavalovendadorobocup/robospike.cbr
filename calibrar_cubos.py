# calibrar_cubos.py -- calibra a cor dos CUBOS no sensor A (frente) da garra. Roda no
# HubGripper (o HubDrive nao precisa estar ligado):
#   .\calibrar_cubos.bat     (ou: pybricksdev run ble --name HubGripper calibrar_cubos.py)
#
# QUALQUER ORDEM: o programa reconhece sozinho qual cubo esta na frente.
#   1. coloque um cubo na frente do sensor A, na distancia em que o robo le o cubo;
#   2. aperte o botao da DIREITA (ou do CENTRO): bipa e mede por 3 s (mexa o cubo devagar);
#   3. dois bipes = reconheceu e guardou (o painel mostra a letra da cor).
#   Cores: vermelho, amarelo, verde, azul, marrom, PRETO e BRANCO (o preto e o branco
#   tem pouca cor: separa pelo brilho). Pode medir a mesma cor mais de uma vez.
#   Sem nada na frente = VAZIO.
#   Botao da ESQUERDA = terminar. Cor nao medida fica com o valor atual do garra_cores.py.
# No fim imprime a tabela pronta para o HSV_A do garra_cores.py e confere: cada leitura
# medida e classificada com a tabela nova (se alguma cor se confunde com outra, avisa).
# O botao do Bluetooth encerra o programa.

from pybricks.hubs import PrimeHub
from pybricks.parameters import Button, Color, Port
from pybricks.pupdevices import ColorSensor
from pybricks.tools import wait, StopWatch

from garra_cores import HSV_A as HSV_A_ATUAL   # cor pulada: fica o valor que ja vale

ORDEM = ("AZUL", "AMARELO", "VERMELHO", "VERDE", "MARROM", "VAZIO")
# letra no painel = 1a letra da cor (AZUL/AMARELO e VERDE/VERMELHO: a luz do hub mostra qual)
LETRA = {"BRANCO": "B", "PRETO": "P", "VERMELHO": "V", "AMARELO": "A", "VERDE": "V",
         "AZUL": "A", "MARROM": "M", "VAZIO": "0"}
LUZ = {"BRANCO": Color.WHITE, "PRETO": Color.WHITE, "VERMELHO": Color.RED,
       "AMARELO": Color.YELLOW, "VERDE": Color.GREEN, "AZUL": Color.BLUE,
       "MARROM": Color.ORANGE, "VAZIO": Color.MAGENTA}
POUCA_COR = ("BRANCO", "PRETO")      # S baixo: o H nao vale nada, separa por S e V
TEMPO_MS = 3000
MARGEM_H, MARGEM_S = 8, 8
MAX = 160                            # leituras por cor

hub = PrimeHub()
hub.system.set_stop_button(Button.BLUETOOTH)
sensor = ColorSensor(Port.A)
sensor.lights.on(70)
dados = {}                           # cor -> (bytearray H/2, bytearray S, bytearray V, n)


def esperar_botao():
    while True:
        b = hub.buttons.pressed()
        if b:
            volta = Button.LEFT in b
            while hub.buttons.pressed():
                wait(10)
            if volta or Button.RIGHT in b or Button.CENTER in b:
                return "pular" if volta else "medir"
        wait(20)


def medir():
    h, s, v = bytearray(MAX), bytearray(MAX), bytearray(MAX)
    n = 0
    cron = StopWatch()
    while cron.time() < TEMPO_MS and n < MAX:
        c = sensor.hsv(surface=True)
        h[n], s[n], v[n] = c.h // 2, min(c.s, 255), min(c.v, 255)
        n += 1
        wait(18)
    return h, s, v, n


def parece(h, s, v):
    """Cor que a leitura parece pelo H (para conferir se o cubo certo esta na frente)."""
    if s < 30:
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


def mediana(lista):
    l = sorted(lista)
    return l[len(l) // 2] if l else 0


def faixa(cor):
    """(h1, h2, s1, s2, v1, v2) de 10% a 90% das leituras, com folga."""
    hb, sb, vb, n = dados[cor]
    hs = [hb[i] * 2 for i in range(n)]
    ss = [sb[i] for i in range(n)]
    vs = [vb[i] for i in range(n)]
    a, b = n // 10, min(n - 1, (n * 9) // 10)
    ms = mediana(ss)
    if cor in POUCA_COR:
        h1, h2 = 0, 360
    else:
        centro = mediana(hs)                     # H continuo em volta da mediana
        if max(hs) - min(hs) > 180:
            hs2 = [(x + 360) if x < 180 else x for x in hs]
            centro = mediana(hs2)
        hs = sorted([centro + ((x - centro + 180) % 360 - 180) for x in hs])
        h1, h2 = hs[a] - MARGEM_H, hs[b] + MARGEM_H
        h1, h2 = (0, 360) if h2 - h1 >= 360 else (h1 % 360, h2 % 360)
    ss.sort(); vs.sort()
    mv = vs[n // 2]
    folga_v = max(1, mv * 15 // 100)
    s1 = max(0, ss[a] - MARGEM_S)
    s2 = min(100, ss[b] + MARGEM_S) if cor in POUCA_COR or cor == "MARROM" else 100
    v1 = max(1, vs[a] - folga_v)              # V 0 = nada na frente (H qualquer)
    v2 = min(100, vs[b] + folga_v) if cor in ("PRETO", "MARROM") else 100   # branco: sem teto
    return (h1, h2, s1, s2, v1, v2), (mediana([hb[i] * 2 for i in range(n)]), ms, mv)


def classificar(h, s, v, tabela):
    for nome, h1, h2, s1, s2, v1, v2 in tabela:
        bate = (h1 <= h <= h2) if h1 <= h2 else (h >= h1 or h <= h2)
        if bate and s1 <= s <= s2 and v1 <= v <= v2:
            return nome
    return "NADA"


def qual_cor(h, s, v):
    """Reconhece o cubo pela leitura (sem ordem): vazio, branco, preto, marrom ou cor."""
    if v <= 1:
        return "VAZIO"
    if 200 <= h <= 280 and 20 <= s <= 50 and v <= 19:
        return "PRETO"                           # preto novo: azulado escuro (240, 36, 1)
    if (h >= 330 or h <= 30) and 21 <= s < 75 and v <= 15:
        return "MARROM"                          # (10, 24, 7) (10, 43, 1): S abaixo do vermelho
    if s <= 14 and v > 15:
        return "BRANCO"                          # pouca cor + brilho: branco (nao confunde com reflexo)
    return parece(h, s, v)



junta = {}                                       # cor -> [hs, ss, vs] (varias medidas)
print("CALIBRACAO DOS CUBOS NO SENSOR A - QUALQUER ORDEM")
print("  cubo colado na frente do sensor A + DIREITA (ou CENTRO) = mede e reconhece a cor")
print("  pode medir a mesma cor mais de uma vez (junta tudo). Sem nada na frente = VAZIO.")
print("  ESQUERDA = terminar e imprimir a tabela")
hub.display.char("?")
while True:
    print("")
    print(">> coloque um cubo e aperte DIREITA (ESQUERDA = terminar)")
    if esperar_botao() == "pular":
        break
    hub.speaker.beep(800, 100)
    hb, sb, vb, n = medir()
    mh = mediana([hb[i] * 2 for i in range(n)])
    ms_ = mediana([sb[i] for i in range(n)])
    mv_ = mediana([vb[i] for i in range(n)])
    cor = qual_cor(mh, ms_, mv_)
    if cor == "?":
        print("   !! nao reconheci (h=%d s=%d v=%d): mede de novo" % (mh, ms_, mv_))
        hub.speaker.beep(300, 400)
        continue
    j = junta.setdefault(cor, [bytearray(), bytearray(), bytearray()])
    cabe = max(0, min(n, 3 * MAX - len(j[0])))   # ate 3 medidas por cor (memoria)
    j[0].extend(hb[:cabe])
    j[1].extend(sb[:cabe])
    j[2].extend(vb[:cabe])
    hub.display.char(LETRA.get(cor, "?"))
    hub.light.on(LUZ.get(cor, Color.WHITE))
    hub.speaker.beep(1000, 80)
    wait(80)
    hub.speaker.beep(1000, 80)
    print("   -> %s (h=%d s=%d v=%d, v de %d a %d) | ja medidas: %s" % (
        cor, mh, ms_, mv_, min(vb[:n]), max(vb[:n]), ", ".join(sorted(junta))))

for cor in junta:
    j = junta[cor]
    dados[cor] = (j[0], j[1], j[2], len(j[0]))
if "VAZIO" not in dados:
    dados["VAZIO"] = (bytearray(1), bytearray(1), bytearray(1), 1)

# tabela: pouca cor primeiro (branco, preto), depois as cores, marrom por ultimo
tabela = []
info = {}
for linha in HSV_A_ATUAL:                       # mesma ordem da tabela atual
    cor = linha[0]
    if cor in dados:
        f, med = faixa(cor)
        tabela.append((cor,) + f)
        info[cor] = "mediana %s (medido agora)" % (med,)
    else:
        tabela.append(tuple(linha))
        info[cor] = "(nao medido: valor atual)"
# o vazio nao pode virar cor: se as leituras do vazio caem na faixa de uma cor (H e S
# parecidos), sobe o V minimo dessa cor para acima do V do vazio
hb, sb, vb, n = dados["VAZIO"]
v_vazio = sorted(vb[:n])[min(n - 1, (n * 9) // 10)]
for i in range(len(tabela)):
    t = list(tabela[i])
    if t[0] not in dados:
        continue
    batem = 0
    for j in range(n):
        if classificar(hb[j] * 2, sb[j], vb[j], [tabela[i]]) != "NADA":
            batem += 1
    if batem * 20 > n and t[5] <= v_vazio:      # mais de 5% do vazio vira essa cor
        t[5] = v_vazio + 1
        print("  (%s: o vazio caia nessa faixa: V minimo sobe para %d)" % (t[0], t[5]))
    tabela[i] = tuple(t)

hub.light.on(Color.GREEN)
print("")
print("===== HSV_A (cubos, sensor A): cole no garra_cores.py =====")
print("HSV_A = (")
for t in tabela:
    print('    ("%s", %d, %d, %d, %d, %d, %d),   # %s' % (t + (info[t[0]],)))
print(")")
print("# vazio medido: V ate %d" % v_vazio)

print("")
print("===== CONFERENCIA: cada leitura medida classificada com a tabela nova =====")
tudo_ok = True
for cor in dados:
    hb, sb, vb, n = dados[cor]
    conta = {}
    for i in range(n):
        r = classificar(hb[i] * 2, sb[i], vb[i], tabela)
        conta[r] = conta.get(r, 0) + 1
    certo = conta.get("NADA" if cor == "VAZIO" else cor, 0)
    pct = certo * 100 // n
    erros = ", ".join(["%s %d" % (c, conta[c]) for c in conta if c != ("NADA" if cor == "VAZIO" else cor)])
    print("  %-8s %3d%% certo %s" % (cor, pct, ("| confunde: " + erros) if erros else ""))
    if pct < 90:
        tudo_ok = False
print("  RESULTADO:", "TUDO SEPARADO" if tudo_ok else "!! alguma cor se confunde: mede de novo essa(s) cor(es) na distancia em que o robo le")
print("===== fim =====")
hub.speaker.beep(600, 300)
