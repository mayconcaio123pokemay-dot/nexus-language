#!/usr/bin/env python3
"""Critério 1 — ERRO QUE ENSINA: medição real e reproduzível (Fase 7, Frente A).

Protocolo pré-registrado:
- Suíte fixa de 20 categorias de erro plantado equivalentes, tentadas em
  Nexus, GDScript (Godot headless), C/GBDK (SDCC via lcc, só compilação —
  alvo Game Boy não executa aqui) e Python (toolchain já pronta: python3).
  Kotlin NÃO medido: sem toolchain instalada neste ambiente (nada instalado).
- Rubrica por erro: 0=críptica/sem mensagem, 1=aponta o local,
  2=local+causa provável, 3=local+causa+correção acionável (hierárquica).
- Pontuação MECÂNICA por padrões de texto, idênticos para todas as linguagens:
  local    = referência a linha (linha N / arquivo:N / line N)
  causa    = a mensagem nomeia o problema específico (identificador, tipo,
             token esperado, divisão por zero etc.); "invalid syntax" sozinho
             NÃO conta como causa.
  correcao = instrução acionável de correção ("Correção sugerida:",
             "Did you mean", imperativo de conserto etc.)
  portugues = registrado à parte, NÃO entra nos pontos.
- Erro não detectado (compilou/rodou sem erro) = 0 pontos, status declarado.
- Nenhum número inventado: só entra mensagem realmente capturada da execução.

Viés declarado: rubrica, categorias e snippets foram escritos pela mesma IA
que construiu a Nexus; as mensagens da Nexus foram desenhadas para ter as
4 partes (onde/o que/causa/correção), então a rubrica mede em parte o quanto
cada linguagem se parece com esse desenho. Categorias 13/14/15/18/19 têm
equivalência aproximada (validação de conteúdo de jogo na Nexus vs constructo
genérico mais próximo nas outras). C é só compilação; GDScript/Python/Nexus
incluem a etapa que cada um realmente executa aqui.

Uso: python3 criterio1_erros.py   (a partir de qualquer pasta)
Saída: criterio1_resultados.json + snippets em criterio1_snippets/
"""
import json
import re
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
SNIPPETS = AQUI / "criterio1_snippets"
GODOT = Path.home() / "workspace/tools/godot/Godot_v4.8-stable_linux.x86_64"
LCC = Path.home() / "workspace/kaizo-kirby-rom/tools/gbdk/bin/lcc"
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "tests"))

from nexus.parser import parse_code, parse_data          # noqa: E402
from nexus.analyzer import analyze                        # noqa: E402
from test_nexus import VALID_CODE, VALID_DATA, PLANTED    # noqa: E402

V, D = VALID_CODE, VALID_DATA

# (id, nome, nexus_code, nexus_data, gdscript, c, python, nota_equivalencia)
GD = "extends SceneTree\nfunc _init():\n{}\n\tquit()\n"
C = "void main(void) {{\n{}\n}}\n"
CATS = [
 ("01", "texto sem fechar aspas", 'game "Teste version 1', D,
  GD.format('\tvar s = "abc'), 'char *s = "abc;\n' + C.format(""), 's = "abc', ""),
 ("02", "símbolo estranho", V + "\n@\n", D,
  GD.format("\tvar x = 1 @ 2"), C.format("\tint x = 1 @ 2;"),
  "x = 1 \u00a7 2", "Python: @ é operador válido, usado § como símbolo inválido."),
 ("03", "declaração incompleta", 'game "Teste"', D,
  GD.format("\tvar hp: int ="), C.format("\tint hp = ;"), "hp =", ""),
 ("04", "palavra desconhecida solta", "banana split", D,
  GD.format("\tbanana split"), C.format("\tbanana split;"), "banana split", ""),
 ("05", "bloco sem fechar", "entity Player {\n state hp: int = 1", D,
  "extends SceneTree\nfunc _init():\n", "void main(void) {\n\tint hp = 100;\n",
  "def f():\n", ""),
 ("06", "função/comando inexistente", V.replace("use target", "fly target"), D,
  GD.format("\tvoar()"), C.format("\tvoar();"), "voar()", ""),
 ("07", "variável não declarada (uso em expressão)",
  V.replace("set hp = hp - amount", "set hp = hp - mana"), D,
  GD.format("\tprint(mana)"), C.format("\tint hp = mana;"), "print(mana)", ""),
 ("08", "declaração duplicada",
  V + '\naction jump bind touch "P" key "Space"', D,
  GD.format("\tvar hp = 100\n\tvar hp = 50"),
  C.format("\tint hp = 100;\n\tint hp = 50;"), "hp = 100\nhp = 50", ""),
 ("09", "tipo inexistente", V.replace("state hp: int", "state hp: inteiro"), D,
  GD.format("\tvar hp: inteiro = 100"), C.format("\tinteiro hp = 100;"),
  "hp: inteiro = 100", ""),
 ("10", "none/null em tipo não-opcional",
  V.replace("state target: Entity? = none", "state target: Entity = none"), D,
  GD.format("\tvar hp: int = null"),
  "#include <stddef.h>\n" + C.format("\tint hp = NULL;"),
  "hp: int = None", ""),
 ("11", "usar opcional/null sem verificar",
  V.replace("check target\n    use target", "use target"), D,
  GD.format("\tvar alvo = null\n\tprint(alvo.hp)"),
  "struct Alvo { int hp; };\n" + C.format(
      "\tstruct Alvo *alvo = 0;\n\tint x = alvo->hp;"),
  "alvo = None\nprint(alvo.hp)",
  "C: só compilação (alvo GB não executa); deref de NULL não é detectado ao compilar."),
 ("12", "atribuição a estado/variável inexistente",
  V.replace("set hp = hp - amount", "set mana = mana - amount"), D,
  GD.format("\tmana = 10"), C.format("\tmana = 10;"), "mana = 10", ""),
 ("13", "valor impossível (gravidade zero)",
  V.replace("gravity 1800", "gravity 0"), D,
  GD.format("\tvar gravity: int = 0\n\tprint(gravity)"),
  C.format("\tint gravity = 0;"), "gravity = 0",
  "Validação de domínio: linguagens genéricas não têm regra de gravidade."),
 ("14", "recurso/área inexistente", V,
  D.replace("fragment at 350 380", "portal narnia at 900 450\n  fragment at 350 380"),
  GD.format('\tvar tex = preload("res://narnia.png")\n\tprint(tex)'),
  '#include "narnia.h"\n' + C.format(""), 'open("narnia.png")',
  "Nexus: portal p/ área inexistente; outras: arquivo/include inexistente."),
 ("15", "tipo de inimigo/enum inexistente", V,
  D.replace("enemy patrol", "enemy dragao"),
  "extends SceneTree\nenum Tipo { PATRULHA, CACADOR }\n"
  "func _init():\n\tvar t = Tipo.DRAGAO\n\tprint(t)\n\tquit()\n",
  "enum Tipo { PATRULHA, CACADOR };\n" + C.format("\tenum Tipo t = DRAGAO;"),
  "from enum import Enum\nclass Tipo(Enum):\n    PATRULHA = 1\n"
  "t = Tipo.DRAGAO", ""),
 ("16", "tipo errado na atribuição (texto em int)",
  V.replace("state hp: int = 100", 'state hp: int = "cem"'), D,
  GD.format('\tvar hp: int = "cem"'), C.format('\tint hp = "cem";'),
  'hp: int = "cem"', ""),
 ("17", "divisão por zero",
  V.replace("set hp = hp - amount", "set hp = hp / 0"), D,
  GD.format("\tvar x: int = 10 / 0\n\tprint(x)"),
  C.format("\tint x = 10 / 0;"), "x = 10 / 0",
  "GD/C: constante; Nexus/Python: na execução da expressão."),
 ("18", "quantidade errada de argumentos", V,
  D.replace("spawn 100 440", "spawn 100"),
  "extends SceneTree\nfunc curar(amount):\n\tpass\n"
  "func _init():\n\tcurar()\n\tquit()\n",
  "void curar(int amount) { }\n" + C.format("\tcurar();"),
  "def curar(amount):\n    pass\ncurar()",
  "Nexus: spawn com 1 coordenada em vez de 2; outras: chamada sem argumento."),
 ("19", "índice/posição fora dos limites", V,
  D.replace("fragment at 350 380", "fragment at 99999 380"),
  GD.format("\tvar itens = [1, 2, 3]\n\tprint(itens[99])"),
  C.format("\tint itens[3] = {1, 2, 3};\n\tint x = itens[99];"),
  "itens = [1, 2, 3]\nprint(itens[99])",
  "Nexus: fragmento fora da largura da área; outras: índice fora do vetor. "
  "C: só compilação."),
 ("20", "sintaxe quebrada (token faltando)",
  V.replace("state hp: int", "state hp int"), D,
  GD.format("\tvar hp int = 100"),
  C.format("\tint hp = 100\n\tint mp = 50;"), "hp = = 100", ""),
]

# ---------------- pontuação mecânica (idêntica p/ todas) ----------------
RE_LOCAL = re.compile(r"(linha \d+|line \d+|:\d+[:\)]|\.gd:\d+|\.c:\d+|\.py\"?, line \d+)")
RE_CAUSA = re.compile(
    r"(Causa provável|not declared|undefined|Undefined|n[ãa]o conhece|inexistente|"
    r"esperava|expected|Expected|division by zero|Division by zero|"
    r"is not defined|has no attribute|no attribute|out of bounds|IndexError|"
    r"cannot assign|Cannot assign|incompatible|unterminated|Unterminated|"
    r"duplicate|already|duplicad|missing|Missing|not found|No such|"
    r"invalid character|unexpected|Unexpected|syntax error: token -> '[^']+'|"
    r"too few|takes \d+|argument|ZeroDivision|TypeError|NameError|"
    r"AttributeError|FileNotFound|n[ãa]o existe|sem verificar|pode não existir|"
    r"ficou incompleta|impossível|não fecha|não fecham|de menos|zero|"
    r"sem controle|sem declarar|não pode|precisa|deve ser|fora de|"
    r"cannot|Cannot|implicit declaration|dividing by 0|outside of the array bounds|"
    r"converting pointer|Invalid access|does not exist|could not find|Cannot find|"
    r"indirections to different types|too few parameters|redefinition)", re.I)
RE_CORRECAO = re.compile(
    r"(Correção sugerida|did you mean|Did you mean|suggestion|"
    r"escreva|complete a|declare (o|a|um|uma|que)|adicione|remova|troque|use \w+ antes|"
    r"comece a linha|reescreva|feche|corrija|defina)", re.I)
RE_PT = re.compile(r"(Erro em|O que aconteceu|Causa provável|Correção sugerida|"
                   r"linha \d+|não |inexistente|esperava)", re.I)


def pontuar(msg):
    """Rubrica hierárquica 0-3 por padrões mecânicos; devolve (pontos, detalhe).

    Caminhos e nomes de arquivo são removidos antes de pontuar (o nome do
    snippet contém palavras como "inexistente" e inflaria causa/português);
    mantém-se o :linha para detectar o local.
    """
    if not msg:
        return 0, {"local": False, "causa": False, "correcao": False,
                   "portugues": False, "soma_features": 0,
                   "justificativa": "sem mensagem (não detectado)"}
    msg = re.sub(r"(/[\w.\-]+)+", "arquivo", msg)
    msg = re.sub(r"res://[\w.\-]+", "arquivo", msg)
    msg = re.sub(r"\b\d{2}_[a-z_]+\b", "snippet", msg)
    local = bool(RE_LOCAL.search(msg))
    causa = bool(RE_CAUSA.search(msg))
    correcao = bool(RE_CORRECAO.search(msg))
    pt = bool(RE_PT.search(msg))
    pontos = 0
    if local:
        pontos = 1
        if causa:
            pontos = 2
            if correcao:
                pontos = 3
    soma = int(local) + int(causa) + int(correcao)
    just = (f"local={'sim' if local else 'não'}, causa={'sim' if causa else 'não'}, "
            f"correção={'sim' if correcao else 'não'}, "
            f"português={'sim' if pt else 'não'} -> {pontos} (hierárquica)")
    return pontos, {"local": local, "causa": causa, "correcao": correcao,
                    "portugues": pt, "soma_features": soma,
                    "justificativa": just}


def rodar(cmd, timeout=20):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return p.returncode, (p.stdout + p.stderr).strip()
    except subprocess.TimeoutExpired as e:
        return None, f"TIMEOUT após {timeout}s: {(e.stdout or b'').decode(errors='replace')}"


def limpar_godot(saida):
    linhas = [l for l in saida.splitlines()
              if l.strip() and "Godot Engine" not in l
              and "godotengine.org" not in l]
    return "\n".join(linhas).strip()


def main():
    for sub in ("nexus", "gdscript", "c", "python"):
        (SNIPPETS / sub).mkdir(parents=True, exist_ok=True)
    (SNIPPETS / "gdscript" / "project.godot").write_text(
        '; Engine configuration file.\nconfig_version=5\n\n[application]\n'
        'config/name="criterio1"\n', encoding="utf-8")

    resultados = []
    for cid, nome, ncode, ndata, gd, c, py, nota in CATS:
        base = f"{cid}_{re.sub(r'[^a-z0-9]+', '_', nome.lower()).strip('_')}"
        (SNIPPETS / "nexus" / f"{base}.nx").write_text(ncode, encoding="utf-8")
        (SNIPPETS / "nexus" / f"{base}.nxd").write_text(ndata, encoding="utf-8")
        (SNIPPETS / "gdscript" / f"{base}.gd").write_text(gd, encoding="utf-8")
        (SNIPPETS / "c" / f"{base}.c").write_text(c, encoding="utf-8")
        (SNIPPETS / "python" / f"{base}.py").write_text(py + "\n", encoding="utf-8")

        capturas = {}
        # Nexus: compila de verdade (parser + analisador)
        try:
            analyze(parse_code(ncode, f"{base}.nx"), parse_data(ndata, f"{base}.nxd"),
                    f"{base}.nx", f"{base}.nxd")
            capturas["nexus"] = (0, "")
        except Exception as e:  # NexusError ou outro: mensagem real capturada
            capturas["nexus"] = (1, str(e))
        # GDScript: Godot headless executando o script
        rc, out = rodar([str(GODOT), "--headless", "--quit-after", "5", "--path",
                         str(SNIPPETS / "gdscript"), "--script", f"{base}.gd"])
        capturas["gdscript"] = (rc, limpar_godot(out))
        # C/GBDK: SDCC via lcc, só compilação (alvo Game Boy)
        rc, out = rodar([str(LCC), "-c", str(SNIPPETS / "c" / f"{base}.c"),
                         "-o", f"/tmp/criterio1_{base}.o"])
        capturas["c_gbdk"] = (rc, out)
        # Python: executa
        rc, out = rodar([sys.executable, str(SNIPPETS / "python" / f"{base}.py")])
        capturas["python"] = (rc, out)

        for lingua, (rc, msg) in capturas.items():
            tem_msg_erro = bool(re.search(
                r"error|warning|erro|exception|traceback", msg, re.I))
            detectado = bool(msg) and (rc != 0 or tem_msg_erro)
            status = ("erro_capturado" if detectado and rc != 0 else
                      "mensagem_capturada_exit0" if detectado else
                      "nao_detectado")
            pontos, detalhe = pontuar(msg if detectado else "")
            resultados.append({
                "categoria": cid, "erro": nome, "linguagem": lingua,
                "status": status,
                "exit_code": rc,
                "mensagem_resumida": " ".join(msg.split())[:300],
                "mensagem_completa": msg[:2000],
                "pontos": pontos, **detalhe,
                "nota_equivalencia": nota,
            })
            print(f"{cid} {nome[:38]:38s} {lingua:9s} rc={rc} pts={pontos} "
                  f"{' '.join(msg.split())[:90]}")

    # (1) suíte Nexus existente: 24 erros plantados, mensagens reais
    suite = []
    for nome, code, data, esperado in PLANTED:
        try:
            analyze(parse_code(code or V, "teste.nx"),
                    parse_data(data or D, "teste.nxd"), "teste.nx", "teste.nxd")
            msg, codigo = "", None
        except Exception as e:
            msg, codigo = str(e), getattr(e, "code", None)
        pontos, detalhe = pontuar(msg)
        suite.append({"erro": nome, "codigo_esperado": esperado,
                      "codigo_obtido": codigo,
                      "mensagem_resumida": " ".join(msg.split())[:300],
                      "pontos": pontos, **detalhe})

    resumo = {}
    for lingua in ("nexus", "gdscript", "c_gbdk", "python"):
        rs = [r for r in resultados if r["linguagem"] == lingua]
        resumo[lingua] = {
            "n": len(rs), "soma": sum(r["pontos"] for r in rs),
            "media": round(sum(r["pontos"] for r in rs) / len(rs), 3),
            "nao_detectados": sum(1 for r in rs if r["status"] == "nao_detectado"),
            "em_portugues": sum(1 for r in rs if r["portugues"]),
        }
    resumo[f"suite_nexus_existente_{len(suite)}"] = {
        "n": len(suite), "soma": sum(s["pontos"] for s in suite),
        "media": round(sum(s["pontos"] for s in suite) / len(suite), 3)}

    versoes = {}
    for nome, cmd in (("godot", [str(GODOT), "--version"]),
                      ("python", [sys.executable, "--version"])):
        _, out = rodar(cmd)
        versoes[nome] = out.splitlines()[0] if out else "não capturado"
    versoes["gbdk_lcc"] = "lcc (GBDK-2020) em " + str(LCC)
    versoes["kotlin"] = "NÃO MEDIDO: sem toolchain Kotlin/Java neste ambiente"

    doc = {
        "criterio": "1 - Erro que ensina (Fase 7, Frente A)",
        "protocolo": "20 categorias equivalentes x 4 linguagens; rubrica "
                     "hierárquica 0-3 mecânica (local/causa/correção); "
                     "português registrado sem pontuar; não detectado = 0.",
        "vies_declarado": "Rubrica, categorias e snippets escritos pela mesma "
                          "IA que construiu a Nexus, cujas mensagens foram "
                          "desenhadas nas 4 partes que a rubrica premia. "
                          "Categorias 13/14/15/18/19: equivalência aproximada. "
                          "C/GBDK só compilação; demais executam a etapa real.",
        "versoes": versoes, "resumo": resumo,
        "resultados": resultados, "suite_nexus_existente": suite,
    }
    (AQUI / "criterio1_resultados.json").write_text(
        json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\nRESUMO:", json.dumps(resumo, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
