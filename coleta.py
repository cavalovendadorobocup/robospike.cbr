# coleta.py -- coleta dos cubos na cidade, depois da rota do Ecoponto.
#
# Para cada rua (comecando pela rua entre o vermelho e o X4):
#   1. IDA: esquadra na linha azul (1a vez: PRIMEIRO PONTO do rumo; depois so a posicao e
#      metade da deriva) e anda RETO pela rua, com A e B segurando a linha preta no meio.
#      Antes de cada casa o sensor A (frente) le a cor:
#      - cubo: pega, anda AVANCO_DEPOIS_PEGAR_MM, gira 180 e vai entregar (PEGAR_DOIS =
#        True: segue procurando outro e empilha);
#      Branco/sem lixeira/incerto: sinaliza e nao mexe (a rua fica bloqueada).
#      Vai ate X_LIMITE (antes do Y1), parando antes da 1a casa que nao visita.
#   2. VOLTA: gira 180 (sensores E/F da lateral apontam para as transversais) e
#      para em cada transversal; se o E ve cubo:
#      - garra vazia: gira 90 e pega (cubo de transversal nao e empilhado);
#      - garra com cubo: ANOTA onde ele esta e segue para as lixeiras;
#      - BRANCO na transversal do lado ou do outro lado da rua: ABANDONA (nao arrisca bater).
#   3. Com cubo no fim da rua: entrega (tudo e entregue antes de voltar para a
#      cidade). Depois volta na rua so para buscar os anotados, um por viagem.
#      No verde, anda de lado ate a proxima rua. Faz as 5 ruas, ate o outro vermelho.
#   CUBO REPOSTO (caiu/errou a lixeira: o juiz o devolve a casa de onde saiu): voltando pela
#      rua, o A confere cada casa de onde ja pegou; reposto = pega e entrega UMA vez; reposto
#      de novo = nao tenta mais e para antes dele (nao atropela).
# Entrega: vai direto na lixeira da cor (contada na rota). Pilha de 2 cores:
# solta na lixeira do cubo de baixo, pega de volta o de cima e leva na dele.
# Andar de lado SO na area verde (na cidade derruba os cubos).

import gc

from pybricks.tools import wait, StopWatch

from config import *
from comum import ParadaSegura, norm180
from cores import CORES_CUBO

FICA = ("BRANCO", "INCERTA", "ABANDONADO")   # cubos que o robo nao pega (na revisao: nem le)
import garra_link as garra
import lixeiras

LESTE, SUL, OESTE, NORTE = 0, 1, 2, 3          # LESTE = para dentro da cidade
NOMES_DIR = ("LESTE", "SUL", "OESTE", "NORTE")
_FRENTE = ((1, 0), (0, -1), (-1, 0), (0, 1))
_DIREITA = ((0, -1), (-1, 0), (0, 1), (1, 0))


class Pose:
    def __init__(self, x, y, d):
        self.x = x
        self.y = y
        self.d = d
        self.desvio = 0          # quanto ja deslizou para a esquerda ao entrar na cidade


def mover(robo, pose, x, y):
    """Vai ate (x, y) num so eixo, sem girar: reto (frente/re) ou de lado."""
    dx = x - pose.x
    dy = y - pose.y
    if abs(dx) > 0.5 and abs(dy) > 0.5:
        raise ParadaSegura("movimento em diagonal (erro do roteiro)")
    frente = dx * _FRENTE[pose.d][0] + dy * _FRENTE[pose.d][1]
    direita = dx * _DIREITA[pose.d][0] + dy * _DIREITA[pose.d][1]
    if abs(frente) > 0.5:
        na_rua = (pose.d in (0, 2) and pose.y in RUAS_COLETA and x > X_LINHA_AZUL and
                  pose.x >= X_LINHA_AZUL - DIST_SENSOR_CENTRO_MM - 5) or \
                 (pose.d in (1, 3) and pose.x in TRANSVERSAIS_X)
        guia = None
        if GUIAR_CRUZAMENTOS and pose.d in (0, 2) and pose.y in RUAS_COLETA \
                and max(pose.x, x) > X_LINHA_AZUL:
            sentido = _FRENTE[pose.d][0]
            x0 = pose.x

            def guia(andou):
                """Os dois sensores no preto: cruzamento. Devolve quanto somar ao que
                falta andar (negativo = ja andou mais do que achava)."""
                estimado = x0 + sentido * (andou + DIST_SENSOR_CENTRO_MM)
                linha = min(LINHAS_VERTICAIS_X, key=lambda lx: abs(lx - estimado))
                real = linha - sentido * MEIA_LINHA_MM       # o sensor ve a borda de entrada
                erro = (real - estimado) * sentido               # > 0: andou mais que achava
                if abs(erro) > TOL_CRUZAMENTO_MM:
                    return 0
                print("  (cruzamento x=%d: corrige %+.0f mm)" % (linha, -erro))
                return -erro
        cor_guia = "PRETO"
        if GUIAR_AZUL_NA_VOLTA and pose.d == OESTE \
                and min(pose.x, x) < X_LINHA_AZUL < max(pose.x, x):
            # atravessando a linha azul: ela esta num x conhecido -> corrige quanto falta
            # (se as rodas patinaram empurrando alguma coisa, a conta das rodas erra)
            sentido_az = _FRENTE[pose.d][0]
            x0_az = pose.x
            cor_guia = "AZUL"

            def guia(andou):
                estimado = x0_az + sentido_az * (andou + DIST_SENSOR_CENTRO_MM)
                real = X_LINHA_AZUL - sentido_az * MEIA_LINHA_MM
                erro = (real - estimado) * sentido_az
                if abs(erro) > TOL_AZUL_MM:
                    return 0
                print("  (linha azul: corrige %+.0f mm)" % (-erro))
                return -erro
        robo.reta(frente, None, SEGUIR_LINHA_NA_RUA and na_rua, guia, cor_guia)
    elif abs(direita) > 0.5:
        garra.segura(robo)
        if pose.d in (0, 2) and pose.x <= X_GIRO + 1 and abs(dy) > LATERAL_MAX_MM:
            _de_lado_pelo_verde(robo, pose, y)
            return
        robo.lateral(direita)
    pose.x = x
    pose.y = y


def _de_lado_pelo_verde(robo, pose, y):
    """Na area verde, para ir longe para o lado: andar de lado escorrega muito (o
    robo para fora da lixeira). Entao gira 90, anda RETO (as rodas nao escorregam) e
    gira de volta. Perto das pontas (|y| > Y_FRENTE_MAX) o resto e de lado, porque
    virado para la a garra alcancaria o vermelho."""
    d0 = pose.d
    y0 = pose.y
    a = max(-Y_FRENTE_MAX, min(Y_FRENTE_MAX, y0))
    b = max(-Y_FRENTE_MAX, min(Y_FRENTE_MAX, y))
    if a != y0:                                   # sai da ponta de lado (pouco)
        robo.lateral((a - y0) * _DIREITA[d0][1])
        pose.y = a
    if abs(b - a) > 0.5:
        girar_para(robo, pose, NORTE if b > a else SUL)
        robo.reta(abs(b - a))
        pose.y = b
        girar_para(robo, pose, d0)
    if b != y:                                    # entra na ponta de lado (pouco)
        robo.lateral((y - b) * _DIREITA[pose.d][1])
        pose.y = y


_RUMO_LESTE = [None]      # rumo (IMU) do Leste da ARENA: os giros miram nele + 90 x d
_PRIMEIRO_PONTO = [False]  # o rumo da arena ja foi fixado no 1o esquadro da linha azul


def girar_para(robo, pose, d):
    """Gira para a direcao d. O angulo final e o da ARENA (rumo do Leste + 90 x d), nao
    o rumo da rua (que o esquadro no azul acerta so para andar nela): assim um esquadro
    um pouco torto nao vai passando para os giros seguintes."""
    delta = (d - pose.d) % 4
    if delta == 0:
        if _RUMO_LESTE[0] is not None and GIRAR_PELA_ARENA:
            alvo = _RUMO_LESTE[0] + 90 * d
            if abs(norm180(alvo - robo.alvo)) > 0.3:
                robo.alvo = alvo
                robo.alinhar_fino(25, parar_no_vermelho=False)
        return
    garra.segura(robo)
    graus = (0, 90, 180, -90)[delta]
    if delta == 2 and pose.d in (LESTE, OESTE):
        # 180: a garra (20 cm) passa pelo lado de DENTRO da cidade, longe do vermelho
        # (na rua de cima o vermelho fica a 13 cm: girando para la, bate na borda)
        vermelho_em_cima = pose.y >= 0
        direita_passa_por_baixo = (pose.d == LESTE)   # virado para Leste, a direita e o Sul
        graus = 180 if direita_passa_por_baixo == vermelho_em_cima else -180
    if _RUMO_LESTE[0] is not None and GIRAR_PELA_ARENA:
        alvo = _RUMO_LESTE[0] + 90 * d
        graus += norm180(alvo - (robo.alvo + graus))   # termina no rumo da arena
    robo.girar(graus)
    pose.d = d


def _passada_esquadro(robo, vel):
    """Anda devagar para a linha azul; cada lado para quando o SEU sensor (A esq,
    B dir) sai do verde e entra no azul. Devolve True se os dois acharam."""
    frentes = (robo.m_diant_esq, robo.m_diant_dir)
    ini = [frentes[0].angle(), frentes[1].angle()]
    saiu = [False, False]                        # ja viu o VERDE (antes da linha azul)
    fora = [0, 0]
    cont = [0, 0]
    ok = [False, False]
    rumo_ini = robo.rumo()
    robo.rodar(vel, vel)
    cron = StopWatch()
    while not (ok[0] and ok[1]):
        a, b = robo.ler_ab()
        if "VERMELHO" in (a, b):
            robo.freiar()
            raise ParadaSegura("vermelho no esquadro")
        if abs(norm180(robo.rumo() - rumo_ini)) > ESQUADRO_GIRO_MAX_GRAUS:
            robo.freiar()
            print("  !! esquadro: girou > %d graus" % ESQUADRO_GIRO_MAX_GRAUS)
            return False
        for i in range(2):
            if ok[i]:
                continue
            c = (a, b)[i]
            if not saiu[i]:
                fora[i] = fora[i] + 1 if c != "AZUL" else 0
                saiu[i] = c == "VERDE" or fora[i] >= 4      # borda verde;azul
                cont[i] = 0
            else:
                cont[i] = cont[i] + 1 if c == "AZUL" else 0
                if cont[i] >= 2:
                    ok[i] = True
                    if i == 0:
                        robo.freiar_lado_esq()
                    else:
                        robo.freiar_lado_dir()
                    continue
            if abs(frentes[i].angle() - ini[i]) > LIMITE_ESQUADRO_GRAUS or \
                    cron.time() > TIMEOUT_ESQUADRO_MS:
                robo.freiar()
                print("  !! esquadro: o sensor %s nao achou o azul" % "AB"[i])
                return False
        wait(CICLO_MOVIMENTO_MS)
    robo.freiar()
    wait(ASSENTAR_MS)
    return True


def esquadrar_na_azul(robo, pose):
    """Antes de entrar na cidade: PARA antes da linha azul e esquadra nela com o A e
    o B (cada lado anda ate o seu sensor entrar no azul). Faz duas passadas (a 2a
    devagar). O rumo medido ali vira o rumo de toda a rua (o robo segue ele reto)."""
    if not ALINHAR_NA_AZUL or pose.d != LESTE:
        return False
    mover(robo, pose, X_LINHA_AZUL - DIST_SENSOR_CENTRO_MM - FOLGA_AZUL_MM, pose.y)
    robo.freiar()
    wait(ASSENTAR_MS)
    for _ in range(3):                           # sensores ja em cima do azul: volta um pouco
        a, b = robo.ler_ab()
        if a != "AZUL" and b != "AZUL":
            break
        print("  esquadro: sensor ja no azul: volta %d mm" % RECUO_ESQUADRO_MM)
        robo.reta(-RECUO_ESQUADRO_MM)
    alvo_antes = robo.alvo
    rumos = []
    for vel in (VEL_ESQUADRO, VEL_ESQUADRO_FINO):
        if rumos:                                # 2a passada: volta reto (rumo da 1a) e repete
            robo.alvo = rumos[-1]
            robo.reiniciar_pid()
            robo.reta(-RECUO_ESQUADRO_MM)
        if not _passada_esquadro(robo, vel):
            break
        rumos.append(robo.rumo())
    if not rumos:
        robo.alvo = alvo_antes
        robo.alinhar_fino(25)
        return False
    corr = norm180(rumos[-1] - alvo_antes)
    if abs(corr) > ESQUADRO_MAX_CORRECAO_GRAUS:
        print("  !! esquadro mediu %.1f graus: estranho, nao corrige" % corr)
        robo.alvo = alvo_antes
        robo.alinhar_fino(25)
        return False
    if len(rumos) == 2 and abs(norm180(rumos[1] - rumos[0])) > 3:
        print("  (passadas %.1f e %.1f: vale a 2a)" % (
            norm180(rumos[0] - alvo_antes), corr))
    # PRIMEIRO PONTO: o 1o esquadro confiavel na linha azul fixa o rumo da arena; os outros
    # acertam a POSICAO e corrigem so METADE da deriva do giroscopio (se forem confiaveis)
    duplo = len(rumos) == 2 and abs(norm180(rumos[1] - rumos[0])) <= ESQUADRO_PASSADAS_IGUAIS
    confiavel = duplo and abs(corr) <= ESQUADRO_CONFIAVEL_GRAUS
    if (not _PRIMEIRO_PONTO[0] and confiavel) or (ZERAR_RUMO_NO_ESQUADRO and duplo):
        # ZERA o rumo da arena aqui: as 2 passadas bateram = a borda e a referencia
        _PRIMEIRO_PONTO[0] = True
        _RUMO_LESTE[0] = rumos[-1]
        robo.alvo = rumos[-1]
        print("  ZEROU O RUMO na linha azul (%+.1f)" % corr)
    else:
        # METADE do que mediu: um esquadro so erra ~1,5 grau para cada lado (28/11: zerando
        # o rumo inteiro ele pulou -1,8 e +1,3 na mesma rua); metade + metade acompanha a
        # deriva. 2 passadas iguais valem ate 20 graus (sem o teto de 4 que deixava fugir)
        f = ESQUADRO_DERIVA_FILTRO if (duplo or abs(corr) <= ESQUADRO_CONFIAVEL_GRAUS) else 0.0
        if _RUMO_LESTE[0] is not None:
            _RUMO_LESTE[0] += f * corr
        robo.alvo = alvo_antes + f * corr
        print("  rumo da arena %+.1f (metade do esquadro)" % (f * corr))
    robo.alinhar_fino(25, parar_no_vermelho=False)
    falta = DESVIO_ESQUERDA_MM - pose.desvio
    if abs(falta) >= 1:
        robo.lateral(-falta)
        pose.desvio = DESVIO_ESQUERDA_MM
    pose.x = X_LINHA_AZUL - DIST_SENSOR_CENTRO_MM
    robo.reiniciar_pid()
    print("  esquadrou na azul (%d passadas): %+.1f graus" % (len(rumos), corr))
    return True


def fim_da_rua(rua):
    """Ate onde o robo anda na rua: X_LIMITE, mas parando com a ponta da garra a
    FOLGA_CUBO_MM da primeira casa que ele NAO visita (do adversario), para nunca
    passar por cima de um cubo sem ter lido."""
    fim = X_LIMITE
    for cx in CASAS_TODAS_X:
        if nome_casa(cx, rua) == "?":
            fim = min(fim, cx - 25 - FOLGA_CUBO_MM - ALCANCE_FRENTE_MM)
            break
    return fim


def procurar_na_frente(robo, pose, max_mm):
    """O A nao viu nada onde o cubo deveria estar: avanca DEVAGAR ate o A ver alguma
    coisa (ou andar max_mm). Para antes de encostar. Devolve quanto andou."""
    robo.reiniciar_pid()
    ini = robo.progresso_mm()
    andou = 0
    while andou < max_mm:
        if garra.a_ve_algo(robo):
            break
        robo.avancar_ciclo(-VEL_PROCURA_CUBO)
        wait(CICLO_MOVIMENTO_MS)
        andou = robo.progresso_mm() - ini
    robo.freiar()
    wait(ASSENTAR_MS)
    andou = robo.progresso_mm() - ini
    pose.x += _FRENTE[pose.d][0] * andou
    pose.y += _FRENTE[pose.d][1] * andou
    return andou


def assentar_na_linha(robo):
    """Na rua, depois de andar de lado (as rodas escorregam): a linha preta deve ficar
    NO MEIO do A e do B. Se um deles esta em cima dela, desliza devagar ate o sensor sair
    da linha e, sem parar, mais CENTRAR_EXTRA_MM: quando o sensor sai, a linha esta
    encostada nele; o meio fica (vao entre A e B - largura da linha) / 2 adiante.
    Os dois no preto = cruzamento: nao mexe."""
    if ASSENTAR_NA_LINHA_MM <= 0:
        return
    a, b = robo.ler_ab()
    if a == "PRETO" and b == "PRETO":
        return
    if a == "PRETO":                             # linha embaixo do A (esq): robo foi para a direita
        robo.lateral_ate_borda(-1, lambda a, b: a != "PRETO", ASSENTAR_NA_LINHA_MM, VEL_BORDAS,
                               CENTRAR_EXTRA_MM)
        print("  linha no A: centrou")
    elif b == "PRETO":                           # embaixo do B (dir): robo foi para a esquerda
        robo.lateral_ate_borda(1, lambda a, b: b != "PRETO", ASSENTAR_NA_LINHA_MM, VEL_BORDAS,
                               CENTRAR_EXTRA_MM)
        print("  linha no B: centrou")


def achar_preto_a_direita(robo):
    """Virado para o cubo da transversal: desliza para a DIREITA do robo ate o A ou o B
    ver a linha preta. Se nao achar em PROCURAR_PRETO_LADO_MM, volta e procura do mesmo
    jeito para a ESQUERDA (a linha pode estar do outro lado). Nada: volta ao comeco."""
    if PROCURAR_PRETO_LADO_MM <= 0:
        return
    a, b = robo.ler_ab()
    if (a == "PRETO") != (b == "PRETO"):         # so UM no preto = a linha da transversal
        return
    for sentido, nome in ((1, "direita"), (-1, "esquerda")):
        achou, andou = robo.lateral_ate_borda(sentido, lambda a, b: (a == "PRETO") != (b == "PRETO"),
                                              PROCURAR_PRETO_LADO_MM, VEL_BORDAS)
        if achou:
            print("  achou a linha preta %d mm a %s" % (andou, nome))
            return
        print("  nao achou a linha preta ate %d mm a %s: volta" % (andou, nome))
        robo.lateral(-sentido * andou, VEL_BORDAS)
    print("  !! sem linha preta dos 2 lados")


def ler_cubo(robo, pose, casa):
    """Cor do cubo pelo A. INCERTA = tem alguma coisa na frente mas a cor nao bateu:
    chega mais perto e le de novo (ate 2 vezes); se continuar, devolve INCERTA e o
    robo NAO segue por cima (o cubo fica). O preto de perto e o branco um pouco mais
    longe leem quase igual: se der PRETO, chega 1 cm e le de novo."""
    cor = garra.ler_cor_frente(robo, casa)
    if cor == "NADA" and USAR_GARRA and PROCURAR_CUBO_MM > 0:
        andou = procurar_na_frente(robo, pose, PROCURAR_CUBO_MM)
        if andou < PROCURAR_CUBO_MM - 2:         # parou porque viu alguma coisa
            print("  o A viu algo a %d mm: le de novo" % andou)
            cor = garra.ler_cor_frente(robo, casa)
            if cor == "NADA":
                cor = "INCERTA"                  # viu algo: nao pode passar por cima
        else:
            print("  nada ate %d mm a frente: casa vazia" % andou)
    chegou = 0
    while cor == "INCERTA" and chegou < 2 * CHEGA_RELER_MM:
        print("  cor incerta: chega %d mm e le de novo" % CHEGA_RELER_MM)
        robo.reta(CHEGA_RELER_MM, VEL_APROX_PEGAR)
        chegou += CHEGA_RELER_MM
        cor = garra.ler_cor_frente(robo, casa)
    if chegou:
        robo.reta(-chegou, VEL_APROX_PEGAR)
    return cor


def nome_casa(x, y):
    """Nome da casa cinza no regulamento, ou '?' se nao for da equipe."""
    if y in (600, 300, 0, -300, -600) and x in (-600, -300):
        return ("A" if x == -600 else "B") + str((y + 600) // 300 + 1)
    if x == 0 and y in (-600, -300, 0):
        return "C" + str((y + 600) // 300 + 1)
    letras = {450: "D", 150: "E", -150: "F", -450: "G"}
    if y in letras and x in (-750, -450, -150):
        return letras[y] + str((x + 750) // 300 + 1)
    return "?"


def coletar(robo):
    """Comeca com os sensores sobre a linha azul da 1a rua, virado para a cidade."""
    tempos = []
    est = {"vistos": 0, "entregues": 0, "sinalizados": 0, "pilhas": 0, "cubos": []}
    pose = Pose(X_LINHA_AZUL - DIST_SENSOR_CENTRO_MM, RUAS_COLETA[0], LESTE)
    _RUMO_LESTE[0] = robo.alvo               # a rota termina virada para a cidade (Leste)
    x_soltar = X_PLATAFORMA + DIST_CENTRO_GARRA_MM - APROXIMAR_LIXEIRA_MM

    def passo(nome, func, *args):
        print(">", nome)
        cron = StopWatch()
        r = func(*args)
        if len(tempos) < 120:                    # 12 min de partida: nao enche a memoria do hub
            tempos.append((nome, cron.time()))
        return r

    chutes = {}               # cor -> lixeira sem cor escolhida para ela (uma cor por lixeira)

    def lixeira_da_cor(cor, y_ref):
        """y da lixeira da cor, contada pelo F na rota. Cor nao lida: uma lixeira SEM cor
        (a provavel, senao a mais perto), e a mesma para essa cor ate o fim; duas cores
        nunca vao na mesma lixeira chutada. Nenhuma sobrando: None (solta no verde).
        (o A nao serve para procurar: com o cubo na garra ele le o proprio cubo)."""
        slot = lixeiras.POR_COR.get(cor)
        if slot is not None:
            print("  lixeira %s em y=%d (contada na rota): vai direto" % (cor, slot))
            return slot
        if SINALIZAR_SEM_LIXEIRA and lixeiras.CONHECIDAS[0]:
            print("  !! nao ha lixeira %s nesta partida" % cor)
            return None
        if cor in chutes:
            print("  lixeira %s (chute) em y=%d" % (cor, chutes[cor]))
            return chutes[cor]
        outras = list(chutes.values())
        sem = [s for s in lixeiras.sem_cor(y_ref) if s not in outras]
        if lixeiras.PROVAVEL.get(cor) in sem:
            slot = lixeiras.PROVAVEL[cor]
        elif sem:                                # lixeira vista sem cor lida: a mais perto
            slot = sem[0]
        else:                                    # a lixeira que a passagem nao viu
            usadas = [lixeiras.POR_COR[c] for c in lixeiras.POR_COR] + outras
            livres = sorted([s for s in SLOTS_Y if s not in usadas], key=lambda s: abs(s - y_ref))
            if not livres:
                print("  !! sem lixeira livre: solta o %s no verde" % cor)
                return None
            slot = livres[0]
        chutes[cor] = slot
        print("  lixeira %s nao lida: vai na sem cor y=%d" % (cor, slot))
        return slot

    soltos = {}               # lixeira (y) -> quantos cubos ja foram soltos nela
    revisao = [False]         # ciclo final de revisao (passa de novo pelas ruas)

    def conhecido(casa):
        """Ultima cor anotada nessa casa (ou None)."""
        r = None
        for c in est["cubos"]:
            if c[1] == casa:
                r = c[2]
        return r

    pegos = {}                # casa da rua -> quantas vezes pegou um cubo ali
    trava = {}                # rua -> x do cubo reposto que ficou (nao tenta de novo)

    def voltar_pela_rua(x, rua):
        """Anda na rua (virado para LESTE) ate x. Antes de cada casa de onde ja pegou um
        cubo, le com o A: o juiz repoe ali o cubo que caiu/errou a lixeira. Reposto: pega
        e entrega (UMA vez so). De novo: para antes dele. Devolve False se parou."""
        for cx in CASAS_RUA_X:
            casa = (cx, rua)
            x_ler = cx - DIST_CENTRO_GARRA_MM - RECUO_PEGAR_MM
            if casa not in pegos or x_ler < pose.x - 1 or cx - 25 - ALCANCE_FRENTE_MM > x:
                continue
            nome = nome_casa(cx, rua)
            passo("confere %s (cubo reposto?)" % nome, mover, robo, pose, x_ler, rua)
            cor = ler_cubo(robo, pose, casa)
            if cor == "NADA":
                continue
            if pegos[casa] < 2 and cor in CORES_CUBO:
                print("  %s: cubo REPOSTO (%s): pega de novo" % (nome, cor))
                if pegar_ou_empilhar(casa, cor) and rua not in trava:
                    continue
            print("  %s: cubo reposto de novo: NAO tenta mais" % nome)
            trava[rua] = cx
            return False
        passo("volta ate x=%d" % x, mover, robo, pose, x, rua)
        return True

    def entregar(voltar=True):
        """Gira para o Ecoponto e entrega o que esta na garra, direto na lixeira da
        cor. Pilha da mesma cor: solta os 2 juntos. Pilha de cores diferentes:
        solta na lixeira do cubo de baixo, pega de volta o de cima e leva na dele.
        Com voltar=True, volta depois para onde estava na cidade."""
        volta = (pose.x, pose.y, pose.d)
        print("  -> ENTREGA de %s" % " + ".join(garra.GARRA["cubos"]))
        passo("vira para o Ecoponto", girar_para, robo, pose, OESTE)
        passo("anda ate a area verde", mover, robo, pose, X_LATERAL, pose.y)
        while garra.GARRA["cubos"]:
            cubos = garra.GARRA["cubos"]
            cor = cubos[0]                               # o de baixo (ou o unico)
            slot = lixeira_da_cor(cor, volta[1])
            if slot is None:                     # nao sabe a lixeira: deixa no verde
                passo("SOLTAR o %s na area verde (lixeira desconhecida)" % cor, garra.soltar, robo)
                continue
            n_ja = soltos.get(slot, 0)                   # cubos ja soltos nesta lixeira
            soltos[slot] = n_ja + 1
            y_solta = slot + LUGARES_NA_LIXEIRA_MM[n_ja % len(LUGARES_NA_LIXEIRA_MM)]
            if n_ja:
                print("  ja tem %d cubo(s) ali: solta a %+d mm" % (
                    n_ja, y_solta - slot))
            if pose.y != y_solta:
                passo("de lado ate a lixeira y=%d" % y_solta, mover, robo, pose, X_LATERAL, y_solta)
            achou, andou = False, 0
            if LIXEIRA_PELA_DIVISA:
                # a lixeira fica a DIST_DIVISA_LIXEIRA_MM da divisa verde;amarelo: anda devagar
                # ate o A/B ver o amarelo e mede dali (nao depende da conta das rodas)
                achou, andou = passo("anda ate a divisa verde;amarelo", robo.anda_ate_cor,
                                     "AMARELO", PROCURAR_DIVISA_MM)
            if achou:
                pose.x = X_DIVISA_AMARELO - _FRENTE[pose.d][0] * DIST_SENSOR_CENTRO_MM
                falta = (DIST_DIVISA_LIXEIRA_MM + CUBO_DENTRO_DA_LIXEIRA_MM + RE_ANTES_DE_SOLTAR_MM
                         - (DIST_CENTRO_GARRA_MM - DIST_SENSOR_CENTRO_MM))
                print("  divisa: lixeira a %d mm, anda %d mm" % (
                    DIST_DIVISA_LIXEIRA_MM, falta))
                if falta > 0:
                    passo("chega na lixeira %s (pela divisa)" % cor, robo.reta, falta, VEL_APROX_PEGAR)
                    pose.x += _FRENTE[pose.d][0] * falta
            else:
                if LIXEIRA_PELA_DIVISA:
                    print("  !! sem divisa verde;amarelo: pelas rodas")
                    pose.x += _FRENTE[pose.d][0] * andou     # o que ja andou procurando
                passo("chega na lixeira %s" % cor, mover, robo, pose, x_soltar, y_solta)
            if RE_ANTES_DE_SOLTAR_MM > 0:        # recuo de milimetros: o cubo cai certo dentro
                passo("re de %d mm antes de soltar" % RE_ANTES_DE_SOLTAR_MM, robo.reta,
                      -RE_ANTES_DE_SOLTAR_MM, VEL_APROX_PEGAR)
                pose.x -= _FRENTE[pose.d][0] * RE_ANTES_DE_SOLTAR_MM
                pose.y -= _FRENTE[pose.d][1] * RE_ANTES_DE_SOLTAR_MM
            if len(cubos) == 1 or cubos[1] == cor:
                n = len(cubos)
                if n_ja:                         # ja tem cubo ali: abre so o minimo
                    passo("SOLTAR %s abrindo pouco (ja tem cubo na lixeira)" % cor, garra.soltar, robo, True)
                else:
                    passo("SOLTAR %d cubo(s) %s em cima da lixeira" % (n, cor), garra.soltar, robo)
                est["entregues"] += n
            else:
                de_cima = cubos[1]
                ok = passo("SEPARAR: solta a pilha no %s e pega o %s de volta" % (cor, de_cima),
                           garra.separar, robo)
                est["entregues"] += 1
                if not ok:
                    print("  !! nao pegou o %s de volta: ficou na lixeira %s" % (de_cima, cor))
            passo("re ate a area verde", mover, robo, pose, X_LATERAL, pose.y)
            if n_ja:                             # soltou abrindo pouco: so agora, longe, abre toda
                passo("abre a garra toda (ja longe dos cubos)", garra.abrir_toda, robo)
        if not voltar:
            return
        if volta[1] in RUAS_COLETA and MEDIR_TODA_RUA:
            ir_para_rua(volta[1])
        else:
            passo("de lado de volta ate y=%d" % volta[1], mover, robo, pose, X_LATERAL, volta[1])
        passo("re ate o ponto de giro", mover, robo, pose, X_GIRO, volta[1])
        passo("vira para a cidade", girar_para, robo, pose, LESTE)
        passo("esquadra na linha azul", esquadrar_na_azul, robo, pose)
        if volta[1] in RUAS_COLETA:
            if not voltar_pela_rua(volta[0], volta[1]):
                if volta[2] == pose.d:
                    return                       # a ida ve a trava e encerra a rua
                passo("recua do cubo antes de girar", mover, robo, pose,
                      pose.x - RECUO_ANTES_DE_GIRAR_MM, pose.y)
        else:
            passo("volta ate x=%d" % volta[0], mover, robo, pose, volta[0], volta[1])
        passo("retoma a direcao " + NOMES_DIR[volta[2]], girar_para, robo, pose, volta[2])

    def decidir(casa, cor, fonte):
        """'vazia', 'pegar' ou 'fica' (branco, sem lixeira ou cor incerta)."""
        nome = nome_casa(casa[0], casa[1])
        if cor == "NADA":
            print("  casa %s %s vazia (%s)" % (nome, casa, fonte))
            return "vazia"
        est["vistos"] += 1
        est["cubos"].append((nome, casa, cor))
        print("  CUBO %s %s cor %s (%s)" % (nome, casa, cor, fonte))
        if SINALIZAR_SEM_LIXEIRA and cor in CORES_CUBO and lixeiras.CONHECIDAS[0]                 and cor not in lixeiras.POR_COR:
            print("    nao ha lixeira %s nesta partida: sinaliza e nao mexe" % cor)
            est["sinalizados"] += 1
            garra.sinalizar(robo)
            return "fica"
        if cor in CORES_CUBO:
            return "pegar"
        if cor == "INCERTA":
            print("    cor incerta: nao mexe")
        else:
            print("    branco/sem lixeira: sinaliza e nao mexe")
            est["sinalizados"] += 1
            garra.sinalizar(robo)
        return "fica"

    def aproximar():
        """Da posicao de ler, chega devagar ate a garra ficar centrada no cubo."""
        if AVANCO_PEGAR_MM > 0:
            print("> aproxima levemente (%d mm)" % AVANCO_PEGAR_MM)
            robo.reta(AVANCO_PEGAR_MM, VEL_APROX_PEGAR)
            pose.x += _FRENTE[pose.d][0] * AVANCO_PEGAR_MM
            pose.y += _FRENTE[pose.d][1] * AVANCO_PEGAR_MM

    def recuar():
        """Volta AVANCO_PEGAR_MM (desfaz o aproximar)."""
        print("> recua %d mm" % AVANCO_PEGAR_MM)
        robo.reta(-AVANCO_PEGAR_MM, VEL_APROX_PEGAR)
        pose.x -= _FRENTE[pose.d][0] * AVANCO_PEGAR_MM
        pose.y -= _FRENTE[pose.d][1] * AVANCO_PEGAR_MM

    def avanca_depois_de_pegar(casa=None):
        """Pegou (garra alta, com o cubo): anda para frente antes de girar, para a garra
        nao acertar os cubos das transversais do lado no giro. Na rua, para com o centro
        do robo EM CIMA da casa: e o meio entre as duas transversais (o mais longe dos
        cubos delas, ~21 cm de cada lado)."""
        anda = AVANCO_DEPOIS_PEGAR_MM
        na_rua = casa is not None and pose.d == LESTE and pose.y in RUAS_COLETA
        if GIRAR_NA_ENCRUZILHADA and na_rua:
            # o centro do robo vai para a ENCRUZILHADA logo atras da casa (rua x transversal)
            anda = casa[0] - 150 - pose.x
            anda = max(-AVANCO_DEPOIS_PEGAR_MAX_MM, min(AVANCO_DEPOIS_PEGAR_MAX_MM, anda))
        elif GIRAR_EM_CIMA_DA_CASA and na_rua:
            anda = casa[0] + AJUSTE_GIRO_CASA_MM - pose.x
            anda = max(0, min(AVANCO_DEPOIS_PEGAR_MAX_MM, anda))
        if abs(anda) >= 1:
            passo("anda %d mm antes de girar" % anda, robo.reta, anda)
            pose.x += _FRENTE[pose.d][0] * anda
            pose.y += _FRENTE[pose.d][1] * anda

    def pegar_ou_empilhar(casa, cor):
        """Na posicao de ler o cubo. Garra vazia: pega e vai entregar (com
        PEGAR_DOIS, segue procurando outro). Com 1 cubo: empilha em cima deste,
        pega os 2 e entrega. Devolve False se a garra falhou."""
        nome = nome_casa(casa[0], casa[1])
        if not garra.GARRA["cubos"]:
            # nunca desce a garra em cima do cubo: recua, desce aberta e volta
            robo.reta(-RECUO_DESCER_MM, VEL_APROX_PEGAR)
            garra.pronta(robo)
            robo.reta(RECUO_DESCER_MM, VEL_APROX_PEGAR)
            aproximar()
            if not passo("PEGAR", garra.pegar, robo, casa, cor):
                print("  garra fechou vazia: tenta de novo")
                recuar()
                aproximar()
                if not passo("PEGAR (2a tentativa)", garra.pegar, robo, casa, cor):
                    print("  garra nao pegou o cubo %s: deixa ele" % nome)
                    return False
            pegos[casa] = pegos.get(casa, 0) + 1         # o juiz pode repor o cubo aqui
            if not PEGAR_DOIS:
                avanca_depois_de_pegar(casa)
                entregar()                       # um cubo por viagem
                return True
            print("  com 1 cubo (%s): procura outro" % cor)
            return True
        entregar()                               # (nao acontece: um cubo por viagem)
        return pegar_ou_empilhar(casa, cor)

    def ida(rua):
        """Anda RETO pela rua parando antes de cada casa. Devolve o x da casa que
        bloqueou a rua, ou None."""
        passo("vira para a cidade", girar_para, robo, pose, LESTE)
        passo("esquadra na linha azul", esquadrar_na_azul, robo, pose)
        for cx in CASAS_RUA_X:
            if nome_casa(cx, rua) == "?":            # casa do adversario: nao mexe
                continue
            x_pegar = cx - DIST_CENTRO_GARRA_MM - RECUO_PEGAR_MM
            if cx > X_LIMITE or x_pegar < pose.x:
                continue
            casa = (cx, rua)
            if revisao[0] and conhecido(casa) in FICA:
                return cx                                # revisao: branco ja conhecido = bloqueio
            garra.segura(robo)
            passo("vai ate a casa (%d, %d)" % (cx, rua), mover, robo, pose, x_pegar, rua)
            cor = ler_cubo(robo, pose, casa)
            d = decidir(casa, cor, "sensor A")
            if d == "vazia":
                continue
            if d == "fica" or not pegar_ou_empilhar(casa, cor):
                return cx                                # o cubo continua na rua
            if rua in trava:                             # voltando, achou cubo reposto que ficou
                return trava[rua]
        fim = fim_da_rua(rua)
        if fim > pose.x:
            passo("reto ate o fim da rua x=%d" % fim, mover, robo, pose, fim, rua)
        return None

    def pegar_simples(casa, cor):
        """Na posicao de ler o cubo, garra vazia: desce aberta (recua um pouco para nao
        descer em cima do cubo), chega e pega. NAO entrega. True se pegou."""
        robo.reta(-RECUO_DESCER_MM, VEL_APROX_PEGAR)
        garra.pronta(robo)
        robo.reta(RECUO_DESCER_MM, VEL_APROX_PEGAR)
        aproximar()
        if passo("PEGAR", garra.pegar, robo, casa, cor):
            return True
        print("  garra fechou vazia: tenta de novo")
        recuar()
        aproximar()
        if passo("PEGAR (2a tentativa)", garra.pegar, robo, casa, cor):
            return True
        print("  garra nao pegou o cubo %s: deixa ele" % nome_casa(casa[0], casa[1]))
        return False

    def pegar_na_transversal(vx, rua, y_casa, cor, anotado=False):
        """Cubo de transversal (D1..G3) visto pelo E na rua:
        1. o ponto da rua em frente a transversal vira o PONTO PRINCIPAL;
        2. gira para o cubo, vai ate a posicao de ler, confere a cor com o A e pega;
        3. VOLTA ao ponto principal, gira de volta (Oeste) e vai para as lixeiras;
        4. branco (ou vazio): nao pega, volta ao ponto, gira e segue procurando.
        Com anotado=True (busca depois da entrega) nao entrega aqui: quem chamou entrega.
        Devolve True se pegou."""
        casa = (vx, y_casa)
        nome = nome_casa(vx, y_casa)
        passo("vai ao ponto principal da transversal %s" % nome, mover, robo, pose, vx, rua)
        ponto = (pose.x, pose.y)
        y_giro = y_casa + DIST_GIRO_TRANSVERSAL_MM       # longe do cubo: o giro nao acerta nele
        print("  PONTO PRINCIPAL (%d, %d) -> %s" % (
            ponto[0], ponto[1], nome))
        passo("se afasta do cubo %d mm (de lado) antes de girar" % (y_giro - pose.y),
              mover, robo, pose, vx, y_giro)
        passo("gira para o cubo", girar_para, robo, pose, SUL)
        a, b = robo.ler_ab()
        if a == "PRETO" and b == "PRETO":
            # os DOIS no preto = em cima da linha da RUA (horizontal), nao da transversal:
            # anda um pouco para os sensores sairem dela antes de procurar a transversal
            passo("sai da linha da rua", mover, robo, pose, vx, pose.y - SAIR_DA_RUA_MM)
        passo("de lado para a direita ate ver a linha preta", achar_preto_a_direita, robo)
        passo("assenta na linha preta da transversal", assentar_na_linha, robo)
        passo("vai de frente ate a posicao de ler o cubo", mover, robo, pose, vx,
              y_casa + DIST_CENTRO_GARRA_MM + RECUO_PEGAR_MM)
        y_ler = y_casa + DIST_CENTRO_GARRA_MM + RECUO_PEGAR_MM
        lida = ler_cubo(robo, pose, casa)
        pegou = False
        if lida == "NADA" and PEGAR_PRETO_TRANSVERSAL:
            # o E viu um cubo aqui, mas o A nao le nada: o cubo PRETO le como vazio (V ~1).
            # Volta para a posicao de ler e tenta pegar; a garra confere se fechou em algo.
            print("  E viu cubo, A leu nada: PRETO? tenta pegar")
            if abs(pose.y - y_ler) > 0.5:
                passo("volta para a posicao de pegar", mover, robo, pose, vx, y_ler)
            pegou = pegar_simples(casa, "PRETO")
            if pegou:
                decidir(casa, "PRETO", "E viu, A nada, a garra pegou")
            else:
                print("  a garra fechou vazia: nao tinha cubo em %s" % nome)
            cor = None
        elif cor is None or anotado or lida in ("BRANCO", "NADA"):
            if anotado and lida == "NADA":
                print("  o cubo anotado em %s nao esta mais la" % nome)
            d = decidir(casa, lida, "sensor A")  # branco: sinaliza e nao mexe
            cor = lida if d == "pegar" else None
        elif lida in CORES_CUBO:
            cor = lida                           # o A de perto vale mais que o F de longe
            if SINALIZAR_SEM_LIXEIRA and lixeiras.CONHECIDAS[0] and cor not in lixeiras.POR_COR:
                print("  %s: nao ha lixeira %s: apita e nao pega" % (nome, cor))
                est["sinalizados"] += 1
                garra.sinalizar(robo)
                cor = None
        if cor is not None:
            pegou = pegar_simples(casa, cor)
        passo("re ate o ponto de giro", mover, robo, pose, vx, y_giro)
        passo("gira de volta para o Ecoponto", girar_para, robo, pose, OESTE)
        passo("volta ao ponto principal (%d, %d)" % ponto, mover, robo, pose, ponto[0], ponto[1])
        passo("assenta na linha preta da rua", assentar_na_linha, robo)
        if pegou and not anotado:
            entregar()                           # leva e volta a este ponto para seguir procurando
        return pegou

    def volta(rua, prox, anotados):
        """Virado para o Ecoponto, para em cada transversal e olha com E/F. So pega
        com a garra vazia; com cubo na garra, anota o cubo para buscar depois."""
        passo("vira para o Ecoponto (E/F para as transversais)", girar_para, robo, pose, OESTE)
        if prox is None:
            return
        y_casa = (rua + prox) // 2
        lidas = {}                                   # vx -> (dist, cor) do E/F

        def branco_em(vx2):
            """Tem um cubo BRANCO conhecido na transversal vx2 desta linha?"""
            r = lidas.get(vx2)
            if r is not None and r[0] <= DIST_CUBO_LATERAL_MM and r[1] == "BRANCO":
                return True
            return any(c[1] == (vx2, y_casa) and c[2] == "BRANCO" for c in est["cubos"])

        viu_e = []                                   # x onde o E viu algo perto, ANDANDO

        def ir_olhando(nome, x):
            """Anda na rua ate x com o E olhando: o robo pode parar uns cm fora do x da
            transversal e o feixe do ultrassom e estreito; andando ele passa pelo cubo."""
            x0 = pose.x
            s = 1 if x > x0 else -1

            def amostra(andou):
                e = robo.dist_e()
                if e is not None and e <= DIST_CUBO_LATERAL_MM:
                    viu_e.append(x0 + s * andou)
            robo.ao_andar = amostra
            try:
                passo(nome, mover, robo, pose, x, rua)
            finally:
                robo.ao_andar = None

        def ler_t(v):
            """E/F parado na transversal v; o que o E viu andando perto dela tambem vale."""
            d, c = garra.ler_lado(robo, (v, y_casa))
            n_aqui = len([p for p in viu_e if abs(p - v) <= JANELA_E_MM])
            if d > DIST_CUBO_LATERAL_MM and n_aqui >= 2:
                print("  E viu cubo ANDANDO perto de x=%d" % v)
                d = DIST_CUBO_LATERAL_MM
            elif E_CUBO_CERTO_MM < d <= DIST_CUBO_LATERAL_MM and n_aqui == 0:
                # longe e o E andando NAO viu nada no x da transversal: e o cubo do QUADRADO do
                # meio (x +-150), visto de lado -> nao e cubo de transversal: ignora
                print("  E = %d: cubo do quadrado do meio? ignora" % d)
                d = 2000
            lidas[v] = (d, c)
            return d, c

        for vx in TRANSVERSAIS_X:
            if nome_casa(vx, y_casa) == "?":         # transversal do adversario: nao olha
                continue
            casa = (vx, y_casa)
            if revisao[0] and conhecido(casa) in FICA:
                continue                             # revisao: branco/abandonado ja conhecido
            x_ler = vx + SENSOR_LATERAL_X_MM
            if vx in lidas:                          # ja lida antes (olhando a do lado)
                ir_olhando("vai x=%d (lida)" % vx, x_ler)
            elif x_ler > pose.x:
                # transversal que ficou para tras (D3/E3: a rua termina em x=-255 por causa
                # da casa do adversario em x=0): volta de RE ate ela (a garra fica longe do x=0)
                if x_ler - pose.x > RE_TRANSVERSAL_MAX_MM:
                    continue
                ir_olhando("re ate a transversal x=%d" % vx, x_ler)
            else:
                ir_olhando("olha a transversal x=%d" % vx, x_ler)
            dist, cor = lidas[vx] if vx in lidas else ler_t(vx)
            if dist <= DIST_CUBO_LATERAL_MM and cor != "BRANCO" and NAO_PEGAR_COM_BRANCO_AO_LADO:
                # antes de pegar: olha tambem a transversal do lado (a seguinte, a Oeste)
                viz = vx - 300
                if viz in TRANSVERSAIS_X and viz not in lidas and nome_casa(viz, y_casa) != "?":
                    ir_olhando("olha x=%d (branco?)" % viz, viz + SENSOR_LATERAL_X_MM)
                    ler_t(viz)
                    ir_olhando("volta a transversal x=%d" % vx, x_ler)
                if branco_em(vx - 300) or branco_em(vx + 300):
                    print("  %s: BRANCO ao lado: ABANDONA" % (
                        nome_casa(vx, y_casa)))
                    est["cubos"].append((nome_casa(vx, y_casa), casa, "ABANDONADO"))
                    continue
            if dist > DIST_CUBO_LATERAL_MM:
                print("  transversal %s vazia (E=%d mm)" % (nome_casa(vx, y_casa), dist))
                continue
            # o E (ultrassom) confirma que TEM cubo; a COR quem decide e o sensor A, de perto
            # (gira, chega e le), como no codigo antigo: o F de longe erra (V baixo) e um
            # branco/cor sem lixeira lido errado pelo F fazia o robo nem ir la
            print("  %s: E viu cubo (F: %s): gira e confirma com o A" % (nome_casa(vx, y_casa), cor))
            cor = None
            oposta = (vx, 2 * rua - y_casa)              # a casa do OUTRO lado da rua, na mesma transversal
            if NAO_PEGAR_COM_BRANCO_OPOSTO and any(
                    c[1] == oposta and c[2] == "BRANCO" for c in est["cubos"]):
                print("  %s: BRANCO do outro lado (%s): nao pega" % (
                    nome_casa(vx, y_casa), nome_casa(oposta[0], oposta[1])))
                continue
            if garra.GARRA["cubos"]:
                print("  garra cheia: ANOTA %s em %s (%d, %d)" % (
                    cor or "?", nome_casa(vx, y_casa), vx, y_casa))
                anotados.append((vx, y_casa, cor))
                continue
            pegar_na_transversal(vx, rua, y_casa, cor)

    def buscar_anotados(rua, anotados, bloqueio):
        """Depois de entregar: volta na rua e pega cada cubo de transversal ANOTADO (visto
        pelo E com a garra cheia), um por viagem: entra pela linha azul, vai ate a
        transversal, pega e entrega."""
        fim = fim_da_rua(rua)
        for vx, y_casa, cor in anotados:
            nome = nome_casa(vx, y_casa)
            if rua in trava:
                bloqueio = trava[rua] if bloqueio is None else min(bloqueio, trava[rua])
            if bloqueio is not None and vx + ALCANCE_FRENTE_MM + FOLGA_CUBO_MM + 25 > bloqueio:
                print("  %s: bloqueado em x=%d" % (nome, bloqueio))
                continue
            print("")
            print("== BUSCA %s (%d, %d)" % (nome, vx, y_casa))
            if rua in RUAS_COLETA and MEDIR_TODA_RUA:
                ir_para_rua(rua)
            else:
                passo("de lado ate y=%d" % rua, mover, robo, pose, X_LATERAL, rua)
            passo("re ate o ponto de giro", mover, robo, pose, X_GIRO, rua)
            passo("vira para a cidade", girar_para, robo, pose, LESTE)
            passo("esquadra na linha azul", esquadrar_na_azul, robo, pose)
            # pela rua conferindo as casas de onde ja pegou cubo (o juiz pode ter reposto)
            if not voltar_pela_rua(min(vx, fim), rua):
                passo("recua do cubo antes de girar", mover, robo, pose,
                      pose.x - RECUO_ANTES_DE_GIRAR_MM, rua)
                passo("vira para o Ecoponto", girar_para, robo, pose, OESTE)
                return
            if vx > fim:
                # D3/E3: de frente a garra chegaria na casa do adversario em x=0 -> foi ate o
                # fim da rua, vira para o Ecoponto e volta de re ate a transversal
                passo("vira para o Ecoponto", girar_para, robo, pose, OESTE)
                passo("vai ate a transversal x=%d" % vx, mover, robo, pose, vx, rua)
            pegar_na_transversal(vx, rua, y_casa, cor, anotado=True)
            if garra.GARRA["cubos"]:
                entregar(voltar=False)

    if USAR_GARRA:
        cron = StopWatch()
        while garra.status(robo) is None:
            if cron.time() > 5000:
                raise ParadaSegura("HubGripper nao responde (garra_servidor.py rodando?)")
            wait(100)
    robo.reiniciar_pid()

    def ir_para_rua(rua):
        """Vai para a rua MEDINDO no vermelho mais perto (a mesma regra da 1a rua): as
        ruas ficam a 13, 43 e 73 cm do vermelho (de cada lado). Vira para o vermelho,
        anda ate os sensores de baixo o verem, da re ate o centro do robo ficar na
        distancia da rua e gira 90 para o azul. Assim o lado (y) de TODA rua e medido."""
        print("")
        print("===== VAI PARA A RUA y=%d =====" % rua)
        if pose.x != X_LATERAL:
            if pose.d not in (LESTE, OESTE):
                passo("vira para o Ecoponto", girar_para, robo, pose, OESTE)
            passo("anda ate a area verde", mover, robo, pose, X_LATERAL, pose.y)
        lado = 1 if (rua > 0 or (rua == 0 and pose.y >= 0)) else -1
        passo("vira para o vermelho", girar_para, robo, pose, NORTE if lado > 0 else SUL)
        y_perto = lado * (Y_VERMELHO_OESTE - DIST_SENSOR_CENTRO_MM - FOLGA_ATE_VERMELHO_MM)
        if (y_perto - pose.y) * lado > 0:
            passo("anda ate perto do vermelho", mover, robo, pose, X_LATERAL, y_perto)
        dist_rua = Y_VERMELHO_OESTE - abs(rua) + AJUSTE_RUA_MM   # 135, 435 ou 735 mm
        re = dist_rua - DIST_SENSOR_CENTRO_MM            # o sensor esta a frente do centro
        ini = robo.progresso_mm()
        esquadrou = False
        if ESQUADRAR_NO_VERMELHO and ACHAR_VERMELHO_ANTES:
            # o y da conta das rodas erra (andar de lado escorrega): acha o vermelho DE VERDADE,
            # devagar, e volta um pouco -> o esquadro comeca sempre perto da borda
            passo("acha o vermelho antes do esquadro", robo.anda_ate_vermelho,
                  FOLGA_ATE_VERMELHO_MM + 150, RECUO_ANTES_ESQUADRO_MM)
        if ESQUADRAR_NO_VERMELHO:
            # borda verde;vermelho: e paralela as ruas -> o rumo medido alinha com a linha preta
            esquadrou = passo("esquadra na borda verde;vermelho", robo.esquadrar_na_borda,
                              "VERMELHO", "VERDE")
        if esquadrou:
            corr = robo.esquadro_corr
            f = ESQUADRO_DERIVA_FILTRO if abs(corr) <= ESQUADRO_CONFIAVEL_GRAUS else 0.0
            if ZERAR_RUMO_NO_VERMELHO and robo.esquadro_duplo:
                f = 1.0                                      # 2 passadas iguais: ZERA o rumo aqui
                print("  ZEROU O RUMO no vermelho (%+.1f)" % corr)
            elif not robo.esquadro_duplo:
                f = 0.0                                      # esquadro nao confiavel: so a posicao
            if _RUMO_LESTE[0] is not None:
                _RUMO_LESTE[0] += f * corr                   # deriva do giroscopio, aos poucos
            robo.alvo = robo.alvo - corr + f * corr
            robo.alinhar_fino(25, parar_no_vermelho=False)
            devagar = min(re, RE_DEVAGAR_VERMELHO_MM)
            passo("re devagar saindo do vermelho", robo.re_livre, devagar)
            if re - devagar > 1:
                passo("re ate o centro ficar a %d mm do vermelho" % dist_rua, robo.reta, -(re - devagar))
            pose.y = rua
            print("  rua y=%d medida no vermelho (centro a %d mm)" % (rua, dist_rua))
        elif passo("acha o vermelho e re ate %d mm" % dist_rua,
                   robo.anda_ate_vermelho, FOLGA_ATE_VERMELHO_MM + 80, re):
            pose.y = rua
            print("  rua y=%d MEDIDA no vermelho (centro a %d mm dele)" % (rua, dist_rua))
        else:
            pose.y += lado * (robo.progresso_mm() - ini)
            print("  !! sem vermelho: pelas rodas (y=%d)" % pose.y)
        passo("gira 90 para o azul", girar_para, robo, pose, LESTE)
        if abs(pose.y - rua) > 0.5:
            mover(robo, pose, pose.x, rua)

    def referencia_no_vermelho():
        ir_para_rua(RUAS_COLETA[0])

    def fazer_rua(rua, prox):
        """IDA pela rua (casas pelo A), VOLTA olhando as transversais (E/F) e entrega."""
        print("")
        print("===== %sRUA y = %d =====" % ("REVISAO " if revisao[0] else "", rua))
        bloqueio = ida(rua)
        if bloqueio is not None:
            print("  rua bloqueada pelo cubo em x=%d: volta daqui" % bloqueio)
            garra.segura(robo)
            passo("recua do cubo antes de girar", mover, robo, pose,
                  pose.x - RECUO_ANTES_DE_GIRAR_MM, rua)
        anotados = []
        volta(rua, prox, anotados)
        if garra.GARRA["cubos"]:
            print("  fim da rua com cubo na garra: entrega")
            entregar(voltar=False)
        if anotados and BUSCAR_ANOTADOS:
            buscar_anotados(rua, anotados, bloqueio)

    referencia_no_vermelho()
    try:
        for k in range(len(RUAS_COLETA)):
            rua = RUAS_COLETA[k]
            prox = RUAS_COLETA[k + 1] if k + 1 < len(RUAS_COLETA) else None
            fazer_rua(rua, prox)
            if prox is not None and MEDIR_TODA_RUA:
                ir_para_rua(prox)
            else:
                passo("volta ate o ponto de giro", mover, robo, pose, X_GIRO, pose.y)
                if prox is not None:
                    passo("de lado ate a rua y=%d" % prox, mover, robo, pose, X_GIRO, prox)
        # REVISAO: com tempo sobrando na partida, passa de novo pelas ruas (de baixo para
        # cima: o robo terminou embaixo) procurando cubo que nao leu ou que o juiz repos
        revisao[0] = True
        for rua in sorted(RUAS_COLETA):
            falta = TEMPO_PARTIDA_MS - robo.cron_partida.time()
            if not REVISAO_FINAL or falta < TEMPO_RUA_REVISAO_MS:
                print("  revisao: faltam %d s: para aqui" % (falta // 1000))
                break
            ir_para_rua(rua)
            fazer_rua(rua, rua - 300 if rua - 300 in RUAS_COLETA else None)
        passo("volta ate o ponto de giro", mover, robo, pose, X_GIRO, pose.y)
    finally:
        robo.freiar()
        print("")
        print("TEMPOS DA COLETA (ms):")
        for nome, ms in tempos:
            print("  %6d  %s" % (ms, nome))
        print("Cubos vistos: %d | entregues: %d | pilhas: %d | sinalizados: %d" % (
            est["vistos"], est["entregues"], est["pilhas"], est["sinalizados"]))
        print("LIXEIRAS (cor -> y):", lixeiras.POR_COR)
        print("CUBOS ENCONTRADOS:")
        for nome, casa, cor in est["cubos"]:
            print("  %-3s x=%5d y=%5d  %s" % (nome, casa[0], casa[1], cor))
    return est["vistos"], est["entregues"]
