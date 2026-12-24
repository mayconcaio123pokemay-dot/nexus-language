# Ω NEXUS LANGUAGE v2.0 — FASE 7: MEDIÇÃO COMPARATIVA HONESTA

Data: 2026-12-24 · Comando de Maycon: jogou a ROM da Fase 6 e comandou a Fase 7.
Base: critérios pré-registrados no prompt v2.0, Pareto da Fase 2, artefatos das Fases 4–6.
Método declarado antes do resultado; todo número abaixo saiu de script guardado em
`./medicao/` (README de reprodução na pasta). Ambiente: **VM**,
nunca o Moto G9 Play — número de um não é apresentado como do outro.

## Resumo executivo

1. **Critério 1 (erro que ensina): Nexus ganha** — 45/60 (média 2,25) contra GDScript 38,
   C/GBDK 35 e Python 27, nas mesmas 20 categorias de erro com mensagens reais capturadas.
2. Mas a vitória tem buraco declarado: a Nexus **não detecta 5 das 20 categorias** — quando
   detecta, sempre ensina em português com nota 3; quando não detecta, nota 0.
3. **Critério 2 (um núcleo, três destinos): Nexus ganha** — 254 linhas de fonte, **0 alteradas**
   entre navegador/APK/ROM, 205/205 itens de conteúdo preservados, reverificado por script.
4. O custo sem maquiagem: a Nexus paga compilador+backends+runtimes = **6.012 linhas** no
   primeiro jogo; a vantagem é o reuso, não o primeiro jogo.
5. **Critério 3 (menos código até o jogável): Nexus ganha no uso, empata na construção** —
   254 linhas à mão contra pisos manuais somados de 4.194 (duro) a 7.612 (legível) nos
   3 destinos; do zero, construir a Nexus custa a mesma ordem de grandeza.
6. Medição do Critério 3 é **parcial por desenho**: nenhum equivalente manual completo foi
   escrito; os números das outras rotas são pisos declarados, nunca medições.
7. Apoio medido: HTML 59.663 B, APK 27.525.951 B com **0 permissões**, ROM 32.768 B;
   compilar leva ~0,1 s (HTML), 20,2 s (APK) e 36,1 s (ROM) na VM.
8. Testes rerodados nesta fase: 24 do compilador + 57 de simulação, todos verdes.
9. Derrotas declaradas continuam de pé: ecossistema, editor visual, desempenho bruto,
   expressividade máxima — nenhum número desta fase as derruba.
10. Portão da Fase 7 (medição): **passou** — 3 critérios medidos com protocolo, viés e
    limites declarados. O destino 3 (aplicativo Kotlin) segue pendente de comando.

## Método e honestidade

- **Rótulos:** MEDIDO = contado/executado por script nesta rodada, na VM. PISO = limite
  inferior declarado do equivalente manual, derivado do artefato gerado. Estimativa nunca
  é apresentada como medição.
- **Viés declarado:** rubrica, categorias de erro e snippets foram escritos pela mesma IA
  que construiu a Nexus, cujas mensagens foram desenhadas nas 4 partes que a rubrica
  premia. A medição mede em parte o quanto cada linguagem se parece com esse desenho.
- Nenhum benchmark de terceiros foi usado como comparável. Kotlin não foi medido no
  Critério 1 (sem toolchain no ambiente; nada instalado) — registrado como não medido.
- Checkpoint do progresso foi feito antes da medição
  (`(checkpoint local, não publicado)`); artefatos publicados das
  Fases 4–6 não foram tocados (compilações de medição em pasta temporária).

## Critério 1 — Erro que ensina (MEDIDO)

Protocolo pré-registrado: 20 categorias de erro equivalentes por linguagem; pontuação
0 = críptica, 1 = aponta o local, 2 = local + causa provável, 3 = local + causa +
correção acionável. Português registrado à parte, sem pontuar. Mensagens reais capturadas:
Nexus pelo parser/analisador, GDScript pelo Godot 4.8 headless executando, C pelo
SDCC/GBDK (`lcc -c`, só compilação — o alvo Game Boy não executa aqui), Python 3.12.3
executando. Pontuação mecânica por padrões de texto idênticos para todas.

| Linguagem | Soma (máx. 60) | Média | Erros não detectados | Mensagens em português |
|---|---|---|---|---|
| **Nexus** | **45** | **2,25** | 5 | 15/20 |
| GDScript | 38 | 1,90 | 1 | 0 |
| C/GBDK (SDCC) | 35 | 1,75 | 2 | 0 |
| Python | 27 | 1,35 | 5 | 0 |
| Kotlin | não medido | — | — | — |

Exemplos reais capturados (mesma categoria, variável não declarada / opcional sem verificar):

- Nexus: `[E019] Erro em …, linha 8, entidade Player, evento on attack: O que aconteceu:
  o estado target pode não existir e foi usado sem verificar antes. Causa provável: é o
  erro clássico do chefão atacando sem alvo… Correção sugerida: escreva check target
  antes de use target…` → nota 3.
- GDScript: `Parse Error: Identifier "mana" not declared in the current scope. … .gd:3` → 2.
- C/SDCC: `error 20: Undefined identifier 'mana'` com linha → 2.
- Python: `NameError: name 'mana' is not defined` com linha no traceback → 2.

**Achados contra a Nexus (derrota parcial declarada):** ela não detecta 5 das 20
categorias — variável não declarada em expressão, tipo errado literal, divisão por zero,
`spawn` com 1 coordenada e fragmento fora da área compilam sem erro. É uma linguagem de
"tudo ou nada" neste critério: detectou, ensina com nota 3 em português; não detectou, 0.
GDScript só não detectou gravidade zero (validação de domínio). A suíte plantada própria
da Nexus (24 erros) pontua 69/72 (média 2,875), com um erro sem linha apontada zerando
pela rubrica hierárquica — também registrado, sem esconder.

**Veredito: Nexus ganha** (45 × 38 × 35 × 27), com o buraco de detecção declarado como
conserto pendente do analisador — não como vitória limpa.

## Critério 2 — Um núcleo, três destinos (MEDIDO)

Reverificado por script a partir dos artefatos, não copiado da Fase 6:

- Fonte Nexus: **254 linhas físicas em 2 arquivos** (`.nx` 97 + `.nxd` 157), **0 linhas
  alteradas** entre navegador, APK e ROM — os 3 backends consomem a mesma NIR regenerada
  dos mesmos arquivos (hashes conferem com a NIR em disco).
- Conteúdo preservado: **205/205 itens** (4 áreas, 38 plataformas, 6 portais, 29 inimigos,
  30 fragmentos, 64 moedas, 6 segredos, 13 decorações, 6 missões, 5 itens de loja,
  3 desbloqueios, 1 chefão). Lógica: 5 entidades, 17 estados, 16 eventos, 10 ações,
  4 sistemas.
- Custo total da Nexus, sem maquiagem: compilador núcleo 795 + backends 1.285
  (JS 100, GDScript 205, C/GBDK 980) + runtimes 3.678 (JS 999, GDScript 1.387, C 1.292)
  + fonte 254 = **6.012 linhas** no primeiro jogo nos 3 destinos (7.049 com testes).
  Custo incremental por destino: JS 1.099, APK 1.592, ROM 2.272.
- A comparação pré-registrada (mesmo jogo do zero em GDScript e em C, reaproveitamento
  entre as duas bases perto de zero) não foi construída à mão; o que está medido é o lado
  Nexus. Declarado como parcial nesse ponto.

**Veredito: Nexus ganha** no que foi medido (0 linhas alteradas, 100% dos itens), pagando
o preço declarado do compilador. A vantagem cresce a cada jogo e destino novos.

## Critério 3 — Menos código repetido até o jogável (MEDIDO × PISO — parcial)

| Rota | Linhas à mão | Arquivos | Configurações | Rótulo |
|---|---|---|---|---|
| **Nexus (fonte única, 3 destinos)** | **254** | **2** | **0** | MEDIDO |
| GDScript/Godot (APK) | 1.482 duro / 3.191 legível | 5 | project/presets/cena | PISO |
| C/GBDK (ROM) | 1.637 | 1 + flags | flags do `lcc` não contadas | PISO |
| JavaScript (navegador) | 1.075 duro / 2.784 legível | 1 | 0 | PISO |
| Soma dos 3 pisos manuais | 4.194 duro / 7.612 legível | — | — | PISO |

Conteúdo que em Nexus é dado e nas outras rotas seria código, item a item (itens MEDIDO /
linhas declarantes no `.nxd` MEDIDO / piso em entradas de tabela PISO): fragmentos
30/4/30 e moedas 64/4/64 (o `scatter` gera vários por linha); plataformas 38/38/38,
inimigos 29/29/29, decorações 13/13/13, portais 6/6/6, segredos 6/6/6, missões 6/6/6,
itens 5/5/5, desbloqueios 3/3/3, áreas 4/20/4, chefão 1/6/1. Um humano com laço próprio
escreveria menos linhas de dados e mais código de geração — o piso é do estilo tabela.

**Leitura honesta:** para quem escreve o jogo com o compilador já existente, são 254
linhas contra pisos somados de 4.194–7.612 (razão 16,5× a 30,0×). Construindo tudo do
zero, o custo total Nexus medido (6.012) é da mesma ordem da soma dos pisos — **empate
na construção, vitória no uso e no reuso**. Nenhum equivalente manual completo foi
escrito nesta fase; por isso a medição é parcial e os números alheios são pisos.

**Veredito: Nexus ganha no uso** (254 × piso 4.194–7.612), **empata do zero**, medição
parcial declarada.

## Medições de apoio (MEDIDO, VM)

| Medição | Resultado | Fonte |
|---|---|---|
| HTML Marco 0 | 59.663 B | arquivo publicado |
| APK | 27.525.951 B, **0 permissões**, minSdk 24, arm64 | aapt no arquivo publicado |
| ROM | 32.768 B, checksums OK, MBC5+RAM+bateria | cabeçalho do arquivo publicado |
| Tempo fonte→NIR | mediana 0,0035 s | 5 rodadas, script |
| Gerar HTML / projeto Godot / projeto C | 0,0018 s / 0,086 s / 0,097 s | script, em temp |
| Exportar APK / compilar ROM | 20,2 s / 36,1 s | script, em temp, artefatos idênticos |
| Testes rerodados | 24 Python OK + 57/57 simulação | execução nesta fase |

Tempo de abertura, FPS e memória no Moto G9 Play **não foram medidos** — só o teste de
Maycon no aparelho prova, e ele já jogou os três destinos sem relatar travamento
(registro dele, não medição). Lei da Escala: mediu-se sustentação e custo, nunca se
premiou encolhimento — o APK grande é a engine Godot, declarado desde o ADR-001.

## Pareto atualizado e derrotas declaradas

**Na fronteira, com número desta fase:** erro que ensina em português (45/60, melhor da
mesa), um núcleo/três destinos (0 linhas alteradas, 205/205 itens), menos código até o
jogável no uso (254 linhas), segurança de aparelho por padrão (APK com 0 permissões),
escala de conteúdo sustentável (fatia densa inteira nos 3 destinos, ROM de 32 KB inclusa).

**Aceita ficar atrás (confirmado ou não derrubado pelos números):** desempenho bruto de
lógica pesada (C++/Rust), expressividade máxima (Haskell/Scala/C++), prototipagem pura do
primeiro dia (Python/GDScript soltos) e — achado novo desta fase — **detecção de erro**:
GDScript detecta 19/20 categorias contra 15/20 da Nexus; o analisador gradual ainda é
raso onde a linguagem promete apertar.

**Derrota declarada no ciclo inicial (Fase 2, mantida):** ecossistema, bibliotecas,
comunidade e adoção; ferramentas de editor visual maduras (Godot/Unity). Nenhum número
desta fase muda isso, e fingir o contrário seria o teatro que a v2.0 proibiu.

## Limites do método

Rubrica e snippets da mesma IA que fez a Nexus (viés a favor do desenho dela); categorias
de erro com equivalência aproximada em 5 casos; C medido só em compilação, os outros
executando; linhas físicas ≠ esforço (por isso piso duro e legível coexistem); runtime
gerado pode ser mais verboso ou enxuto que o de um humano; custo de aprender, depurar e
testar no aparelho fora de qualquer contagem; ferramentas de terceiros não contam como
linhas em nenhum lado; tudo na VM, nada no G9 Play.

## Bloco de estado

```
Ω NEXUS LANGUAGE v2.0 — BLOCO DE ESTADO
Fase concluída: 7 — Medição comparativa honesta (o destino 3 aplicativo Kotlin do desenho
original da fase segue pendente de comando de Maycon)
Portão: passou — 3 critérios medidos com protocolo pré-registrado, scripts guardados,
viés e limites declarados; vitória sem protocolo não contou
Vereditos: Critério 1 Nexus ganha 45/60 (GDScript 38, C 35, Python 27, Kotlin não medido)
com buraco de detecção 15/20 declarado; Critério 2 Nexus ganha (254 linhas, 0 alteradas,
205/205 itens) pagando 6.012 linhas de compilador+backends+runtimes+fonte; Critério 3
Nexus ganha no uso (254 × piso manual 4.194–7.612), empata do zero, medição parcial
Decisões travadas: nenhuma nova de arquitetura; conserto pendente do analisador (detectar
as 5 categorias que hoje compilam sem erro) entra na fila da Fase 8
Hipóteses abertas: destino 3 aplicativo Kotlin, licença MIT (decisão dele até a Fase 8),
desempenho medido no G9 Play, equivalentes manuais completos para fechar o Critério 3
Provado rodando: scripts de medição executados, mensagens de erro reais capturadas das
4 linguagens, contagens reverificadas dos artefatos, 24+57 testes verdes rerodados
Provado no G9 Play de Maycon: ele jogou navegador, APK e ROM (relato dele, sem medição)
Presumido, não provado: que pisos manuais representam o esforço humano real; FPS/abertura
no aparelho; que a vantagem de reuso se mantém em jogo muito maior que a fatia
Artefatos: este documento; ./medicao/ (2 scripts, 2 JSONs de
dados brutos, snippets, README de reprodução); checkpoint em
(checkpoint local, não publicado)
Derrotas e limites declarados: ecossistema/comunidade, editor visual, desempenho bruto,
expressividade máxima, detecção de erro atrás do GDScript, Critério 3 parcial, viés da
rubrica, Kotlin não medido, VM ≠ G9 Play
Próxima fase: 8 — qualidade/segurança/ecossistema (inclui fechar o buraco de detecção)
ou destino 3 aplicativo Kotlin; precisa só do comando de Maycon
```
