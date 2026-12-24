# Ω NEXUS LANGUAGE v2.0 — FASE 1: PESQUISA EM CAMADAS

Data: 2026-12-24 · Comando de Maycon: "Executar a Fase 1 — pesquisa em camadas"
Base: decisões da Fase 0 (`FASE-0-DESTINOS-E-DECISOES.md`) e Lei da Escala Gigantesca.

## Resumo executivo

1. Pesquisa feita em camadas: 12 linguagens profundas, 25 fichas curtas, catálogo de uma linha.
2. Nenhuma linguagem existente resolve sozinha o problema da Nexus: um núcleo gigantesco que vira APK, ROM e aplicativo.
3. GDScript e Luau provam que linguagem feita para jogo, integrada ao motor, vence em produtividade de conteúdo.
4. C continua sendo a ponte real para ROM retro (GBDK/SDCC); Kotlin é a ponte real para Android.
5. Rust e Zig mostram como ter desempenho e controle sem coletor de lixo — cobrando curva e disciplina.
6. Tipagem gradual (TypeScript, Luau, GDScript) é o padrão vencedor para quem cria aprendendo: começa solto, aperta onde importa.
7. Erro que ensina tem referência forte em Rust e Elm; nenhuma das 12 faz isso em português para jogo.
8. Memória automática (GC/ARC) compra produtividade e cobra pausa ou custo por objeto; manual compra controle e cobra erro.
9. A Nexus perde em ecossistema para todas as 12, e isso fica declarado desde já.
10. Portão da Fase 1: **passou** — Camada A completa com fontes; próxima é a Fase 2, oportunidades e trade-offs.

## Método e honestidade da pesquisa

- Fontes consultadas em 2026-12-24, com hierarquia: documentação oficial/especificação > fonte secundária identificada. URLs na seção Fontes, ao fim.
- Separação mantida: **comprovado** (documentação), **opinião técnica** (marcada), **hipótese para a Nexus** (marcada como lição a testar, não como fato).
- Nenhum benchmark de terceiros é apresentado como comparável: números de desempenho só entram na Fase 7, medidos pelo nosso protocolo.
- O que não foi verificado nesta fase está listado no fim, sem preencher célula com chute.

## CAMADA A — Estudo profundo (12)

### 1. C
- **Origem/objetivo:** Bell Labs, início dos anos 1970; linguagem de sistemas portável, perto do hardware.
- **Paradigmas/tipos:** procedural; tipagem estática fraca, conversões implícitas perigosas.
- **Memória/execução:** manual (malloc/free), sem coletor; compila para nativo em praticamente tudo que tem processador.
- **Concorrência/segurança:** threads via biblioteca; segurança de memória é responsabilidade total do programador — buffer overflow é o erro clássico.
- **Jogo/app/ROM:** é a língua franca do homebrew retro: o GBDK-2020 compila C com SDCC e gera ROM .gb/.gbc, com autobanking e makebin no caminho [fonte GBDK]. Também é a base de engines e da ABI que todo mundo conversa.
- **Forte:** portabilidade absoluta, controle total, tamanho e velocidade previsíveis.
- **Limitação/preço:** verboso para lógica de jogo grande, erro críptico, nenhuma proteção — em jogo gigantesco, o custo é manutenção e bug silencioso.
- **Lição Nexus (hipótese):** C é o backend de ROM, não a linguagem que Maycon escreve. A Nexus transpila o subconjunto ROM para C/GBDK.

### 2. C++
- **Origem/objetivo:** Bell Labs, anos 1980; "C com classes", depois templates e biblioteca padrão enorme.
- **Paradigmas/tipos:** multiparadigma (OO, genérico, funcional); estática forte, templates resolvidos em compilação.
- **Memória/execução:** RAII — recurso amarrado à vida do objeto, destrutor libera deterministicamente, sem GC; smart pointers expressam posse [fonte RAII].
- **Concorrência/segurança:** threads e atômicos na biblioteca; segurança depende de disciplina — o compilador não impede use-after-free.
- **Jogo/app/ROM:** língua das engines grandes (Unreal) e do desempenho máximo em jogo; Android NDK fala C++.
- **Forte:** abstração de custo zero, controle de layout de memória — ouro para sustentar escala gigantesca (ECS, pooling).
- **Limitação/preço:** complexidade da linguagem é gigantesca no mau sentido: tempo de compilação, mensagens de erro famosas por serem ilegíveis, curva brutal para quem cria do celular.
- **Lição Nexus:** roubar RAII e layout de dados; não roubar a superfície da linguagem.

### 3. Rust
- **Origem/objetivo:** Mozilla, 2010s; segurança e velocidade sem coletor de lixo.
- **Paradigmas/tipos:** multiparadigma; estática forte com inferência, tipos algébricos, traits.
- **Memória/execução:** ownership + borrowing verificados em compilação; sem GC, libera deterministicamente [fonte Rust]. Compila para nativo e WebAssembly.
- **Concorrência/segurança:** o mesmo sistema impede data race em código seguro — segurança de memória e de concorrência provadas pelo compilador.
- **Jogo/app/ROM:** engines e ferramentas de jogo crescentes; Android e embedded possíveis, mas ecossistema de jogo ainda menor que C++/C#.
- **Forte:** mensagens de erro que ensinam (referência do Critério 1), desempenho de C com segurança.
- **Limitação/preço:** curva de aprendizado alta no começo; borrow checker briga com padrões comuns de jogo (grafo de entidades se referenciando).
- **Lição Nexus:** erro que ensina + posse clara de recursos; não exigir borrow checker completo de quem está criando o primeiro jogo gigantesco.

### 4. Kotlin
- **Origem/objetivo:** JetBrains, 2011; linguagem moderna para a JVM e, depois, a preferida do Android.
- **Paradigmas/tipos:** OO + funcional; estática com inferência e null safety no tipo (String ≠ String?) [fonte Kotlin/Android].
- **Memória/execução:** GC da JVM/ART no Android; também compila para nativo e JS (multiplatform).
- **Concorrência/segurança:** corrotinas estruturadas — cancelar o escopo cancela o trabalho, essencial em tela de aplicativo e carregamento de jogo.
- **Jogo/app/ROM:** é a ponte oficial para aplicativo Android e uma rota real de backend APK; jogo grande em Kotlin puro é raro (engine costuma ser outra).
- **Forte:** concisão sem perder tipo, interoperabilidade total com Java/Android.
- **Limitação/preço:** depende do ecossistema Android/Gradle, pesado para construir; não vai para ROM retro.
- **Lição Nexus:** null safety e corrotina estruturada são lições diretas; Kotlin é candidato a backend do destino aplicativo/APK (ADR na Fase 3).

### 5. Swift
- **Origem/objetivo:** Apple, 2014; substituir Objective-C com segurança e velocidade.
- **Paradigmas/tipos:** multiparadigma; estática com inferência, optionals, protocolos, tipos por valor (struct/enum) como padrão.
- **Memória/execução:** ARC — contagem de referências inserida pelo compilador, liberação determinística sem pausa de GC.
- **Concorrência/segurança:** async/await e actors com verificação de data race em compilação no modo estrito.
- **Jogo/app/ROM:** excelente em aplicativo Apple; fora da Apple existe, mas o ecossistema de jogo/Android não é o forte.
- **Forte:** semântica de valor + copy-on-write: copiar dado grande sem custo até alguém mexer — ideia valiosa para estado de jogo.
- **Limitação/preço:** preso ao ecossistema Apple na prática; não resolve Android nem ROM.
- **Lição Nexus:** valor por padrão, referência só quando precisa de identidade; ARC como meio-termo entre GC e manual.

### 6. TypeScript
- **Origem/objetivo:** Microsoft, 2012; tipos sobre JavaScript sem quebrar o JavaScript existente.
- **Paradigmas/tipos:** multiparadigma; tipagem **gradual e estrutural** — compatibilidade pela forma do valor, tipos apagados ao emitir JS [fontes TypeScript].
- **Memória/execução:** GC do motor JS; roda em navegador, Node e, empacotado, em aplicativo.
- **Concorrência/segurança:** async/await de thread única com event loop; segurança de tipos é só em compilação, dado externo continua perigoso.
- **Jogo/app/ROM:** jogo web e aplicativo híbrido fortes; ROM, impossível.
- **Forte:** adoção incremental — tipa onde importa, solta onde não importa; ferramenta de editor excelente.
- **Limitação/preço:** desempenho e memória do JS; `any` desliga a proteção e contamina.
- **Lição Nexus:** tipagem gradual estrutural é o modelo de tipos mais provado para criador que aprende criando; a Nexus pode nascer gradual e apertar por módulo.

### 7. GDScript (Godot)
- **Origem/objetivo:** criada para a engine Godot; linguagem de jogo integrada ao editor, sintaxe de indentação parecida com Python, independente dele [fonte Godot].
- **Paradigmas/tipos:** OO imperativo; tipagem gradual — dinâmica por padrão, com anotações que o analisador verifica.
- **Memória/execução:** sem GC (contagem de referências dos objetos da engine), vetores e transformações nativos para álgebra de jogo; compila e carrega rápido [fonte Godot].
- **Concorrência/segurança:** threads suportadas; segurança é a da engine, script errado quebra em runtime com erro da engine.
- **Jogo/app/ROM:** referência direta do destino 1: jogo 2D/3D exportando APK Android pela Godot, que já está provada neste ambiente. ROM, não.
- **Forte:** menos código até o jogável — script grudado no nó, sinais, integração total com cena e editor. É a régua do Critério 3.
- **Limitação/preço:** presa à Godot; desempenho abaixo de C#/C++ em lógica pesada; erro nem sempre ensina.
- **Lição Nexus:** linguagem de jogo de verdade nasce grudada nos conceitos do jogo (entidade, sinal/evento, cena), não como linguagem genérica com biblioteca depois.

### 8. Luau (Roblox)
- **Origem/objetivo:** Roblox, derivada de Lua 5.1; linguagem de jogo em escala de plataforma, milhões de experiências.
- **Paradigmas/tipos:** procedural/OO por tabelas; tipagem gradual estrutural com inferência e modos nonstrict/strict [fonte Luau].
- **Memória/execução:** GC incremental com controle de ritmo; VM própria rápida e geração de código nativo em plataformas suportadas.
- **Concorrência/segurança:** sandbox de segurança por desenho — código de criador não acessa o que não deve.
- **Jogo/app/ROM:** prova viva de que linguagem gradual, rápida e segura sustenta jogo gigantesco criado por milhões de pessoas, incluindo no celular. Maycon já publica jogos nela via Roblox.
- **Forte:** equilíbrio raro entre facilidade, tipo, velocidade e sandbox.
- **Limitação/preço:** ecossistema fechado no Roblox; fora dele, ferramentas e bibliotecas são poucas.
- **Lição Nexus:** sandbox/permissão por desenho e modo strict opcional por arquivo são lições diretas para APK seguro e para crescer sem reescrever.

### 9. Lua
- **Origem/objetivo:** PUC-Rio, Brasil, 1993; linguagem embutível pequena e rápida para estender programas hospedeiros [fonte Lua].
- **Paradigmas/tipos:** procedural com tabelas como única estrutura de dados; dinâmica.
- **Memória/execução:** GC; VM de registradores; implementação em C limpo, fácil de embutir.
- **Concorrência/segurança:** corrotinas colaborativas; segurança depende do hospedeiro.
- **Jogo/app/ROM:** décadas de jogo usando Lua como script (do WoW a engines indie); tamanho minúsculo interessa até para embarcado.
- **Forte:** simplicidade radical — uma estrutura (tabela) faz lista, mapa, objeto e módulo.
- **Limitação/preço:** sem tipos, erro só aparece rodando; biblioteca padrão mínima demais para aplicativo.
- **Lição Nexus:** núcleo pequeno e embutível é viável; mas a Nexus precisa de tipos graduais por cima, como o Luau provou.

### 10. Python
- **Origem/objetivo:** Guido van Rossum, 1991; legibilidade e produtividade acima de tudo.
- **Paradigmas/tipos:** multiparadigma; dinâmica forte, anotações opcionais verificadas por ferramenta externa.
- **Memória/execução:** contagem de referências + coletor de ciclos; bytecode em VM; GIL limita paralelismo de CPU em threads no CPython clássico [fontes Python].
- **Concorrência/segurança:** asyncio e processos; segurança de memória garantida pelo runtime.
- **Jogo/app/ROM:** protótipo e ferramenta excelentes; jogo gigantesco em Python puro sofre em desempenho e empacotamento Android é sofrido; ROM, impossível.
- **Forte:** velocidade de escrita e clareza — por isso é a hipótese de host do interpretador Nexus no Marco 0.
- **Limitação/preço:** desempenho e memória por objeto; erro de tipo só em runtime.
- **Lição Nexus:** legibilidade de Python + tipos graduais + erro em português; e usar Python como andaime, não como destino final do jogo.

### 11. Zig
- **Origem/objetivo:** Andrew Kelley, 2016; "C moderno" sem os defeitos do C e sem a complexidade do C++.
- **Paradigmas/tipos:** procedural de sistemas; estática, tipos como valores em tempo de compilação (`comptime`) [fonte Zig].
- **Memória/execução:** manual e explícita — sem GC, sem alocação escondida, alocador passado como valor; compila cruzado para muitos alvos de um hospedeiro só.
- **Concorrência/segurança:** sem exceções, erro como valor; segurança por verificações em modo debug e por explicitude, não por prova.
- **Jogo/app/ROM:** interesse crescente em jogo e embarcado; interoperabilidade com C de primeira classe interessa para backend.
- **Forte:** `comptime` — gerar código e dados de jogo em compilação com a própria linguagem, sem macro separada.
- **Limitação/preço:** pré-1.0, quebra entre versões; manual demais para lógica de conteúdo gigantesca escrita por quem aprende.
- **Lição Nexus:** geração de conteúdo em tempo de compilação (mapa, tabela de inimigo, asset) com a própria linguagem; alocação explícita só no subconjunto ROM/baixo nível.

### 12. Go
- **Origem/objetivo:** Google, 2009; simplicidade e concorrência para sistemas grandes com equipes grandes.
- **Paradigmas/tipos:** procedural com interfaces estruturais; estática simples, generics recentes.
- **Memória/execução:** GC concorrente de baixa pausa; binário nativo único, compilação rápida [fonte Go].
- **Concorrência/segurança:** goroutines e canais como centro da linguagem; segurança de memória pelo runtime.
- **Jogo/app/ROM:** servidor e ferramenta fortes; jogo e aplicativo móvel são nicho (bindings), ROM não.
- **Forte:** uma forma óbvia de fazer cada coisa, ferramenta completa na caixa (formatador, teste, build).
- **Limitação/preço:** GC e runtime pesam para jogo de quadro apertado e para embarcado; expressividade limitada de propósito.
- **Lição Nexus:** ferramenta completa desde o nascimento (formatador, test runner, build) e poucas formas de fazer a mesma coisa — inclusive para IA gerar código certo.

## Síntese comparativa (o que cada uma ensina e cobra)

| Linguagem | Ensina à Nexus | Cobra / não resolve |
|---|---|---|
| C | backend de ROM, portabilidade total | erro críptico, manutenção em escala |
| C++ | RAII, layout de dados, custo zero | complexidade e erro ilegível |
| Rust | erro que ensina, posse segura | curva inicial, briga com grafo de entidades |
| Kotlin | null safety, corrotina estruturada, ponte Android | peso do ecossistema Gradle, sem ROM |
| Swift | valor por padrão, ARC determinístico | ecossistema Apple |
| TypeScript | tipagem gradual estrutural | desempenho/memória do JS |
| GDScript | linguagem grudada no jogo, menos cerimônia | presa à Godot, sem ROM |
| Luau | gradual + rápido + sandbox em escala real | ecossistema fechado |
| Lua | núcleo pequeno embutível, tabela única | sem tipos, biblioteca mínima |
| Python | legibilidade, velocidade de escrita, host do Marco 0 | desempenho, empacotamento Android |
| Zig | comptime, alocação explícita, compilação cruzada | pré-1.0, manual demais p/ conteúdo |
| Go | ferramenta completa, uma forma de fazer | GC/runtime para jogo e embarcado |

Leitura de conjunto (opinião técnica, a testar na Fase 2): o desenho vencedor para o nicho combina **superfície de GDScript/Luau** (jogo primeiro, gradual), **erro de Rust/Elm em português**, **segurança de Kotlin/Luau** (null safety, sandbox/permissão), **sustentação de escala de C++/Zig** (layout, pooling, comptime) e **backends reais** (APK via rota Android/Godot, ROM via C/GBDK). Nenhuma das 12 entrega isso junto — é aí que mora a oportunidade, e também o risco de incoerência que a Fase 2 precisa domar.

## CAMADA B — Ficha curta: o ensino único de cada uma (25)

- **Java** — VM portável e ecossistema gigante; ensina o custo de cerimônia que a Nexus deve evitar.
- **C#** — linguagem de jogo via Unity; propriedades, eventos e async bem desenhados.
- **Dart** — Flutter: uma base para aplicativo multiplataforma com UI declarativa.
- **Ruby** — expressividade e blocos; ensina legibilidade, cobra desempenho.
- **PHP** — web pragmática; ensina o que acontece sem desenho de tipos desde o início.
- **Haskell** — tipos algébricos e pureza; ensina modelar estado de jogo sem mutação escondida.
- **OCaml** — inferência forte e compilação rápida; base de ferramentas sérias.
- **F#** — funcional pragmático na .NET; pipelines de dados legíveis.
- **Elixir** — processos leves e tolerância a falha (BEAM); ensina supervisão de sistemas vivos.
- **Erlang** — "deixe quebrar" com supervisores; ensina recuperação em vez de prevenção total.
- **Clojure** — dados imutáveis e REPL vivo; ensina desenvolvimento interativo.
- **Scala** — OO + funcional na JVM; ensina o preço de poder demais.
- **Gleam** — funcional tipada sobre BEAM/JS com erro amigável; referência moderna de mensagem clara.
- **Nim** — sintaxe limpa compilando para C; ensina transpilar sem vergonha.
- **Odin** — linguagem feita para jogo, dados orientados; referência direta de desenho para gamedev.
- **D** — C++ repensado com GC opcional e metaprogramação; ensina evolução sem compatibilidade eterna.
- **Julia** — desempenho científico com sintaxe de script; ensina especialização por tipos (multiple dispatch).
- **R** — estatística e visualização; ensina domínio específico bem servido.
- **Elm** — erro que ensina como arte e arquitetura sem exceção em runtime; referência do Critério 1.
- **Prolog** — lógica e busca declarativa; ensina IA de NPC por regras, não por código imperativo.
- **Smalltalk** — tudo é objeto e ambiente vivo; ensina ferramenta integrada à linguagem.
- **Ada** — segurança crítica e contratos; ensina rigor onde falhar não é opção.
- **Scratch** — blocos visuais para criança criar jogo; ensina entrada sem sintaxe — e o teto disso.
- **Bash** — automação onipresente; ensina o custo de sintaxe hostil.
- **SQL** — declarar o que quer, não como buscar; ensina consulta sobre dados do jogo/save.

## CAMADA C — Catálogo de uma linha (sem fingir profundidade)

Históricas e educacionais: COBOL (negócios legados), ALGOL (ancestral das linguagens de bloco), BASIC (entrada popular), Pascal (ensino estruturado), Logo (tartaruga e pensamento computacional), Fortran (ciência numérica viva até hoje), Lisp/Scheme/Racket (macro e homoiconicidade), APL/J (vetor como pensamento), Forth (pilha e embarcado mínimo).
Sistemas e baixo nível: Assembly por arquitetura (controle total, custo total), Objective-C (Apple legado), Carbon (sucessor experimental do C++), V, Crystal, D já fichado, Ada já fichada.
Especializadas: GLSL/HLSL/WGSL (shader de GPU), CUDA/OpenCL (computação paralela), MATLAB/Wolfram (matemática), GraphQL/Cypher/SPARQL (consulta), PL/SQL (banco), PowerShell/Tcl/AWK/Groovy (automação), Mercury/Datalog (lógica), Solidity/Move (contrato de blockchain), GDScript/Luau já profundas.
Experimentais e de nicho: Hare, Roc, Bend, Austral, Vale, Hylo, Mojo (IA/desempenho), Chapel (paralelismo), Pony (atores com capacidades), Idris/Agda/Lean (tipos dependentes e prova).
Visual e de jogo: Scratch já fichado, Snap!, GameMaker Language, RPG Maker (Ruby/JS), Ren'Py (visual novel em Python), Ink/Yarn (narrativa de jogo), Haxe (transpila para muitos alvos — parente conceitual da Nexus).

## Não verificado nesta fase (declarado, não chutado)

- Números comparáveis de desempenho, memória e tamanho entre as 12: só na Fase 7, pelo nosso protocolo.
- Estado atual detalhado de versões e roadmaps de cada linguagem além das fontes consultadas.
- Viabilidade fina de cada backend (APK e ROM) para a fatia REINO PARTIDO: prova nas Fases 3 a 6.
- Qualidade real das mensagens de erro de cada uma nos 20 erros plantados: medição do Critério 1, Fase 7.

## Fontes consultadas em 2026-12-24

- Rust — livro oficial: https://doc.rust-lang.org/1.4.0/book/
- Kotlin no Android — Android Developers: https://developer.android.com/kotlin/faq
- GDScript — documentação oficial da Godot: https://docs.godotengine.org/en/stable/tutorials/scripting/gdscript/gdscript_basics.html e https://docs.godotengine.org/en/4.0/getting_started/step_by_step/scripting_languages.html
- Luau — visão geral e fontes oficiais citadas: https://en.wikipedia.org/wiki/Luau_(programming_language)
- Zig — documentação oficial: https://ziglang.org/documentation/0.14.0/
- Go — runtime/GC oficial: https://go.dev/src/runtime/mgc.go
- GBDK-2020 — toolchain oficial: https://gbdk.org/docs/api/docs_toolchain.html
- RAII — referência: https://en.wikipedia.org/wiki/Resource_Acquisition_Is_Initialization
- TypeScript — gradual/estrutural: https://github.com/microsoft/TypeScript-Website/blob/v2/packages/documentation/copy/en/get-started/TS for Functional Programmers.md
- Lua — manual oficial: https://lua.org/manual/5.5/manual.html
- Python — características e GIL: https://en.wikipedia.org/wiki/Python_programming_language
- Swift — valor, ARC e concorrência (fonte secundária): https://wiki.wikantik.com/wiki/SwiftLanguage

## Bloco de estado

```
Ω NEXUS LANGUAGE v2.0 — BLOCO DE ESTADO
Fase concluída: 1 — Pesquisa em camadas
Portão: passou — Camada A (12) completa com fontes datadas, Camada B (25) fichada, Camada C catalogada, não verificado declarado
Decisões travadas: as da Fase 0, sem alteração; nenhuma decisão de arquitetura tomada nesta fase
Hipóteses abertas: combinação vencedora (superfície GDScript/Luau + erro Rust/Elm em português + segurança Kotlin/Luau + sustentação C++/Zig + backends reais) é opinião técnica a testar na Fase 2; backend do APK, host, licença e assets seguem para a Fase 3
Provado rodando: nada ainda — Fase 1 é pesquisa, não construção
Provado no G9 Play de Maycon: nada ainda; aguardando Marco 0 jogável
Presumido, não provado: desempenho comparável entre linguagens e viabilidade fina dos backends para a fatia REINO PARTIDO
Artefatos: docs/FASE-1-PESQUISA-EM-CAMADAS.md
Derrotas e limites declarados: Nexus perde em ecossistema/comunidade para as 12 da Camada A no ciclo inicial
Próxima fase: 2 — Oportunidades, trade-offs e mapa de Pareto; precisa só do comando de Maycon
```
