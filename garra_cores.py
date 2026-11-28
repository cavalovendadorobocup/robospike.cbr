# garra_cores.py -- calibracao dos sensores de cor do HubGripper.
#   A (porta A): frente, fixo, le o cubo antes de pegar e a lixeira na entrega.
#   F (porta F): lateral esquerda, le as lixeiras na rota e os cubos das transversais.

# Codigo = posicao na lista (igual ao CORES_GARRA do cores.py, no HubDrive).
CORES = ("NADA", "BRANCO", "VERMELHO", "AMARELO", "VERDE", "AZUL", "INCERTA", "MARROM", "PRETO")

# Tabelas: (nome, h_min, h_max, s_min, s_max, v_min, v_max); quando h_min > h_max a
# faixa passa pelo 0. A primeira que bate e a cor; nenhuma = NADA.

# F (lateral), medido NA COMPETICAO:
#   azul (207..208, 87..88, 41)   verde (165, 75, 30)       vermelho (343..345, 75..77, 31)
#   amarelo (53..55, 56..57, 29)  preto (190..192, 37..45, 13)
#   branco (210..214, 19..20, 66..67)   marrom (180..210, 13, 14)
#   sem nada: (168..180, 51..66, 7)
# Lixeiras na distancia da rota (E = 40 mm), medido na arena:
#   vermelha (330..340, 43..49, 13)   verde (166..170, 68..70, 14..15)
#   preta (180..192, 39..51, 10..11) e as vezes (180, 49..52, 8)
#   sem nada: (168..190, 51..66, 7) -> o verde so se separa pelo V (14 x 7)
# CALIBRADO NA MAO em 24/11 (calibrar_hsv.py), lixeiras a ~1,5 cm, deslizando ao longo:
#   verde (165, 64, 10)   marrom (10, 0, 8)   azul (210, 81, 15)
#   amarelo (32, 70, 46)  vermelho (349, 83, 29)
# RECALIBRADO 24/11 de manha (outra luz): verde (165, 72..75, 18..28)  marrom (180, 15..22, 13)
#   azul (205, 86, 30) (208, 90, 67) (199, 77, 15)  amarelo (52, 62, 42) (53, 59, 35)
#   vermelho (346, 70, 24)  lixeira PRETA / nada do lado: (180, 57, 7) -> le "nada"
# Cada faixa junta a lixeira medida agora com o que ja valia (cubos das transversais).
# RECALIBRADO 27/11 (calibracao do F) -- antes: vermelho (325, 20, 40, 100, 6, 100)
#   amarelo (35, 65, 45, 100, 15, 100)  verde (155, 178, 52, 100, 11, 100)
#   azul (195, 220, 55, 100, 12, 100)   marrom (322, 25, 19, 45, 2, 12)
HSV_F = (
    ("BRANCO",   0,   360,  0,  12,  60, 100),
    # V minimos baixados 27/11: na passagem (E = 40) o F leu amarelo (49, 70, 33..34),
    # verde (161, 78, 13..14) e vermelho (345, 89, 21..35) -> com 38/21/21 o amarelo e o verde davam NADA
    # 27/11 tarde: passagem leu azul (204, 90, 5..7), vermelho (343, 90, 2..4), verde (162, 78, 4..7),
    # amarelo (49, 69, 20..25); o vazio le V 0..1 -> V minimo 3 (amarelo 15)
    ("VERMELHO", 336, 353, 78, 100, 2, 100),    # (344, 89, 25). 28/11: V min 3 -> 2: a lixeira
                                                # vermelha leu (345..348, 81..91, 2) = NADA
    ("AMARELO", 40, 58, 59, 100, 8, 100),       # (49, 70, 44). 28/11: V min 15 -> 8: a lixeira
                                                # amarela leu (44..51, 67..72, 10..14) = NADA e o
                                                # robo achou que era a PRETA (por eliminacao)
    ("VERDE", 155, 171, 70, 100, 3, 100),       # (163, 80, 25); o "nada" le (168..180, 51..66, 7)
    ("AZUL", 199, 216, 82, 100, 3, 100),        # (207, 92, 36)
    # 28/11: na passagem a lixeira PRETA leu (180..210, 26, 7) e a MARROM (345..10, 19..26, 14..17):
    # as duas davam NADA. PRETO: H ate 215, S 20..50 (o "nada" le S 51+), V a partir de 5.
    ("PRETO", 175, 215, 20, 50, 5, 22),
    ("MARROM", 322, 18, 12, 49, 3, 20),         # (10, 39, 4) e (10, 22, 15); V minimo 3: a borda da amarela
                                                # leu (10, 43, 1) e virou MARROM (10 votos)
)
# Preto bem escuro (V 8..9) e quase igual ao "nada" (V 7): so vale se o E ve
# alguma coisa do lado (lixeira ou cubo perto).
PRETO_ESCURO = (172, 205, 30, 58, 8, 9)
ESCURO_V = 15                  # verde/marrom mais escuros que isso so valem com o E perto
E_PERTO_MM = 120               # o E ve a lixeira/cubo do lado (sem nada ele marca 2000)

# A (frente), medido NA COMPETICAO com o cubo perto (posicao de ler):
#   azul (204..208, 89, 10)   verde (160..170, 78..82, 5)   vermelho (356, 88, 5)
#   amarelo (45, 76, 13)      branco (240, 9, 10)            marrom (10, 43, 1)
#   preto (10, 0, 2) na maioria; tambem (10, 0, 5) (240, 13, 7) (300, 19, 4) (240, 19, 4)
# Longe (sem cubo): V 0 ou 1 com H e S quaisquer -> NADA.
# Preto x branco: os dois tem pouca cor (S baixo); o branco perto le V 10, o preto ate 7.
# CALIBRADO 24/11 (calibrar_cubos.py), cubo na frente do A:
#   vermelho (350, 88, 10)  amarelo (40, 82, 15)  verde (150, 67, 8)  azul (220, 92, 18)
#   marrom (10, 68, 4)
# RECALIBRADO 24/11 de manha (cubos novos, outra luz), cubo a ~1 cm do A:
#   branco (210, 9, 36) (204, 11, 68)  verde (158, 81, 21)  azul (208, 90, 15)
#   amarelo (48, 75, 29)  vermelho (348, 91, 8)  marrom (10, 32, 5) (10, 43, 1)
#   PRETO NOVO (240, 36, 1): quase nao reflete (V 1, como o vazio) -> separa pelo H e S
#   vazio: V 0 (H e S quaisquer)
# RECALIBRADO 27/11 (calibrar_cubos.py):
#   verde (160, 66, 2) e (150, 64, 1) -> este com V 1 = igual ao vazio (cubo longe demais)
#   azul (224, 88, 2) (220, 93, 15)   amarelo (40, 78, 7) v 2..18, (46, 75, 8)
#   vermelho (342, 91, 4) (348, 91, 2)
#   -> o amarelo agora le V 7..8: o V minimo dele desceu de 13 para 3 (com 13 lia NADA)
# CALIBRADO 28/11 (calibrar_cubos.py), medianas: branco (208, 11, 53)  vermelho (348, 91, 10)
#   amarelo (50, 75, 33)  verde (158, 78, 13)  azul (208, 91, 22)  marrom (10, 36, 7)
#   -> todas as cores cabem nas faixas abaixo, MENOS o branco: com S ate 10 ele lia NADA
#   (= INCERTA, o cubo branco da A4). Branco: S ate 18 e V a partir de 30 (a calibracao
#   sugeriu V 18, mas assim 29 leituras do cubo sem cor/preto viravam BRANCO).
HSV_A = (
    ("BRANCO",   0,   360,  0,  18,  30, 100),  # brilho alto + saturacao baixa = so branco real
    ("PRETO",    180, 290,  15, 65,  1,  5),    # preto real tem tom azulado escuro (ex: 240, 36, 1) e V <= 5
    # 28/11: era (325, 25, 40..): o MARROM (10, 43..68, 1..5) caia aqui antes de chegar na
    # linha dele e ia para a lixeira VERMELHA. Vermelho medido: H 342..356, S 85..93.
    ("VERMELHO", 325, 5,    75, 100, 1,  100),
    ("AMARELO",  30,  70,   45, 100, 3,  100),
    ("VERDE",    140, 190,  48, 100, 2,  100),
    ("AZUL",     191, 235,  60, 100, 2,  100),
    ("MARROM",   0,   45,   15, 74,  2,  12),
)


def classificar(hsv, tabela):
    """Nome da cor de uma leitura HSV pela tabela; nenhuma = NADA."""
    for nome, h_min, h_max, s_min, s_max, v_min, v_max in tabela:
        if h_min <= h_max:
            bate = h_min <= hsv.h <= h_max
        else:
            bate = hsv.h >= h_min or hsv.h <= h_max
        if bate and s_min <= hsv.s <= s_max and v_min <= hsv.v <= v_max:
            return nome
    return "NADA"


def cor_frente(hsv):
    return classificar(hsv, HSV_A)


# PRETO, BRANCO e VAZIO no sensor A: as cores (e o branco, quando o HSV ve) continuam pelo
# HSV_A, como sempre. SO quando o HSV deu NADA ou PRETO, o garra_servidor mede a luz
# DEPOIS, separado do HSV (misturar os modos do sensor estragava a leitura das cores):
#   reflexao >= REFL_BRANCO_MIN -> BRANCO
#   reflexao >= REFL_PRETO_MIN E luz ambiente <= AMB_PRETO_MAX -> PRETO (as DUAS tem de
#   concordar: o preto reflete um pouco e tapa a luz da sala; assim nao agarra o vento)
#   senao -> NADA (vazio)
# Medido 26/11 (cada modo separado): vazio refl 0 / amb 2; preto refl 2 / amb 0;
# branco refl 40..50 / amb 0..1.
PB_POR_REFLEXAO = True
REFL_BRANCO_MIN = 25       # 28/11: era 999 (desligado). Na arena o cubo BRANCO leu INCERTA 3 vezes
                           # pelo HSV (A4): pela reflexao o branco da 40..50 (preto 1..4, vazio 0)
REFL_BRANCO_MAX = 999
REFL_PRETO_MIN = 1         # no teste: preto deu 1..4 (vazio deu 0)
REFL_PRETO_MAX = 8         # margem de seguranca acima do 4
AMB_PRETO_MAX = 0.5        # no teste: preto tapou a luz para 0.0..0.2 (vazio deu > 1.0)


# Limites F; None ate a primeira calibracao. O runtime usa reflexao apenas no A.
PB_POR_REFLEXAO_F = True
REFL_BRANCO_MIN_F = 24
REFL_BRANCO_MAX_F = 100
REFL_PRETO_MIN_F = 1
AMB_PRETO_MAX_F = 0



def cor_lado(hsv, dist_mm=2000):
    """Cor do F; dist_mm = o que o E mede (para o preto bem escuro)."""
    cor = classificar(hsv, HSV_F)
    if cor in ("VERDE", "MARROM") and hsv.v < ESCURO_V and dist_mm > E_PERTO_MM:
        return "NADA"                            # escuro sem nada do lado: e o vazio, nao cor
    if cor == "NADA" and dist_mm <= E_PERTO_MM:
        h1, h2, s1, s2, v1, v2 = PRETO_ESCURO
        if h1 <= hsv.h <= h2 and s1 <= hsv.s <= s2 and v1 <= hsv.v <= v2:
            return "PRETO"
    return cor
