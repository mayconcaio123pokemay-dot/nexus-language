# Ω NEXUS LANGUAGE v2.0 — FASE 8: CONSERTO DA DETECÇÃO DE ERROS

Data: 2026-12-24 · Comando de Maycon: executar a Fase 8 — consertar a detecção de erros.
Base: buraco medido na Fase 7 (Nexus detectava 15/20 categorias; GDScript, 19/20).
Checkpoint prévio do progresso: `(checkpoint local, não publicado)`;
frentes paralelas (conserto do analisador + verificação de artefatos somente leitura),
sem cortar prova. Ambiente: **VM**, nunca o Moto G9 Play.

## Resumo executivo

1. As 5 categorias que compilavam sem erro agora são **detectadas na compilação**,
   cada uma com código próprio e erro que ensina em português nas 4 partes.
2. **E033** variável não declarada em expressão; **E034** tipo errado literal;
   **E035** divisão por zero literal; **E036** coordenada com quantidade errada
   (spawn com 1 só); **E037** coletável/spawn fora dos limites da área.
3. Remedição do Critério 1 com o **mesmo protocolo** da Fase 7 (mesmas 20 categorias,
   mesma rubrica mecânica, mesmo script): Nexus **45/60 → 60/60**, detecção
   **15/20 → 20/20**, mensagens em português 15/20 → 20/20.
4. GDScript, C/GBDK e Python remedidos na mesma rodada reproduziram exatamente
   38, 35 e 27 — a régua não mudou, quem mudou foi a Nexus.
5. Sem falso positivo: o jogo real (`reino-partido.nx` + `mundo.nxd`) continua
   compilando limpo nos 3 destinos (`check` OK).
6. Suíte de erros plantados cresceu de 24 para **32** (as 5 categorias + moeda fora,
   spawn fora e texto atribuído a int); pontuação própria 69/72 → **93/96**.
7. Regressão completa verde: 24 testes Python + 57/57 simulação + 28/28 autoteste
   Godot headless + 13/13 emulador PyBoy da ROM.
8. Artefatos regenerados e conferidos: HTML e ROM **byte a byte idênticos**
   (mesmo SHA-256); APK mesmo tamanho, hash novo (exportação Godot não é
   determinística), assinatura v2+v3 verificada e **0 permissões** de novo.
9. Limites declarados: divisão por zero só é detectada com divisor literal;
   tipo de Vec2/Color/Time e texto sem aspas em `text` não são julgados (sem
   falso positivo); limites de área valem para x e y negativo, sem altura
   declarada de área não há teto de y para cobrar.
10. Portão da Fase 8: **passou**. Licença MIT segue **pendente de decisão de
    Maycon** — não decidida aqui. Destino 3 (aplicativo Kotlin) segue pendente.

## O que foi consertado, categoria a categoria

Causa raiz comum: o analisador validava declaração e conteúdo, mas não olhava
**dentro** da expressão, do valor inicial nem das coordenadas. O parser passou a
guardar o tipo do literal (`value_kind`/`initial_kind`) e linha/contagem das
coordenadas como metadado interno, removido antes da NIR — por isso o jogo gerado
não mudou. Exemplos reais capturados dos snippets da Fase 7:

### 1. Variável não declarada em expressão — E033 (categoria 07)
`set hp = hp - mana` sem `mana` declarado nem parâmetro:
> [E033] Erro em …, linha 10, entidade Player, evento on hurt: O que aconteceu: a
> variável 'mana' foi usada na expressão, mas não existe… Causa provável:
> provavelmente é erro de digitação ou faltou declarar o estado; o que existe aqui
> é: amount, hp, target. Correção sugerida: declare um estado com
> `state mana: int = 0` em Player, ou corrija o nome…

### 2. Tipo errado literal — E034 (categoria 16)
`state hp: int = "cem"`, e também `set hp = "cem"` e texto/bool dentro de conta:
> [E034] … o estado hp é do tipo int, mas o valor inicial 'cem' é texto e não
> pode entrar nesse tipo. Causa provável: tipo declarado é contrato… Correção
> sugerida: troque o valor inicial por um do tipo int (ex.: `state hp: int = 100`)…

Vale para int/float/bool/text/Entity no valor inicial e na atribuição literal;
parâmetro de evento com tipo inexistente também passou a ser cobrado (E014).

### 3. Divisão por zero — E035 (categoria 17)
`set hp = hp / 0`:
> [E035] … a expressão divide por zero, e divisão por zero não tem resultado.
> Causa provável: o divisor é o literal 0 escrito no código… Correção sugerida:
> troque o 0 por um divisor diferente de zero; se o divisor vier de variável,
> garanta antes que ela nunca vale zero.

Limite exato declarado: só divisor **literal** 0/0.0 é detectado na compilação.
Divisor variável que zera em jogo continua sendo responsabilidade de quem escreve
(nenhuma das linguagens medidas resolve isso na compilação).

### 4. Spawn com 1 coordenada só — E036 (categoria 18)
`spawn 100` em vez de `spawn 100 440` (e fragmento/moeda com coordenada faltando):
> [E036] Erro em …, linha 6, área hub: o spawn da área hub tem 1 coordenada(s),
> mas posição precisa de 2 coordenadas: x e y… Correção sugerida: escreva
> `spawn x y`, por exemplo `spawn 140 440`.

### 5. Fragmento fora dos limites da área — E037 (categoria 19)
`fragment at 99999 380` numa área de largura 2000 (vale também para moeda e spawn,
incluindo os gerados por `scatter`):
> [E037] … um(a) fragmento em (99999, 380) está fora dos limites da área hub,
> que vai de x 0 até x 2000. Causa provável: coletável fora da área nunca pode
> ser pegado… Correção sugerida: mova o fragmento para dentro da área… ou
> aumente o width da área.

Limite exato declarado: cobram-se x dentro de [0, width] e y não-negativo. A área
não declara altura, então não há teto de y honesto para cobrar sem inventar regra.

Bônus no mesmo conserto, sem categoria nova: `check` em estado inexistente agora
também ensina (E018), em vez de passar calado.

## Remedição do Critério 1 (mesmo protocolo da Fase 7)

Mesmo script (`medicao/criterio1_erros.py`), mesmas 20 categorias, mesma rubrica
mecânica 0–3, mensagens reais capturadas das 4 linguagens na mesma rodada.
Dados: `medicao/criterio1_resultados_fase8.json` (o da Fase 7 preservado em
`criterio1_resultados_fase7.json`).

| Linguagem | Fase 7 | Fase 8 | Não detectados | Em português |
|---|---|---|---|---|
| **Nexus** | 45/60 (15/20) | **60/60 (20/20)** | 5 → **0** | 15/20 → **20/20** |
| GDScript | 38/60 (19/20) | 38/60 (19/20) | 1 | 0 |
| C/GBDK (SDCC) | 35/60 (18/20) | 35/60 (18/20) | 2 | 0 |
| Python | 27/60 (15/20) | 27/60 (15/20) | 5 | 0 |
| Kotlin | não medido | não medido | — | — |

As outras três reproduziram a nota exata da Fase 7, o que confirma que a régua
não foi afrouxada. As 5 categorias consertadas pontuaram 3 cada uma (local +
causa + correção, em português). Suíte plantada própria: 32 erros, **93/96**
(média 2,906; o erro sem linha apontada da Fase 7 continua zerando pela rubrica
hierárquica — registrado, não escondido). Viés declarado continua valendo:
rubrica e snippets da mesma IA que construiu a Nexus.

## Regressão e artefatos regenerados (números reais)

| Verificação | Resultado |
|---|---|
| `python3 -m nexus.cli check` (jogo real) | OK, nenhum erro — sem falso positivo |
| `python3 -m unittest discover -s tests` | **24 testes, OK** (suíte plantada agora com 32 erros) |
| `node tests/sim.js` | **57/57** |
| Autoteste Godot headless | **28/28** |
| Emulador PyBoy da ROM | **13/13** (título, andar, pular, combate, pausa, mapa, portal, coleta, save SRAM) |
| HTML regenerado | 59.663 B, SHA-256 `e156beed…` — **idêntico** ao entregue |
| ROM regenerada | 32.768 B, SHA-256 `d7c6d2a5…` — **idêntica**, checksums header/global OK |
| APK regenerado | 27.525.951 B (mesmo tamanho), SHA-256 `8226d788…` (novo: exportação Godot grava carimbos de tempo); apksigner **Verifies** v2+v3, pacote `com.maycon.nexusreinopartido` v1.0, minSdk 24, **0 permissões** |

Analisador mais estrito não mudou o jogo: metadado de detecção é removido antes
da NIR, e HTML/ROM saíram byte a byte iguais. Nenhum artefato entregue foi
substituído por versão pior; o APK novo foi verificado de novo por inteiro.

## Limites restantes (declarados, sem fingir 20/20 perfeito)

- Divisão por zero: só literal. Divisor variável/estado que zera em jogo não é
  detectado na compilação.
- Tipos Vec2/Color/Time: valor inicial não é julgado (formato próprio ainda não
  fechado); `text` aceita só texto entre aspas, nome solto é cobrado como tipo
  errado — comportamento declarado, não acidente.
- Expressão continua simples (valor [operador valor]): sem parênteses nem
  encadeamento, então não há constante composta tipo `hp / (2 - 2)` para detectar.
- Limites de área: x e y negativo cobrados; teto de y não, por falta de altura
  declarada. Plataforma/inimigo/portal fora da área ainda não são cobrados.
- Detecção não é compreensão: 20/20 nas categorias medidas não significa que
  todo erro possível é detectado — significa que o buraco medido fechou.
- Derrotas da Fase 7 continuam de pé: ecossistema/comunidade, editor visual,
  desempenho bruto, expressividade máxima. Kotlin segue não medido.

## Bloco de estado

```
Ω NEXUS LANGUAGE v2.0 — BLOCO DE ESTADO
Fase concluída: 8 — Conserto da detecção de erros
Portão: passou — 5 categorias detectadas na compilação com erro que ensina,
remedição no mesmo protocolo, regressão completa verde, artefatos conferidos
Detecção: 15/20 → 20/20; nota Critério 1: 45/60 → 60/60 (GDScript 38 e 19/20,
C/GBDK 35, Python 27, remedidos iguais na mesma rodada; Kotlin não medido)
Códigos novos: E033 variável não declarada, E034 tipo errado literal, E035
divisão por zero literal, E036 quantidade de coordenadas, E037 fora dos limites
Decisões travadas: metadado de literal/coordenada é interno e sai antes da NIR
(jogo gerado idêntico); nenhum falso positivo no jogo real
Hipóteses abertas: destino 3 aplicativo Kotlin, licença MIT (decisão de Maycon,
pendente — não decidida nesta fase), desempenho medido no G9 Play
Provado rodando: 24 testes Python (32 erros plantados), 57/57 simulação,
28/28 autoteste Godot, 13/13 emulador PyBoy, remedição completa das 4 linguagens
Provado no G9 Play de Maycon: ele jogou navegador, APK e ROM das fases anteriores;
artefatos desta fase são os mesmos bytes (HTML/ROM) e APK reverificado
Presumido, não provado: que 20/20 nas categorias medidas cobre todo erro real de
quem escreve; sensação do APK regenerado no aparelho (mesmo jogo, novo carimbo)
Artefatos: este documento; compilador consertado em ./
(analyzer.py, parser.py, testes); medição em medicao/ (fase7 e fase8 preservadas);
checkpoint em (checkpoint local, não publicado)
Derrotas e limites declarados: ecossistema/comunidade, editor visual, desempenho
bruto, expressividade máxima, divisão por zero só literal, teto de y sem regra,
viés da rubrica, Kotlin não medido, VM ≠ G9 Play
Próxima fase: destino 3 aplicativo Kotlin ou decisão de licença MIT;
precisa só do comando de Maycon
```
