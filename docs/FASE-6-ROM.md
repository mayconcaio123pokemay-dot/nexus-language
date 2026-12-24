# Ω NEXUS LANGUAGE v2.0 — FASE 6: ROM

Data: 2026-12-24 · Comando de Maycon: instalou e jogou o APK da Fase 5 e
comandou a Fase 6; depois ordenou acelerar com multitarefa sem perder o
progresso (checkpoint feito antes de qualquer mudança grande em
`(checkpoint local, não publicado)`, 56 arquivos,
e frentes em paralelo sem cortar teste nem conteúdo).
Base: Fases 0–5, ADR-002 (ROM via C/GBDK), Lei da Escala Gigantesca e
isolamento total — ROM homebrew própria, feita do zero, zero material
comercial ou de terceiros.

## Resumo executivo

1. A mesma fonte Nexus (`.nx` + `.nxd`) e a mesma NIR do navegador e do
   APK viraram **ROM homebrew de Game Boy Color de verdade**.
2. Backend novo no compilador: `nexus/backend_c_gbdk.py` gera C legível
   do subconjunto Nexus ROM e compila com GBDK-2020.
3. Fatia densa completa no cartucho: 4 áreas, 30 fragmentos, 64 moedas,
   6 segredos, 29 inimigos de 4 IAs, chefão de 3 fases, loja, missões.
4. Sistemas todos presentes: física, câmera, partículas em pool, loja,
   progressão com 3 desbloqueios, save em SRAM, telas título/pausa/mapa/
   loja/fim, som e música gerados por código.
5. ROM: `fase6/nexus-reino-partido.gbc`, **32.768 bytes** (32 KB).
6. Cabeçalho conferido: título `NEXUS REINO`, CGB 0x80, cartucho
   0x1B (MBC5+RAM+BATERIA), RAM 8 KB, checksums header e global OK.
7. Critério 2 medido: **205/205 itens de conteúdo preservados (100%)**,
   fonte Nexus alterada em **0 linhas** entre os três destinos.
8. 12 adaptações de hardware declaradas item a item, com número e
   sustentação — nenhum corte silencioso (ver seção própria).
9. Testes executados: 24 do compilador + 57 de simulação + 13 no
   emulador headless = **94 verificações verdes**.
10. Portão da Fase 6: **passou na VM/emulador**; a prova final é Maycon
    jogar no Lemuroid do Moto G9 Play.

## Como jogar no celular (Lemuroid, passo a passo)

1. Baixe o arquivo `nexus-reino-partido.gbc` no Moto G9 Play.
2. Abra o **Lemuroid** e toque em **+** (adicionar jogos) ou em
   **Configurações → Pastas de ROMs** e aponte para a pasta de Downloads,
   se o jogo ainda não aparecer na lista.
3. Toque em **Nexus Reino** (ou no arquivo `.gbc`) para abrir.
4. Na tela de título: **START** começa jogo novo; **A** continua o save
   (o save fica guardado pelo emulador, como bateria do cartucho).
5. Jogue deitado, com os botões na tela do Lemuroid.

Controles (10 ações Nexus nos 8 entradas do console, combinação declarada):

| Ação | Botão |
|---|---|
| Andar | Setas ◀ ▶ |
| Pular (pulo duplo ao desbloquear) | A |
| Atacar | B |
| Dash do Eco (desbloqueável) | SELECT |
| Nova Partida (desbloqueável) | A + B juntos |
| Usar portal / abrir loja | CIMA perto do portal/loja |
| Poção de vida | BAIXO |
| Pausa (status e missões) | START |
| Mapa (na pausa) | SELECT |
| Comprar na loja | Setas escolhem, A compra, B sai |

## O que foi construído

### Backend C/GBDK — `./nexus/backend_c_gbdk.py`
- A partir da **mesma fonte e da mesma NIR**, gera `build/gb/main.c`
  (tabelas do mundo reescaladas + tilemaps de área compilados na build +
  runtime), `build/gb/adaptacoes.json` e `build/gb/reaproveitamento.json`.
- Tiles, sprites (jogador 5 quadros, 4 inimigos, chefão 32×32), fonte
  8×8, paletas por tema e música/efeitos são **gerados por código** a
  partir de pixel-art declarada no backend. Zero asset de terceiros.
- Analisador do subconjunto ROM: limite duro estourado vira erro que
  ensina em português (códigos R001–R012, 4 partes: onde/o que/causa/
  correção); o que cabe com adaptação entra na lista declarada.
- Um comando regenera tudo: `python3 -m nexus.cli rom`
  (só o C, sem compilar: `python3 -m nexus.cli gb`).

### Runtime — `nexus/runtime_main.c` (1.292 linhas)
Mundo vivo no console: entidade/estado/evento, pools fixos (6 inimigos
ativos perto da câmera, 8 partículas, 6 projéteis), carregamento por
área, colunas de fundo desenhadas no VBlank, CPU do GBC em velocidade
dupla, save versionado em SRAM com checksum e máscaras de coleta.

### Frentes em paralelo (ordem de aceleração multitarefa)
Checkpoint primeiro; depois frentes independentes ao mesmo tempo, sem
conflito de arquivos: (1) inspeção do compilador/NIR, (2) toolchain
GBDK/emulador, (3) backend C + runtime, (4) testes do backend,
(5) coleta de números do documento. Integração e prova final por uma
frente só. Acelerar não cortou teste nem conteúdo.

## Adaptações declaradas (item a item, sem corte silencioso)

| Item | Número | Sustentação |
|---|---|---|
| Coordenadas do mundo | x/8, y=(y−180)/3; 2800–3600 → 350–450 px | mundo inteiro reescalado, câmera rolando, colunas redesenhadas |
| Ações de entrada | 10 ações → D-pad+A+B+START+SELECT | combinações declaradas (A+B=Nova, SELECT=dash, CIMA=usar, BAIXO=poção) |
| Capability vibrate | 1 sem correspondente | impacto vira tremor de tela + som grave |
| Energia float | 100.0 → inteiro 0..100/130 | aritmética inteira fixa (CPU sem ponto flutuante) |
| Partículas | pool fixo de 8 sprites | pool reciclado (limite: 40 sprites, 10/linha) |
| Inimigos simultâneos | 29 no mundo, até 10/área, pool de 6 ativos | carregamento por área + ativação por proximidade; nenhum removido |
| Parallax | 3 camadas → fundo rolando + janela de HUD | decoração declarada continua no fundo de cada área |
| Música em camadas | 4 canais: melodia + baixo + efeitos | melodia por código por tema + tema do chefão |
| Texto com acentos | nomes transliterados (ex.: CORACAO) | fonte Nexus continua com acento; charset da ROM é próprio |
| Save | SRAM MBC5+RAM+BATERIA 8 KB, versionado + checksum | mesmos campos `saved` + máscaras de coleta/visita |
| Tilemap e CPU | tilemap compilado na build; `cpu_fast` | calcular tile a tile custava ~1,6 s/área (medido) |
| Visual | sprites 16×16 (chefão 32×32), 4 cores/paleta | pixel-art por código, paleta própria por área |

## Medição do Critério 2 (um núcleo, três destinos)

Números reproduzíveis (`build/gb/reaproveitamento.json`, gerado pelo
backend a cada build):

- Fonte Nexus única: **254 linhas** (97 `.nx` + 157 `.nxd`),
  **0 linhas alteradas** para navegador, APK ou ROM.
- Itens de conteúdo da NIR: **205** (4 áreas, 38 plataformas, 6 portais,
  29 inimigos, 30 fragmentos, 64 moedas, 6 segredos, 13 decorações,
  6 missões, 5 itens de loja, 3 desbloqueios, 1 chefão).
- Preservados na ROM: **205/205 = 100%**.
- Declarações de lógica reaproveitadas: 5 entidades, 17 estados,
  16 eventos, 10 ações, 4 sistemas, 3 regras, 3 capacidades.
- Custo por destino, sem maquiagem: runtime navegador 999 linhas,
  APK/GDScript 1.387, ROM/C 1.292; backend JS 100, GDScript 205,
  C/GBDK 980 (inclui pixel-art, fonte e paletas geradas por código).
- Leitura honesta: o núcleo (fonte + NIR + compilador) é um só; o que
  se reescreve por destino é a apresentação/hardware. A ROM não exigiu
  mudar uma linha do jogo — exigiu declarar 12 adaptações.

## Verificação real executada (números lidos dos arquivos)

| Verificação | Resultado |
|---|---|
| `python3 -m nexus.cli rom` | OK, ROM de **32.768 bytes** |
| Cabeçalho | título `NEXUS REINO`, CGB 0x80, cartucho 0x1B, ROM 32 KB, RAM 8 KB |
| Checksums | header OK, global OK |
| SHA-256 | `d7c6d2a5bd322936d3792435975a7a4e71f250274fdb332c302e62791583f273` |
| `python3 -m unittest discover -s tests` | **24 testes, OK** (15 anteriores + 9 do backend C) |
| `node tests/sim.js` | **57/57** (regressão do Marco 0 intacta) |
| Emulador headless (PyBoy, `tests/emu_rom.py`) | **13/13**: título, início, andar, pular, combate com abate, pausa, mapa, portal vila→floresta, coleta, save SRAM com magic `NXRP` |
| Capturas do emulador | `fase6/capturas/01-titulo.png` … `06-floresta.png` |

Total: **94 verificações executadas, todas verdes.**

Defeitos achados e corrigidos na causa durante a prova (registrados):
interrupção de VBlank não habilitada travava o loop; HUD estourava o
buffer de 20 colunas; testar máscara de coleta de 32 bits por tile
custava ~1,6 s por área (virou tilemap compilado + flags em RAM);
escrita de VRAM fora do VBlank perdia colunas (virou fila no VBlank +
display desligado nas telas).

## O que está provado e o que só o G9 Play confirma

**Provado aqui, com teste executado:**
- A mesma NIR gera navegador (Fase 4), APK (Fase 5) e ROM (Fase 6) sem
  reescrever a lógica nem o conteúdo — Critério 2 medido, 100%.
- ROM válida de GBC com save em SRAM, jogável de ponta a ponta no
  emulador headless com entradas simuladas e capturas conferidas.

**Só o teste de Maycon no Moto G9 Play confirma:**
- Abrir no Lemuroid dele, sensação dos botões na tela, som e diversão.
- Save persistindo entre fechar e abrir no emulador dele.
- Travessia completa até o chefão no aparelho real.

## Limites declarados

- ROM de 32 KB sem banking de código: o jogo inteiro coube; crescer
  muito além disso pede MBC5 com bancos (decisão futura, com números).
- Pool de 6 inimigos ativos e 8 partículas são teto de hardware
  declarado, não corte de conteúdo: o mundo tem todos os 29 inimigos.
- Nomes na tela sem acento e missões abreviadas na pausa (20 colunas).
- Publicar/vender cartucho ou loja é decisão separada e expressa dele;
  nada foi publicado.

## Bloco de estado

```
Ω NEXUS LANGUAGE v2.0 — BLOCO DE ESTADO
Fase concluída: 6 — ROM homebrew Game Boy Color
Portão: passou na VM/emulador — ROM real compilada, cabeçalho e checksums conferidos, 94 verificações verdes; prova final é jogar no Lemuroid do G9 Play
Decisões travadas: backend C/GBDK a partir da mesma NIR (ADR-002 cumprido), cartucho MBC5+RAM+BATERIA 32 KB/8 KB SRAM, controles combinados declarados, tilemap compilado + cpu_fast, checkpoint antes de acelerar
Hipóteses abertas: sensação/som/save no Lemuroid dele (teste dele), destino aplicativo Kotlin, medição comparativa Fase 7, licença MIT (decisão dele até a Fase 8), banking se o jogo crescer além de 32 KB
Provado rodando: compilação GBDK, cabeçalho/checksums, 24 testes Python + 57 simulações + 13 verificações em emulador com capturas, Critério 2 em 205/205 itens e 0 linhas de fonte alteradas
Provado no G9 Play de Maycon: Marco 0 testado e APK instalado/jogado por ele; ROM aguardando teste no Lemuroid
Presumido, não provado: sensação e som no aparelho real; que o destino aplicativo reaproveita o núcleo com a mesma folga
Artefatos: docs/fase6/nexus-reino-partido.gbc (32.768 bytes, SHA-256 d7c6d2a5...), capturas em fase6/capturas/, ./ (backend_c_gbdk.py, runtime_main.c, testes, README), checkpoint em (checkpoint local, não publicado) este documento
Derrotas e limites declarados: pool de sprites/inimigos ativos, texto sem acento, ROM sem banking de código, FPS/sensação reais não medidos no aparelho
Próxima fase: 7 — medição comparativa honesta dos 3 critérios (ou destino aplicativo); precisa só do comando de Maycon (e do relato do teste da ROM)
```
