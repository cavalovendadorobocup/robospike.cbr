# Cavalo Vendado – rota do Ecoponto + coleta (Pybricks)

Dois hubs conversando por Bluetooth:

| Hub | Programa que se roda | Arquivos que ele usa |
| --- | --- | --- |
| **HubDrive** (rodas) | `partida.py` | `config.py`, `comum.py`, `cores.py`, `robo.py`, `rota.py`, `lixeiras.py`, `garra_link.py`, `coleta.py` |
| **HubGripper** (garra) | `garra_servidor.py` | `garra_cores.py`, `garra.py`, `sensores.py` |

O `pybricksdev` manda sozinho os arquivos que cada programa usa.

## Como rodar

```bash
.\rodar_dois.bat
```

Abre uma janela para cada hub. Espere `HubGripper OK` na janela das rodas e aperte **Bluetooth** no HubDrive.
Parada de emergência: **CENTER + BLUETOOTH**.

Um hub só:

```bash
pybricksdev run ble --name "HubGripper" garra_servidor.py
pybricksdev run ble --name "HubDrive" partida.py
```

## Onde mexer

| Quero ajustar... | Arquivo |
| --- | --- |
| Velocidades, giros, alinhamento, medidas, mapa, ligar/desligar coisas | `config.py` |
| Cores do piso (sensor A de baixo do HubDrive) | `config.py` (seção CORES DO PISO) |
| Centralizar na linha preta (ligar/desligar, alcance) | `config.py` (`ALINHAR_NA_PRETA`, `CENTRALIZAR_...`) |
| Cores dos cubos e lixeiras (sensores A e F do HubGripper) | `garra_cores.py` |
| Alturas da garra (andar, levar, empilhar, pegar a pilha, separar) | `garra_servidor.py` (`ALTURA_..._CM`) |
| Força da garra | `garra.py` (`FORCA_APERTO`) |

## O que cada arquivo faz

- **`partida.py`** – liga tudo: rota do Ecoponto → conta as lixeiras → coleta.
- **`robo.py`** – hardware e movimentos: retas com PID, giros pela IMU, andar de lado (mecanum), alinhamento fino.
- **`rota.py`** – rota do Ecoponto (verde → azul final) pela tabela `REGRAS`.
- **`lixeiras.py`** – no trecho Oeste da rota, o E conta as lixeiras e o F lê a cor de cada uma; guarda onde fica cada cor.
- **`coleta.py`** – rua por rua: esquadra na linha azul, anda reto, antes de cada cubo se centraliza (parado) na linha preta, o A lê o cubo e pega; segue até achar outro (na rua ou nas transversais, na volta), empilha e leva os 2. Na entrega vai direto à lixeira da cor; pilha de 2 cores: solta na lixeira do cubo de baixo e leva o de cima na dele.
- **`garra_link.py`** – comandos para a garra (ler cor, erguer, preparar, pegar, empilhar, soltar, separar) e o que ela está segurando.
- **`garra_servidor.py`** – programa da garra: executa os comandos e manda E, F e A o tempo todo.

## Pastas

- `docs/` – mapa da arena e a estratégia (referência).
- `antigos/` – versões antigas, guardadas só por segurança. Não são usadas.

Nada foi validado na arena oficial; os valores do mapa vêm da figura do regulamento (±5 mm).
