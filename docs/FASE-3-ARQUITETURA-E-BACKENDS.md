# Ω NEXUS LANGUAGE v2.0 — FASE 3: ARQUITETURA E BACKENDS

Data: 2026-12-24 · Comando de Maycon: "Executar a Fase 3 — arquitetura e backends"
Base: Fase 0 (destinos), Fase 1 (pesquisa), Fase 2 (mundo vivo, trade-offs, Pareto), Lei da Escala Gigantesca.

## Resumo executivo

1. Arquitetura fechada em camadas: código Nexus → análise com erro em português → representação intermediária (NIR) → backend por destino.
2. Backend do APK decidido por ADR: transpilar para GDScript/Godot, cuja exportação Android já foi provada neste ambiente.
3. Backend da ROM decidido: transpilar o subconjunto Nexus ROM para C e compilar com GBDK-2020, já provado gerando homebrew.
4. Marco 0 roda no navegador do celular via backend JavaScript; aplicativo Android transpila para Kotlin no destino 3.
5. Host do compilador/interpretador: Python 3.12, presente e provado na VM; andaime de construção, não destino do jogo.
6. Modelo central: entidade com estado, comportamento por evento, conteúdo declarado como dado validado.
7. Tipagem gradual estrutural com null safety; modo strict por módulo; memória automática no APK/app, explícita na ROM.
8. Save, permissões e assets são conceitos da linguagem, gerados e conferidos pelo compilador.
9. Licença proposta: MIT para linguagem e ferramentas; os jogos, aplicativos e ROMs de Maycon são dele. Decisão final é dele.
10. Portão da Fase 3: **passou** — arquitetura e ADRs registrados; próxima é a Fase 4, Marco 0 jogável.

## Verificação do ambiente (feita nesta fase, não presumida)

- Python 3.12.3 presente na VM — host do compilador confirmado.
- Godot portátil presente em `(toolchain local do autor)`, com exportação de APK arm64 já provada e assinatura verificada em trabalho anterior (2026-12-22), junto de JDK 17 e Android SDK na central de ferramentas.
- GBDK presente em `(pasta local do autor)` (ferramenta reutilizável; nenhum conteúdo daquele projeto entra na Nexus — isolamento mantido).
- Node presente na VM, útil para testar o backend JavaScript do Marco 0.
- Limite declarado: o APK de teste anterior ainda não foi rodado no G9 Play de Maycon; a prova no aparelho entra na Fase 5, com o jogo Nexus de verdade.

## Arquitetura em camadas

```
Código Nexus (.nx) + conteúdo como dado (.nxd) + assets
        │
        ▼
1. LEITOR (lexer/parser) — sintaxe regular, feita para teclado de celular e para IA gerar certo
        │
        ▼
2. ANALISADOR — tipos graduais, null safety, capacidades/permissões,
   subconjunto ROM, validação de conteúdo-dado
   └─ todo problema sai como ERRO QUE ENSINA em português:
      onde, o que aconteceu, causa provável, correção sugerida
        │
        ▼
3. NIR (Nexus Intermediate Representation) — o mundo vivo em forma neutra:
   entidades, estado, eventos, sistemas, conteúdo, save, capacidades
   O núcleo não conhece Android, Godot, GBC nem navegador.
        │
        ├──────────────┬──────────────┬──────────────┐
        ▼              ▼              ▼              ▼
4a. Backend JS   4b. Backend    4c. Backend    4d. Backend
    Marco 0 no       GDScript/      C/GBDK         Kotlin
    navegador        Godot → APK    → ROM GBC      → aplicativo
                     (destino 1)    (destino 2)    (destino 3)
```

Regra de ouro da arquitetura: **destino nenhum manda no núcleo.** Quem conhece limite de console, permissão de Android ou tela de aplicativo é a camada de destino; o Core só conhece mundo vivo. É isso que torna o Critério 2 (reaproveitamento medido) possível de verdade.

## Os quatro módulos da linguagem

### Nexus Core — o mundo vivo
- **Entidade:** tudo que existe (jogador, inimigo, chefão, item, porta, tela, botão) é entidade com identidade e estado declarado.
- **Estado:** campos tipados declarados na entidade; o compilador sabe o que é estado de jogo, o que é estado salvo e o que é temporário.
- **Evento:** comportamento acontece respondendo a evento (`on hit`, `on enter`, `on timer`, `on tap`), nunca por laço escondido espalhado.
- **Sistema:** regra que age sobre muitas entidades (física, IA, economia, missões) declarada uma vez, aplicada ao mundo inteiro — é assim que a escala gigantesca se organiza sem repetir código.
- **Conteúdo como dado:** mundo, área, inimigo, item, missão e chefão descritos em arquivo de dado validado (`.nxd`), conferido em compilação como código.

### Nexus Jogo — o vocabulário do jogo gigantesco
Sprite e animação, mapa por tiles e por área, câmera, colisão e física 2D, partículas, som e música em camadas, entrada por ações (não por tecla crua: `action jump` vira toque no APK e botão A na ROM), HUD, telas, mapa-múndi, inventário, loja, progressão e save. Tudo declarado, tudo com erro que ensina quando usado errado.

### Nexus App — o vocabulário do aplicativo
Tela, componente, lista, formulário, navegação, armazenamento local e notificação — as mesmas entidades/eventos/estado do Core, com apresentação de aplicativo Android via backend Kotlin.

### Nexus ROM — o subconjunto que cabe no console
O mesmo Core, com limites declarados e ensinados pelo compilador:
- Inteiros de tamanho fixo e ponto fixo no lugar de decimal livre.
- Sem alocação dinâmica livre: entidades e objetos em pools de tamanho declarado.
- Sem texto dinâmico ilimitado, sem recursão profunda, sem biblioteca gigante.
- Assets convertidos para o formato do console (tiles, paleta, som) na compilação.
- O que não cabe vira **erro que ensina** apontando a alternativa — nunca falha calada nem corte silencioso de conteúdo. Cortar conteúdo continua sendo decisão só de Maycon.

## Sistema de tipos e memória

- **Tipagem gradual estrutural:** começa solto, anota onde importa, modo `strict` por módulo quando o sistema vira permanente. Compatibilidade pela forma do valor, como TypeScript/Luau provaram.
- **Null safety:** nada é nulo sem declarar `?`; usar valor que pode faltar sem tratar é erro que ensina, com a correção sugerida.
- **Tipos de jogo nativos:** vetor 2D, cor, tempo/duração, probabilidade e identificador de entidade são tipos da linguagem, não gambiarra de biblioteca.
- **Memória:** automática no APK, navegador e aplicativo (o runtime do destino cuida); explícita por pool no subconjunto ROM, onde não há aparelho forte para cuidar. Dois modelos, separados por destino e ensinados pelo compilador — trade-off T3 da Fase 2.
- **Concorrência:** eventos e tarefas estruturadas (carregar área, tocar música, salvar) com dono e cancelamento claros, na lição das corrotinas do Kotlin; nada de thread solta na lógica do jogo.

## Erro que ensina — desenho do sistema

Todo erro da Nexus tem quatro partes obrigatórias, em português:
1. **Onde:** arquivo, linha e a entidade/evento envolvidos.
2. **O que aconteceu:** frase simples, sem código de erro críptico como mensagem principal.
3. **Causa provável:** a explicação do porquê, no contexto do mundo vivo.
4. **Correção sugerida:** o conserto concreto, pronto para aplicar.

Exemplo de formato (ilustrativo, sintaxe final é da Fase 4):

```
Erro na entidade Chefao, evento on attack (chefao.nx, linha 42):
O chefão tentou atacar, mas o alvo pode não existir.
Causa provável: o jogador saiu da área e o alvo ficou vazio.
Correção sugerida: verifique o alvo antes de atacar, ou declare
o que o chefão faz quando não há alvo (ex.: voltar a patrulhar).
```

A suíte de 20 erros plantados do Critério 1 nasce junto do Marco 0 e cresce a cada versão; erro novo sem mensagem ensinando não entra.

## Save, permissões e assets como conceitos da linguagem

- **Save:** o programador declara quais campos são estado salvo; o compilador gera salvar/carregar, com versão e migração quando o jogo cresce. Save quebrado é tratado como erro grave com recuperação, nunca como crash.
- **Permissões/capacidades:** o código declara a capacidade que usa (guardar arquivo, vibrar, internet); o backend APK pede só aquilo, explicado em português. Sem capacidade declarada, sem acesso — sandbox por desenho, lição do Luau.
- **Assets:** sprite em PNG organizado em atlas, mapa e conteúdo em dado `.nxd`, som/música em arquivo comum convertido por destino. O compilador confere existência, tamanho e formato, comprime e carrega por partes (streaming) para sustentar a escala — engenharia de sustentação, nunca corte.

## ADR-001 — Backend do APK: GDScript/Godot

**Contexto:** destino 1 é jogo gigantesco em APK testável no G9 Play, sem PC, orçamento zero.
**Opções:** (a) transpilar para GDScript e exportar pela Godot; (b) gerar Kotlin/Android próprio; (c) HTML5 empacotado em WebView.
**Decisão:** opção (a). A Godot já está instalada e a exportação de APK arm64 assinado já foi provada neste ambiente; a engine sustenta 2D, física, som e toque sem reinventarmos plataforma; e a comparação do Critério 3 fica honesta, porque a régua GDScript/Godot é o próprio backend.
**Preço aceito:** limites e manias da Godot aparecem na camada de destino; tamanho do APK carrega a engine — declarado e medido na Fase 5, sem meta de encolher o jogo.
**Revisão:** se a medição da Fase 5 mostrar que a Godot não sustenta a escala no G9 Play, o ADR reabre com números, e a opção (b) entra — decisão registrada, não improviso.

## ADR-002 — Backend da ROM: C via GBDK-2020

**Contexto:** destino 2 é ROM homebrew de Game Boy Color do mesmo núcleo, feita do zero.
**Opções:** (a) transpilar o subconjunto Nexus ROM para C e compilar com GBDK-2020/SDCC; (b) gerar assembly direto; (c) interpretador Nexus dentro da ROM.
**Decisão:** opção (a). GBDK já está presente e provado gerando homebrew neste ambiente; C gerado é legível e depurável; assembly direto custaria meses sem ganho para a fatia de prova; interpretador na ROM desperdiçaria o console.
**Preço aceito:** o subconjunto ROM é restrito de verdade e o compilador precisa ensinar cada limite; Nintendo DS (BlocksDS) entra depois, como novo backend do mesmo NIR.

## ADR-003 — Host do compilador e Marco 0: Python + backend JavaScript

**Contexto:** construir rápido, provar jogável no navegador do celular antes de qualquer ecossistema.
**Decisão:** compilador e interpretador de referência em Python 3.12 (presente e provado na VM); Marco 0 transpila a fatia REINO PARTIDO para JavaScript e roda como página jogável no navegador do G9 Play, com controles de toque.
**Preço aceito:** Python é andaime de construção, não o destino final do jogo; desempenho do Marco 0 prova lógica e sensação, não o limite do APK.

## ADR-004 — Licença proposta: MIT

**Proposta:** linguagem, compilador e ferramentas sob licença MIT (uso livre, com crédito), como Godot e Luau fizeram; **os jogos, aplicativos e ROMs criados por Maycon são dele**, sem nenhuma obrigação sobre o conteúdo. Publicação de qualquer coisa continua sendo decisão separada e expressa dele.
**Estado:** proposta registrada — a decisão final da licença é de Maycon e pode ser tomada até a Fase 8, sem travar a construção.

## O que a Fase 4 recebe pronto para construir

- Sintaxe mínima do Core/Jogo para a fatia REINO PARTIDO, regular e digitável no celular.
- Leitor, analisador com os primeiros erros que ensinam e a suíte inicial de erros plantados.
- NIR mínimo (entidade, estado, evento, sistema, conteúdo-dado, save).
- Backend JavaScript gerando a página jogável do Marco 0, com testes automatizados.
- Medição inicial de sustentação de escala (entidades vivas, tempo de quadro) com ambiente declarado.

## Bloco de estado

```
Ω NEXUS LANGUAGE v2.0 — BLOCO DE ESTADO
Fase concluída: 3 — Arquitetura e backends
Portão: passou — arquitetura em camadas, módulos Core/Jogo/App/ROM, subconjunto ROM e 4 ADRs registrados
Decisões travadas: pipeline código → analisador com erro em português → NIR neutro → backend por destino; APK via GDScript/Godot (ADR-001), ROM via C/GBDK-2020 (ADR-002), host Python 3.12 e Marco 0 em JavaScript no navegador (ADR-003); tipagem gradual estrutural com null safety; memória automática no APK/app e pool explícito na ROM; save/permissões/assets como conceitos da linguagem
Hipóteses abertas: licença MIT proposta, decisão final de Maycon até a Fase 8; sintaxe concreta fecha na Fase 4; sustentação da escala no G9 Play mede no Marco 0 e na Fase 5, com ADR-001 reabrindo se os números mandarem
Provado rodando: ambiente verificado nesta fase (Python 3.12.3, Godot portátil, GBDK presente, Node presente); exportação de APK Godot e homebrew GBDK provados em trabalhos anteriores
Provado no G9 Play de Maycon: nada da Nexus ainda; Marco 0 jogável no navegador é a próxima prova
Presumido, não provado: que o NIR sustenta os três destinos sem incoerência e que a Godot sustenta a escala gigantesca no aparelho — provas nas Fases 4 a 6
Artefatos: docs/FASE-3-ARQUITETURA-E-BACKENDS.md
Derrotas e limites declarados: tamanho do APK carrega a engine Godot; subconjunto ROM é restrito por desenho; Python é andaime, não destino
Próxima fase: 4 — Marco 0 jogável no navegador do celular; precisa só do comando de Maycon
```
