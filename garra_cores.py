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
HSV_F = (
    # CALIBRADO 26/11 (calibrar_hsv.py, F de volta no lugar), lixeiras a ~1,5 cm. Mediana
    # medida em cada cor; as faixas tem um pouco de folga no V (partes mais escuras da arena).
    ("BRANCO", 0, 360, 0, 30, 45, 100),
    ("VERMELHO", 330, 15, 70, 100, 8, 100),     # (346, 88, 18)
    ("AMARELO", 35, 65, 50, 100, 15, 100),      # (50, 69, 34)
    ("VERDE", 155, 178, 65, 100, 11, 100),      # (165, 81, 15); o "nada" le (168..180, 51..66, 7)
    ("AZUL", 195, 220, 75, 100, 12, 100),       # (206, 91, 28)
    ("PRETO", 175, 205, 30, 60, 10, 22),
    ("MARROM", 322, 25, 19, 45, 2, 12),         # (10, 29, 5)
    ("MARROM", 170, 220, 5, 29, 10, 25),        # (valores antigos do marrom: outra luz)
    ("MARROM", 0, 360, 0, 15, 4, 14),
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
HSV_A = (
    # branco x preto pelo TOM e SATURACAO (o brilho muda com a distancia e trocava os dois):
    #   branco novo: S 8..11 (H ~205)   preto novo: H ~240, S ~36 (azulado escuro)
    ("BRANCO", 0, 360, 0, 19, 3, 100),
    ("PRETO", 200, 280, 20, 50, 1, 19),         # o vazio longe tem S 55..75
    ("VERMELHO", 330, 20, 75, 100, 3, 100),     # cubo: (350, 88, 10) - S alto separa do marrom
    ("AMARELO", 30, 70, 50, 100, 3, 100),
    ("VERDE", 140, 190, 55, 100, 3, 100),       # cubo: (150, 67, 8)
    ("AZUL", 191, 235, 70, 100, 3, 100),        # cubo: (220, 92, 18)
    ("MARROM", 0, 30, 21, 74, 1, 12),           # marrom novo (10, 24, 7); S abaixo do vermelho (75+)            # cubo: (10, 68, 4) e (10, 43, 1) - S abaixo do vermelho     # escuro: so H 0..30 e S 25..60 (o longe tem S 55..75 em H 180..300)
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
REFL_BRANCO_MIN = 21
REFL_PRETO_MIN = 1
AMB_PRETO_MAX = 1

# Limites F; None ate a primeira calibracao. O runtime usa reflexao apenas no A.
PB_POR_REFLEXAO_F = None
REFL_BRANCO_MIN_F = None
REFL_PRETO_MIN_F = None
AMB_PRETO_MAX_F = None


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
