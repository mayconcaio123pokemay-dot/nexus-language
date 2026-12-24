# Ω NEXUS LANGUAGE v2.0 — FASE 4: MARCO 0 JOGÁVEL

Data: 2026-12-24 · Comando de Maycon: "Executar a Fase 4 — Marco 0 jogável"
Base: Fases 0–3 e Lei da Escala Gigantesca (fatia densa, nunca joguinho encolhido).

## Resumo executivo

1. A Nexus existe rodando: compilador real em Python lê código `.nx` + conteúdo `.nxd` e gera o jogo.
2. O jogo **NEXUS: REINO PARTIDO — Fatia de Prova** foi escrito em Nexus e compilado para HTML único offline.
3. Arquivo final: `marco0/nexus-reino-partido.html`, 59.663 bytes, zero arquivo externo, zero material de terceiros.
4. Mundo denso provado: hub + floresta + caverna + castelo, 30 fragmentos, 64 moedas, 6 segredos.
5. Sistemas ao mesmo tempo: física, câmera, partículas, inventário, loja, progressão, missões e save versionado.
6. 29 inimigos de 4 IAs (patrulha, perseguição, atirador, voador) + chefão de 3 fases com padrões que mudam.
7. Erro que ensina em português funcionando, com suíte de 24 erros plantados maior que os 20 do Critério 1.
8. Testes executados de verdade: 5 testes do compilador (24 erros plantados dentro) + 57 de simulação = 86 verificações, todas verdes.
9. Sustentação de escala medida na VM: quadro médio de lógica ~0,03 ms com até ~410 entidades vivas — VM não é o G9 Play.
10. Portão da Fase 4: **passou na VM**; a prova final é Maycon jogando no navegador do Moto G9 Play.

## Como jogar no celular

1. Abra o arquivo `nexus-reino-partido.html` no navegador do Moto G9 Play (funciona offline depois de aberto).
2. Toque em **▶ Novo jogo** — ou **↻ Continuar** se já tiver save no aparelho.
3. Controles de toque grandes na tela: ◀ ▶ mover, **PULAR**, **ATACAR**, **DASH**,
   **NOVA**, **USAR** (portal e loja), **POÇÃO**, **MAPA** e **PAUSA**.
4. Objetivo: reúna **12 fragmentos**, suba de nível para desbloquear pulo duplo (Nv 2),
   dash (Nv 3) e Nova Partida (Nv 4), atravesse floresta e caverna, e derrote o
   **Guardião do Reino Partido** no castelo. Os 30 fragmentos, 6 segredos e
   5 missões secundárias são para quem quiser completar tudo.
5. O jogo salva sozinho no navegador (save versionado); fechar e voltar continua de onde parou.
6. No teclado (teste): setas/A,D mover · Espaço pular · J atacar · K dash ·
   L Nova · E usar · Q poção · M mapa · P pausa · 1–4 viajar pelo mapa.

## O que foi construído

### Compilador Nexus mínimo real — `./`
- **Leitor/parser** de sintaxe regular, palavras-chave em inglês, digitável no celular.
- **Analisador** com tipos graduais, null safety (`Entity?` + `check` antes de `use`),
  capacidades declaradas e validação do conteúdo-dado como código.
- **Erro que ensina** em português, sempre em 4 partes: onde, o que aconteceu,
  causa provável e correção sugerida. Exemplo real gerado pela suíte:

  ```
  [E019] Erro em teste.nx, entidade Player, evento on attack:
  O que aconteceu: o estado target pode não existir e foi usado sem verificar antes.
  Causa provável: é o erro clássico do chefão atacando sem alvo: o alvo saiu da área e ficou vazio.
  Correção sugerida: escreva check target antes de use target, e declare o que acontece quando ele falta.
  ```
- **NIR** neutra (entidade/estado/evento/sistema/conteúdo-dado/save) em `build/nir.json`,
  pronta para os backends APK (Fase 5) e ROM (Fase 6) sem conhecer destino nenhum.
- **Backend JavaScript** que embute NIR + runtime no HTML único; recompilar é um comando
  (`python3 -m nexus.cli build`, ver README em `./README.md`).

### O jogo, escrito em Nexus
- Código em `game/reino-partido.nx`: entidades Player/Enemy/Boss/Fragment/Shopkeeper
  com estado declarado (incl. o que é `saved`), eventos, 10 ações ligadas a toque e
  teclado, regras e sistemas (Physics/Combat/Economy/Progression).
- Conteúdo como dado em `game/mundo.nxd`: 4 áreas ligadas por portais e mapa com viagem,
  40 plataformas, 30 fragmentos, 64 moedas, 6 segredos nomeados, 29 inimigos,
  loja de 5 itens, missão principal + 5 secundárias, 3 desbloqueios e o chefão.
- Runtime com física e colisão AABB, câmera que segue, parallax em 3 camadas,
  partículas com pool, projéteis com pool, carregamento por área (só a área atual
  vive como entidade ativa), som e música em camadas via WebAudio gerado por código,
  telas de título, pausa, mapa, loja e fim, HUD com vida/energia/missões/habilidades
  e barra do chefão. Visual todo desenhado por código em canvas.

## Testes executados (números reais)

| Suíte | O que prova | Resultado |
|---|---|---|
| `python3 -m unittest discover -s tests` | parser, analisador, jogo real compila, backend offline | **5 testes, OK** |
| Suíte de erros plantados (dentro dos testes) | 24 erros diferentes falham com código certo e as 4 partes em português | **24/24** |
| `node tests/sim.js` | simulação headless: física, pulo duplo, dash, portais, mapa, pausa, coleta, segredo, loja, poção, 4 IAs, combate, chefão em 3 fases, missões, save v1 + migração v0 | **57/57** |
| `node tests/benchmark.js` | sustentação de escala na área mais densa | ver medição abaixo |

Total: **86 verificações executadas, todas verdes.** Compilação completa do jogo: ~0,1 s na VM.

## Medição de sustentação de escala (ambiente declarado)

Ambiente: **VM da Muse, Node v24.22.1 — não é o Moto G9 Play.** Só a lógica foi
medida (renderização em canvas não roda headless); o número do aparelho vem do
teste de Maycon.

- 3.600 quadros simulados (60 s) no castelo, área mais densa, com chefão ativo
  e partículas forçadas perto do teto do pool.
- Entidades vivas: **51** no castelo sem partículas; **máximo de ~410** com partículas.
- Tempo de quadro de lógica: **médio ~0,03 ms**, **p95 ~0,06 ms** (varia um pouco entre execuções) — orçamento de
  60 fps é 16,7 ms, ou seja, a lógica usa menos de 1% do quadro na VM.
- Pico isolado de **21–34 ms** conforme a execução num único quadro (coleta de lixo do Node), declarado
  sem esconder: é o tipo de soluço que o pool de partículas existe para reduzir,
  e que só o teste no aparelho confirma se aparece jogando.

## O que está provado e o que só o G9 Play confirma

**Provado aqui, com teste executado:**
- Compilador lê, analisa, ensina erro em português e gera o jogo a partir do código Nexus.
- Lógica completa do jogo simulada sem erro: travessia entre áreas, sistemas,
  combate, chefão, missões, loja, progressão e save/migração.
- HTML único offline, sem referência externa nenhuma (conferido no arquivo).

**Só o teste de Maycon no Moto G9 Play confirma:**
- Sensação de jogo: toque, tamanho dos botões, câmera, dificuldade e diversão.
- Desempenho e som reais no aparelho e no navegador dele.
- Se o save persiste no navegador dele entre fechar e abrir.

## Limites declarados (sem encolher nada em silêncio)

- Marco 0 é backend JavaScript/navegador por desenho (ADR-003): APK via Godot é a
  Fase 5 e ROM via C/GBDK é a Fase 6, sobre a mesma NIR.
- A sintaxe é a mínima do Core/Jogo para a fatia; cresce por marco sem quebrar o que compila.
- Renderização não foi medida headless; número de FPS real é do aparelho.
- Licença MIT segue proposta, decisão final de Maycon até a Fase 8.

## Bloco de estado

```
Ω NEXUS LANGUAGE v2.0 — BLOCO DE ESTADO
Fase concluída: 4 — Marco 0 jogável
Portão: passou na VM — compilador real, jogo denso compilado de código Nexus, 86 verificações verdes; prova final é o teste de Maycon no G9 Play
Decisões travadas: sintaxe mínima Core/Jogo (palavras-chave em inglês, erro em português em 4 partes), conteúdo como dado validado, NIR neutra, backend JS gerando HTML único offline, pools de partículas/projéteis e carregamento por área como sustentação de escala
Hipóteses abertas: sensação/desempenho/som no G9 Play (teste dele), backend APK Godot (Fase 5), subconjunto ROM compilando de verdade (Fase 6), licença MIT (decisão dele até a Fase 8)
Provado rodando: compilação em ~0,1s, 5 testes do compilador + 24 erros plantados + 57 simulações headless, lógica a ~0,03ms/quadro médio na VM com até ~410 entidades vivas
Provado no G9 Play de Maycon: ainda não — aguardando ele abrir marco0/nexus-reino-partido.html no navegador do celular
Presumido, não provado: FPS e sensação reais no aparelho; que a mesma NIR sustenta APK e ROM sem incoerência (Fases 5 e 6)
Artefatos: ./ (compilador, jogo .nx/.nxd, testes, README), docs/marco0/nexus-reino-partido.html (59.663 bytes), este documento
Derrotas e limites declarados: renderização não medida headless; pico isolado de 21–34ms de lógica na VM (GC do Node); sintaxe ainda mínima
Próxima fase: 5 — APK do jogo de referência via Godot; precisa só do comando de Maycon (e do relato do teste dele no Marco 0)
```
