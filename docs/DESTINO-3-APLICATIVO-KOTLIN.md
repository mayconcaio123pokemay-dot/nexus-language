# Ω NEXUS LANGUAGE v2.0 — DESTINO 3: APLICATIVO ANDROID EM KOTLIN

Data: 2026-12-24 · Comando de Maycon: executar o destino 3.
Base: Fase 3 (módulo Nexus App), Fase 8 (detecção de erros), Lei da Escala Gigantesca.

## Resumo executivo

1. O quarto destino da Nexus nasceu: **aplicativo Android em Kotlin**, da mesma linguagem.
2. O app de referência é o **Companheiro do Reino Partido**, denso e útil, em português.
3. Fonte Nexus nova: `app/companheiro.nx` (126 linhas) — 9 telas, 3 entidades, estado salvo.
4. O conteúdo vem do **mesmo conteúdo-dado do jogo** (`game/mundo.nxd`), nada inventado solto.
5. Sintaxe Nexus App nova no compilador: `app`, `screen`, `shows`, `list`, `form`, `search`, `filter`, `nav`.
6. Erros novos que ensinam em português: E038–E042 (tela duplicada, componente/lista inexistente, navegação sem destino, app sem tela, pacote inválido).
7. Backend Kotlin novo gera projeto Android completo: Kotlin com Views puras, sem AndroidX/Compose.
8. APK real compilado e verificado: **922.056 bytes**, pacote `com.maycon.nexuscompanheiro`, v1.0, minSdk 24, **zero permissões**.
9. Regressão completa verde: 29 testes Python + 57/57 simulação; HTML e ROM do jogo intactos.
10. Portão do Destino 3: **passou na VM**; a prova final é Maycon instalar e usar no Moto G9 Play.

## Como instalar no celular (passo a passo)

1. Baixe `nexus-companheiro.apk` no Moto G9 Play.
2. Toque no arquivo baixado para instalar.
3. Se o Android pedir permissão para instalar apps de fora da Play Store, toque em **Configurações**, ative **Permitir desta fonte** para o app usado no download, volte e toque em **Instalar**.
4. Se aparecer aviso do Play Protect, toque em **Mais detalhes → Instalar mesmo assim** (assinatura de teste; o app pede **nenhuma permissão**: sem internet, sem câmera, sem localização, sem anúncios).
5. Abra **Companheiro do Reino Partido**. Tudo que você marcar fica salvo no aparelho, mesmo fechando o app. Ele é o companheiro do jogo: você marca aqui o que conquistou jogando no navegador, no APK do jogo ou na ROM.

## Telas e sistemas (9 telas interligadas)

| Tela | O que faz |
|---|---|
| 🏰 Painel da Jornada | nível/XP/moedas, barras de fragmentos/segredos/áreas/missões, estado do chefão, formulário de progresso com botões +/− |
| 🗺 Áreas do Reino | as 4 áreas reais com inimigos por tipo, portais, loja, busca e marcação de visita |
| ◆ Coleção de Fragmentos | os **30 fragmentos** por área com posição real no mundo, marcação, busca e filtro por área |
| ⚔ Missões | as **6 missões** com progresso calculado do seu estado (fragmentos, moedas, inimigos, segredos, áreas, compras), filtro principal/secundárias |
| 🛒 Loja do Reino | os **5 itens** com preço/efeito, quanto já gastou, aviso quando suas moedas já pagam um item |
| 🔎 Segredos | os **6 segredos** com posição, nomes escondidos atrás de spoiler até você liberar ou achar |
| ⭐ Progressão e Chefão | **3 desbloqueios** por nível/XP, cartão do Guardião (900 de vida, 3 fases, dicas por fase), os 29 inimigos por tipo com dica de combate |
| ✏ Anotações e Metas | formulário de anotação (título + texto), formulário de meta própria, listas com busca, apagar e marcar meta feita |
| 📊 Estatísticas | conclusão geral ponderada, tudo por sistema e por área, o mundo em números |

Estado salvo de verdade em `SharedPreferences` versionado (`save_version`, migração v0→v1): marcações, progresso, anotações e metas persistem entre fechar e abrir. Sem conta, sem nuvem, sem internet.

## Como foi construído

- **Nexus App na linguagem** (`nexus/parser.py`, `nexus/analyzer.py`): `app "Título" version 1 package "com.exemplo.app"` e blocos `screen nome { title, icon, shows, list, form, search, filter, nav }`, reaproveitando entidade/estado/evento do Core (`entity Jornada`, `on toggle`, `on submit`…). A NIR do jogo **não mudou** (chaves `app`/`screens` só entram na NIR do aplicativo) — HTML e ROM regenerados continuam byte a byte os mesmos hashes de antes.
- **Backend Kotlin** (`nexus/backend_kotlin.py`, 284 linhas): gera o projeto Android em `build/kotlin-app/`, o `Mundo.kt` com o conteúdo tipado vindo da NIR, ícone próprio desenhado por código (fragmento dourado partido) em 5 densidades e o runtime `nexus/runtime_main.kt` (788 linhas, Views puras).
- **Escolha declarada:** Kotlin com Views do Android, **sem Compose e sem AndroidX** — nenhuma dependência externa nova; só `kotlin-stdlib`. AGP 9.4.1 já traz suporte Kotlin embutido (aplicar o plugin Kotlin por cima conflita, erro real encontrado e contornado). Um artefato que faltava no cache local (`kotlin-build-tools-impl:2.2.10`) foi baixado da fonte oficial Maven Central para o cache, pela receita já existente da central.
- **Notificação:** não declarada e não usada — por isso **zero permissões** de verdade. Se um dia entrar, será capacidade declarada e explicada, como manda a arquitetura.
- Checkpoint prévio em `(checkpoint local, não publicado)`; frentes paralelas: prova da toolchain, inspeção do analisador e construção.

## Verificação real executada (números lidos dos arquivos)

| Verificação | Resultado |
|---|---|
| `python3 -m nexus.cli app-apk` | OK, APK de **922.056 bytes** |
| `apksigner verify --verbose` | **Verifies**, esquema v2 verdadeiro, assinatura debug de teste |
| `aapt dump badging` | pacote `com.maycon.nexuscompanheiro`, versão 1.0 (1), label "Companheiro do Reino Partido", minSdk **24**, targetSdk 35, ícone próprio |
| `aapt dump permissions` | **nenhuma permissão** (só a linha do pacote) |
| SHA-256 do APK | `c295f0efdc16af70990a802f94bf9dfdac0984ec7edb074b1de6ca8e4c561070` |
| Conteúdo vindo do jogo | 4 áreas, 30 fragmentos, 64 moedas, 29 inimigos (patrulha 10, perseguidor 7, voador 7, atirador 5), 6 segredos, 6 missões, 5 itens, 3 desbloqueios, chefão 900 HP/3 fases — conferidos por teste |
| `python3 -m unittest discover -s tests` | **29 testes OK** (24 anteriores + 5 novos do backend Kotlin, incl. erros E038–E042) |
| `node tests/sim.js` | **57/57** (regressão do jogo intacta) |
| `check` + `check-app` | jogo e app válidos, nenhum erro |

## Reaproveitamento medido (sem maquiagem)

- Fonte Nexus do app: **126 linhas** (`app/companheiro.nx`) + o conteúdo-dado do jogo reaproveitado sem alteração (**157 linhas**, `game/mundo.nxd`).
- Kotlin gerado: `MainActivity.kt` 788 linhas (runtime Nexus App, escrito uma vez e reusável) + `Mundo.kt` 85 linhas geradas da NIR.
- Backend: 284 linhas. Ou seja: escrever o próximo aplicativo Nexus custa a fonte `.nx` dele; runtime e backend já estão pagos, igual ao que a Fase 7 mediu para os jogos.

## Limites declarados

- Assinatura **debug para teste**: publicar em loja exigiria chave de release própria e decisão expressa de Maycon. A licença MIT segue **pendente da decisão dele** — não decidida aqui.
- O companheiro **não lê o save do jogo** automaticamente (navegador/APK/ROM guardam save em lugares separados); a marcação é manual, por desenho honesto desta versão. Sincronizar save entre destinos é trabalho futuro declarado.
- Sensação, toque e leitura das telas no aparelho real só o teste de Maycon no G9 Play confirma; aqui foi provado compilação, assinatura, pacote, permissões e conteúdo.
- Views puras sem Compose: visual próprio desenhado por código, sem biblioteca de componentes moderna — preço declarado da zero-dependência.

## Bloco de estado

```
Ω NEXUS LANGUAGE v2.0 — BLOCO DE ESTADO
Fase concluída: Destino 3 — aplicativo Android em Kotlin (Companheiro do Reino Partido)
Portão: passou na VM — APK real compilado, assinado e verificado, regressão verde; prova final é instalar e usar no G9 Play
Decisões travadas: sintaxe Nexus App (app/screen/shows/list/form/search/filter/nav, erros E038–E042), backend Kotlin com Views puras sem AndroidX/Compose, zero permissões, save local versionado, conteúdo do mesmo mundo.nxd do jogo
Hipóteses abertas: teste no aparelho (dele), sincronização de save jogo↔companheiro (futuro), licença MIT (decisão dele), chave de release só se ele comandar publicar
Provado rodando: APK 922.056 bytes, apksigner Verifies (v2), aapt pacote/minSdk 24/zero permissões, 29 testes Python + 57 simulações verdes, conteúdo 30/64/29/6/6/5/3 conferido
Provado no G9 Play de Maycon: navegador, APK do jogo e ROM jogados por ele; companheiro aguardando instalação e teste dele
Presumido, não provado: sensação/leitura das telas no aparelho; que o runtime Nexus App sustenta um segundo aplicativo sem crescer (só o próximo app prova)
Artefatos: docs/destino3/nexus-companheiro.apk, ./app/companheiro.nx, nexus/backend_kotlin.py, nexus/runtime_main.kt, build/kotlin-app/, este documento
Derrotas e limites declarados: assinatura debug, sem sincronização automática de save, sem Compose/AndroidX, ecossistema/editor visual seguem derrota do ciclo inicial
Próxima fase: decisão de Maycon — licença MIT, sincronização de save, ou usar a Nexus num projeto novo dele
```
