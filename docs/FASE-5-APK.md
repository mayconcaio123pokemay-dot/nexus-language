# Ω NEXUS LANGUAGE v2.0 — FASE 5: APK

Data: 2026-12-24 · Comando de Maycon: testou o Marco 0 no celular e comandou a Fase 5;
depois ordenou acelerar com processamento multitarefa (frentes em paralelo, sem cortar teste nem conteúdo).
Base: Fases 0–4, ADR-001 (backend GDScript/Godot) e Lei da Escala Gigantesca.

## Resumo executivo

1. O mesmo código Nexus (`.nx` + `.nxd`) e a mesma NIR do Marco 0 viraram **APK Android de verdade**.
2. Backend novo no compilador: `nexus/backend_gdscript.py` gera projeto Godot completo a partir da NIR.
3. Fatia densa completa no APK, sem encolher nada: 4 áreas, 30 fragmentos, 64 moedas, 6 segredos.
4. Sistemas todos presentes: física, câmera, parallax, partículas, loja, progressão, missões e save versionado.
5. 29 inimigos de 4 IAs + chefão de 3 fases, som/música gerados por código, visual desenhado por código.
6. APK: `fase5/nexus-reino-partido.apk`, **27.525.951 bytes** (26,3 MiB — o peso é a engine Godot, declarado).
7. Assinatura verificada com apksigner: **Verifies**, esquemas v2 e v3, chave de debug para teste.
8. Pacote lido do arquivo: `com.maycon.nexusreinopartido`, versão 1.0 (código 1), **zero permissões**.
9. Testes executados: 15 do compilador + 57 de simulação + 28 de autoteste dentro do Godot = **100 verificações verdes**.
10. Portão da Fase 5: **passou na VM**; a prova final é Maycon instalar e jogar no Moto G9 Play.

## Como instalar no celular (passo a passo)

1. Baixe o arquivo `nexus-reino-partido.apk` no Moto G9 Play.
2. Toque no arquivo baixado para instalar.
3. Se o Android pedir permissão para instalar apps de fora da Play Store,
   toque em **Configurações** na tela que abrir, ative **Permitir desta fonte**
   (ou "Instalar apps desconhecidos") para o app que você usou para baixar,
   volte e toque em **Instalar**. Isso é normal para APK de teste fora da loja.
4. Se aparecer aviso do Play Protect, toque em **Mais detalhes → Instalar mesmo assim**
   (o APK é assinado com chave de debug de teste, por isso o aviso; ele não pede
   nenhuma permissão: sem internet, sem câmera, sem localização, sem anúncios).
5. Abra **Nexus: Reino Partido** na tela inicial, vire o celular deitado e jogue:
   botões grandes na tela (◀ ▶, PULAR, ATACAR, DASH, NOVA, USAR, POÇÃO, MAPA, PAUSA).
6. O jogo salva sozinho no aparelho; fechar e abrir continua de onde parou
   (botão **Continuar** na tela de título).

Requisitos: Android 7 ou mais novo (minSdk 24 lido do APK) — o G9 Play com
Android 11 está coberto. Arquitetura arm64-v8a, a do aparelho dele.

## O que foi construído

### Backend GDScript/Godot — `./nexus/backend_gdscript.py`
- A partir da **mesma fonte Nexus e da mesma NIR** do Marco 0, gera o projeto
  Godot completo em `build/godot/` (project.godot, cena, `main.gd` com a NIR
  embutida, preset de exportação Android e ícone próprio gerado por código).
- Runtime em GDScript (`nexus/runtime_main.gd`, ~1.400 linhas): a lógica do
  mundo vivo portada fielmente do núcleo do Marco 0 — entidade/estado/evento,
  carregamento por área, pools de partículas e projéteis como sustentação de
  escala, save versionado com migração v0→v1 em `user://`.
- Visual todo desenhado por código (céu em degradê, parallax em 3 camadas,
  decoração declarada no conteúdo-dado, personagem com capa e espada, chefão
  com coroa partida), som e música gerados por código (tons sintetizados,
  escala musical por área e tema de chefão). Zero asset de terceiros.
- Um comando regenera tudo: `python3 -m nexus.cli apk` (ver README).

### Frentes em paralelo (ordem de aceleração multitarefa)
A construção rodou em frentes independentes ao mesmo tempo, sem conflito de
arquivos: (1) backend/runtime Godot e exportação, (2) verificação da toolchain
Android (templates/JDK/SDK/keystore íntegros, sem bloqueio), (3) testes do
backend novo, (4) regressão do compilador. Acelerar não cortou teste nem
conteúdo: o APK só saiu com assinatura, pacote e permissões verificados.

## Verificação real executada (números lidos dos arquivos)

| Verificação | Resultado |
|---|---|
| Exportação `python3 -m nexus.cli apk` | OK em ~20 s, APK de **27.525.951 bytes** |
| `apksigner verify --verbose` | **Verifies**; v2 e v3 verdadeiros; 1 assinante `CN=Android Debug` RSA 2048 |
| `aapt dump badging` | pacote `com.maycon.nexusreinopartido`, versão 1.0 (1), label "Nexus: Reino Partido", minSdk **24**, targetSdk 36, `native-code: arm64-v8a` |
| `aapt dump permissions` | **nenhuma permissão** (só a linha do pacote) |
| Conteúdo do APK | `lib/arm64-v8a/libgodot_android.so`, `assets/main.gdc`, ícone próprio em todos os tamanhos, 111 arquivos |
| SHA-256 do APK | `9a368008a061fa6d9dc8ac314aec8433af1d5494d84b0b67ae378869eebf4dcf` |
| Autoteste no Godot headless | **28/28** (sistemas, física, desbloqueios, loja, mapa, chefão 3 fases, save/migração) |
| `python3 -m unittest discover -s tests` | **15 testes, OK** (5 antigos + 10 do backend GDScript, incl. 24 erros plantados) |
| `node tests/sim.js` | **57/57** (regressão do Marco 0 intacta) |

Total: **100 verificações executadas, todas verdes.**

## O que está provado e o que só o G9 Play confirma

**Provado aqui, com teste executado:**
- A mesma NIR gera navegador (Marco 0) e APK (Fase 5) sem reescrever a lógica —
  primeira prova real do Critério 2 (um núcleo, vários destinos).
- Projeto Godot válido, sem erro de script, com a lógica completa simulada
  dentro do próprio Godot (28/28).
- APK assinado, instalável em Android 7+, arm64, zero permissões, ícone próprio.

**Só o teste de Maycon no Moto G9 Play confirma:**
- Instalação no aparelho dele e abertura do jogo.
- Sensação: toque, tamanho dos botões, câmera, FPS, som e diversão no aparelho real.
- Save persistindo entre fechar e abrir o app.

## Limites declarados (sem encolher nada em silêncio)

- Assinatura é de **debug para teste**: serve para instalar e jogar; publicar
  em loja exigiria chave de release própria e decisão expressa de Maycon.
- O tamanho do APK (26,3 MiB) é quase todo a engine Godot — declarado desde o
  ADR-001; a Lei da Escala manda sustentar o conteúdo, não encolher o jogo.
- Renderização/FPS reais não foram medidos headless; número do aparelho é do teste dele.
- ROM via C/GBDK é a Fase 6, sobre a mesma NIR; aplicativo Kotlin é o destino 3.

## Bloco de estado

```
Ω NEXUS LANGUAGE v2.0 — BLOCO DE ESTADO
Fase concluída: 5 — APK
Portão: passou na VM — APK real exportado, assinado e verificado, 100 verificações verdes; prova final é instalar e jogar no G9 Play
Decisões travadas: backend GDScript/Godot a partir da mesma NIR (ADR-001 cumprido), pacote com.maycon.nexusreinopartido v1.0, zero permissões, ícone e som gerados por código, save versionado em user://
Hipóteses abertas: instalação/FPS/sensação/som no G9 Play (teste dele), ROM C/GBDK (Fase 6), aplicativo Kotlin (destino 3), licença MIT (decisão dele até a Fase 8), chave de release só se ele comandar publicar
Provado rodando: exportação em ~20s, apksigner Verifies (v2+v3), aapt pacote/minSdk 24/arm64/zero permissões, autoteste Godot 28/28, 15 testes Python + 57 simulações verdes
Provado no G9 Play de Maycon: Marco 0 testado por ele no celular; APK aguardando instalação e teste dele
Presumido, não provado: desempenho e sensação do APK no aparelho; que a mesma NIR sustenta a ROM sem incoerência (Fase 6)
Artefatos: docs/fase5/nexus-reino-partido.apk (27.525.951 bytes, SHA-256 9a368008...), ./ (backend_gdscript.py, runtime_main.gd, testes, README), este documento
Derrotas e limites declarados: assinatura debug (não é de loja), tamanho do APK dominado pela engine, FPS real não medido headless
Próxima fase: 6 — ROM homebrew do mesmo núcleo via C/GBDK; precisa só do comando de Maycon (e do relato do teste do APK)
```
