# Medição da Fase 7 — como reproduzir

Tudo nesta pasta foi gerado por execução real na VM em 2026-12-24 (ambiente
declarado: VM, nunca o Moto G9 Play). Nenhum número foi digitado à mão nos
JSONs; rodar os scripts de novo regenera os resultados.

## Critério 1 — Erro que ensina

```bash
cd ./
python3 medicao/criterio1_erros.py
```

Gera os snippets em `medicao/criterio1_snippets/` (20 categorias × Nexus,
GDScript, C, Python), executa cada um com a ferramenta real (parser/analisador
Nexus, Godot 4.8 headless, SDCC/GBDK via `lcc -c`, Python 3.12.3), captura as
mensagens e pontua pela rubrica pré-registrada 0–3. Saída:
`medicao/criterio1_resultados.json`. Kotlin não foi medido (sem toolchain no
ambiente; nada foi instalado).

## Critérios 2 e 3 + apoio

```bash
cd ./
python3 medicao/criterios2_3_contagem.py
```

Conta linhas/arquivos/itens a partir dos artefatos, mede tamanhos, permissões
do APK (aapt), tempos de compilação em pasta temporária (artefatos publicados
não são tocados) e reroda os testes. Saída:
`medicao/criterios2_3_resultados.json`. Flags `--sem-apk`, `--sem-rom` e
`--sem-testes` pulam as etapas lentas para recontagem rápida.

## Rótulos

- **MEDIDO** = contado ou executado pelo script nesta rodada, na VM.
- **PISO** = limite inferior declarado do equivalente manual, derivado do
  artefato gerado. Nenhum jogo manual equivalente foi escrito; piso nunca é
  medição.

O relatório completo, com veredito e limites, está em
`docs/FASE-7-MEDICAO.md`.
