# Ω NEXUS LANGUAGE

**A linguagem de programação de Maycon para criar os jogos, APKs, aplicativos
e ROMs dele — um núcleo escrito uma vez, virando vários destinos.**

A ideia central é o **mundo vivo**: tudo no jogo ou no aplicativo é uma
entidade com estado, o comportamento acontece por eventos e o conteúdo
gigantesco é declarado como dado validado, não espalhado como código.
Palavras-chave em inglês; **erros, ensino e documentação em português
brasileiro** — cada erro diz onde ocorreu, o que aconteceu, a causa provável
e a correção sugerida.

## Destinos provados (2026-12-24)

A mesma fonte Nexus e a mesma NIR (representação intermediária neutra)
geraram, de verdade:

| Destino | Backend | Prova |
|---|---|---|
| Navegador (Marco 0) | JavaScript | HTML único offline de 59.663 bytes, jogável no celular |
| Jogo Android (APK) | GDScript/Godot | APK arm64 de 27.525.951 bytes, zero permissões |
| ROM Game Boy Color | C/GBDK-2020 | ROM homebrew de 32.768 bytes, checksums corretos, save em SRAM |
| Aplicativo Android | Kotlin | APK de 922.056 bytes, zero permissões, 9 telas |

O jogo de referência (fatia vertical densa: 4 áreas, 29 inimigos de 4 IAs,
chefão de 3 fases, 30 fragmentos, missões, loja, progressão, segredos) é
obra do autor e **não está neste repositório** — aqui ficam a linguagem,
as ferramentas, os testes, a medição e a documentação. Um exemplo mínimo
e genérico está em `exemplos/minimo/`.

## Números honestos (medição das Fases 7–8)

Medidos com protocolo pré-registrado, scripts em `medicao/`:

- **Erro que ensina:** 60/60 e detecção 20/20 em 20 categorias de erro,
  contra GDScript 38 (19/20), C/GBDK 35 e Python 27, mensagens reais
  capturadas de cada ferramenta. Viés declarado: a rubrica foi escrita
  pela mesma IA que construiu a Nexus — por isso os dados brutos estão aqui.
- **Um núcleo, três destinos:** fonte de 254 linhas com 0 linhas alteradas
  entre navegador/APK/ROM e 205/205 itens de conteúdo preservados,
  pagando o custo do compilador (6.012 linhas no primeiro jogo).
- **Menos código até o jogável:** 254 linhas, 2 arquivos, 0 configurações
  para o jogo de referência (medição parcial declarada contra pisos manuais).
- **Derrotas declaradas:** ecossistema/comunidade, editor visual maduro,
  desempenho bruto e expressividade máxima seguem atrás das linguagens
  estabelecidas neste ciclo inicial.

## Como compilar e testar

Requer Python 3.12+. A partir da raiz do repositório:

```bash
# analisar o exemplo mínimo (código + conteúdo como dado)
python3 -c "from nexus.cli import compile_game; \
  nir = compile_game('exemplos/minimo/exemplo.nx', 'exemplos/minimo/exemplo.nxd'); \
  print('OK:', nir['game'], len(nir['areas']), 'área(s)')"

# testes do compilador (parser, analisador, erros plantados)
python3 -m unittest tests.test_nexus -v
```

Os comandos completos do compilador (`build`, `apk`, `rom`, `app-apk` etc.)
esperam a fonte de um jogo/aplicativo nos caminhos padrão (`game/`, `app/`)
e as toolchains de cada destino (Godot, GBDK-2020, Android SDK/Gradle);
veja `python3 -m nexus.cli` e os documentos em `docs/`. Parte dos testes
em `tests/` foi escrita contra o jogo de referência do autor, que não
acompanha este repositório; esses casos falham por arquivo ausente num
clone limpo, e isso está declarado aqui em vez de escondido.

## Estrutura

- `nexus/` — compilador: lexer, parser, analisador com erro que ensina,
  backends JavaScript, GDScript/Godot, C/GBDK e Kotlin, e os runtimes.
- `tests/` — testes automatizados (inclui a suíte de erros plantados).
- `medicao/` — scripts e dados brutos da medição comparativa.
- `docs/` — o prompt v2.0 e o relatório de cada fase de construção.
- `exemplos/minimo/` — exemplo genérico mínimo em Nexus.

## Licença

A linguagem e as ferramentas são **MIT** (copyright de Maycon) — ver
`LICENSE`. Jogos, aplicativos e ROMs criados com a Nexus pertencem a
quem os criou, sem nenhuma obrigação sobre o conteúdo.
