#!/usr/bin/env python3
"""mapa_arena.py -- geometria da arena (Figura 1 do regulamento) e distancias.

Roda NO COMPUTADOR. Gera mapa_arena.json e imprime conferencias e tabelas.

ORIGEM DOS NUMEROS: medidos por mim nos pixels da Figura 1 (escala = 2840 mm / largura
da arena na imagem). Sao ESTIMATIVAS (+-5 mm): confirme com fita na arena real.
Eixos: origem no CENTRO da cidade; X cresce para a DIREITA da figura, Y para CIMA.
O lado "esquerdo" (X < 0) e usado como o lado da equipe; se a equipe ficar do outro
lado, a arena e simetrica por rotacao de 180 graus: (x, y) -> (-x, -y).
"""
import heapq
import json
import math
import os

PASSO = 300           # mm entre ruas (medido: ~301)
BLUE_X = 892          # linha azul (centro) em |x| (medido: ~892)
RED_Y = 734           # limite vermelho em |y| (medido: ~734, borda interna)
LARG_LINHA = 20       # regulamento
XS = [-750, -450, -150, 150, 450, 750]      # ruas verticais
YS = [-600, -300, 0, 300, 600]              # ruas horizontais
CELULAS_X = [-600, -300, 0, 300, 600]       # centros das 5 colunas de celulas
CELULAS_Y = [-450, -150, 150, 450]          # centros das 4 linhas de celulas
PLATAFORMAS_Y = [-520, -260, 0, 260, 520]   # 5 slots do Ecoponto (160 mm + 100 mm de vao)
PLATAFORMA_X = -1328                        # centro dos slots no Ecoponto esquerdo
VERDE_X = (-1181, -907)                     # area livre (verde) esquerda
AMARELO_X = (-1401, -1184)                  # Ecoponto esquerdo
VEL_MM_S = 140                              # [SUPOSICAO] 260 deg/s com roda de ~62 mm


def construir():
    nos = {}
    for i, x in enumerate(XS):
        for j, y in enumerate(YS):
            nos["I%d%d" % (i, j)] = (x, y)
    entradas = {}
    for j, y in enumerate(YS):
        entradas["EL%d" % j] = (-BLUE_X, y)        # entrada pela linha azul esquerda
        entradas["ER%d" % j] = (BLUE_X, y)
    ruas = []                                      # (a, b, comprimento, tipo)
    for j in range(len(YS)):
        for i in range(len(XS) - 1):
            ruas.append(("I%d%d" % (i, j), "I%d%d" % (i + 1, j), PASSO, "H"))
        ruas.append(("EL%d" % j, "I0%d" % j, BLUE_X - 750, "H"))
        ruas.append(("I5%d" % j, "ER%d" % j, BLUE_X - 750, "H"))
    for i in range(len(XS)):
        for j in range(len(YS) - 1):
            ruas.append(("I%d%d" % (i, j), "I%d%d" % (i, j + 1), PASSO, "V"))
    # casas cinza (pontos medios das ruas internas)
    cinza = {}
    for j, y in enumerate(YS):
        for i, x in enumerate(CELULAS_X):
            cinza["H%d%d" % (i, j)] = (x, y)               # em rua horizontal
    for i, x in enumerate(XS):
        for j, y in enumerate(CELULAS_Y):
            cinza["V%d%d" % (i, j)] = (x, y)               # em rua vertical
    marrom = {"M%d%d" % (i, j): (x, y) for i, x in enumerate(CELULAS_X) for j, y in enumerate(CELULAS_Y)}
    return nos, entradas, ruas, cinza, marrom


def rotulos_esq():
    """Nomes das casas da equipe da ESQUERDA (texto de pe na Figura 1). A equipe da
    direita usa os mesmos nomes na arena girada 180 graus: (x, y) -> (-x, -y).
    Lido das Figuras 1 e do zoom: A/B nas ruas horizontais (1 em baixo, 5 em cima),
    C no centro (C1 em y=-600, C2 em y=-300, C3 no centro exato, compartilhada),
    D..G nas ruas verticais (D = linha de cima, G = linha de baixo; 1..3 da esquerda)."""
    r = {}
    for k in range(1, 6):
        r["A%d" % k] = (-600, -600 + 300 * (k - 1))
        r["B%d" % k] = (-300, -600 + 300 * (k - 1))
    r["C1"], r["C2"], r["C3"] = (0, -600), (0, -300), (0, 0)
    for letra, y in (("D", 450), ("E", 150), ("F", -150), ("G", -450)):
        for n in range(1, 4):
            r["%s%d" % (letra, n)] = (-750 + 300 * (n - 1), y)
    marrom = {}
    for k in range(1, 5):
        marrom["X%d" % k] = (-600, -450 + 300 * (k - 1))
        marrom["Y%d" % k] = (-300, -450 + 300 * (k - 1))
    marrom["Z1"], marrom["Z2"] = (0, -450), (0, -150)
    return r, marrom


def vizinhos(nos, entradas, ruas):
    pos = dict(nos)
    pos.update(entradas)
    adj = {n: [] for n in pos}
    for a, b, c, t in ruas:
        adj[a].append((b, c))
        adj[b].append((a, c))
    return pos, adj


def dist_estados(pos, adj, origem):
    """Dijkstra com estado (no, rumo): custo (comprimento, curvas)."""
    def rumo(a, b):
        dx, dy = pos[b][0] - pos[a][0], pos[b][1] - pos[a][1]
        return (1 if dx > 0 else -1, 0) if abs(dx) > abs(dy) else (0, 1 if dy > 0 else -1)
    fila = [(0, 0, origem, None)]
    melhor = {}
    while fila:
        c, t, n, r = heapq.heappop(fila)
        if (n, r) in melhor:
            continue
        melhor[(n, r)] = (c, t)
        for m, comp in adj[n]:
            r2 = rumo(n, m)
            heapq.heappush(fila, (c + comp, t + (1 if (r is not None and r2 != r) else 0), m, r2))
    return melhor


def dist_ate_casa(pos, adj, ruas, entrada, nome_casa, ponto):
    """Menor (comprimento, curvas) de uma entrada ate o centro de uma casa cinza,
    chegando por um dos dois cruzamentos do segmento onde ela esta (conta a curva
    final de entrar na rua da casa)."""
    estados = dist_estados(pos, adj, entrada)
    x, y = ponto
    melhor = None
    for a, b, comp, tipo in ruas:
        (ax, ay), (bx, by) = pos[a], pos[b]
        if not (min(ax, bx) - 1 <= x <= max(ax, bx) + 1 and min(ay, by) - 1 <= y <= max(ay, by) + 1):
            continue
        for no in (a, b):
            dx, dy = x - pos[no][0], y - pos[no][1]
            rf = (1 if dx > 0 else -1, 0) if abs(dx) > abs(dy) else (0, 1 if dy > 0 else -1)
            for (n, r), (c, t) in estados.items():
                if n != no:
                    continue
                cand = (c + math.hypot(dx, dy), t + (1 if (r is not None and r != rf) else 0))
                if melhor is None or cand < melhor:
                    melhor = cand
    return melhor


def main():
    nos, entradas, ruas, cinza, marrom = construir()
    pos, adj = vizinhos(nos, entradas, ruas)

    # ---- conferencias contra o regulamento
    assert len(nos) == 30, len(nos)
    assert len(cinza) == 49, len(cinza)        # 25 em ruas horizontais + 24 em verticais
    assert len(marrom) == 20, len(marrom)      # 10 por lado (X1-4, Y1-4, Z1-2) x 2
    meio = [c for c in cinza.values() if c[0] < 0]
    print("Conferencias: 30 cruzamentos, 49 casas cinza, 20 casas marrons OK")
    print("Casas cinza so do lado esquerdo (x<0): %d | centro (x=0): %d | lado direito: %d" % (
        len(meio), sum(1 for c in cinza.values() if c[0] == 0), sum(1 for c in cinza.values() if c[0] > 0)))
    print("Plataformas: espaco entre slots = %d mm (regulamento: 160 + 100 = 260)" % (PLATAFORMAS_Y[1] - PLATAFORMAS_Y[0]))
    print("Entrada da cidade (linha azul) ate o 1o cruzamento: %d mm; ate a plataforma: ~%d mm em X" % (
        BLUE_X - 750, abs(PLATAFORMA_X) - BLUE_X))

    rot, rot_marrom = rotulos_esq()
    assert len(rot) == 25 and len(rot_marrom) == 10
    assert all(p in cinza.values() for p in rot.values()), "rotulo fora das casas cinza"
    assert all(p in marrom.values() for p in rot_marrom.values()), "rotulo marrom fora das casas"
    giradas = {(-x, -y) for (x, y) in rot.values()}
    todas = set(rot.values()) | giradas
    assert todas == set(cinza.values()) and len(todas) == 49, "rotacao de 180 graus nao cobre as 49 casas"
    assert set(rot.values()) & giradas == {(0, 0)}, "so a C3 (centro) deve ser compartilhada"
    print("Rotulos da equipe esquerda: 25 casas cinza + 10 marrons; a copia girada 180 graus cobre as outras 24; so a C3 e compartilhada. OK")

    linhas = []
    for nome, p in rot.items():
        melhor = None
        for e in ("EL0", "EL1", "EL2", "EL3", "EL4"):
            d = dist_ate_casa(pos, adj, ruas, e, nome, p)
            if d and (melhor is None or d < melhor[0]):
                melhor = (d, e)
        (comp, curvas), entrada = melhor
        linhas.append((comp, curvas, nome, p, entrada))
    linhas.sort()
    print("Casas da equipe esquerda, da mais perto para a mais longe (entrada pela linha azul esquerda):")
    print("%-5s %-14s %-6s %-7s %-6s" % ("casa", "posicao (x,y)", "mm", "curvas", "ida (s)"))
    for comp, curvas, nome, p, e in linhas:
        print("%-5s %-14s %-6d %-7d %-6.1f  (entra por %s)" % (nome, str(p), comp, curvas, comp / VEL_MM_S, e))
    compr = [l[0] for l in linhas]
    print("Equipe esquerda: %d casas | distancia media %d mm | maior %d mm" % (
        len(linhas), sum(compr) / len(compr), max(compr)))

    dados = {
        "aviso": "ESTIMADO da Figura 1 (+-5 mm). Confirmar na arena real. Origem = centro da cidade; X para a direita, Y para cima; lado da equipe: x<0 (rotacione 180 graus se estiver do outro lado).",
        "passo_mm": PASSO, "largura_linha_mm": LARG_LINHA,
        "linha_azul_x_mm": [-BLUE_X, BLUE_X], "limite_vermelho_y_mm": [-RED_Y, RED_Y],
        "cruzamentos": nos, "entradas_pela_linha_azul": entradas,
        "ruas": [{"a": a, "b": b, "comprimento_mm": c, "tipo": t} for a, b, c, t in ruas],
        "casas_cinza": cinza, "casas_marrons_obstaculo": marrom,
        "rotulos_equipe_esquerda": {k: list(v) for k, v in rotulos_esq()[0].items()},
        "rotulos_marrons_equipe_esquerda": {k: list(v) for k, v in rotulos_esq()[1].items()},
        "nota_rotulos": "Equipe da direita: mesmos nomes com (x,y) -> (-x,-y). Unica casa compartilhada: C3 (0,0).",
        "ecoponto_esquerdo": {"area_amarela_x_mm": list(AMARELO_X), "area_verde_x_mm": list(VERDE_X),
                              "plataformas_slots_y_mm": PLATAFORMAS_Y, "plataformas_x_mm": PLATAFORMA_X},
    }
    caminho = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mapa_arena.json")
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=1)
    print("\nGravado:", caminho)


if __name__ == "__main__":
    main()
