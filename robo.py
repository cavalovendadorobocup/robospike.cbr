# robo.py -- hardware do HubDrive e os movimentos basicos (retas, giros,
# andar de lado e alinhamento pelo giroscopio).

from pybricks.hubs import PrimeHub
from pybricks.pupdevices import Motor, ColorSensor
from pybricks.parameters import Button, Color
from pybricks.tools import wait, StopWatch

from config import *
from comum import ParadaSegura, norm180, limitar
from cores import classificar_hsv, combinar, FiltroCor, VERMELHO, VERDE, AMARELO, BRANCO, AZUL, PRETO


class Pid:
    """Controle do rumo (PID). correcao() > 0 = precisa virar para a direita."""

    def __init__(self, robo, kp=KP_RETA, corr_max=CORRECAO_MAX):
        self.robo = robo
        self.kp = kp
        self.corr_max = corr_max
        self.cron = StopWatch()
        self.reiniciar()

    def reiniciar(self):
        self.erro = None
        self.t = 0
        self.soma = 0.0

    def correcao(self):
        agora = self.cron.time()
        erro = norm180(self.robo.alvo - self.robo.rumo())
        if abs(erro) > LIMITE_DESVIO_RETA_GRAUS:
            raise ParadaSegura("rumo desviou %.0f graus (confira SINAL_IMU_HORARIO e o hub)" % erro)
        der = 0.0
        if self.erro is not None:
            dt = (agora - self.t) / 1000.0
            if 0 < dt < 0.3:
                der = norm180(erro - self.erro) / dt
                self.soma = limitar(self.soma + erro * dt, -INTEGRAL_MAX, INTEGRAL_MAX)
            else:
                self.soma = 0.0
        self.erro = erro
        self.t = agora
        c = self.kp * erro + KI_RETA * self.soma + KD_RETA * der
        return limitar(c, -self.corr_max, self.corr_max) * SINAL_GIRO_DIREITA


class Robo:
    def __init__(self):
        try:
            from pybricks.messaging import BLERadio
            self.hub = PrimeHub(top_side=HUB_LADO_CIMA, front_side=HUB_LADO_FRENTE)
            self.radio = BLERadio(broadcast_channel=CANAL_COMANDO,
                                  observe_channels=[CANAL_STATUS])
        except ImportError:
            self.hub = PrimeHub(top_side=HUB_LADO_CIMA, front_side=HUB_LADO_FRENTE,
                                broadcast_channel=CANAL_COMANDO,
                                observe_channels=[CANAL_STATUS])
            self.radio = self.hub.ble
        self.hub.system.set_stop_button((Button.CENTER, Button.BLUETOOTH))
        self.fator_vel = 1.0                     # > 1 so na entrega (VEL_ENTREGA_FATOR)

        self.sensor_esq = ColorSensor(PORTA_SENSOR_ESQ)
        self.sensor_dir = ColorSensor(PORTA_SENSOR_DIR)
        self.sensor_esq.lights.on(LUZ_SENSOR_A_CHAO)
        self.sensor_dir.lights.on(LUZ_SENSOR_B_CHAO)
        self.m_tras_dir = Motor(PORTA_TRAS_DIR, DIRECAO_TRAS_DIR)
        self.m_diant_esq = Motor(PORTA_DIANT_ESQ, DIRECAO_DIANT_ESQ)
        self.m_diant_dir = Motor(PORTA_DIANT_DIR, DIRECAO_DIANT_DIR)
        self.m_tras_esq = Motor(PORTA_TRAS_ESQ, DIRECAO_TRAS_ESQ)
        self.lado_esq = (self.m_diant_esq, self.m_tras_esq)   # D, F
        self.lado_dir = (self.m_diant_dir, self.m_tras_dir)   # E, C
        self.todos = (self.m_diant_esq, self.m_tras_esq, self.m_diant_dir, self.m_tras_dir)

        self.alvo = 0                  # rumo-alvo (positivo = direita)
        self.pid = Pid(self)           # PID das retas da rota
        self.cron_dbg = StopWatch()
        self.cron_redir = StopWatch()
        self.redir_t = -100000
        self.redir_conta = 0
        self.cron_partida = StopWatch()  # tempo desde a largada
        self.ao_andar = None             # f(mm andados) chamada a cada ciclo das retas

    # ---- motores --------------------------------------------------------------
    def freiar(self):
        for m in self.todos:
            m.brake()

    def freiar_lado_esq(self):
        for m in self.lado_esq:
            m.brake()

    def freiar_lado_dir(self):
        for m in self.lado_dir:
            m.brake()

    def rodar(self, vel_esq, vel_dir):
        for m in self.lado_esq:
            m.run(vel_esq)
        for m in self.lado_dir:
            m.run(vel_dir)

    def girar_motores(self, vel):
        """Gira no lugar: vel > 0 para a direita."""
        self.rodar(-vel * SINAL_GIRO_DIREITA, vel * SINAL_GIRO_DIREITA)

    def _de_lado(self, v, c):
        """Mecanum: v > 0 desliza para a direita (com SINAL_LATERAL); c corrige o rumo."""
        self.m_diant_esq.run(-v - c)
        self.m_tras_esq.run(v * FATOR_TRASEIRA_LATERAL - c)
        self.m_diant_dir.run(v + c)
        self.m_tras_dir.run(-v * FATOR_TRASEIRA_LATERAL + c)

    def lado_mm(self):
        """Quanto o robo andou DE LADO desde o zero, pelas rodas (mm, + = direita).
        Andar para frente e girar nao mudam esse valor (mecanum)."""
        de = self.m_diant_esq.angle()
        te = self.m_tras_esq.angle()
        dd = self.m_diant_dir.angle()
        td = self.m_tras_dir.angle()
        return (-de + te + dd - td) / 4 * SINAL_LATERAL * MM_POR_GRAU * FATOR_LATERAL

    def _andou_mm(self, inicio):
        """Distancia das rodas (soma absoluta, serve para andar de lado)."""
        total = 0
        for i in range(4):
            total += abs(self.todos[i].angle() - inicio[i])
        return total / 4 * MM_POR_GRAU

    def progresso_mm(self):
        """Quanto andou PARA A FRENTE desde o zero (re desconta; giros se cancelam)."""
        total = 0
        for m in self.todos:
            total += m.angle()
        return -total / 4 * MM_POR_GRAU

    # ---- sensores -------------------------------------------------------------
    def ler_ab(self):
        """(cor do A esquerdo, cor do B direito), cada uma classificada."""
        a = self.sensor_esq.hsv()
        b = self.sensor_dir.hsv()
        return classificar_hsv(a.h, a.s, a.v), classificar_hsv(b.h, b.s, b.v)

    def ler_chao(self):
        """Cor do piso juntando o A e o B (um vermelho = vermelho)."""
        a, b = self.ler_ab()
        return combinar(a, b)

    def brilho_chao(self):
        """(cor juntando A e B, brilho V do A, brilho V do B)."""
        a = self.sensor_esq.hsv()
        b = self.sensor_dir.hsv()
        cor = combinar(classificar_hsv(a.h, a.s, a.v), classificar_hsv(b.h, b.s, b.v))
        return cor, a.v, b.v

    def rumo(self):
        """Rumo pela IMU: positivo = girou para a direita."""
        # GIRO_GRAUS_POR_VOLTA: quanto a IMU marca numa volta de verdade (calibrar_giro.py)
        return SINAL_IMU_HORARIO * self.hub.imu.heading() * (360.0 / GIRO_GRAUS_POR_VOLTA)

    def reiniciar_pid(self):
        self.pid.reiniciar()

    # ---- partida --------------------------------------------------------------
    def inicializar(self):
        self.hub.light.on(Color.BLUE)
        print("Aguardando IMU (deixe o robo parado)...")
        cron = StopWatch()
        while not (self.hub.imu.ready() and self.hub.imu.stationary()):
            if cron.time() > 3000:
                cron.reset()
                print("  ainda esperando a IMU: o robo precisa ficar totalmente parado")
            wait(100)
        self.hub.imu.reset_heading(0)
        self.freiar()
        for m in self.todos:
            m.reset_angle(0)

    def aguardar_partida(self):
        """Espera verde confirmado e o botao Bluetooth."""
        print("Coloque na area verde e aperte BLUETOOTH.")
        filtro = FiltroCor()
        while True:
            verde = filtro.atualizar(self.ler_chao()) == VERDE
            self.hub.light.on(Color.GREEN if verde else Color.ORANGE)
            if verde and Button.BLUETOOTH in self.hub.buttons.pressed():
                break
            wait(CICLO_MS)
        self.cron_partida.reset()                # o relogio da partida (12 min) comeca aqui
        while Button.BLUETOOTH in self.hub.buttons.pressed():
            wait(20)

    # ---- alinhamento e giros --------------------------------------------------
    def alinhar_fino(self, erro_max=ALINHAR_ERRO_MAX_GRAUS, parar_no_vermelho=True):
        """Gira no lugar ate o rumo-alvo, mais devagar perto do angulo certo; so aceita
        a menos de ALINHAR_TOLERANCIA_GRAUS, parado ali por ALINHAR_ESTAVEL leituras."""
        self.freiar()
        wait(ASSENTAR_MS)
        cron = StopWatch()
        dentro = 0
        while cron.time() < ALINHAR_TIMEOUT_MS:
            erro = norm180(self.alvo - self.rumo())
            if abs(erro) > erro_max:
                raise ParadaSegura("rumo %.0f graus fora do alvo" % erro)
            if self.ler_chao() == VERMELHO:
                if parar_no_vermelho:
                    raise ParadaSegura("vermelho durante o alinhamento")
                break
            if abs(erro) <= ALINHAR_TOLERANCIA_GRAUS:
                self.freiar()
                dentro += 1
                if dentro >= ALINHAR_ESTAVEL:
                    break
            else:
                dentro = 0
                v = limitar(ALINHAR_KP * abs(erro), ALINHAR_VEL_MIN, ALINHAR_VEL_MAX)
                self.girar_motores(v if erro > 0 else -v)
            wait(CICLO_MOVIMENTO_MS)
        self.freiar()
        self.reiniciar_pid()

    def girar(self, graus, suave=False):
        """graus > 0: direita; < 0: esquerda. Pela IMU, termina com alinhamento fino.
        O alvo vira o angulo pretendido (nao a leitura)."""
        self.freiar()
        sentido = 1 if graus > 0 else -1
        rapido = GIRO_NORMAL_AMARELO if suave else GIRO_NORMAL
        lento = GIRO_LENTO_AMARELO if suave else GIRO_LENTO
        cron = StopWatch()
        ultimo = self.rumo()
        prog = 0.0
        while True:
            if cron.time() > TIMEOUT_GIRO_MS:
                raise ParadaSegura("timeout do giro de %d" % graus)
            if self.ler_chao() == VERMELHO:
                raise ParadaSegura("vermelho durante o giro")
            atual = self.rumo()
            prog += norm180(atual - ultimo)
            ultimo = atual
            feito = prog * sentido
            if feito < -GIRO_SENTIDO_ERRADO_GRAUS:
                raise ParadaSegura("giro no sentido inesperado")
            restante = abs(graus) - feito
            if restante <= GIRO_TOLERANCIA_GRAUS:
                break
            # 29/11 (pedido: girar mais rapido e suave): nos ultimos GIRO_ZONA_LENTA_GRAUS a velocidade
            # desce AOS POUCOS ate a lenta (antes caia de uma vez: tranco e escorregao)
            v = rapido if restante > GIRO_ZONA_LENTA_GRAUS else (
                lento + (rapido - lento) * restante / GIRO_ZONA_LENTA_GRAUS)
            t = cron.time()
            if t < GIRO_RAMPA_MS:
                # 29/11: comeca devagar e acelera aos poucos. Arrancando de uma vez a toda o robo
                # escorregava no giro e SAIA DO LUGAR: depois de um giro de 180 a linha azul corrigia
                # +45..70 mm (+136 com cubo) e na transversal a linha aparecia ~4 cm para o lado.
                # Pelo TEMPO (nao pelo angulo): se demorar a sair do lugar, acelera do mesmo jeito
                v = min(v, GIRO_INICIO + (rapido - GIRO_INICIO) * t / GIRO_RAMPA_MS)
            self.girar_motores(v * sentido)
            wait(CICLO_LEITURA_MS)
        self.freiar()
        self.alvo = self.alvo + graus
        self.alinhar_fino(GIRO_ERRO_MAX_GRAUS)

    # ---- rota: um ciclo de reta -------------------------------------------------
    def rodar_com_lado(self, vel_esq, vel_dir, u, ff_giro=False):
        """Anda para frente (vel_esq/vel_dir) e ao mesmo tempo desliza u deg/s
        (u > 0 = direita), sem girar (mecanum). ff_giro (so na coleta, seguindo a linha):
        soma a correcao fixa de giro do andar de lado (FF_GIRO_LATERAL). Na passagem pelas
        lixeiras NAO (28/11: com ela o robo passou a bater nas lixeiras)."""
        u = u * SINAL_LATERAL
        if FF_NO_DESLIZE and ff_giro:
            ff = FF_GIRO_LATERAL * u * SINAL_GIRO_DIREITA
            vel_esq -= ff
            vel_dir += ff
        self.m_diant_esq.run(vel_esq - u)
        self.m_tras_esq.run(vel_esq + u)
        self.m_diant_dir.run(vel_dir + u)
        self.m_tras_dir.run(vel_dir - u)

    def avancar_ciclo(self, vel, redirecionar=False, lado=0):
        """Um ciclo de reta (frente se vel < 0) mantendo o rumo pelo PID. Com
        redirecionar=True, se sair mais de REDIRECIONAR_ERRO_GRAUS, para e realinha.
        lado: deslize ao mesmo tempo (deg/s, > 0 direita)."""
        erro = norm180(self.alvo - self.rumo())
        if redirecionar and REDIRECIONAR_ATIVO and abs(erro) > REDIRECIONAR_ERRO_GRAUS:
            self.redirecionar(erro)
            return
        c = self.pid.correcao()
        if DEBUG_RETA and self.cron_dbg.time() >= 500:
            self.cron_dbg.reset()
            print("reta: alvo %.1f rumo %.1f erro %.1f corr %.1f" % (
                self.alvo, self.rumo(), erro, c))
        if lado:
            self.rodar_com_lado(vel - c, vel + c, lado)
        else:
            self.rodar(vel - c, vel + c)

    def redirecionar(self, erro):
        """Saiu do rumo numa reta: para e gira de volta. Muitas vezes seguidas = parada."""
        agora = self.cron_redir.time()
        self.redir_conta = self.redir_conta + 1 if agora - self.redir_t < 2000 else 1
        self.redir_t = agora
        if self.redir_conta > REDIRECIONAR_MAX_SEGUIDOS:
            raise ParadaSegura("perdeu o rumo %d vezes seguidas" % self.redir_conta)
        if DEBUG:
            print("REDIRECIONANDO: erro %.1f graus (alvo %.1f)" % (erro, self.alvo))
        self.alinhar_fino(180, parar_no_vermelho=False)

    def sair_do_vermelho(self):
        """Re ate 3 leituras seguidas sem vermelho + RE_ADICIONAL_MS sem vermelho."""
        self.freiar()
        self.reiniciar_pid()
        cron = StopWatch()
        livres = 0
        margem = None
        while True:
            if cron.time() > TIMEOUT_SAIDA_VERMELHO_MS:
                raise ParadaSegura("timeout saindo do vermelho")
            if self.ler_chao() == VERMELHO:
                livres = 0
                margem = None
            else:
                livres += 1
                if livres >= LEITURAS_LIVRES_SAIDA and margem is None:
                    margem = StopWatch()
            if margem is not None and margem.time() >= RE_ADICIONAL_MS:
                break
            self.avancar_ciclo(VEL_SAIDA_VERMELHO)
            wait(CICLO_MOVIMENTO_MS)
        self.freiar()

    # ---- coleta: retas e deslizes por distancia ---------------------------------
    def anda_ate_cor(self, cor, max_mm):
        """Anda reto devagar (rumo pela IMU) ate o A ou o B ver `cor` 2 leituras seguidas.
        Devolve (achou, mm andados)."""
        self.alinhar_fino(parar_no_vermelho=False)
        pid = Pid(self)
        inicio = self.progresso_mm()
        cont = 0
        achou = False
        while abs(self.progresso_mm() - inicio) < max_mm:
            a, b = self.ler_ab()
            cont = cont + 1 if (a == cor or b == cor) else 0
            if cont >= 2:
                achou = True
                break
            c = pid.correcao()
            self.rodar(-VEL_ATE_VERMELHO - c, -VEL_ATE_VERMELHO + c)
            wait(CICLO_MOVIMENTO_MS)
        self.freiar()
        wait(ASSENTAR_MS)
        return achou, abs(self.progresso_mm() - inicio)

    def anda_ate_vermelho(self, max_mm, re_mm=0):
        """Anda reto devagar (rumo pela IMU) ate os sensores de baixo verem vermelho e
        depois da re_mm (sem parar por estar no vermelho). Devolve True se achou."""
        self.alinhar_fino(parar_no_vermelho=False)
        pid = Pid(self)
        inicio = self.progresso_mm()
        cont = 0
        achou = False
        while abs(self.progresso_mm() - inicio) < max_mm:
            cont = cont + 1 if self.ler_chao() == VERMELHO else 0
            if cont >= 2:
                achou = True
                break
            c = pid.correcao()
            self.rodar(-VEL_ATE_VERMELHO - c, -VEL_ATE_VERMELHO + c)
            wait(CICLO_MOVIMENTO_MS)
        self.freiar()
        wait(ASSENTAR_MS)
        if achou and re_mm > 0:
            devagar = min(re_mm, RE_DEVAGAR_VERMELHO_MM)   # devagar so ate sair do vermelho
            pid = Pid(self)
            ini = self.progresso_mm()
            while ini - self.progresso_mm() < devagar:
                c = pid.correcao()
                self.rodar(VEL_ATE_VERMELHO - c, VEL_ATE_VERMELHO + c)
                wait(CICLO_MOVIMENTO_MS)
            self.freiar()
            wait(ASSENTAR_MS)
            resto = re_mm - (ini - self.progresso_mm())
            if resto > 1:
                self.reta(-resto)                # o resto da re na velocidade normal
        return achou

    def reta(self, dist_mm, vel_max=None, seguir_linha=False, ao_cruzar=None, cor_cruzar="PRETO",
             linha_ate_mm=None):
        """Anda dist_mm (> 0 frente, < 0 re) mantendo o rumo. Alinha antes; se sair
        mais de REALINHAR_GRAUS no caminho, para e realinha. seguir_linha: na rua, se a
        linha preta encosta num sensor de baixo, desliza de leve (sem girar) para o
        lado dela, ate ela voltar para o meio dos dois."""
        if abs(dist_mm) < 1:
            return
        lim = None
        wa = wb = 1                              # BRANCO de cada sensor (o mais claro ja visto)
        if seguir_linha:
            _, va0, vb0 = self.brilho_chao()
            claro = max(va0, vb0)
            escuro = min(va0, vb0)
            if claro >= 30 and escuro >= claro * CURTO_ESCURO:   # comeca com a linha no meio
                lim = claro * CURTO_ESCURO
                # Na linha AZUL (toda ida pela rua) o A le ~40 e o B ~65: cada sensor comeca com o que
                # ELE le (senao essa diferenca virava erro e o robo deslizava na saida). No BRANCO,
                # um branco so para os dois: 29/11 com cada um o seu, uma linha ja embaixo de PARTE
                # de um sensor (le ~60) virava o "branco" dele e o robo seguia torto, fora do meio
                wa, wb = (claro, claro) if claro >= LINHA_BRANCO_MIN else (va0, vb0)
            elif SEGUIR_LINHA_COMECANDO_NELA and claro >= 50:
                # comeca com a linha embaixo de UM sensor (toda ou so uma parte: 28/11 com so uma
                # parte ele nem seguia), o outro no branco: segue; o deslize traz a linha para o meio
                lim = claro * CURTO_ESCURO
                wa = wb = claro
        sinal = 1 if dist_mm > 0 else -1
        alvo_mm = abs(dist_mm)
        if abs(norm180(self.alvo - self.rumo())) > ALINHAR_ANTES_RETA_GRAUS:
            self.alinhar_fino()                  # so para e gira se estiver torto mesmo
        pid = Pid(self)
        inicio = self.progresso_mm()
        limite_ms = alvo_mm / (VEL_COLETA_LENTA * MM_POR_GRAU) * 1000 * 2 + 2000
        # reta LIVRE (sem seguir linha, sem cruzamento, sem limite): na area verde, res
        # longas -> VEL_COLETA_LIVRE. Na rua (linha/cruzamentos) continua VEL_COLETA
        topo = VEL_COLETA * self.fator_vel
        if not seguir_linha and ao_cruzar is None and vel_max is None:
            topo = VEL_COLETA_LIVRE * self.fator_vel
        f = (topo - VEL_COLETA_LENTA) / (VEL_COLETA - VEL_COLETA_LENTA)
        d_acel, d_freia = DIST_ACELERAR_MM * f, DIST_DESACELERAR_MM * f
        cron = StopWatch()
        realinhou = 0
        no_cruzamento = 0                        # leituras seguidas com os dois no preto
        um_lado = 0                              # leituras seguidas com a linha embaixo de UM sensor
        while True:
            cor, va, vb = self.brilho_chao()
            if ao_cruzar is not None:
                a, b = self.ler_ab()
                if a == cor_cruzar and b == cor_cruzar:
                    no_cruzamento += 1
                    if no_cruzamento == 2:       # cruzamento: corrige so quanto falta
                        alvo_mm += ao_cruzar(sinal * (self.progresso_mm() - inicio))
                else:
                    no_cruzamento = 0
            if cor == VERMELHO:
                raise ParadaSegura("vermelho na reta")
            if self.ao_andar is not None:        # ex.: o E olhando as transversais andando
                self.ao_andar(sinal * (self.progresso_mm() - inicio))
            if seguir_linha and lim is None:
                # a reta comecou em cima do cruzamento (as casas param com os sensores logo
                # depois da linha vertical): segue a linha assim que os dois virem o branco
                # dos lados dela (antes ficava SEM seguir a reta inteira e o robo entortava)
                # 28/11: ou UM no branco e o outro escuro (a linha embaixo dele, toda ou uma parte)
                # por 2 leituras = o robo esta deslocado: segue tambem (antes esperava os dois no
                # branco, que nunca vinha, e o robo ia torto atropelando os cubos)
                cl = max(va, vb)
                um_na_linha = cl >= 50 and min(va, vb) < cl * CURTO_ESCURO
                um_lado = um_lado + 1 if um_na_linha else 0
                if cl >= 30 and min(va, vb) >= cl * CURTO_ESCURO:
                    claro = cl
                    lim = cl * CURTO_ESCURO
                    wa, wb = (cl, cl) if cl >= LINHA_BRANCO_MIN else (va, vb)   # (como acima)
                elif um_lado >= 2:
                    claro = cl
                    lim = cl * CURTO_ESCURO
                    wa = wb = cl                     # so um no branco: vale para os dois
            restante = alvo_mm - sinal * (self.progresso_mm() - inicio)
            if restante <= 0:
                break
            if linha_ate_mm is not None and seguir_linha and alvo_mm - restante >= linha_ate_mm:
                seguir_linha = False             # saindo da rua: a linha preta acaba no azul
                lim = None
            if cron.time() > limite_ms:
                raise ParadaSegura("reta nao terminou (travou?)")
            erro = norm180(self.alvo - self.rumo())
            if abs(erro) > REALINHAR_GRAUS and realinhou < REALINHAR_MAX:
                realinhou += 1
                print("  (torto %.1f graus: para e realinha, faltam %d mm)" % (erro, restante))
                self.alinhar_fino()
                pid = Pid(self)
                cron.reset()
                continue
            feito = alvo_mm - restante
            # rampa: acelera no comeco e freia aos poucos no fim (sem trancos). Mais rapido
            # a rampa fica mais comprida: a aceleracao/freada por mm continua a mesma
            mag = topo
            if feito < d_acel:
                mag = VEL_COLETA_LENTA + (topo - VEL_COLETA_LENTA) * feito / d_acel
            if restante < d_freia:
                mag = min(mag, VEL_COLETA_LENTA + (topo - VEL_COLETA_LENTA) * restante / d_freia)
            if vel_max is not None and mag > vel_max:
                mag = vel_max
            vel = -mag * sinal
            c = pid.correcao()
            u = 0
            if lim is not None:
                # 28/11: o branco de CADA sensor e o mais claro que ele ja viu nesta reta. Antes o
                # "branco" era o que os dois liam no COMECO: comecando em cima da linha AZUL (toda
                # ida pela rua) ele valia o azul (~40), nao o branco (~100) -> qualquer diferenca
                # entre o A e o B no branco virava erro e o robo deslizava sozinho para o lado
                # (desalinhava rua apos rua). Agora cada um e comparado com o SEU branco
                if va > wa:
                    wa = va
                if vb > wb:
                    wb = vb
                lim = max(wa, wb) * CURTO_ESCURO
            if lim is not None and LINHA_PROPORCIONAL:
                # PROPORCIONAL: quanto mais a linha cobre um sensor, mais desliza para ela
                # (A mais escuro = linha para a esquerda). Os dois iguais (branco dos dois
                # lados, ou cruzamento): nao desliza.
                e = vb / wb - va / wa
                if abs(e) > LINHA_ZONA_MORTA:
                    u = -U_LINHA * max(-1.0, min(1.0, e / LINHA_ERRO_CHEIO))
            elif lim is not None:
                if va < lim and vb >= lim:       # linha encostou no A (esquerda)
                    u = -U_LINHA
                elif vb < lim and va >= lim:     # encostou no B (direita)
                    u = U_LINHA
            if u:
                self.rodar_com_lado(vel - c, vel + c, u, True)
            else:
                self.rodar(vel - c, vel + c)
            wait(CICLO_LEITURA_MS)
        self.freiar()

    def lateral(self, dist_mm, vel=VEL_LATERAL):
        """Desliza dist_mm (> 0 para a DIREITA do robo, < 0 esquerda) mantendo o rumo.
        Andar de lado gira um pouco o robo: no fim, para e realinha."""
        if abs(dist_mm) < 1:
            return
        vel *= self.fator_vel
        v = vel * (1 if dist_mm > 0 else -1) * SINAL_LATERAL
        alvo_mm = abs(dist_mm)
        self.alinhar_fino(parar_no_vermelho=False)   # so gira no lugar: nao invade o vermelho
        pid = Pid(self, KP_LATERAL, CORRECAO_MAX_LATERAL)
        inicio = [m.angle() for m in self.todos]
        limite_ms = alvo_mm / (vel * MM_POR_GRAU * FATOR_LATERAL) * 1000 * 3 + 2000
        cron = StopWatch()
        while True:
            if self.ler_chao() == VERMELHO:              # nao entra no vermelho: para aqui
                print("  (vermelho andando de lado: para aqui)")
                break
            if self._andou_mm(inicio) * FATOR_LATERAL >= alvo_mm:
                break
            if cron.time() > limite_ms:
                raise ParadaSegura("andar de lado nao terminou")
            c = pid.correcao() + FF_GIRO_LATERAL * v * SINAL_GIRO_DIREITA
            self._de_lado(v, c)
            wait(CICLO_MOVIMENTO_MS)
        self.freiar()
        wait(ASSENTAR_MS)
        self.alinhar_fino(parar_no_vermelho=False)

    def dist_e(self):
        """Distancia do sensor E (lateral esquerda, no HubGripper), ou None."""
        try:
            st = self.radio.observe(CANAL_STATUS)
        except (RuntimeError, ValueError):      # pacote BLE danificado: espera o proximo
            return None
        ok = isinstance(st, tuple) and len(st) >= 9 and st[8] == ASSINATURA_RADIO
        return st[2] if ok else None

    def _passada_borda(self, cor, vel, de=None, limite=LIMITE_ESQUADRO_GRAUS):
        """Anda devagar para a frente; cada lado para quando o SEU sensor de baixo
        (A esq, B dir) passa da cor `de` (ex.: VERDE) para `cor` (ex.: AZUL): a borda
        entre as duas. True se os dois acharam. Se girar demais, desiste (nao sai do eixo)."""
        frentes = (self.m_diant_esq, self.m_diant_dir)
        ini = [frentes[0].angle(), frentes[1].angle()]
        rumo_ini = self.rumo()
        saiu = [False, False]
        fora = [0, 0]                            # leituras seguidas fora da cor (sem ver `de`)
        cont = [0, 0]
        ok = [False, False]
        self.rodar(vel, vel)
        cron = StopWatch()
        while not (ok[0] and ok[1]):
            a, b = self.ler_ab()
            if VERMELHO in (a, b) and cor != VERMELHO:
                self.freiar()
                print("  !! esquadro em %s: vermelho embaixo" % cor)
                return False
            if abs(norm180(self.rumo() - rumo_ini)) > ESQUADRO_GIRO_MAX_GRAUS:
                self.freiar()
                print("  !! esquadro em %s: girou > %d graus" % (
                    cor, ESQUADRO_GIRO_MAX_GRAUS))
                return False
            for i in range(2):
                if ok[i]:
                    continue
                c = (a, b)[i]
                # o B satura no amarelo (le BRANCO): no amarelo ele vale pela SAIDA do verde
                b_amarelo = i == 1 and cor == AMARELO
                if not saiu[i]:
                    fora[i] = fora[i] + 1 if c != cor else 0
                    saiu[i] = (c == de) if de is not None else (c != cor)
                    if de is not None and fora[i] >= 4:
                        saiu[i] = True           # nao viu `de` mas esta fora da cor: vale
                    if b_amarelo:
                        saiu[i] = c == VERDE
                    cont[i] = 0
                else:
                    # 29/11: o B so chega no amarelo DE VERDADE (le BRANCO ou AMARELO). Antes valia
                    # qualquer coisa que nao fosse verde: um ruido parava o lado do B antes da borda,
                    # o robo ficava girado e a entrega caia antes, depois ou do lado da lixeira
                    # Na linha AZUL o A as vezes le PRETO (azul escuro: (220, 31, 22) ~ preto (220, 27, 21),
                    # desde que o preto vai ate V 30): ele chegava atrasado e o esquadro saia torto.
                    # Vindo do verde, o 1o escuro e a propria linha azul -> PRETO tambem vale
                    chegou = (c in (BRANCO, AMARELO)) if b_amarelo else (c == cor or (cor == AZUL and c == PRETO))
                    cont[i] = cont[i] + 1 if chegou else 0
                    if cont[i] >= 2:
                        ok[i] = True
                        if i == 0:
                            self.freiar_lado_esq()
                        else:
                            self.freiar_lado_dir()
                        continue
                if abs(frentes[i].angle() - ini[i]) > limite or \
                        cron.time() > TIMEOUT_ESQUADRO_MS:
                    self.freiar()
                    print("  !! esquadro em %s: o sensor %s nao achou a borda" % (cor, "AB"[i]))
                    return False
            wait(CICLO_LEITURA_MS)
        self.freiar()
        wait(ASSENTAR_MS)
        return True

    def re_livre(self, mm, vel=None):
        """Re devagar mm, segurando o rumo, SEM parar por estar no vermelho (para sair dele)."""
        vel = VEL_ATE_VERMELHO if vel is None else vel
        pid = Pid(self)
        ini = self.progresso_mm()
        while ini - self.progresso_mm() < mm:
            c = pid.correcao()
            self.rodar(vel - c, vel + c)
            wait(CICLO_MOVIMENTO_MS)
        self.freiar()
        wait(ASSENTAR_MS)

    def esquadrar_na_borda(self, cor, de=None, limite_mm=None, max_corr=ESQUADRO_MAX_CORRECAO_GRAUS):
        """Na borda reta entre duas cores do chao (ex.: verde;azul, verde;vermelho):
        volta um pouco e anda ate cada sensor de baixo entrar na cor (2 passadas, a 2a
        devagar). O rumo medido vira o alvo: o robo fica a 90 graus da borda.
        self.esquadro_corr = quanto o rumo mudou (None se nao esquadrou).
        self.esquadro_na_borda = os sensores ficaram NA borda (a ultima passada achou).
        limite_mm: quanto cada passada anda no maximo (perto das lixeiras: nao encosta)."""
        self.esquadro_corr = None
        self.esquadro_duplo = False
        self.esquadro_na_borda = False
        limite = LIMITE_ESQUADRO_GRAUS if limite_mm is None else limite_mm / MM_POR_GRAU
        self.freiar()
        wait(ASSENTAR_MS)
        alvo_antes = self.alvo
        for _ in range(4):                       # os dois sensores ANTES da borda para comecar
            a, b = self.ler_ab()
            if de is not None:
                # fora da cor E pelo menos um no lado `de` (o verde). So "fora da cor" nao bastava:
                # parado DEPOIS da linha (passou dela na freada) os dois estavam no branco e a passada
                # ia para a frente procurando a linha que ficou para tras (saia reto). Exigir os DOIS
                # no verde era demais: o B le o verde perto do limite do H e as vezes da DESCONHECIDO
                # -> voltava 15 cm e o esquadro falhava (o robo ficava torto)
                pronto = a != cor and b != cor and (a == de or b == de)
            else:
                b_fora = (b == VERDE) if cor == AMARELO else (b != cor)   # B le o amarelo como branco
                pronto = a != cor and b_fora
            if pronto:
                break
            self.re_livre(RECUO_ESQUADRO_MM)
        rumos = []
        # 29/11: na divisa amarela (de frente para as lixeiras) a 1a passada e devagar: rapida, ao frear
        # passava da borda e a garra acertava as lixeiras
        for vel in ((VEL_ESQUADRO_LIXEIRAS if cor == AMARELO else VEL_ESQUADRO), VEL_ESQUADRO_FINO):
            if rumos:
                self.alvo = rumos[-1]
                self.reiniciar_pid()
                self.re_livre(RECUO_ESQUADRO_MM)
                self.esquadro_na_borda = False
            if not self._passada_borda(cor, vel, de, limite):
                break
            rumos.append(self.rumo())
            self.esquadro_na_borda = True
        if not rumos:
            self.alvo = alvo_antes
            self.alinhar_fino(25, parar_no_vermelho=False)
            return False
        corr = norm180(rumos[-1] - alvo_antes)
        if abs(corr) > max_corr:
            print("  !! esquadro em %s mediu %.1f graus: estranho, nao corrige" % (cor, corr))
            self.alvo = alvo_antes
            self.alinhar_fino(25, parar_no_vermelho=False)
            return False
        self.alvo = rumos[-1]
        self.reiniciar_pid()
        self.esquadro_corr = corr
        self.esquadro_duplo = len(rumos) == 2 and abs(norm180(rumos[1] - rumos[0])) <= ESQUADRO_PASSADAS_IGUAIS
        print("  esquadrou na borda %s;%s (%d passadas): %+.1f graus" % (
            de or "?", cor, len(rumos), corr))
        return True

    def e_estavel(self):
        """Leitura do E com o robo parado: mediana de E_ESTAVEL_LEITURAS leituras
        seguidas que quase nao variam. None se nao estabilizar (borda, vao, nada)."""
        lidas = []
        cron = StopWatch()
        while cron.time() < 2000:
            e = self.dist_e()
            if e is not None:
                lidas.append(e)
                if len(lidas) >= E_ESTAVEL_LEITURAS:
                    ult = sorted(lidas[-E_ESTAVEL_LEITURAS:])
                    if ult[-1] - ult[0] <= E_ESTAVEL_TOL_MM:
                        return ult[len(ult) // 2]
            wait(60)                             # o E chega pelo radio a cada ~50 ms
        return None

    def lateral_ate_borda(self, sentido, cond, max_mm, vel, depois_mm=0):
        """Desliza devagar (sentido 1 = direita, -1 = esquerda) ate cond(a, b) dar certo
        2 leituras seguidas ou andar max_mm. Achou: CONTINUA sem parar mais depois_mm
        (contados de onde achou, nao de onde freou). Devolve (achou, mm andados)."""
        v = vel * sentido * SINAL_LATERAL
        self.alinhar_fino(parar_no_vermelho=False)
        pid = Pid(self, KP_LATERAL, CORRECAO_MAX_LATERAL)
        ini = self.lado_mm()
        cont = 0
        achou = False
        while abs(self.lado_mm() - ini) < max_mm:
            if not achou:
                a, b = self.ler_ab()
                cont = cont + 1 if cond(a, b) else 0
                if cont >= 2:
                    achou = True
                    if depois_mm <= 0:
                        break
                    max_mm = abs(self.lado_mm() - ini) + depois_mm   # o resto, sem parar
            c = pid.correcao() + FF_GIRO_LATERAL * v * SINAL_GIRO_DIREITA
            self._de_lado(v, c)
            wait(CICLO_LEITURA_MS)
        self.freiar()
        wait(ASSENTAR_MS)
        return achou, abs(self.lado_mm() - ini)

    def ajustar_lixeiras(self):
        r = self.ajustar_lixeiras_e()
        if ALINHAR_BORDA_LIXEIRAS:
            self.alinhar_borda_lixeiras()
        return r

    def alinhar_borda_lixeiras(self):
        """PARADO, antes da passagem: desliza de lado ate o A (esq, lado das lixeiras) ficar
        no AMARELO e o B no VERDE. Essa posicao vira o PONTO PRINCIPAL da passagem."""
        def na_borda(a, b):
            return a == AMARELO and b == VERDE
        a, b = self.ler_ab()
        if na_borda(a, b):
            print("  borda: ja nela")
            return True
        if a == VERDE and b == VERDE:            # os DOIS no verde: longe -> vai para as lixeiras
                                                 # (pouco: nao bate). So com os dois: com o A lendo
                                                 # outra coisa ele ia para as caixas (28/11)
            def para(a, b):
                # 29/11: para tambem se o E marcar o minimo: ja esta colado na lixeira (o E acabou
                # de chegar ate ela). O amarelo nao chega onde o A passa e ir mais para dentro
                # ATROPELAVA as lixeiras no comeco da leitura
                e = self.dist_e()
                return na_borda(a, b) or (e is not None and e <= E_PARAR_MM)
            _, andou = self.lateral_ate_borda(-1, para, BORDA_PERTO_MAX_MM, VEL_BORDAS)
            achou = na_borda(*self.ler_ab())
            lado = "dentro (para se o E marcar o minimo)"
        else:                                    # B fora do verde: perto demais, se afasta
            achou, andou = self.lateral_ate_borda(1, na_borda, BORDA_LONGE_MAX_MM, VEL_BORDAS)
            lado = "fora"
        print("  borda: %d mm %s%s" % (
            andou, lado, "" if achou else " (!! nao achou)"))
        self.alinhar_fino(parar_no_vermelho=False)
        return achou

    def lateral_ate_e(self, limite, max_mm, vel, depois_mm=0):
        """Desliza devagar para a ESQUERDA (lixeiras) ate o E marcar <= limite 2 vezes
        seguidas, ou andar max_mm. Achou: CONTINUA sem parar mais depois_mm (pelas rodas;
        o E nao mede mais perto). Devolve (achou, mm andados)."""
        v = -vel * SINAL_LATERAL
        self.alinhar_fino(parar_no_vermelho=False)
        pid = Pid(self, KP_LATERAL, CORRECAO_MAX_LATERAL)
        ini = self.lado_mm()
        cont = 0
        achou = False
        while abs(self.lado_mm() - ini) < max_mm:
            if achou:
                if abs(self.lado_mm() - ini) >= max_mm - 1:
                    break
            else:
                e = self.dist_e()
                cont = cont + 1 if (e is not None and e <= limite) else 0
                if cont >= 2:
                    achou = True
                    max_mm = abs(self.lado_mm() - ini) + depois_mm   # o resto, sem parar
                    if depois_mm <= 0:
                        break
            c = pid.correcao() + FF_GIRO_LATERAL * v * SINAL_GIRO_DIREITA
            self._de_lado(v, c)
            wait(CICLO_MOVIMENTO_MS)
        self.freiar()
        wait(ASSENTAR_MS)
        andou = abs(self.lado_mm() - ini)
        self.alinhar_fino(parar_no_vermelho=False)   # andar de lado gira um pouco: sai RETO daqui
        return achou, andou

    def ajustar_lixeiras_e(self):
        """Depois do giro no amarelo (lixeiras a ESQUERDA), PARADO: mede o E estavel.
        Longe (> E_ANTES_ULTIMO_MM + 6): desliza ate perto de E_ANTES_ULTIMO_MM e mede de
        novo. Perto: chega devagar, sem parar, ate o E marcar E_PARAR_MM e desliza mais
        CHEGAR_MAIS_MM (o E nao mede menos de ~40). Perto demais para medir: se afasta."""
        self.freiar()
        wait(ASSENTAR_MS)
        for _ in range(AJUSTE_E_TENTATIVAS):
            e = self.e_estavel()
            if e is None or e > 150:
                print("  (lixeiras: E sem leitura firme: nao mexe)")
                return False
            if E_PARAR_MM < e <= E_ANTES_ULTIMO_MM + 6:
                # chega DEVAGAR, deslizando sem parar, ate o E marcar E_PARAR_MM (o mais perto
                # que ele mede): a distancia e MEDIDA (deslize curto sem conferir nao anda)
                # max e - 10 (era e - 25: com E = 53 parou em 29 mm sem o E marcar 41 = ficou longe)
                achou, andou = self.lateral_ate_e(E_PARAR_MM, e - 10, VEL_CHEGAR_E, CHEGAR_MAIS_MM)
                print("  lixeiras: E = %d -> chegou %d mm (E %d + %d mm)%s" % (
                    e, andou, E_PARAR_MM, CHEGAR_MAIS_MM, "" if achou else " (!! nao marcou: parou no maximo)"))
                return True
            if e < E_CONFIAVEL_MM:               # perto demais para medir: se afasta
                print("  lixeiras: E = %d (perto demais): afasta %d mm" % (
                    e, AFASTA_E_MM))
                self.lateral(AFASTA_E_MM, VEL_AJUSTE_LATERAL)
                continue
            # longe: vai ate E_ANTES_ULTIMO_MM (o E mede bem) e mede de novo. 29/11: desliza OLHANDO o
            # E (para quando ele ja marcar E_ANTES_ULTIMO_MM): a 1a leitura pode ter sido de lado ou do
            # vao, com a lixeira mais perto -> o deslize "cego" de ate 6 cm atropelava as lixeiras
            falta = min(AJUSTE_E_MAX_MM, e - E_ANTES_ULTIMO_MM)
            print("  ajuste das lixeiras: E = %d mm -> desliza ate %d mm (olhando o E)" % (e, -falta))
            self.lateral_ate_e(E_ANTES_ULTIMO_MM, falta, VEL_AJUSTE_LATERAL)
        print("  !! ajuste das lixeiras: nao chegou perto: segue assim")
        return False
