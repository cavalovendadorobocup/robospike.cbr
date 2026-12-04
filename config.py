# config.py -- TUDO que se ajusta no robo das rodas (HubDrive) fica aqui.
#
# Coordenadas da coleta (mm): x cresce para dentro da cidade (linha azul em
# x = -892), y cresce para o lado do vermelho onde a rota do Ecoponto termina.

from pybricks.parameters import Port, Direction, Axis

# =============================================================================
# MODOS
# =============================================================================
FAZER_COLETA = True            # False: so a rota do Ecoponto
DEBUG = True                   # mudancas de etapa/cor no terminal
DEBUG_RETA = True              # erro de rumo a cada 500 ms nas retas da rota

# =============================================================================
# HARDWARE
# =============================================================================
PORTA_SENSOR_ESQ = Port.A      # sensor de cor de baixo, esquerdo
PORTA_SENSOR_DIR = Port.B      # sensor de cor de baixo, direito
PORTA_TRAS_DIR = Port.C
PORTA_DIANT_ESQ = Port.D
PORTA_DIANT_DIR = Port.E
PORTA_TRAS_ESQ = Port.F
# velocidade NEGATIVA = robo para frente (testado)
DIRECAO_TRAS_DIR = Direction.COUNTERCLOCKWISE    # C
DIRECAO_DIANT_ESQ = Direction.CLOCKWISE          # D
DIRECAO_DIANT_DIR = Direction.COUNTERCLOCKWISE   # E
DIRECAO_TRAS_ESQ = Direction.CLOCKWISE           # F
SINAL_GIRO_DIREITA = 1
HUB_LADO_CIMA = Axis.Z         # hub deitado, tela para cima
HUB_LADO_FRENTE = Axis.X
SINAL_IMU_HORARIO = 1          # heading aumenta girando para a direita
GIRO_GRAUS_POR_VOLTA = 362.25  # media de 4 medidas 24/11 (calibrar_giro.py): 363.83 362.73 (devagar)
                               # e 360.35 362.10 (rapido)

# Medidas do robo
DIAMETRO_RODA_MM = 64.3        # medido: 5 voltas = 1010 mm
DIST_CENTRO_GARRA_MM = 175     # centro do robo ao centro do cubo preso na garra
DIST_SENSOR_CENTRO_MM = 84     # sensores A/B de baixo a frente do centro
LUZ_SENSOR_A_CHAO = 85         # % da luz do sensor A de baixo (27/11: era 100, o padrao)
LUZ_SENSOR_B_CHAO = 85         # % da luz do sensor B de baixo (os dois em 85%, como pedido)
MM_POR_GRAU = 3.14159265 * DIAMETRO_RODA_MM / 360

# =============================================================================
# CORES DO PISO (sensores A/B de baixo)
# =============================================================================
VERMELHO_H_MIN, VERMELHO_H_MAX, VERMELHO_S_MIN = 330, 15, 70   # 27/11 (luz 85%): vermelho S 85;
                               # casa MARROM no A = (346, 55, 56): com S minimo 45 virava VERMELHO
AMARELO_H_MIN, AMARELO_H_MAX, AMARELO_S_MIN = 35, 85, 25
VERDE_H_MIN, VERDE_H_MAX, VERDE_S_MIN = 110, 172, 20   # 29/11: H max 165 -> 172: o B le o verde com H
                               # 161..163 (2 graus do limite: as vezes dava DESCONHECIDO). O azul comeca em 190
AZUL_H_MIN, AZUL_H_MAX, AZUL_S_MIN = 190, 260, 35
PRETO_V_MAX = 30               # 27/11 (luz 85%): preto A V 14..22, B V 20..26 (com 20 o B nunca lia
                               # preto); o mais escuro que nao e preto: verde no A V 35, azul no A V 39
BRANCO_S_MAX, BRANCO_V_MIN = 40, 50
REFERENCIA_VENCE_DESCONHECIDO = True   # um sensor numa cor da rota e o outro desconhecido: vale a cor

CICLO_MS = 25                  # ciclo da rota (29/11: 25 -> 15 -> 25: com 15 ele ficava parando e lendo)
CICLO_MOVIMENTO_MS = 20        # ciclo do alinhamento fino (pulsos curtos demais travam o robo)
CICLO_LEITURA_MS = 20          # retas, giros, esquadros e deslizes. 29/11: 20 -> 10 -> 20 (com 10 ficava parando e lendo).
                               # o dobro de leituras -> a linha, os cruzamentos e as bordas sao vistos antes
CONFIRMACOES_COR = 3           # leituras iguais para confirmar uma cor
CONFIRMACOES_AMARELO = 1       # amarelo confirma na 1a leitura (vira logo)
CONFIRMACOES_AZUL = 1          # a linha azul tem 2 cm: a -340 deg/s (~5 mm por ciclo) os DOIS sensores
                               # ficam no azul so ~2 ciclos (entrando e saindo um deles le verde =
                               # TRANSICAO e zera a contagem) -> com 3 as vezes passava direto; 29/11:
                               # com 2 tambem ("nao le a linha azul e sai reto") -> 1. Uma leitura
                               # falsa nao estraga: logo depois vem o esquadro, que acha a linha de verdade

# =============================================================================
# ROTA DO ECOPONTO
# =============================================================================
VEL_AVANCO = -400              # deg/s (negativo = frente; era -260 -> -340; 29/11: -370, +9%)
VEL_TRANSICAO = -400           # um sensor no preto e o outro no branco
VEL_SAIDA_VERMELHO = 200       # re
LEITURAS_LIVRES_SAIDA = 3
RE_ADICIONAL_MS = 300
TIMEOUT_SAIDA_VERMELHO_MS = 3500
TIMEOUT_ETAPA_MS = 30000       # 0 = sem limite
SEM_ACAO_SEGUE_EM_FRENTE = True  # cor desconhecida no chao: segue em frente (nao para)
RE_AZUL_MM = 50                # viu o azul no inicio: re de 5 cm antes de girar para Leste
# Distancia das lixeiras no trecho Oeste, medida pelo E (nao depende de onde o robo comecou):
# depois do giro no amarelo, chega devagar ate o E marcar E_PARAR_MM e desliza mais CHEGAR_MAIS_MM.
E_PARAR_MM = 41               # chega devagar ate o E marcar isto (o E nao mede menos de ~40)
CHEGAR_MAIS_MM = 7             # depois do E marcar E_PARAR_MM, continua deslizando isto (sem parar)
                               # ~1 mm mais perto por mm (0 ~2 cm, 5 ~1,5 cm, 20 colado). Historia:
                               # 13 -> o E marcou o minimo a passagem toda e BATEU na vermelha (a ultima);
                               # 10 -> 0 (pedido 2 cm) -> 7 (pedido mais perto, ~1,3 cm) -> 10 (28/11:
                               # com 7 o robo se afastou e o F nao leu as 2 ultimas; com 10 leu as 5)
                               # -> 7 de novo (29/11: atropelava as lixeiras no comeco da leitura; agora a
                               # passagem segue a borda e nao se afasta mais)
                               # maior = mais perto das caixas. 27/11: 20 passou COLADO -> 5 (~1,5 cm)
                               # -> 7 (~1,3 cm) -> 10 (~1 cm) -> 13 (~0,7 cm: o F so le bem perto)
VEL_CHEGAR_E = 100            # deg/s de lado nessa chegada (devagar, mas andando sem parar)
E_ANTES_ULTIMO_MM = 60         # longe (E > 66): desliza ate aqui (o E mede bem) e mede de novo
ESQUADRAR_NO_AMARELO = True    # antes de girar para as lixeiras: esquadra na borda verde/amarelo
                               # (paralela a elas) -> passa reto, paralelo, sem bater. 27/11: ligado;
                               # sem o esquadro do azul na largada a passagem andava torta
# Passagem pelas lixeiras: segura o RUMO (IMU, da largada) e a LINHA: guarda a posicao
# de lado no inicio da passagem (ponto inicial) e corrige qualquer deriva de lado.
MANTER_LINHA_OESTE = True
# O E na passagem so CONTA as lixeiras (lixeiras.py). 28/11 (pedido): o E corrigindo a linha e o
# rumo em cada lixeira entortava a passagem -> 29/11: esse codigo foi removido (E_NA_PASSAGEM).
FIM_PASSAGEM_TOL_MM = 3        # fim da passagem: mais fora que isso da linha do comeco -> volta
# 27/11 (pedido): antes da passagem, PARADO, se alinha na borda amarelo;verde (A no amarelo,
# B no verde); essa posicao e o PONTO PRINCIPAL e o robo segue a borda dali ate o vermelho.
ALINHAR_BORDA_LIXEIRAS = True  # 28/11: confirmado no ler_chao (robo como na passagem): o sensor do
                               # lado das lixeiras e o A -> A no AMARELO e B no VERDE = ~2 cm delas
BORDA_NA_PASSAGEM = True       # 29/11 (pedido): a passagem SEGUE a borda amarelo;verde ate o fim, com o A
                               # no AMARELO e o B no VERDE (antes so se alinhava no comeco e passava reto:
                               # a partir da 3a lixeira ia se afastando). Os dois no verde -> desliza para
                               # as lixeiras; o B no amarelo -> para fora. So desliza: o rumo nao muda.
                               # (28/11 a borda so com o A, junto com o E mexendo no RUMO, entortou: o E
                               # nao mexe mais.) False = passa reto pelo ponto 0, como antes
BORDA_PASSO_MM = 0.5           # por ciclo (~25 ms) fora da borda: quanto a linha anda (~18 mm/s)
BORDA_DENTRO_MAX_MM = 40       # no maximo isso mais perto (pelas rodas) que o ponto principal
BORDA_FORA_MAX_MM = 30         # no maximo isso mais longe
BORDA_E_MAX_MM = 100           # 29/11: so vai para DENTRO com o E ao lado de uma lixeira (E ate isso) e acima
                               # do minimo (E_PARAR_MM): colado nela ou no vao entre duas, nao vai
BORDA_PERTO_MAX_MM = 40        # os dois no verde: desliza de lado para as lixeiras ate o A ficar no
                               # AMARELO e o B no VERDE (no maximo isso). 28/11 (pedido): 0 -> 40 -- o
                               # robo TEM de ficar com um sensor no amarelo e o outro no verde
BORDA_LONGE_MAX_MM = 40        # B fora do verde: desliza no maximo isso para fora
K_LINHA_OESTE = 6              # deg/s de deslize por mm fora da linha
U_MAX_LINHA_OESTE = 60         # deg/s no maximo
E_CONFIAVEL_MM = 44           # abaixo disso o E nao mede direito (minimo ~40)
# (29/11: o modo de calibracao das lixeiras saiu do programa da partida: calibre o F com o calibrar_hsv.bat)
# Referencia no vermelho (depois de ler as lixeiras): vira para o vermelho, anda ate os
# sensores de baixo verem vermelho e da re ate o CENTRO do robo ficar a esta distancia
# dele (a 1a rua fica a ~13 cm do vermelho). Depois gira 90 para o azul.
VEL_ATE_VERMELHO = 120         # deg/s, devagar
MEDIR_TODA_RUA = True          # toda rua e medida no vermelho mais perto (13/43/73 cm)
AJUSTE_RUA_MM = 10             # +1 cm: da 1 cm a mais de re no vermelho (14, 44 e 74 cm)
FOLGA_ATE_VERMELHO_MM = 100    # anda rapido ate isso antes do vermelho, depois devagar
RE_DEVAGAR_VERMELHO_MM = 60    # depois de ver o vermelho: re devagar ate sair dele
# Guia pelos cruzamentos: os dois sensores de baixo no preto = cruzamento de uma
# rua vertical (posicao conhecida). Corrige so QUANTO falta andar (nao desvia).
GUIAR_CRUZAMENTOS = True
LINHAS_VERTICAIS_X = (-750, -450, -150, 150)
MEIA_LINHA_MM = 10             # o sensor ve o preto na borda da linha
TOL_CRUZAMENTO_MM = 120        # so corrige se o cruzamento estiver perto do esperado. 29/11: 60 -> 120:
                               # depois de um giro de 180 o robo sai 45..70 mm do lugar e a correcao era
                               # JOGADA FORA (as transversais seguintes eram lidas no x errado). As
                               # linhas ficam a 300 mm: ate 150 nao confunde uma com a outra
# Distancia ESTRITA: deslize forte e, se sair da faixa, quase para de andar para frente
# ate voltar (assim nao encosta nem se afasta das lixeiras).
VEL_PASSAGEM_LIXEIRAS = -220   # deg/s na passagem pelas lixeiras (era -340: mais tempo para o E corrigir)
# Ajuste da distancia UMA VEZ, parado, antes de passar pelas lixeiras: so com o E
# estavel (varias leituras iguais), num so deslize, e depois nao mexe mais.
E_ESTAVEL_LEITURAS = 5        # leituras seguidas...
E_ESTAVEL_TOL_MM = 4          # ...que variam no maximo isso
AJUSTE_E_MAX_MM = 60          # desliza no maximo isso por vez
AFASTA_E_MM = 15              # E marcando 40 (perto demais, nao sabe quanto): se afasta isso
AJUSTE_E_TENTATIVAS = 7
VEL_AJUSTE_LATERAL = 150      # deg/s

# =============================================================================
# GIROS E ALINHAMENTO
# =============================================================================
GIRO_NORMAL = 650              # 27/11: 420 -> 500; 28/11: 650 -> 750 -> 550 (entortava); 29/11: 550 -> 450 -> 490 -> 560 -> 650 (com a rampa e a freada suave)
                               # (o giro rapido tirava o robo do lugar). Os ultimos GIRO_ZONA_LENTA_GRAUS
                               # continuam a 260 e o alinhamento fino acerta o resto
GIRO_INICIO = 150              # 29/11: o giro comeca a isso e acelera ate GIRO_NORMAL nos primeiros...
GIRO_RAMPA_MS = 250            # ...ms (arrancar a toda escorregava as rodas). Pelo tempo: se o robo
                               # demorar a sair do lugar, acelera do mesmo jeito (nao fica preso a 150)
GIRO_COM_CUBO_DEVAGAR = True   # 29/11: com cubo na garra os giros da coleta usam as velocidades do amarelo
                               # (240/160): depois de pegar, a linha azul corrigia ate +136 mm
GIRO_LENTO = 260
GIRO_NORMAL_AMARELO = 240      # giro logo apos o amarelo (mais devagar)
GIRO_LENTO_AMARELO = 160
GIRO_ZONA_LENTA_GRAUS = 50     # 28/11: 35 -> 40 -> 45; 29/11: 50 e a velocidade desce aos poucos nela (giro 560, suave)
GIRO_TOLERANCIA_GRAUS = 3
GIRO_SENTIDO_ERRADO_GRAUS = 5
GIRO_ERRO_MAX_GRAUS = 25       # sobra maior que isso depois do giro = parada segura
TIMEOUT_GIRO_MS = 6000
ASSENTAR_MS = 150              # espera o robo parar antes de medir

# Alinhamento fino (depois de cada giro e antes de cada movimento)
ALINHAR_TOLERANCIA_GRAUS = 1.0
ALINHAR_ESTAVEL = 3            # leituras seguidas dentro da tolerancia
ALINHAR_KP = 25                # velocidade = KP x erro...
ALINHAR_VEL_MIN = 120          # ...entre este minimo (menos que isso o robo nao gira)...
ALINHAR_VEL_MAX = 200          # ...e este maximo
ALINHAR_TIMEOUT_MS = 2500
ALINHAR_ERRO_MAX_GRAUS = 45

# =============================================================================
# RETAS (PID do rumo)
# =============================================================================
KP_RETA = 14
KI_RETA = 0.6
KD_RETA = 0.8
INTEGRAL_MAX = 50
CORRECAO_MAX = 90
LIMITE_DESVIO_RETA_GRAUS = 30  # erro maior = parada segura
REDIRECIONAR_ATIVO = True      # rota: saiu > 6 graus, para e gira de volta
REDIRECIONAR_ERRO_GRAUS = 6
REDIRECIONAR_MAX_SEGUIDOS = 3
REALINHAR_GRAUS = 6            # coleta: saiu > 6 graus, para e realinha
REALINHAR_MAX = 6

# Andar na coleta
VEL_COLETA = 480               # 29/11: 400 -> 440 (+10%; as rampas cresceram junto). na rua (seguindo a linha / guiando pelos cruzamentos).
                               # 260 -> 340; 28/11: 450 -> 400 (rampas 75/165 mm)
VEL_COLETA_LIVRE = 560         # 29/11: 450 -> 500. 28/11: 850 -> 650 (escorregava e chegava torto na rua); 29/11 (pedido:
                               # mais reto na area verde / no ecoponto): 650 -> 550 -> 450
                               # retas LIVRES (area verde, res longas, sem linha nem cruzamento).
                               # Acelera e freia na mesma taxa (rampa mais comprida).
                               # 27/11: 520; 28/11: 750 -> 850. Parando fora do lugar no verde: 650
VEL_COLETA_LENTA = 120
DIST_DESACELERAR_MM = 195      # 29/11: 165 -> 180 com VEL_COLETA 440 (freia na mesma taxa, nao escorrega). freia aos poucos nesse trecho final (era 110 com VEL_COLETA 340)
DIST_ACELERAR_MM = 90          # 29/11: 75 -> 82 (idem). acelera aos poucos nesse trecho inicial (era 50 com 340)
ALINHAR_ANTES_RETA_GRAUS = 1.0  # antes de uma reta alinha se estiver mais torto que 1 grau (como antes)
VEL_ENTREGA_FATOR = 1.2        # 29/11 (pedido): +20% nas retas e no andar de lado da entrega (ida, lixeiras e volta ao verde)
VEL_LATERAL = 280             # era 250 -> 330; 29/11 (pedido: mais reto na area verde): 330 -> 280
                               # (andar de lado gira e escorrega o robo; mais devagar, menos)
KP_LATERAL = 15
FF_GIRO_LATERAL = -0.235       # medido: o andar de lado pede essa correcao fixa
FF_NO_DESLIZE = True           # 27/11: a mesma correcao quando desliza ANDANDO (seguir a linha,
                               # passagem): antes o PID ficava brigando (ex.: 6 graus torto e corr -82)
CORRECAO_MAX_LATERAL = 250
FATOR_LATERAL = 1.0
SINAL_LATERAL = 1              # medido na partida
FATOR_TRASEIRA_LATERAL = 1.0

# =============================================================================
# MAPA DA ARENA (mm, mapa_arena.py; estimativas +-5 mm)
# =============================================================================
RUAS_COLETA = (600, 300, 0, -300, -600)   # 1a = rua onde a rota termina (medido: 30 cm entre ruas)
X_LIMITE = 150                            # nao passar do Y1
CASAS_TODAS_X = (-600, -300, 0, 300, 600)   # casas das ruas (nossas e do adversario)
ALCANCE_FRENTE_MM = 200                   # do centro do robo ate a ponta da garra (medido)
FOLGA_CUBO_MM = 30                        # a ponta da garra para a 3 cm de um cubo nao visitado
CASAS_RUA_X = (-600, -300, 0)
TRANSVERSAIS_X = (150, -150, -450, -750)  # ordem na volta
SLOTS_Y = (-520, -260, 0, 260, 520)
X_LINHA_AZUL = -892
X_GIRO = -960                  # onde gira 180 (entre a linha azul e o verde)
X_LATERAL = -1044              # centro da area verde: onde anda de lado
X_PLATAFORMA = -1328
# Medido 24/11 na linha azul, da divisa verde/vermelho: 13 + 30+30+30+30 + 13 cm
# -> ruas a 130 mm do vermelho e 300 mm entre si; vermelho em |y| = 730.
Y_VERMELHO_OESTE = 730

# =============================================================================
# COLETA
# =============================================================================
RECUO_DESCER_MM = 25           # depois de ler a cor: recua isso, desce a garra aberta e volta
                               # (nunca desce a garra em cima do cubo)
RECUO_PEGAR_MM = 20            # le a cor e desce a garra com o cubo 20 mm mais longe
# (28/11, pedido: pegou na rua -> gira ali mesmo e segue para o Ecoponto, sem andar antes de girar;
# 29/11 o codigo desligado de "andar ate a encruzilhada / andar X mm depois de pegar" foi removido)
AVANCO_PEGAR_MM = 15           # depois de descer, avanca isso e fecha (era 20: fecha 5 mm mais longe)
AVANCO_PEGAR_TRANSV_MM = 10    # 29/11: transversal, sem re: le com o cubo no meio da garra, desce, avanca isso e pega
VEL_APROX_PEGAR = 60
PROCURAR_CUBO_MM = 32          # o A nao viu nada: avanca devagar ate isso procurando o cubo.
                               # 28/11: 60 -> 32. Os cubos apareceram sempre a 22..28 mm; o PRETO
                               # quase nao aparece para o A e com 60 a garra o empurrava ~4 cm
PROCURAR_CUBO_TRANSV_MM = 12   # 29/11 (pedido): na transversal o robo ja le com o cubo perto (no meio da garra):
                               # procura so isso (com 32 mm empurrava o cubo)
VEL_PROCURA_CUBO = 70          # deg/s (devagar: para antes de encostar)
GUIAR_AZUL_NA_VOLTA = True     # atravessando a linha azul: corrige a posicao por ela
TOL_AZUL_MM = 150              # (corrige erros grandes: rodas patinando)
NAO_PEGAR_COM_BRANCO_OPOSTO = False # transversal: cubo com um BRANCO do outro lado da rua (mesma x) -> nao pega, segue
NAO_PEGAR_COM_BRANCO_AO_LADO = False # transversal: cubo com um BRANCO na transversal do lado (x +-300,
                               # mesma linha) -> abandona (risco de bater no branco = perde pontos).
                               # Antes de pegar, o E/F ja olha a transversal seguinte para saber
# 29/11 (pedido): NAO abandona mais cubo com BRANCO ao lado/do outro lado da rua: esbarrar no branco
# custa -15 e entregar um cubo vale 100 -> vale a pena pegar
SINALIZAR_SEM_LIXEIRA = True   # com TODAS as lixeiras lidas: cubo de cor sem lixeira -> apita e nao pega
DIST_GIRO_TRANSVERSAL_MM = 150 # transversal: gira com o centro a isso do cubo. 28/11: 200 -> 150 = gira
                               # NO MEIO DA RUA, sem o deslize de 5 cm de lado antes (o robo batia no
                               # cubo da transversal do outro lado da rua). A garra passa alta

ASSENTAR_NA_LINHA_MM = 40      # voltando de lado para a rua: procura a linha preta ate isso
SAIR_DA_RUA_MM = 25            # 28/11: virado para o cubo da transversal com os DOIS sensores no
                               # preto (linha da rua): anda isso antes de procurar a da transversal
CENTRAR_EXTRA_MM = 8          # 28/11: depois do sensor sair da linha, desliza mais isso (sem parar)
                               # = (35 mm entre A e B - 20 mm de linha) / 2 -> linha NO MEIO.
                               # Antes parava com a linha encostada no sensor (torta para um lado)
PEGAR_PRETO_TRANSVERSAL = True # transversal: o E viu cubo e o A leu nada -> tenta pegar (cubo preto le como vazio)
ENTRAR_CENTRAR_MM = 40         # 29/11: depois do esquadro na linha azul, entra isso na rua e centra na linha preta
CENTRAR_MAX_MM = 40            # 29/11: centrar na linha medindo as 2 bordas: desliza ate isso para cada lado
PROCURAR_PRETO_LADO_MM = 80    # (<= 0 DESLIGA a busca) transversal: depois de girar, desliza ate isso para a direita procurando o preto
CHEGA_RELER_MM = 10            # cor incerta: chega isso e le de novo (ate 2 vezes)
RECUO_ANTES_DE_GIRAR_MM = 90   # cubo que ficou na rua: recua antes de girar 180. 29/11: 120 -> 60 -> 90 (com 60 o giro
                               # acertava o cubo que ficou: sem plataforma/branco; com 120 a re acertava os de tras)
                               # maior a re de 12 cm acertava os cubos de tras)

# Esquadro na linha azul (corrige o giroscopio e a distancia ao entrar na cidade)
ALINHAR_NA_AZUL = True
FOLGA_AZUL_MM = 50             # comeca o esquadro 5 cm antes da linha azul (fora dela). 29/11: 70 -> 50 (mais rapido)
RECUO_ESQUADRO_MM = 20         # depois da 1a passada, volta isso e esquadra de novo, devagar. 29/11: 30 -> 20 (mais rapido)
VEL_ESQUADRO_FINO = -25        # 2a passada (precisao). 29/11 (pedido: enquadrar mais devagar): -30 -> -20
                               # -> -25 (folga: com um lado freado, devagar demais o outro pode nao andar)
VEL_ESQUADRO_LIXEIRAS = -50    # 1a passada na divisa amarela (de frente para as lixeiras): devagar, nao passa da borda
VEL_ESQUADRO = -80             # 1a passada (so CHEGA na borda: quem mede e a 2a). 29/11: -80 -> -50 -> -80 (demorava). Os sensores A e B ficam so 35 mm um do
                               # outro: 1 mm de diferenca na parada de cada lado ja da 1,6 grau. Mais
                               # devagar, cada lado para mais perto da borda (o rumo medido erra menos)
LIMITE_ESQUADRO_GRAUS = 300
TIMEOUT_ESQUADRO_MS = 7000     # 29/11: 4000 -> 7000 (as passadas ficaram mais devagar)
ESQUADRO_MAX_LARGADA_GRAUS = 20  # na largada/rota (linha azul, borda da partida) o robo foi posto na mao: ate 20
ESQUADRO_MAX_CORRECAO_GRAUS = 8  # 29/11: 20 -> 8: o robo ja chega quase reto (rumo da arena); mais que isso e leitura
                               # errada de um sensor -> nao vale (era quando ele "se enquadrava torto")
ESQUADRO_GIRO_MAX_GRAUS = 10   # numa passada, se girar mais que isso: um sensor nao acha a borda
ESQUADRO_PASSADAS_IGUAIS = 2.5 # as 2 passadas dao o mesmo rumo (graus): esquadro confiavel. 29/11: 1.5 -> 2.5 (a 1a
                               # agora e rapida e menos precisa; o rumo que vale e o da 2a, devagar)
ESQUADRO_CONFIA_DUPLO = 1.0    # 29/11 (pedido: "se calibra e depois anda"): esquadro com 2 passadas iguais
                               # vale INTEIRO: o robo fica como esquadrou e o rumo da arena passa a ser
                               # esse. Com 0.3 ele se alinhava na linha e virava de volta (enviesado). As
                               # passadas ficaram mais devagar (-50/-20): o esquadro erra menos
ESQUADRO_DERIVA_FILTRO = 0.3   # esquadro de 1 passada so (a 2a nao achou a borda): vale so essa parte,
                               # e so se for ate ESQUADRO_CONFIAVEL_GRAUS (pode ser ruido)
# PRIMEIRO PONTO (27/11, sempre ligado): o 1o esquadro confiavel na linha azul (2 passadas
# iguais) fixa o rumo da arena. Os outros esquadros (azul, verde;vermelho e divisa verde;amarelo)
# acertam a POSICAO e o rumo (ESQUADRO_CONFIA_DUPLO). A linha preta so desliza de lado.
CALIBRAR_NO_ECOPONTO = True    # 29/11 (pedido): antes de ir para outra rua (e depois de cada entrega), parado
                               # no meio da area verde virado para as lixeiras, esquadra na divisa
                               # verde;amarelo, acerta o rumo e SO ENTAO anda. (Virado para a cidade, no
                               # comeco da coleta, nao calibra: gira logo para o vermelho)
ESQUADRAR_NA_DIVISA = True     # 29/11: na entrega, ESQUADRA na divisa verde;amarelo (antes so andava ate
                               # ver o amarelo): chega reto na lixeira. Depois de soltar, calibra de novo
                               # na divisa (CALIBRAR_NO_ECOPONTO) antes de voltar para a coleta
ESQUADRO_DIVISA_MAX_GRAUS = 5  # 29/11: na divisa verde;amarelo (entrega e calibracao) o robo ja chega reto pelo
                               # rumo da arena: um esquadro que mande girar mais que isso e leitura errada -> nao
                               # vale (fica no rumo de antes; a posicao da divisa continua valendo)
LIMITE_CALIBRAR_MM = 75        # calibrando: cada passada anda no maximo isso (a divisa fica ~56 mm a
                               # frente dos sensores; a garra nao chega nas lixeiras)
ESQUADRAR_NA_PARTIDA = True   # comecou vendo o vermelho ou o amarelo: esquadra nessa borda antes de girar
ESQUADRAR_NO_VERMELHO = True   # coleta: esquadra na borda verde;vermelho antes de cada rua
ACHAR_VERMELHO_ANTES = True    # 27/11: antes desse esquadro anda devagar ate VER o vermelho e volta
                               # RECUO_ANTES_ESQUADRO_MM (o y das rodas erra depois de andar de lado:
                               # nas ruas de baixo o esquadro falhava "o sensor A nao achou a borda")
RECUO_ANTES_ESQUADRO_MM = 40
GIRAR_PELA_ARENA = True        # giros miram o rumo da arena, nao o do ultimo esquadro
ESQUADRO_CONFIAVEL_GRAUS = 4   # esquadro ate isso atualiza o rumo da arena...
DESVIO_ESQUERDA_MM = 0         # sem deslize na entrada: o robo ja para em cima da linha preta

# Centralizar na linha preta (parado, antes de cada cubo): desliza devagar ate o
# sensor de baixo achar as duas bordas da linha e fica com ela no meio (+ o desvio acima)
VEL_CENTRALIZAR = 220          # deg/s andando de lado na varredura (era 180)
SEGUIR_LINHA_NA_RUA = True     # na rua: A e B seguram o robo com a linha preta no meio deles
U_LINHA = 60                   # deg/s de deslize para trazer a linha de volta ao meio (maximo)
LINHA_PROPORCIONAL = True      # 27/11: desliza proporcional a quanto a linha cobre o sensor
                               # (antes: 0 ou 60 de uma vez = robo ziguezagueando). False = antigo
LINHA_ZONA_MORTA = 0.10        # diferenca A x B (fracao do branco) menor que isso: nao desliza. 29/11:
                               # 0.15 -> 0.10 (corrige assim que a linha encosta num sensor; no branco a
                               # diferenca fica perto de 0 desde que cada sensor tem o seu branco)
LINHA_ERRO_CHEIO = 0.5         # diferenca a partir disso: desliza U_LINHA inteiro
SEGUIR_LINHA_COMECANDO_NELA = True  # a reta comeca com UM sensor em cima da linha preta: segue
                               # mesmo assim (antes desligava o seguir a reta inteira, sem avisar)
# Centralizacao de ONTEM A NOITE (A e B acham as bordas da linha pela cor PRETO):
VEL_BORDAS = 120               # deg/s andando de lado (devagar)
LATERAL_MAX_MM = 40            # na area verde, mais que isso de lado: gira, anda reto e gira
Y_FRENTE_MAX = 520             # ...so entre -520 e 520 (virado para as pontas a garra alcanca o vermelho)
CURTO_ESCURO = 0.55            # "linha" = mais escuro que 55% do branco lido no comeco
LINHA_BRANCO_MIN = 80          # 29/11: comecando uma reta, V acima disso = chao BRANCO da cidade (satura em 100):
                               # um branco so para A e B. Abaixo (linha azul: A ~40, B ~65): cada um o seu

# Lixeiras
# Mais de um cubo na mesma lixeira: cada um e solto num lugar diferente ao longo dela (y).
# Plataformas (REGRAS 2026, secao 6 e "Local de descarte"): 160 mm de comprimento (ao longo das
# lixeiras) x 50 mm de profundidade x 50 mm de altura, sobre retangulos brancos de 160 x 50 mm a 50 mm
# da linha vermelha, 100 mm entre elas. Cubo: 50 mm. Cubo vale se estiver em cima, mesmo que nao
# inteiro; cai ao colocar outro = perdido (-45 se derrubar o anterior).
COMPRIMENTO_PLATAFORMA_MM = 160
PROFUNDIDADE_PLATAFORMA_MM = 50
# 29/11 (pedido: usar as medidas da regra): cada cubo no MEIO de uma METADE da plataforma -> +-40 mm
# do meio (C/4): 3 cm entre os dois cubos e 1,5 cm ate cada ponta. O 3o (29/11, pedido): no lugar do 1o
# (no meio ele caia entre os dois e derrubava os dois).
LUGARES_NA_LIXEIRA_MM = (40, -40, 40)      # = +C/4, -C/4, +C/4
MEIO_MAX_DESVIO_MM = 60        # meio medido mais longe que isso do mapa = leitura ruim: usa o mapa
RE_ANTES_DE_SOLTAR_MM = 8      # chegou na lixeira: da uma re de milimetros e so entao solta
# Chegar na lixeira pela divisa verde;amarelo (medida: a lixeira fica a 12 cm dela). O robo
# anda devagar ate o A/B ver o amarelo e dali anda o que falta: no fim (depois da re) o
# centro do cubo fica CUBO_DENTRO_DA_LIXEIRA_MM depois da frente da lixeira.
LIXEIRA_PELA_DIVISA = True
X_DIVISA_AMARELO = -1184       # x da divisa verde;amarelo (mapa)
DIST_DIVISA_LIXEIRA_MM = 120   # da divisa ate a frente da lixeira (medido)
CUBO_DENTRO_DA_LIXEIRA_MM = PROFUNDIDADE_PLATAFORMA_MM // 2   # centro do cubo no meio da profundidade
                               # da plataforma (25 mm depois da frente; era 26)
PROCURAR_DIVISA_MM = 110       # procura o amarelo ate isso (a divisa fica ~56 mm a frente dos sensores);
                               # nao achou = vai pela conta das rodas
APROXIMAR_LIXEIRA_MM = 10      # ao soltar, para 2 cm mais longe da caixa (era 30: batia nela)
CONTAR_LIXEIRAS_NA_ROTA = True # E/F contam as lixeiras na rota e medem o HSV de cada uma
MOSTRAR_EF_MS = 250
DIST_LIXEIRA_MM = 60           # E <= isto = lixeira ao lado (passa a ~42; no vao le mais longe)
MIN_AMOSTRAS_LIXEIRA = 3       # leituras perto para contar como lixeira
FOLGA_GRUPO_MM = 30            # falha do E menor que isso nao divide a lixeira
MIN_VOTOS_COR = 3              # cor da lixeira: o F precisa le-la pelo menos isso
DIST_MIN_ENTRE_LIXEIRAS_MM = 170  # centros mais perto que isso = a mesma lixeira (sao 260 mm)
LARGURA_MAX_LIXEIRA_MM = 220   # trecho do E mais comprido = 2 lixeiras grudadas: divide pela cor
TOL_SLOT_CONFIAVEL_MM = 90      # com menos de 5 lixeiras: cada uma ate 9 cm da posicao certa
TOL_SLOT_MM = 130              # avisa se a ordem e a distancia andada nao batem

# Sensores E/F do HubGripper (lateral esquerda)
SENSOR_LATERAL_X_MM = -26      # E/F a frente (+) ou atras (-) do centro. 28/11 (fotos do robo): o E
                               # (e o F logo atras dele) fica embaixo, no meio da lateral, ~2,6 cm
                               # para TRAS do centro. Com +25 o robo parava com o E ~5 cm depois do
                               # cubo da transversal (E = 2000): nunca lia. Ajuste aqui se precisar
USAR_F_NA_TRANSVERSAL = True   # 28/11: o E nao viu o cubo mas o F (cor, ao lado do E) leu uma cor de
                               # cubo -> conta como cubo (o sensor A confirma de perto antes de pegar)
AJUSTE_LIXEIRAS_MM = 8        # so para a CONTAGEM das lixeiras: soma ao y estimado (e ao MEIO medido) de
                               # cada uma. 28/11: 25 (elas sairam ~25 mm antes do lugar). 29/11: 25 -> 8:
                               # nos 2 ultimos logs o meio medido saiu em media 17 mm ALEM da lixeira
                               # (+1..+28): somado aos 36 mm do lugar do cubo, a ponta do cubo ficava a
                               # ate 89 mm do meio e a plataforma acaba em 80 -> o cubo caia na ponta
DIST_CUBO_LATERAL_MM = 150     # E <= isto = cubo ao lado (28/11: 100 -> 150; cubos leram 40..69,
                               # transversal vazia leu 226 ou mais)
RE_TRANSVERSAL_MAX_MM = 200   # transversal atras do robo: volta de re ate isso para olhar
                               # (D3/E3: de x=-255 ate -150 = 105 mm. 28/11: 120 -> 200: rua bloqueada
                               # por um cubo, a transversal de tras ficava a ~185 mm e nao era olhada)
TRASEIRA_MM = 110              # do centro do robo ate a traseira (90) + folga: de re, para antes do cubo. 29/11: 90 -> 110
                               # (mais rapido, de re ele passava do ponto e acertava os cubos de tras)
REVISAO_FINAL = True           # 28/11: depois das 5 ruas, se sobrar tempo, passa de novo por elas
                               # (de baixo para cima) procurando cubo nao lido ou reposto
TEMPO_PARTIDA_MS = 720000      # a partida tem 12 min, contados do BLUETOOTH na largada
TEMPO_RUA_REVISAO_MS = 1000    # so revisa mais uma rua se faltar pelo menos isso. 29/11 (pedido): 75000 -> 1000 =
                               # o loop vai ate o fim dos 12 min (o juiz para o robo no fim)
LEITURAS_LATERAL = 8          # parado na transversal (28/11: 5 -> 8; 2 perto ja = cubo)
F_V_MIN_CUBO = 5               # 28/11: cor do F so conta como CUBO da transversal com V >= isto e
                               # 2 leituras (V 2..3 = cor fraca de longe, ex. cubo do quadrado do meio)
VARRER_TRANSVERSAL_MM = 35     # 28/11: parado nao viu cubo: continua devagar isso no sentido em que chegou
                               # olhando o E e o F (0 = desliga). ~0,7 s a mais por transversal vazia
E_CUBO_CERTO_MM = 100          # 28/11: parado, E ate isso = cubo da transversal com certeza. Entre
                               # isso e DIST_CUBO_LATERAL_MM so vale se o E ANDANDO tambem viu algo
                               # no x da transversal (senao e o cubo do quadrado do meio, de lado)
JANELA_E_MM = 70              # 28/11: andando, o E tambem olha; viu cubo ate isso do x da (29/11: 50 -> 70: depois de girar 180 o x erra)
                               # transversal = tem cubo (o robo pode parar uns cm fora do x certo
                               # e o feixe do ultrassom e estreito)

# Comunicacao com o HubGripper
# Canais pouco usados (na competicao outros robos Pybricks usam 1 e 2) e uma assinatura:
# cada hub so aceita mensagem com ASSINATURA_RADIO no fim (de outro robo e ignorada).
CANAL_COMANDO = 41
CANAL_STATUS = 42
ASSINATURA_RADIO = 73            # pequena: a mensagem de radio tem tamanho maximo
TIMEOUT_GARRA_MS = 8000         # sem resposta: reenvia (comando comecado espera ate 3x)

