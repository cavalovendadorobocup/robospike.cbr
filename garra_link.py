# garra_link.py -- conversa com o HubGripper (garra_servidor.py) por Bluetooth.
#
# Rodas -> canal 1: (seq, comando)
# Garra -> canal 2: (seq_atendida, estado, distancia_E, cor_confirmada, cor_F, cor_A)
# Com USAR_GARRA = False, tudo e simulado com CUBOS_SIMULADOS / LIXEIRAS_SIMULADAS.

from pybricks.parameters import Color
from pybricks.tools import wait, StopWatch

from config import *
from comum import ParadaSegura
from cores import CORES_GARRA

CMD = {"LER_COR": 2, "ERGUER": 7, "PREPARAR": 8, "SOLTAR_ALTO": 9, "PEGAR_DIRETO": 10,
       "EMPILHAR": 11, "SOLTAR_PILHA": 12, "SEPARAR": 13, "SOLTAR_POUCO": 14, "ABRIR": 15}
OCUPADO, FEITO, FALHOU = 1, 2, 3

# Estado da garra visto pelas rodas. cubos = cores na garra, de BAIXO para cima:
# [] vazia, ["AZUL"] um cubo, ["VERDE", "AZUL"] pilha com o verde embaixo.
GARRA = {"seq": 0, "erguida": False, "cubos": []}


def status(robo):
    """Ultimo status da NOSSA garra (tupla com a assinatura no fim) ou None. Mensagem de
    outro robo no mesmo canal e ignorada."""
    try:
        st = robo.radio.observe(CANAL_STATUS)
    except (RuntimeError, ValueError):
        # Um pacote BLE danificado nao deve derrubar a coleta; aguarda-se o proximo.
        return None
    if isinstance(st, tuple) and len(st) >= 9 and st[8] == ASSINATURA_RADIO:
        return st
    return None


def cmd(robo, nome, casa=None):
    """Manda um comando e espera FEITO/FALHOU. Devolve (ok, status).
    So reenvia se a garra nem comecou o comando (nunca repete um comando ja comecado)."""
    if not USAR_GARRA:
        print("  (garra simulada)", nome)
        if nome not in ("LER_COR", "ERGUER", "PREPARAR"):
            wait(PAUSA_SIMULADA_MS)
        if nome in ("PEGAR_DIRETO", "EMPILHAR") and casa in CUBOS_SIMULADOS:
            del CUBOS_SIMULADOS[casa]
        return True, None
    for tentativa in range(2):
        GARRA["seq"] += 1
        robo.radio.broadcast((GARRA["seq"], CMD[nome], ASSINATURA_RADIO))
        cron = StopWatch()
        ultimo = None
        comecou = False
        while cron.time() < TIMEOUT_GARRA_MS * (3 if comecou else 1):
            st = status(robo)
            if st is not None:
                ultimo = st
                if st[0] == GARRA["seq"]:
                    if st[1] in (FEITO, FALHOU):
                        return st[1] == FEITO, st
                    comecou = True              # OCUPADO com o nosso comando: espera
            wait(30)
        if comecou:
            break
        print("  !! garra sem resposta ao %s (ultimo status: %s)%s" % (
            nome, ultimo, " -> reenviando" if tentativa == 0 else ""))
    raise ParadaSegura("garra nao terminou o comando " + nome)


def ler_cor_frente(robo, casa):
    """Cor que o sensor A (frente, fixo) ve. casa = (x, y) ou ("lixeira", y)."""
    if not USAR_GARRA:
        if casa[0] == "lixeira":
            return LIXEIRAS_SIMULADAS.get(casa[1], "NADA")
        return CUBOS_SIMULADOS.get(casa, "NADA")
    ok, st = cmd(robo, "LER_COR")
    cor = CORES_GARRA[st[3]] if (st is not None and len(st) > 3) else "INCERTA"
    print("  [A] frente: %s" % cor)
    return cor


def a_ve_algo(robo):
    """O sensor A (frente) ve alguma coisa AGORA (cor ou brilho)? Pelo status da garra."""
    if not USAR_GARRA:
        return False
    st = status(robo)
    return st is not None and CORES_GARRA[st[5]] != "NADA"


def ler_lado(robo, casa):
    """Sensores da lateral esquerda: (distancia do E em mm, cor do F)."""
    if not USAR_GARRA:
        return (30, CUBOS_SIMULADOS[casa]) if casa in CUBOS_SIMULADOS else (2000, "NADA")
    wait(150)
    dists = []
    votos = {}
    for _ in range(LEITURAS_LATERAL):
        st = status(robo)
        if st is not None:
            dists.append(st[2])
            if len(st) >= 5:
                nome = CORES_GARRA[st[4]]
                votos[nome] = votos.get(nome, 0) + 1
        wait(60)
    if not dists:
        raise ParadaSegura("sem leitura dos sensores da garra")
    dists.sort()
    dist = dists[len(dists) // 2]
    cor = "NADA"
    melhor = 0
    for nome in votos:
        if nome != "NADA" and votos[nome] > melhor:
            cor = nome
            melhor = votos[nome]
    print("  [E/F] E = %d mm | F = %s (votos %s)" % (dist, cor, votos))
    return dist, cor


def segura(robo):
    """Antes de girar ou andar de lado: garra vazia sobe acima dos cubos."""
    if not GARRA["cubos"] and not GARRA["erguida"]:
        cmd(robo, "ERGUER")
        GARRA["erguida"] = True


def pronta(robo):
    """Antes de pegar: garra vazia desce e abre."""
    if not GARRA["cubos"] and GARRA["erguida"]:
        cmd(robo, "PREPARAR")
        GARRA["erguida"] = False


def pegar(robo, casa, cor):
    """O A ja confirmou o cubo: fecha e sobe (alto). Devolve False se fechou vazia."""
    if not USAR_GARRA and casa not in CUBOS_SIMULADOS:
        print("  (garra simulada) PEGAR_DIRETO: fechou vazia")
        GARRA["erguida"] = False
        return False
    ok, _ = cmd(robo, "PEGAR_DIRETO", casa)
    if ok:
        if cor == "PRETO" and USAR_GARRA:       # o A nao tinha visto cor: confere com o cubo na garra
            nova = ler_cor_frente(robo, casa)
            if nova in ("VERMELHO", "AMARELO", "VERDE", "AZUL", "MARROM"):
                print("  o cubo na garra e %s (nao preto): leva na lixeira %s" % (nova, nova))
                cor = nova
        GARRA["cubos"] = [cor]
        GARRA["erguida"] = True
    else:
        GARRA["erguida"] = False                # fechou vazia: abriu e ficou embaixo
    return ok


def empilhar(robo, casa, cor):
    """Com 1 cubo na garra, centrado em cima do cubo `cor` do chao: desce ate
    encostar, solta em cima, pega os 2 e sobe. O do chao fica embaixo.
    Devolve False se nao encostou (nao tinha cubo embaixo): a garra continua
    com o cubo dela."""
    ok, _ = cmd(robo, "EMPILHAR", casa)
    GARRA["erguida"] = True
    if ok:
        GARRA["cubos"] = [cor] + GARRA["cubos"]
    return ok


def soltar(robo, pouco=False):
    """Solta tudo por cima da lixeira: 1 cubo, ou a pilha de 2 da mesma cor. pouco=True
    (ja tem cubo na lixeira): abre so o minimo para o cubo cair e sobe; a garra fica meio
    aberta ate o abrir_toda (chamado depois da re, longe dos cubos)."""
    if len(GARRA["cubos"]) > 1:
        cmd(robo, "SOLTAR_PILHA")
    else:
        cmd(robo, "SOLTAR_POUCO" if pouco else "SOLTAR_ALTO")
    GARRA["cubos"] = []
    GARRA["erguida"] = True


def abrir_toda(robo):
    """Abre a garra toda (depois do soltar pouco, com o robo ja longe da lixeira)."""
    cmd(robo, "ABRIR")


def separar(robo):
    """Pilha de cores diferentes: solta os 2 na lixeira do cubo de baixo e pega de
    volta o de cima. Depois a garra fica so com o de cima."""
    ok, _ = cmd(robo, "SEPARAR")
    GARRA["cubos"] = GARRA["cubos"][1:] if ok else []
    GARRA["erguida"] = True
    return ok


def sinalizar(robo):
    """Cubo branco ou sem lixeira: sinaliza ao arbitro e NAO mexe."""
    robo.hub.light.on(Color.MAGENTA)
    try:
        robo.hub.speaker.beep(1500, 300)
    except Exception:
        pass
    wait(500)
    robo.hub.light.on(Color.WHITE)


def verificar(robo):
    """Antes da rota: ESPERA o HubGripper responder (sem ele a coleta nao funciona).
    Enquanto espera, a luz fica vermelha e avisa a cada 3 s. Para sair: CENTER + BLUETOOTH."""
    print("Conferindo o HubGripper (sensores E e F)...")
    cron = StopWatch()
    aviso = StopWatch()
    while True:
        st = status(robo)
        if st is not None:
            print("HubGripper OK: E = %d mm | F = %s" % (st[2], CORES_GARRA[st[4]]))
            return
        robo.hub.light.on(Color.RED)
        if aviso.time() >= 3000:
            aviso.reset()
            if st is not None:
                print("!! HubGripper com garra_servidor.py ANTIGO: rode o rodar_dois.bat de novo.")
            else:
                print("!! esperando o HubGripper (%d s): veja a janela da GARRA "
                      "(o garra_servidor.py esta rodando nele?)" % (cron.time() // 1000))
        wait(100)
