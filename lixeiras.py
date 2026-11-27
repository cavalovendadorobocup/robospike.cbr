# lixeiras.py -- conta as lixeiras na rota (trecho Oeste) e guarda onde fica cada cor.
#
# Indo para o Oeste, o robo passa bem perto das lixeiras (estabilizado pelo E):
#   - o E (ultrassonico) ve cada lixeira (leituras perto = uma lixeira);
#   - o F le a cor e o HSV dela.
# Na PARTIDA as lixeiras ficam em qualquer ordem: a cor de cada uma e a que o F mais leu.
# Achando as 5, a 1a que passa e a de y = -520, e assim por diante; senao, a posicao vem
# da distancia andada. Cor nao lida: a coleta entrega numa lixeira sem cor (uma por cor).
# CALIBRACAO (CALIBRAR_LIXEIRAS = True): as lixeiras estao na ORDEM_CALIBRACAO; o robo
# mede o HSV de cada uma e imprime as faixas prontas para o HSV_F do garra_cores.py.
# As leituras ficam em espaco fixo (o hub tem pouca memoria).

from pybricks.tools import StopWatch

from config import *
from cores import CORES_GARRA, CORES_CUBO

POR_COR = {}        # cor -> y da lixeira
PROVAVEL = {}       # cor -> y de uma lixeira que o F nao leu mas e provavel (preta)
CONFIAVEL = [False] # achou as 5 lixeiras: cores pela ordem conhecida
CONHECIDAS = [False] # sabe com certeza quais lixeiras EXISTEM (cor sem lixeira = nao mexe)
ACHADAS = []        # y de todas as lixeiras achadas (com ou sem cor)
MEIO = {}           # y da lixeira (do mapa) -> y do MEIO medido na passagem (onde soltar)
HSV_POR_COR = {}    # cor -> (h, s, v) mediano que o F mediu (so na calibracao)
FAIXA_POR_COR = {}  # cor -> (h1, h2, s1, s2, v1, v2) para o HSV_F (so na calibracao)

MAX_AMOSTRAS = 800
_n = [0]
_p = [0] * MAX_AMOSTRAS               # progresso (mm)
_d = bytearray(MAX_AMOSTRAS)          # distancia do E (mm, ate 255)
_c = bytearray(MAX_AMOSTRAS)          # cor do F (codigo)
_h = bytearray(MAX_AMOSTRAS)          # H do F / 2
_s = bytearray(MAX_AMOSTRAS)          # S do F
_v = bytearray(MAX_AMOSTRAS)          # V do F
_cron = StopWatch()
_aviso = [False]


def guardar(p, d, c, h=0, s=0, v=0):
    """Guarda uma leitura (usado tambem pelos testes)."""
    i = _n[0]
    if i >= MAX_AMOSTRAS:
        return
    _p[i] = int(p)
    _d[i] = min(255, max(0, int(d)))
    _c[i] = c
    _h[i] = min(255, max(0, int(h) // 2))
    _s[i] = min(255, max(0, int(s)))
    _v[i] = min(255, max(0, int(v)))
    _n[0] = i + 1


def limpar():
    _n[0] = 0


def amostrar(robo, etapa, vel):
    """Chamado a cada ciclo da rota andando: guarda E/F (e o HSV do F) no trecho Oeste."""
    if not CONTAR_LIXEIRAS_NA_ROTA or vel >= 0 or etapa != "BUSCANDO_OESTE":
        return
    try:
        st = robo.radio.observe(CANAL_STATUS)
    except (RuntimeError, ValueError):          # pacote BLE danificado: espera o proximo
        return
    if not (isinstance(st, tuple) and len(st) >= 9 and st[8] == ASSINATURA_RADIO):
        st = None                                # mensagem de outro robo: ignora
    if st is not None:
        h = s = v = 0
        if len(st) >= 8:
            h, s, v = st[6] // 128, st[6] % 128, st[7]
        guardar(robo.progresso_mm(), st[2], st[4], h, s, v)
        if _cron.time() >= MOSTRAR_EF_MS:
            _cron.reset()
            print("  [lixeiras] E = %4d mm | F = %-8s hsv (%d, %d, %d)" % (
                st[2], CORES_GARRA[st[4]], h, s, v))
    elif not _aviso[0]:
        _aviso[0] = True
        print("  !! sem E/F da garra no trecho Oeste (HubGripper rodando?)")


def _slot_mais_perto(y):
    melhor = SLOTS_Y[0]
    for s in SLOTS_Y:
        if abs(s - y) < abs(melhor - y):
            melhor = s
    return melhor


def _centro(g):
    return (_p[g[0]] + _p[g[1]]) / 2


def _conta_perto(g):
    k = 0
    for i in range(g[0], g[1] + 1):
        if _d[i] <= DIST_LIXEIRA_MM:
            k += 1
    return k


def _grupos():
    """Separa as leituras em lixeiras: trechos (i0, i1) com o E perto. Junta pedacos
    da mesma lixeira e divide duas lixeiras grudadas onde a cor do F muda."""
    grupos = []
    ini = fim = -1
    for i in range(_n[0]):
        if _d[i] <= DIST_LIXEIRA_MM:
            if ini >= 0 and _p[i] - _p[fim] > FOLGA_GRUPO_MM:
                grupos.append((ini, fim))
                ini = -1
            if ini < 0:
                ini = i
            fim = i
    if ini >= 0:
        grupos.append((ini, fim))
    grupos = [g for g in grupos if _conta_perto(g) >= MIN_AMOSTRAS_LIXEIRA]
    juntos = []
    for g in grupos:
        if juntos and _centro(g) - _centro(juntos[-1]) < DIST_MIN_ENTRE_LIXEIRAS_MM:
            juntos[-1] = (juntos[-1][0], g[1])
        else:
            juntos.append(g)
    final = []
    for g in juntos:
        final.extend(_dividir_pela_cor(g))
    return final


def _dividir_pela_cor(g):
    """Trecho comprido demais para uma lixeira, com o F mudando de cor no meio:
    divide onde a cor muda."""
    if _p[g[1]] - _p[g[0]] <= LARGURA_MAX_LIXEIRA_MM:
        return [g]
    corridas = []                                # [cor, primeiro, ultimo, quantas]
    for i in range(g[0], g[1] + 1):
        if _d[i] > DIST_LIXEIRA_MM:
            continue
        nome = CORES_GARRA[_c[i]]
        if nome not in CORES_CUBO:
            continue
        if corridas and corridas[-1][0] == nome:
            corridas[-1][2] = i
            corridas[-1][3] += 1
        else:
            corridas.append([nome, i, i, 1])
    corridas = [c for c in corridas if c[3] >= MIN_VOTOS_COR]
    partes = []
    ini = g[0]
    for k in range(1, len(corridas)):
        if corridas[k][0] != corridas[k - 1][0]:
            corte = (corridas[k - 1][2] + corridas[k][1] + 1) // 2
            partes.append((ini, corte - 1))
            ini = corte
    partes.append((ini, g[1]))
    return [p for p in partes if _conta_perto(p) >= MIN_AMOSTRAS_LIXEIRA]


def _votos(g):
    """Quantas vezes o F leu cada cor de lixeira nessa lixeira."""
    votos = {}
    for i in range(g[0], g[1] + 1):
        nome = CORES_GARRA[_c[i]]
        if nome in CORES_CUBO and _d[i] <= DIST_LIXEIRA_MM:
            votos[nome] = votos.get(nome, 0) + 1
    return votos


def _mediana(lista):
    lista.sort()
    return lista[len(lista) // 2] if lista else 0


def _leituras_hsv(g):
    """Listas H, S, V do F nessa lixeira (so com o E perto), so com as leituras parecidas
    com a maioria (tira a borda da lixeira, o vao, reflexos). O H fica continuo em volta
    do H mais comum (o vermelho, que passa pelo 0, vira ex.: 350..370)."""
    idx = [i for i in range(g[0], g[1] + 1) if _d[i] <= DIST_LIXEIRA_MM and (_s[i] or _v[i])]
    if not idx:
        return [], [], []
    caixas = [0] * 36                            # H de 10 em 10 graus
    for i in idx:
        caixas[(_h[i] * 2 // 10) % 36] += 1
    melhor = 0
    for k in range(36):
        if caixas[k - 1] + caixas[k] + caixas[(k + 1) % 36] > \
                caixas[melhor - 1] + caixas[melhor] + caixas[(melhor + 1) % 36]:
            melhor = k
    centro = melhor * 10 + 5
    hs, ss, vs = [], [], []
    for i in idx:
        dh = (_h[i] * 2 - centro + 180) % 360 - 180
        if abs(dh) <= 40:
            hs.append(centro + dh)
            ss.append(_s[i])
            vs.append(_v[i])
    if not hs:
        return [], [], []
    ms, mv = _mediana(list(ss)), _mediana(list(vs))
    tol_v = max(8, mv // 2)
    h2, s2, v2 = [], [], []
    for k in range(len(hs)):
        if abs(ss[k] - ms) <= 30 and abs(vs[k] - mv) <= tol_v:
            h2.append(hs[k])
            s2.append(ss[k])
            v2.append(vs[k])
    return h2, s2, v2


def _hsv_do_grupo(g):
    """HSV mediano que o F mediu nessa lixeira."""
    hs, ss, vs = _leituras_hsv(g)
    if not hs:
        return None
    return (_mediana(hs) % 360, _mediana(ss), _mediana(vs))


def _faixa_do_grupo(g, cor):
    """Faixa (h1, h2, s1, s2, v1, v2) para o HSV_F: de 10% a 90% das leituras + folga.
    S e V maximos ficam em 100 (como no HSV_F; mais perto le mais forte), menos no PRETO."""
    hs, ss, vs = _leituras_hsv(g)
    if len(hs) < 3:
        return None
    hs.sort(); ss.sort(); vs.sort()
    n = len(hs)
    a, b = n // 10, (n * 9) // 10
    b = min(b, n - 1)
    h1, h2 = hs[a] - MARGEM_CALIB_H, hs[b] + MARGEM_CALIB_H
    if h2 - h1 >= 360:
        h1, h2 = 0, 360
    else:
        h1, h2 = h1 % 360, h2 % 360
    s1 = max(0, ss[a] - MARGEM_CALIB_S)
    s2 = min(100, ss[b] + MARGEM_CALIB_S) if cor == "PRETO" else 100
    v1 = max(0, vs[a] - MARGEM_CALIB_V)
    v2 = min(100, vs[b] + MARGEM_CALIB_V) if cor == "PRETO" else 100
    return (h1, h2, s1, s2, v1, v2)


def _dar_cores(votos, slots):
    """Sem a ordem: a leitura mais forte ganha primeiro; cor repetida fica com a 2a."""
    pares = []
    for i in range(len(votos)):
        topo = max([votos[i][c] for c in votos[i]] + [0])
        for c in votos[i]:
            if votos[i][c] >= MIN_VOTOS_COR and 2 * votos[i][c] >= topo:
                pares.append((votos[i][c], i, c))
    pares.sort(reverse=True)
    cor_de = ["INCERTA"] * len(votos)
    usadas = {}
    ocupadas = []
    for n, i, c in pares:
        if cor_de[i] == "INCERTA" and c not in usadas and slots[i] not in ocupadas:
            cor_de[i] = c
            usadas[c] = slots[i]
            ocupadas.append(slots[i])
    return cor_de, usadas


def contar():
    """Conta as lixeiras e decide a posicao e a cor de cada uma."""
    print("")
    print("===== LIXEIRAS (%d leituras do E/F) =====" % _n[0])
    grupos = _grupos()
    if not grupos:
        print("  nenhuma lixeira vista (HubGripper rodando? DIST_LIXEIRA_MM?)")
        limpar()
        return
    p_fim = _p[_n[0] - 1]
    y_fim = Y_VERMELHO_OESTE - DIST_SENSOR_CENTRO_MM
    estimado = [y_fim - (p_fim - _centro(g)) + SENSOR_LATERAL_X_MM for g in grupos]
    votos = [_votos(g) for g in grupos]
    hsv = [_hsv_do_grupo(g) for g in grupos]
    todas = len(grupos) == len(SLOTS_Y)
    if todas:
        slots = sorted(SLOTS_Y)                   # a 1a que passa e a de menor y
        modo = "pela ordem em que passou"
        if max([abs(slots[i] - estimado[i]) for i in range(len(slots))]) > TOL_SLOT_MM:
            print("  !! ordem x distancia andada nao bate")
    else:
        slots = [_slot_mais_perto(e) for e in estimado]
        modo = "pela distancia (achou %d de %d)" % (len(grupos), len(SLOTS_Y))
    calibrando = CALIBRAR_LIXEIRAS and todas and len(ORDEM_CALIBRACAO) == len(SLOTS_Y)
    if CALIBRAR_LIXEIRAS and not calibrando:
        print("  !! CALIBRACAO: precisa ver as 5 lixeiras (viu %d): nao calibrou" % len(grupos))
    if calibrando:
        cor_de = list(ORDEM_CALIBRACAO)
        usadas = {}
        for i in range(len(slots)):
            usadas[cor_de[i]] = slots[i]
        modo += " - CALIBRACAO (%s)" % ", ".join(ORDEM_CALIBRACAO)
    else:
        cor_de, usadas = _dar_cores(votos, slots)
        mudas = [i for i in range(len(grupos)) if cor_de[i] == "INCERTA" and not votos[i]]
        if len(mudas) == 1 and "PRETO" not in usadas and slots[mudas[0]] not in usadas.values():
            # a lixeira PRETA nao reflete: o E ve a lixeira, mas o F le "nada". Uma so assim = a preta
            i = mudas[0]
            cor_de[i] = "PRETO"
            usadas["PRETO"] = slots[i]
            PROVAVEL["PRETO"] = slots[i]
            print("  lixeira em y=%d: o E viu, o F leu 'nada' -> e a PRETA" % slots[i])
    # Confiavel: o F leu a cor de TODAS as lixeiras que o E viu (3, 4 ou 5, qualquer
    # ordem) e cada uma cai perto de uma posicao de lixeira (sem duas na mesma).
    bem_lidas = all([c != "INCERTA" for c in cor_de]) and len(usadas) == len(grupos)
    no_lugar = todas or max([abs(slots[i] - estimado[i]) for i in range(len(grupos))]) <= TOL_SLOT_CONFIAVEL_MM
    CONFIAVEL[0] = bem_lidas and no_lugar and len(set(slots)) == len(slots)
    if CONFIAVEL[0] and not todas:
        modo += ": as %d lixeiras lidas pelo F (as outras posicoes estao vazias)" % len(grupos)
    if not CONFIAVEL[0]:
        if not bem_lidas:
            modo += ": o F nao leu a cor de todas"
        elif not no_lugar:
            modo += ": posicao duvidosa (longe de uma posicao de lixeira)"
        modo += " -> cor nao lida: vai na lixeira sem cor"
    CONHECIDAS[0] = CONFIAVEL[0]
    for cor in usadas:
        POR_COR[cor] = usadas[cor]
    for y in slots:
        if y not in ACHADAS:
            ACHADAS.append(y)
    ACHADAS.sort()
    print("  posicao %s" % modo)
    for i in range(len(grupos)):
        # MEIO medido: do 1o ao ultimo ponto em que o F leu a cor dela (nada -> cor -> nada);
        # sem cor lida (ex.: a preta), o meio do trecho em que o E viu a lixeira
        g = grupos[i]
        idx = [k for k in range(g[0], g[1] + 1) if CORES_GARRA[_c[k]] == cor_de[i]]
        meio = estimado[i]
        if len(idx) >= MIN_VOTOS_COR:
            meio = y_fim - p_fim + (_p[idx[0]] + _p[idx[-1]]) / 2 + SENSOR_LATERAL_X_MM
        MEIO[slots[i]] = meio
        print("  LIXEIRA %d | y = %5d (meio medido %5d) | %-9s| F leu: %s | HSV: %s" % (
            i + 1, slots[i], meio, cor_de[i], votos[i], hsv[i]))
        if calibrando:
            if hsv[i] is not None:
                HSV_POR_COR[cor_de[i]] = hsv[i]
            f = _faixa_do_grupo(grupos[i], cor_de[i])
            if f is not None:
                FAIXA_POR_COR[cor_de[i]] = f
    if calibrando:
        print("")
        print("  ===== CALIBRACAO DO F: cole no HSV_F do garra_cores.py =====")
        print("  #           (h1,  h2,  s1,  s2,  v1,  v2)   mediana (h, s, v)")
        for cor in ORDEM_CALIBRACAO:
            if cor in FAIXA_POR_COR:
                print('      "%s": (%d, %d, %d, %d, %d, %d),   # %s' % (
                    (cor,) + FAIXA_POR_COR[cor] + (HSV_POR_COR.get(cor),)))
            else:
                print("      # %s: poucas leituras, nao deu para medir" % cor)
        print("  (depois da calibracao: CALIBRAR_LIXEIRAS = False no config.py)")
    limpar()                                     # libera para o resto da partida
    print("  Onde fica cada cor: " + ", ".join(
        ["%s y=%d" % (c, POR_COR[c]) for c in sorted(POR_COR, key=lambda c: POR_COR[c])]))


def sem_cor(y):
    """Lixeiras achadas cuja cor nao se sabe, da mais perto de y para a mais longe."""
    conhecidas = [POR_COR[c] for c in POR_COR]
    todas = ACHADAS if ACHADAS else list(SLOTS_Y)
    return sorted([s for s in todas if s not in conhecidas], key=lambda s: abs(s - y))

