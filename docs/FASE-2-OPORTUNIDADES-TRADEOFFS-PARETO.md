# Ω NEXUS LANGUAGE v2.0 — FASE 2: OPORTUNIDADES, TRADE-OFFS E MAPA DE PARETO

Data: 2026-12-24 · Comando de Maycon: "Executar a Fase 2 — oportunidades e trade-offs"
Base: Fase 0 (destinos travados), Fase 1 (pesquisa em camadas), Lei da Escala Gigantesca.

## Resumo executivo

1. A oportunidade central é real: nenhuma linguagem junta jogo gigantesco, ROM homebrew, aplicativo e erro que ensina em português.
2. A combinação candidata da Fase 1 sobrevive ao teste de coerência se tiver **uma ideia central** — sem ela, vira Frankenstein.
3. Ideia central proposta: **mundo vivo** — entidade com estado, comportamento por evento, conteúdo declarado como dado.
4. Oito oportunidades mapeadas, cada uma com o preço que cobra.
5. Doze trade-offs decididos em princípio, para a Fase 3 não decidir no escuro.
6. Mapa de Pareto: onde a Nexus quer ficar na fronteira, onde aceita perder e onde a derrota é declarada.
7. Dimensões classificadas por método de medição: benchmark, suíte, contagem, rubrica ou não mensurável.
8. Risco maior não é técnico: é incoerência de desenho e escopo sem portão — os dois têm antídoto registrado.
9. Nenhuma arquitetura foi fechada nesta fase; a Fase 3 recebe princípios, não desenho pronto.
10. Portão da Fase 2: **passou** — oportunidades, trade-offs e Pareto registrados; próxima é a Fase 3, arquitetura.

## A ideia central que impede o Frankenstein

Juntar superfície de GDScript/Luau, erro de Rust/Elm, segurança de Kotlin/Luau e sustentação de C++/Zig só funciona se cada peça servir à mesma ideia. A ideia proposta para a Fase 3 testar:

> **A Nexus é a linguagem de mundos vivos: tudo que existe no jogo ou no aplicativo é uma entidade com estado; comportamento acontece por eventos; conteúdo gigantesco é declarado como dado, não espalhado como código.**

Como cada peça serve à ideia:

- **Superfície de jogo (GDScript/Luau):** entidade, evento/sinal e cena são cidadãos de primeira classe porque o mundo é feito deles.
- **Erro que ensina em português (Rust/Elm):** o erro aponta a entidade, o evento e o estado envolvidos — "o chefão tentou atacar sem alvo" ensina mais que "null reference".
- **Segurança (Kotlin/Luau):** null safety protege o estado; sandbox/permissão protege o aparelho; modo strict aperta módulo por módulo conforme o mundo cresce.
- **Sustentação de escala (C++/Zig):** entidade com layout de dados previsível, pooling e conteúdo gerado em tempo de compilação sustentam milhares de entidades vivas sem encolher o mundo.
- **Um núcleo, três destinos:** a mesma entidade/evento/estado roda no APK inteiro, no subconjunto que cabe na ROM e nas telas do aplicativo — muda a apresentação e o limite, não a lógica.

Teste de coerência para toda decisão futura: **"isso serve ao mundo vivo ou é enfeite importado?"** Enfeite importado fica fora, mesmo sendo bonito em outra linguagem.

## Oportunidades (o espaço vazio que a Fase 1 encontrou)

### O1 — Erro que ensina em português, para jogo
Nenhuma das 12 pesquisadas explica erro em português claro, com causa e correção, no contexto de entidade/evento de jogo. É o Critério 1 e a porta de entrada de quem cria do celular.
**Preço:** catálogo de mensagens desenhado como recurso central, testado com a suíte de 20 erros plantados — trabalho permanente, não tradução.

### O2 — Um núcleo gigantesco, três destinos de verdade
GDScript não vai para ROM, C não serve para escrever conteúdo gigantesco, Kotlin não vai para console retro. Escrever a lógica uma vez e exportar APK + ROM + aplicativo é espaço vazio comprovado pela pesquisa. É o Critério 2.
**Preço:** subconjunto ROM desenhado desde o início e compilador que ensina quando algo não cabe, em vez de falhar calado.

### O3 — Menos cerimônia até o jogável, sem perder escala
GDScript prova que linguagem grudada no jogo reduz código; nenhuma prova isso junto com reaproveitamento entre destinos. É o Critério 3.
**Preço:** conceitos de jogo (entidade, evento, cena, save) dentro da linguagem aumentam o desenho inicial — paga-se uma vez, colhe-se em todo jogo.

### O4 — Conteúdo gigantesco declarado como dado
Mundo, inimigo, missão, item e chefão descritos como dado validado pela linguagem, gerados e conferidos em tempo de compilação (lição do comptime do Zig). Conteúdo cresce sem virar código espaguete.
**Preço:** formato de dado e validador são parte da linguagem; erro de dado precisa ensinar igual a erro de código.

### O5 — Segurança de aparelho por desenho
APK Nexus pede só a permissão que o código realmente usa, explicada em português, sem anúncio/rastreamento por padrão (lição do sandbox do Luau). Nenhuma linguagem de jogo entrega isso como padrão.
**Preço:** sistema de capacidades/permissões no desenho desde a Fase 3; recurso fora da permissão é erro que ensina, não crash.

### O6 — Tipagem gradual que aperta com o mundo
Começa solto para prototipar a ideia, aperta módulo por módulo (strict) quando o sistema vira permanente — sem reescrever o jogo (lição de TypeScript/Luau/GDScript).
**Preço:** analisador de tipos gradual é a peça mais complexa do compilador; entra em camadas, com o Marco 0 provando o mínimo.

### O7 — Linguagem feita para ser escrita com IA
Sintaxe regular, poucas formas de fazer a mesma coisa (lição do Go), erro estruturado que a IA lê e corrige, e regras explícitas que cabem num prompt. Maycon já cria comandando IA — a Nexus nasce para esse fluxo, não contra ele.
**Preço:** regularidade limita truque esperto de sintaxe; a linguagem escolhe clareza sempre que houver conflito.

### O8 — Save e estado como cidadão de primeira classe
Jogo gigantesco vive de save grande, versionado e migrável. Nenhuma linguagem trata save como conceito da linguagem; todo mundo improvisa com JSON e reza. A Nexus pode declarar o que é estado salvo e gerar o save sozinha.
**Preço:** desenho de serialização e migração desde cedo; save quebrado é o erro que mais destrói confiança de jogador.

## Trade-offs decididos em princípio (a Fase 3 detalha, não reabre sem motivo)

| # | Decisão | Compra | Cobra |
|---|---|---|---|
| T1 | Tipagem gradual estrutural, strict por módulo | começar rápido, apertar sem reescrever | analisador complexo; erro de tipo pode escapar no modo solto |
| T2 | Null safety no tipo (nada pode ser nulo sem declarar) | some a classe de crash mais comum | sintaxe de opcional que precisa ser ensinada pelo erro |
| T3 | Memória automática no APK/app; manual explícita só no subconjunto ROM | produtividade onde há aparelho forte, controle onde não há | dois modelos mentais, separados por destino e ensinados pelo compilador |
| T4 | Entidade/evento/estado como centro, OO clássica como apoio | coerência do mundo vivo, reaproveitamento entre destinos | quem vem de Java/C# estranha no começo |
| T5 | Conteúdo como dado validado + geração em compilação | escala gigantesca organizada | formato e validador viram parte da linguagem |
| T6 | Backends reais (Android/Godot e C/GBDK), nada de reinventar plataforma | destino de verdade em meses, não anos | limites e manias de cada backend aparecem no desenho |
| T7 | Erro em português com causa e correção, sempre | aprendizado e Critério 1 | catálogo vivo de mensagens, testado a cada versão |
| T8 | Permissão/capacidade declarada, mínima por padrão | APK confiável, sem surpresa | recurso novo pode exigir declarar capacidade nova |
| T9 | Poucas formas de fazer a mesma coisa | IA e humano acertam mais, código uniforme | menos liberdade de estilo |
| T10 | Desempenho por sustentação (layout, pooling, streaming), nunca por corte | Lei da Escala cumprida rodando no G9 Play | engenharia de runtime mais trabalhosa |
| T11 | Palavras-chave em inglês, todo o resto em português | vocabulário mundial + ensino na língua do autor | mistura que precisa ser consistente para não virar bagunça |
| T12 | Ferramenta completa desde o nascimento (formatador, teste, build, erro estruturado) | fluxo de criação sem fricção do celular | mais peças para construir antes do ecossistema |

## Mapa de Pareto — onde a Nexus quer ficar

Fronteira de Pareto: o conjunto de posições em que melhorar uma dimensão cobra piorar outra. A Nexus não promete vencer tudo; ela escolhe **onde** ficar na fronteira.

**Quer ficar na fronteira (disputar de verdade):**
- Erro que ensina (Critério 1) — alvo: vencer as referências na suíte de 20 erros.
- Reaproveitamento um núcleo/três destinos (Critério 2) — alvo: vencer, porque as referências nem disputam.
- Código até o jogável (Critério 3) — alvo: vencer GDScript/Godot e C/GBDK na fatia REINO PARTIDO.
- Escala de conteúdo sustentável — alvo: mundo gigantesco organizado como dado, sem teto artificial.
- Segurança de aparelho por padrão — alvo: permissão mínima explicada, sem rastreamento.

**Aceita ficar atrás, declarando o porquê:**
- Desempenho bruto de lógica pesada: C++/Rust vencem; a Nexus sustenta escala por engenharia, não por ser a mais rápida em tudo.
- Expressividade máxima: Haskell/Scala/C++ têm mais truque; a Nexus troca truque por clareza e regularidade.
- Velocidade de prototipagem pura: Python/GDScript soltos prototipam mais rápido no primeiro dia; a Nexus ganha quando o mundo cresce e precisa de tipo, save e destino.

**Derrota declarada no ciclo inicial:**
- Ecossistema, bibliotecas, comunidade e adoção: perde para as 12 da Camada A. Sem fingimento.
- Ferramentas de editor visual maduras: Godot/Unity vencem; a Nexus começa por código e dado, editor é marco futuro.

## Dimensões por método de medição (nada de número onde não há régua)

- **Benchmark** (ambiente declarado, VM ≠ G9 Play): FPS/tempo de quadro da fatia, tempo de abertura, memória, tamanho de APK/ROM.
- **Suíte fixa**: 20 erros plantados do Critério 1; testes automatizados do Marco 0 em diante.
- **Contagem reproduzível**: linhas/arquivos/configurações do Critério 3; percentual de reaproveitamento do Critério 2.
- **Rubrica com critério escrito**: clareza de sintaxe no teclado do celular, qualidade do ensino no erro, coerência do desenho (teste do mundo vivo).
- **Não mensurável, só declarável**: beleza, gosto, ambição — registrados como opinião, nunca como vitória.

## Riscos e antídotos

- **Incoerência (Frankenstein):** antídoto é a ideia central e o teste "serve ao mundo vivo?" em toda decisão da Fase 3.
- **Escopo sem portão:** antídoto é a ordem das fases — Marco 0 jogável antes de ecossistema, sempre.
- **Backend mandar na linguagem:** antídoto é o núcleo Core não conhecer Android nem GBC; quem conhece destino é a camada de destino.
- **Escala prometer e não rodar no G9 Play:** antídoto é medir no Marco 0 e na Fase 5, com limite declarado em números e sustentação, nunca corte silencioso.
- **Analisador gradual travar o projeto:** antídoto é entrar em camadas — Marco 0 com verificação mínima útil, strict crescendo por marco.

## Bloco de estado

```
Ω NEXUS LANGUAGE v2.0 — BLOCO DE ESTADO
Fase concluída: 2 — Oportunidades, trade-offs e mapa de Pareto
Portão: passou — 8 oportunidades com preço, 12 trade-offs decididos em princípio, Pareto e métodos de medição registrados
Decisões travadas: ideia central candidata "mundo vivo" (entidade com estado, comportamento por evento, conteúdo como dado) como teste de coerência; posição de Pareto escolhida; derrotas declaradas (ecossistema, editor visual, desempenho bruto, expressividade máxima)
Hipóteses abertas: arquitetura concreta, backend do APK, host, licença e assets fecham na Fase 3 com ADR; combinação da Fase 1 aprovada em princípio, desenho é da Fase 3
Provado rodando: nada ainda — Fase 2 é decisão de desenho, não construção
Provado no G9 Play de Maycon: nada ainda; aguardando Marco 0 jogável
Presumido, não provado: que a ideia central sustenta os três destinos sem incoerência — prova é o desenho da Fase 3 e o Marco 0
Artefatos: docs/FASE-2-OPORTUNIDADES-TRADEOFFS-PARETO.md
Derrotas e limites declarados: ecossistema/comunidade, editor visual maduro, desempenho bruto e expressividade máxima ficam atrás das referências no ciclo inicial
Próxima fase: 3 — Arquitetura e ADR dos backends; precisa só do comando de Maycon
```
