# calibrar_preto_branco_F.py -- mede o PRETO, o BRANCO e o VAZIO no sensor F (frente) da garra
# pela REFLEXAO (separa o branco) e pela LUZ AMBIENTE (separa o preto do vazio: o cubo tapa a
# luz da sala). Imprime limites identificados especificamente para o sensor F. FACA NA ARENA, com a luz de la.
# Roda no HubGripper:
#   .\calibrar_preto_branco_F.bat (atualiza garra_cores.py ao concluir com amostras completas)
#
# Escolha no Hub: ESQUERDA/DIREITA percorre VAZIO, PRETO, BRANCO e FIM; CENTRO confirma.
# Pode medir em qualquer ordem e repetir uma amostra. Bluetooth interrompe o programa.
# Para PRETO/BRANCO, mova o cubo de colado ate ~3 cm durante a coleta.
# O botao do Bluetooth encerra o programa.

from pybricks.hubs import PrimeHub
from pybricks.parameters import Button, Color, Port
from pybricks.pupdevices import ColorSensor
from pybricks.tools import wait, StopWatch

ORDEM = ("VAZIO", "PRETO", "BRANCO")
OPCOES = ORDEM + ("FIM",)
LETRA = {"VAZIO": "0", "PRETO": "P", "BRANCO": "B", "FIM": "F"}
TEMPO_MS = 3000               # por modo (HSV, reflexao, ambiente): 9 s no total
MAX = 200

hub = PrimeHub()
hub.system.set_stop_button(Button.BLUETOOTH)
sensor = ColorSensor(Port.F)
refl = {}
vs = {}
ss = {}
amb = {}


def escolher_amostra():
    """Esquerda/direita escolhem a amostra; centro confirma."""
    i = 0
    while True:
        opcao = OPCOES[i]
        hub.display.char(LETRA[opcao])
        print("Escolha: ESQUERDA/DIREITA muda; CENTRO confirma %s." % opcao)
        while True:
            b = hub.buttons.pressed()
            if b:
                while hub.buttons.pressed():
                    wait(10)
                if Button.LEFT in b:
                    i = (i - 1) % len(OPCOES)
                    break
                if Button.RIGHT in b:
                    i = (i + 1) % len(OPCOES)
                    break
                if Button.CENTER in b:
                    return opcao
            wait(20)


def medir(cor):
    # cada modo do sensor SEPARADO (misturar os modos estraga as leituras): 3 s de HSV,
    # 3 s de reflexao e 3 s de luz ambiente; a 1a leitura depois de trocar o modo e jogada fora
    listas = []
    for modo in ("hsv", "refl", "amb"):
        ler = sensor.hsv if modo == "hsv" else (sensor.reflection if modo == "refl" else sensor.ambient)
        ler()
        wait(60)
        x, y = bytearray(MAX), bytearray(MAX)
        n = 0
        cron = StopWatch()
        while cron.time() < TEMPO_MS and n < MAX:
            c = ler()
            if modo == "hsv":
                x[n], y[n] = min(c.v, 255), min(c.s, 255)
            else:
                x[n] = min(255, int(c))
            n += 1
            wait(15)
        listas.append((sorted(x[:n]), sorted(y[:n])))
    vs[cor], ss[cor] = listas[0]
    refl[cor] = listas[1][0]
    amb[cor] = listas[2][0]


def pct(lista, p):
    return lista[min(len(lista) - 1, len(lista) * p // 100)]


print("CALIBRACAO DO PRETO, BRANCO E VAZIO NO SENSOR F (reflexao)")
while True:
    print("")
    cor = escolher_amostra()
    if cor == "FIM":
        break
    print(">> %s na frente do sensor F" % cor)
    hub.speaker.beep(800, 100)
    hub.light.on(Color.YELLOW)
    medir(cor)
    hub.light.on(Color.GREEN)
    hub.speaker.beep(1000, 80)
    r = refl[cor]
    am = amb[cor]
    print("   %s: reflexao %d a %d (mediana %d) | ambiente %d a %d (mediana %d) | V %d a %d" % (
        cor, r[0], r[-1], pct(r, 50), am[0], am[-1], pct(am, 50), vs[cor][0], vs[cor][-1]))

print("")
print("===== RESULTADO =====")
for cor in ORDEM:
    if cor in refl:
        r, am = refl[cor], amb[cor]
        print("  %-6s reflexao 5%%..95%%: %d..%d | ambiente 5%%..95%%: %d..%d" % (
            cor, pct(r, 5), pct(r, 95), pct(am, 5), pct(am, 95)))
if all(c in refl for c in ORDEM):
    ok = True
    escuro_max = max(pct(refl["PRETO"], 95), pct(refl["VAZIO"], 95))
    branco_min = pct(refl["BRANCO"], 5)
    if branco_min <= escuro_max:
        ok = False
        print("  !! BRANCO se mistura com preto/vazio na reflexao (branco desce ate %d, os outros sobem ate %d)" % (
            branco_min, escuro_max))
    lim_branco = max(escuro_max + 1, (escuro_max + branco_min + 1) // 2)
    preto_max = pct(amb["PRETO"], 95)
    vazio_min = pct(amb["VAZIO"], 5)
    if vazio_min <= preto_max:
        ok = False
        print("  !! PRETO e VAZIO se misturam na luz ambiente (preto sobe ate %d, vazio desce ate %d)" % (
            preto_max, vazio_min))
    lim_preto = max(preto_max, (preto_max + vazio_min - 1) // 2)
    if pct(refl["PRETO"], 5) <= pct(refl["VAZIO"], 95):
        print("  (PRETO e VAZIO tambem se misturam na reflexao: o preto vale so pela luz ambiente)")
    print("")
    print("===== LIMITES MEDIDOS NO SENSOR F (nao substituem os valores A) =====")
    print("PB_POR_REFLEXAO_F = True")
    print("REFL_BRANCO_MIN_F = %d" % lim_branco)
    v95, p5 = pct(refl["VAZIO"], 95), pct(refl["PRETO"], 5)
    print("REFL_PRETO_MIN_F = %d" % (v95 + 1 if p5 > v95 else 0))   # 0 = nao usa a reflexao no preto
    print("AMB_PRETO_MAX_F = %d" % lim_preto)
    print("")
    print("RESULTADO:", "SEPARA BEM" if ok else "!! nao separa bem: mande este resultado")
else:
    print("  (faltou medir alguma: precisa de VAZIO, PRETO e BRANCO)")
hub.speaker.beep(600, 300)

