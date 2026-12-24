# Ω NEXUS LANGUAGE v2.0 — FASE 0: DESTINOS E DECISÕES

Data: 2026-12-24 · Comando de Maycon: "Executar a Fase 0 com as hipóteses padrão"
Comando do projeto: `docs/PROMPT-NEXUS-LANGUAGE-v2.0.md`

## Resumo executivo

1. Fase 0 executada com as hipóteses padrão, aprovadas por Maycon ao comandar esta fase.
2. Ordem dos destinos travada: jogo gigantesco em APK → ROM homebrew → aplicativo Android.
3. Primeira ROM: Game Boy Color, via GBDK já provado neste ambiente; Nintendo DS depois.
4. Palavras-chave em inglês; erros, ensino e documentação em português brasileiro.
5. Jogo de referência definido: fatia vertical densa de jogo gigantesco novo, isolado dos outros projetos dele.
6. Lei da Escala Gigantesca vale em tudo: nada de jogo leve, pequeno, simples ou genérico.
7. Nenhuma sintaxe e nenhuma pesquisa profunda foram começadas nesta fase, como manda o portão.
8. Portão da Fase 0: **passou** — 4 decisões registradas abaixo.
9. Próxima fase liberada: Fase 1, pesquisa em camadas.
10. Nada foi construído, instalado, comprado ou publicado nesta fase.

## As 4 decisões travadas

### Decisão 1 — Ordem dos destinos
**Jogo 2D gigantescamente complexo em APK Android primeiro, ROM homebrew própria segundo, aplicativo Android terceiro.**
Motivo: o APK é o destino que Maycon testa direto no G9 Play e onde a escala gigantesca aparece inteira; a ROM prova o reaproveitamento do mesmo núcleo no subconjunto restrito; o aplicativo reaproveita a base Android já provada.
O que cobra: a arquitetura (Fase 3) precisa nascer pensando nos três destinos desde o começo, senão o núcleo do APK não cabe na ROM depois. É exatamente por isso que o subconjunto Nexus ROM é desenhado na Fase 3, antes da sintaxe final.

### Decisão 2 — Console da primeira ROM
**Game Boy Color, compilando via GBDK** (toolchain já instalada e provada neste ambiente compilando homebrew original). Nintendo DS via BlocksDS entra como segundo console, em marco posterior.
Motivo: GBC é o console retro com caminho mais curto e já provado entre código e ROM jogável em emulador no celular dele; DS é mais poderoso e mais complexo, e entra quando o reaproveitamento já estiver medido no GBC.
Regra permanente: ROM sempre homebrew feita do zero — nunca ROM, código, sprite ou música de jogo comercial.

### Decisão 3 — Língua da linguagem
**Palavras-chave em inglês; mensagens de erro, ensino e documentação em português brasileiro.**
Motivo: palavras-chave em inglês mantêm a Nexus legível para o mundo e compatível com o vocabulário que Maycon já vê em GDScript, Luau, Python e Kotlin; o erro que ensina em português é o diferencial do Critério 1 e é onde o aprendizado acontece. Identificadores do programador podem ser em português sem problema.
O que cobra: a Fase 3 precisa desenhar o catálogo de mensagens de erro em português como recurso de primeira classe, não como tradução posterior.

### Decisão 4 — Jogo de referência (Critérios 2 e 3)
**Fatia vertical densa de um jogo gigantesco novo, criado só para provar a Nexus**, isolado de todos os outros projetos de Maycon (nenhum personagem, mundo ou regra de outro jogo entra aqui).
Nome de trabalho da fatia: **NEXUS: REINO PARTIDO — Fatia de Prova**. Não é o jogo final encolhido: é um corte denso de um jogo gigantesco, com os sistemas abaixo funcionando ao mesmo tempo, e desenhado para crescer sem teto nos marcos seguintes:

- Hub explorável + 3 áreas ligadas (floresta, caverna, castelo), com mapa e viagem entre elas.
- Personagem com correr, pulo duplo, dash, ataque, habilidade especial e barra de vida/energia.
- Plataformas, física, colisão, câmera que segue, partículas e camadas de fundo.
- Inventário, coleta de 30 fragmentos, moedas e uma loja simples (economia).
- Progressão: nível, experiência e 3 habilidades desbloqueáveis.
- 4 tipos de inimigo com IA (patrulha, perseguição, atirador, voador) + 1 chefão com fases e padrões que mudam.
- Missões (principal + 5 secundárias), segredos escondidos e coleção registrada.
- Som, música em camadas, save completo versionado e telas de título, pausa, mapa e fim de fase.
- Controles de toque grandes no APK; mapeamento para botões do console na ROM.

É essa fatia que será implementada uma vez em Nexus, exportada para APK e para ROM GBC, e comparada com o mesmo conteúdo feito em GDScript/Godot e em C/GBDK nos Critérios 2 e 3. Se Maycon quiser trocar a fatia por um jogo dele já existente, a troca é decisão dele registrada antes da Fase 4 — depois que o Marco 0 começar, trocar a referência invalida a comparação e conta como recomeço declarado.

## Hipóteses abertas (fecham nas fases indicadas)

- **Rota de backend do APK** (empacotamento próprio, Kotlin, Godot ou HTML5): decide na Fase 3, com ADR comparando escala sustentada, tamanho e simplicidade. Fecha com o ADR.
- **Host inicial do interpretador**: hipótese Python, pela iteração rápida na VM. Confirma ou troca na Fase 3/4, com o Marco 0 como prova.
- **Licença da linguagem**: proposta na Fase 3, decisão de Maycon. Nada é publicado antes disso.
- **Formato de assets e compressão** (sprite, mapa, som): desenho na Fase 3, prova no Marco 0 e no APK.
- **Até onde a escala gigantesca roda no G9 Play**: não se presume — mede-se no Marco 0 e na Fase 5, com engenharia de sustentação (streaming, pooling, carregamento por partes) e limite real declarado com números, sem corte de conteúdo em silêncio.
- **Aplicativo de referência do destino 3**: escolhido por Maycon na Fase 7.

## O que esta fase não fez (de propósito)

Não criou sintaxe, não pesquisou linguagens, não construiu código, não instalou nada e não mexeu em nenhum outro projeto de Maycon. A Fase 0 só trava destino e decisão — é o que impede a Fase 1 de pesquisar para o nicho errado.

## Bloco de estado

```
Ω NEXUS LANGUAGE v2.0 — BLOCO DE ESTADO
Fase concluída: 0 — Destinos e decisões
Portão: passou — 4 decisões registradas e aprovadas por Maycon ao comandar a fase com as hipóteses padrão
Decisões travadas: ordem APK gigantesco → ROM homebrew → aplicativo; 1ª ROM Game Boy Color via GBDK (DS depois); palavras-chave em inglês, erros/ensino/documentação em português; jogo de referência = fatia vertical densa nova "NEXUS: REINO PARTIDO — Fatia de Prova", isolada dos outros projetos
Hipóteses abertas: rota de backend do APK (Fase 3), host Python do interpretador (Fase 3/4), licença (Fase 3, decisão dele), formato/compressão de assets (Fase 3), limite real da escala no G9 Play (medir no Marco 0/Fase 5), aplicativo de referência (Fase 7)
Provado rodando: nada ainda — Fase 0 é decisão, não construção
Provado no G9 Play de Maycon: nada ainda; aguardando Marco 0 jogável no navegador do celular
Presumido, não provado: que GBDK e a rota APK sustentam a fatia de prova na escala desenhada — prova vem nas Fases 4 a 6
Artefatos: docs/FASE-0-DESTINOS-E-DECISOES.md
Derrotas e limites declarados: nenhuma derrota nesta fase; limite declarado: ecossistema/comunidade perde para as linguagens estabelecidas no ciclo inicial
Próxima fase: 1 — Pesquisa em camadas (12 profundas, 25 fichas, catálogo); precisa só do comando de Maycon
```
