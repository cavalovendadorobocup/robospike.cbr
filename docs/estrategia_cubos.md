# Estratégia para coletar o máximo de cubos na cidade

Base: regulamento Challenge 2026 (seções 4 a 9), os arquivos da garra do projeto (`garra.py`, `pegar.py`, `sensores.py`) e a regra de linha que a equipe definiu. Ponto de partida: a rota do Ecoponto já funciona.

Tudo marcado como **[SUPOSIÇÃO]** é estimativa minha e precisa ser medida. Nada aqui foi testado no robô.

## 1. O que o regulamento impõe

| Regra | Efeito na estratégia |
| --- | --- |
| 12 min por partida | Orçamento de tempo é central; o fim é por tempo ou quando todos os cubos são entregues. |
| Máx. **2 cubos por viagem**; entregar **tudo** antes de nova entrada na cidade | O ciclo é: sair, pegar 1 ou 2, voltar, entregar. Não dá para acumular. |
| 36 cubos na pista: 5 de cada cor (azul, vermelho, verde, amarelo, preto, marrom) + 6 brancos | Cada lado tem cerca de metade, se a distribuição for simétrica. |
| Plataformas: de 1 a 5 por Ecoponto, de cores **distintas**; 6 cores existem (2 de cada na pista) | Pode faltar plataforma de 1 ou mais cores: cubo dessa cor **não é entregável**. |
| Cada plataforma comporta 5 cubos | Não limita (há ~2 a 3 cubos por cor por lado). |
| Cubo na cor errada ou fora da plataforma, ou derrubado | Cubo perdido: -10. Derrubar cubo já entregue: -45. |
| Cubo **branco** (e cubo de cor **sem plataforma**): identificar e sinalizar, **sem mover**: +50; mover: -15 | Vale dinheiro só por ser identificado; a rua fica **bloqueada**. |
| Quadrados **marrons** (centro): cubos funcionam só como obstáculo | Não tocar (-15 "obstáculo não identificado"). |
| Quadrados **cinza** (A–C nas ruas pretas, D–G): onde o árbitro põe cubos coloridos | São os alvos de coleta. |
| Robô fora da área, vermelho ou azul do outro lado | -5 e volta ao início. Reinício: -15. Inativo: -10. |
| Robô começa em posição aleatória na área verde | A rota do Ecoponto (já pronta) vem antes. |

## 1b. O que o mapa (Figuras 1 e 2) mostra

Medi a Figura 1 pelos pixels (escala = 2840 mm / largura da arena). São **estimativas de ±5 mm**: confirme com fita. Os números estão em `mapa_arena.py` / `mapa_arena.json`.

**Geometria**
- **Grade de 6 ruas verticais × 5 horizontais** = **30 cruzamentos**, com **300 mm** entre ruas (medi ~301). Origem no centro da cidade: ruas verticais em X = ±150, ±450, ±750 mm e horizontais em Y = 0, ±300, ±600 mm.
- **As ruas horizontais vão até a linha azul** (sobram ~142 mm até o primeiro cruzamento). **É por elas que o robô entra na cidade**: são 5 entradas por lado.
- **As ruas verticais vão até o limite vermelho** (sobram ~130 mm além do último cruzamento). **Nunca seguir uma rua vertical além do último cruzamento**: dá vermelho.
- **Casas cinza: 49** (uma no ponto médio de cada trecho entre cruzamentos: 25 em ruas horizontais e 24 em verticais). **Cada equipe tem 25 casas** (A1–A5, B1–B5, C1–C3, D1–D3, E1–E3, F1–F3, G1–G3); a única que as duas compartilham é a **C3, no centro exato**. As outras 24 de cada equipe são cópias giradas 180°.
- **Casas marrons: 20**, uma no centro de cada quadra (10 por lado), a 150 mm da rua. **São obstáculos: não tocar.**
- **Plataformas:** 5 slots a cada 260 mm ao longo do Ecoponto (160 mm + 100 mm de vão, como no regulamento), a ~436 mm da linha azul.
- **A arena é simétrica por rotação de 180°**, não por espelho (os textos do lado direito, e da metade de cima da coluna central, aparecem de cabeça para baixo: são os nomes da outra equipe). Por isso a coluna central tem 5 casas C com só 3 nomes (C1 e C2 repetem em cima e embaixo), e o Z só tem 2 nomes (Z1, Z2).

**Distâncias (pelo caminho de ruas, da linha azul esquerda até a casa)**

| Grupo de casas | Distância | Ida a ~140 mm/s | Curvas |
| --- | --- | --- | --- |
| A1–A5 e D1–G1 (primeira coluna) | 292 mm | ~2 s | 0 (A) ou 1 (D–G) |
| B1–B5 e D2–G2 | 592 mm | ~4 s | 0 ou 1 |
| C1–C3 e D3–G3 (coluna do centro) | 892 mm | ~6 s | 0 ou 1 |

Conclusão: **a cidade é pequena** (qualquer casa do seu lado fica a menos de 6,5 s de ida). **Pegar e soltar** pesam muito mais que andar.

**Consequências importantes**
1. **O tamanho do robô é restrição de mapa.** Os cubos marrons ficam a 150 mm do eixo da rua; um cubo ocupa de 125 a 175 mm. Um robô centrado na rua só passa sem tocar neles se tiver **largura abaixo de ~250 mm** (garra incluída). Para **girar num cruzamento** sem bater no cubo mais próximo (canto a ~177 mm do centro do cruzamento), o raio do robô girando precisa ficar **abaixo de ~175 mm** (de preferência ≤ 160 mm). O limite do regulamento (300 × 300 mm) é **maior** que isso: confira as medidas reais.
2. **O que vem pela rua bloqueia a rua.** Cada cubo está em cima da linha; o robô só passa depois de pegá-lo. Cubo branco ou de cor sem plataforma (que não pode ser movido) **bloqueia aquele trecho**: desvie por outra rua horizontal (300 mm acima ou abaixo) usando as ruas verticais.
3. **Varredura barata:** uma passada reta por uma rua horizontal mostra, com o ultrassônico de frente, os cubos das casas dela (a 292, 592, 892 mm...). Cubos em ruas verticais só aparecem de dentro da rua vertical.
4. **Pegar dois seguidos na mesma rua** é natural: o 1º cubo bloqueia o caminho, mas depois de levá-lo o 2º está 300 mm adiante. (Só vale com garra de 2 cubos.)
5. **A área verde pode ser um depósito temporário.** O regulamento diz que cubo largado na **área livre (verde)** não é perdido, e que "descarte" também libera uma nova entrada. Cubo encostando na linha azul ou na área amarela é perdido. Isso permitiria **separar** as viagens: cidade → verde (curto) e verde → plataforma (sem tráfego). **Confirmar com o árbitro** antes de contar com isso: o texto é ambíguo sobre o que vale como "descarte".
6. **Casas C: leia a posição, não só o nome.** Para a equipe da esquerda (nomes de pé na figura), C1 fica em (0, -600), C2 em (0, -300) e C3 em (0, 0). As casas C da metade de cima (y = +300 e +600) têm os mesmos nomes, mas são da **outra equipe**. Todas ficam a ~892 mm das duas entradas, então **as duas equipes alcançam qualquer uma delas ao mesmo tempo**: vale pegar cubos de C cedo, antes do oponente, se estiverem à vista.
7. **As casas D3–G3 (x = -150)** e as demais do seu lado ficam **mais perto de você que do oponente** (892 mm contra ~1042 mm); essas são seguras de deixar para depois.

**Nomes (conferidos no zoom que você enviou):** A5…A1 e B5…B1 de cima para baixo; D, E, F, G de cima para baixo (D1…D3 da esquerda para a direita); X4…X1 e Y4…Y1 de cima para baixo; Z1 em y = ±450 e Z2 em y = ±150 na coluna central; C1 em y = ±600, C2 em ±300 e C3 em 0. Os nomes da equipe da direita são os mesmos, girados 180°. Tudo isso está em `mapa_arena.py` (`rotulos_esq`) e foi verificado: as 25 casas da esquerda mais as cópias giradas 180° cobrem exatamente as 49 casas cinza.

## 2. Economia de pontos

| Ação | Pontos | Comentário |
| --- | --- | --- |
| Cubo colorido entregue na plataforma certa | **+100** | Meta principal. |
| Cubo branco ou sem plataforma, identificado e sinalizado, sem mover | +50 | Quase de graça: o robô já passa ao lado. |
| Cubo perdido | -10 | Perder custa pouco perto do ganho. |
| Derrubar cubo já entregue | -45 | O pior erro comum: **entregar com cuidado**. |
| Reinício | -15 | Mais barato que ficar travado, mas evite. |

**Teto teórico do lado** (se a distribuição for simétrica e houver 5 plataformas): ~12 a 13 cubos coloridos entregáveis (+100 cada) mais ~5 a 6 cubos "brancos ou sem plataforma" identificados (+50 cada), cerca de 1500 pontos. O oponente disputa os cubos do centro.

**Conclusão:** a conta é de **confiabilidade, não de velocidade**. Um cubo perdido (-10) ou um entregue derrubando outro (-45) apaga muito do que se ganha rápido.

## 3. Orçamento de tempo (modelo [SUPOSIÇÃO], com as distâncias reais do mapa)

Velocidade de cruzeiro: 260 deg/s com roda de ~62 mm dá ~140 mm/s.

Por cubo entregue (1 cubo por viagem), com casa média a ~590 mm da linha azul e plataforma a ~436 mm da linha azul mais ~260 mm de deslocamento lateral:

| Parte | Tempo |
| --- | --- |
| Cidade, ida e volta (2 × 590 mm) | ~8 s |
| Área verde e Ecoponto, ida e volta (2 × ~500 mm) | ~7 s |
| Curvas (4 × 1,5 s) | ~6 s |
| **Pegar** (aproximar, fechar, subir) | **8 a 15 s** [SUPOSIÇÃO] |
| **Soltar** (descer, abrir, recuar) | **5 a 10 s** [SUPOSIÇÃO] |
| **Total por cubo** | **~35 a 46 s** |

Com ~60 s para chegar ao Ecoponto e ler as plataformas, em 11 min cabem **~14 a 18 cubos**, mais do que a oferta do lado (~11 a 14 coloridos entregáveis). Logo **a oferta e a confiabilidade limitam, não o tempo**, desde que pegar e soltar fiquem abaixo de ~25 s no total. Se ficarem em ~40 s, cai para ~10 cubos e aí 2 cubos por viagem passa a compensar. **Meça pegar e soltar de verdade** antes de decidir.

## 4. Decisão de hardware que muda tudo: 1 ou 2 cubos na garra?

Dos arquivos: abertura da garra ~90 mm e elevador de ~7,5 cm; `pegar.py` segura **um** objeto. Dois cubos de 50 mm lado a lado ocupam 100 mm, mais que a abertura. Para levar 2 é preciso um **segundo compartimento** ou empilhar. Opções:

1. **Um cubo por viagem** (hoje). Simples, mas dobra as viagens.
2. **Cestinha ou rampa** que recebe o 1º cubo e libera a garra para o 2º.
3. **Empilhar** (2 cubos na vertical), se a garra aguentar e o elevador alcançar.

Recomendação: começar com **1 cubo** (menor risco, entrega confiável), e só desenvolver 2 se a medição mostrar que o tempo é o gargalo.

## 5. Estratégia em fases

**Fase 0: antes da cidade (~1 min).** Rota do Ecoponto (pronta) e **leitura das plataformas**: percorrer o Ecoponto lendo, com o sensor F, a cor de cada plataforma e anotando o slot (1 a 5). Resultado: tabela `PLAT[cor] = slot`. As cores **sem plataforma** viram "branco": só identificar.

**Fase 1: coleta dos cubos próximos.** Nas primeiras viagens, as casas cinza **mais perto do Ecoponto no seu lado** (menor `t por cubo`, menor risco de encontro com o oponente).

**Fase 2: coleta do lado inteiro.** Ordem por **valor/tempo** (Seção 6), cobrindo uma rua e as vizinhas antes de mudar de setor (menos retorno).

**Fase 3: o centro (casas Z e D–G), só se sobrar tempo**, pois é onde o robô adversário aparece e onde há obstáculos marrons.

**Fase final.** Regra de parada: **não começar viagem se `tempo_restante < t_ida_e_volta_estimado + margem`**. A última viagem entrega o que está na garra ou termina. Se sobrar pouco tempo, prefira **identificar brancos** (+50) a arriscar uma coleta.

## 6. Regra de decisão em cada casa cinza

Ao chegar na casa, o robô lê a cor com o sensor F (já calibrado para vermelho, amarelo, verde e azul; **faltam preto e marrom**):

```
se não há cubo (ultrassônico longe)      -> segue; marca casa livre
se cor está em PLAT (tem plataforma)     -> pega (se p_sucesso > ~10%)
se cor é branco ou sem plataforma        -> identifica, sinaliza (luz/som), NÃO mexe,
                                            marca a rua BLOQUEADA, desvia
se cor incerta (leituras diferentes)     -> não mexe (evita -15 e -10); reavalia de outro ângulo
```

Valor esperado de tentar pegar: `100·p - 10·(1-p)`. Positivo a partir de **p ≈ 9%**, então **sempre vale tentar** um cubo de cor com plataforma. Já derrubar um cubo entregue custa -45: priorize **soltar devagar e a cor certa**.

## 7. Escolha do que pegar e roteiro

- **Custo de um alvo** = tempo do caminho até a casa + volta até a plataforma da cor dele.
- **Ordem:** menor custo primeiro, com pequeno desconto para casas **na mesma rua** (menos curvas).
- Com 2 cubos por viagem, **parear** cubos de mesma cor (uma plataforma) ou de plataformas vizinhas, e pegar o **mais longe primeiro**.
- Casa **bloqueada** (cubo branco/sem plataforma que não pode ser movido) tira aquela rua do mapa: o roteiro **recalcula** o caminho mais curto sem ela.

Reaproveitar o projeto `cidade/`: o planejador já faz o grafo de ruas e cruzamentos, rua bloqueada e caminho mais curto. Para coleta precisa de uma versão que **recalcula no hub** (Dijkstra em ~20 nós cabe no MicroPython).

## 8. Navegação com a regra de linha da equipe

- **Um sensor preto e o outro branco:** está na linha, segue reto (rumo preso pela IMU).
- **Os dois pretos:** intersecção; conta como nó do mapa.
- Cada casa cinza fica **entre dois cruzamentos, a uma distância conhecida** de um deles. O robô conta cruzamentos, desacelera perto da casa e **para antes**, quando o ultrassônico vê algo a ≤ ~60 mm (`DIST_PEGAR_MM`).
- Em cada cruzamento a posição é corrigida para as coordenadas do nó. Em ruas sem cruzamento esperado, vale a odometria, que precisa do diâmetro da roda medido.

## 9. Oponente

- **Comece pelo seu lado**; só cruze ao centro depois.
- Em cruzamento, **entrar devagar e parar** se o ultrassônico vir algo (regra 7.1: o último a entrar no cruzamento leva -10 se poderia ter evitado).
- Sem sensor lateral/traseiro, não dá para evitar colisão traseira: **nunca dar ré em rua com tráfego**.
- Se o oponente **ocupar** a rua, escolha outro alvo em vez de esperar (inatividade custa -10).

## 10. Arquitetura de software

- **Hub de movimento** (A–F): `main_antigo.py` + navegação da cidade.
- **Hub da garra** (C = garra, D = elevador, E = ultrassônico, F = cor): `garra.py`, `sensores.py`.
- **Comunicação entre os dois hubs** é o ponto aberto: o Pybricks permite `hub.ble.broadcast` e `observe`, mas **não validei** que funcione entre os dois hubs do robô. Alternativa: um hub só conduz (movimento) e manda comandos de texto curtos ("PEGAR", "SOLTAR", "COR?") ao outro, que responde.
- Máquina de estados da viagem:
  `IR_ATE_CASA → IDENTIFICAR → DECIDIR → PEGAR → VOLTAR → ENTREGAR → (próximo alvo)`

## 11. Ordem de desenvolvimento (marcos)

1. **Marco 1:** entregar **1 cubo** de uma casa fixa e conhecida, perto do Ecoponto.
2. **Marco 2:** várias casas e leitura das plataformas, entregando cada cubo na cor certa.
3. **Marco 3:** regra de bloqueio (branco/sem plataforma): identificar, sinalizar, desviar.
4. **Marco 4:** orçamento de tempo (parar de sair quando não der para voltar).
5. **Marco 5:** 2 cubos por viagem (só se o tempo mostrar necessidade).
6. **Marco 6:** convivência com o oponente (ultrassônico em cruzamentos).

## 12. O que preciso da equipe para detalhar

1. ~~A figura da arena~~ **(recebida)**. Falta confirmar **na arena real** o passo de 300 mm e a posição das linhas (os números do mapa são estimativas da figura).
2. A garra **leva 1 ou 2 cubos**? Qual o tempo real de pegar e soltar?
3. Como os dois hubs **se comunicam**?
4. Calibração das cores **preto** e **marrom** no sensor F (hoje só vermelho, amarelo, verde e azul).
5. **Diâmetro da roda** e posição do sensor F em relação ao centro, para a odometria.
6. O sinal ao árbitro do cubo branco: **luz, som ou os dois**?
7. **Largura e comprimento reais do robô** (com a garra), por causa dos cubos marrons a 150 mm da rua (Seção 1b).
8. **De que lado da arena** a equipe fica (a arena é simétrica por rotação de 180°, então só muda o sinal das coordenadas).
9. Perguntar ao árbitro se **largar cubo na área verde** conta como "descarte" e libera nova entrada.
