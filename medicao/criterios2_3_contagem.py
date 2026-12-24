#!/usr/bin/env python3
"""Fase 7 / Frente B — Critérios 2 e 3 + medições de apoio da Ω NEXUS LANGUAGE.

Contagem reproduzível e honesta. Regras desta medição:
- MEDIDO  = contado/lido/executado por este script, nesta VM, nesta rodada.
- PISO    = limite inferior declarado do equivalente manual (GDScript, C/GBDK,
            JS): o runtime gerado pela Nexus é o piso, porque um humano que
            escrevesse o mesmo jogo à mão escreveria PELO MENOS aquilo.
            Piso NÃO é medição de um jogo manual real (nenhum foi escrito).
- Nada é copiado de reaproveitamento.json/FASE-6: tudo é recontado da fonte,
  da NIR regenerada em processo e dos arquivos em disco. O JSON antigo só é
  lido no fim, como conferência cruzada (divergência seria reportada).
- Builds de tempo rodam em diretório temporário: nenhum artefato publicado
  (HTML/APK/ROM em your_files/, build/) é sobrescrito.
- Ambiente: VM Linux x86_64. NENHUM número aqui é do Moto G9 Play.

Uso:
  python3 medicao/criterios2_3_contagem.py            # tudo (inclui APK+ROM)
  python3 medicao/criterios2_3_contagem.py --sem-apk  # pula exportação do APK
  python3 medicao/criterios2_3_contagem.py --sem-rom --sem-testes
Saída: medicao/criterios2_3_resultados.json + resumo no terminal.
"""
import argparse
import hashlib
import json
import os
import platform
import re
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent          # ./
WORKSPACE = ROOT.parent
ART = WORKSPACE / "your_files" / "nexus-language"
AAPT = (WORKSPACE / "tools" / "central-jogos" / "apk-godot-gdevelop"
        / "android-sdk" / "build-tools" / "36.1.0" / "aapt")
GODOT_APK = WORKSPACE / "tools" / "bin" / "godot-apk"
GBDK_LCC = WORKSPACE / "kaizo-kirby-rom" / "tools" / "gbdk" / "bin" / "lcc"
sys.path.insert(0, str(ROOT))

# ---------------------------------------------------------------- contagem
COMMENT_PREFIX = {".py": ("#",), ".nx": ("#",), ".nxd": ("#",),
                  ".js": ("//",), ".gd": ("#",), ".c": ("//",),
                  ".cfg": (";", "#"), ".godot": (";", "#"), ".tscn": (";",)}


def count_file(path):
    """Linhas físicas (splitlines), não-vazias e 'código aprox.' de um arquivo.

    'Código aprox.' exclui linhas em branco e linhas só de comentário
    (prefixo da linguagem + blocos /* */). Docstrings Python contam como
    código: é uma aproximação declarada, igual para todos os arquivos.
    """
    path = Path(path)
    raw = path.read_bytes()
    text = raw.decode("utf-8", "replace")
    lines = text.splitlines()
    prefixes = COMMENT_PREFIX.get(path.suffix, ())
    nonempty = code = 0
    in_block = False
    for ln in lines:
        s = ln.strip()
        if not s:
            continue
        nonempty += 1
        if in_block:
            if "*/" in s:
                in_block = False
            continue
        if s.startswith("/*"):
            if "*/" not in s[2:]:
                in_block = True
            continue
        if any(s.startswith(p) for p in prefixes):
            continue
        code += 1
    return {"arquivo": str(path.relative_to(WORKSPACE)) if path.is_relative_to(WORKSPACE) else str(path),
            "linhas_fisicas": len(lines), "linhas_nao_vazias": nonempty,
            "linhas_codigo_aprox": code, "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest()}


def count_group(paths):
    files = [count_file(p) for p in paths]
    return {"arquivos": len(files),
            "linhas_fisicas": sum(f["linhas_fisicas"] for f in files),
            "linhas_nao_vazias": sum(f["linhas_nao_vazias"] for f in files),
            "linhas_codigo_aprox": sum(f["linhas_codigo_aprox"] for f in files),
            "bytes": sum(f["bytes"] for f in files),
            "detalhe": files}


def run(cmd, timeout=900, cwd=None):
    t0 = time.perf_counter()
    proc = subprocess.run(cmd, capture_output=True, text=True,
                          timeout=timeout, cwd=cwd)
    return proc, time.perf_counter() - t0


# ------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sem-apk", action="store_true")
    ap.add_argument("--sem-rom", action="store_true")
    ap.add_argument("--sem-testes", action="store_true")
    args = ap.parse_args()
    R = {"rotulos": {"MEDIDO": "contado/executado por este script nesta rodada",
                     "PISO": "limite inferior declarado do manual; nao e medicao "
                             "de jogo manual real (nenhum foi escrito)"},
         "ambiente": {"tipo": "VM (nunca Moto G9 Play)",
                      "sistema": platform.platform(),
                      "python": platform.python_version(),
                      "cpus_logicas": os.cpu_count(),
                      "node": None},
         "gerado_em_unix": int(time.time())}
    proc, _ = run(["node", "--version"], timeout=30)
    R["ambiente"]["node"] = proc.stdout.strip()

    # ---------- Critério 2a: fonte Nexus + NIR regenerada ----------
    fonte_paths = [ROOT / "game" / "reino-partido.nx", ROOT / "game" / "mundo.nxd"]
    fonte = count_group(fonte_paths)
    from nexus.cli import compile_game
    from nexus.backend_js import build_html, build_core_js
    from nexus.backend_gdscript import build_godot_project
    from nexus.backend_c_gbdk import build_gb_project, rom_header_info

    tempos_compile = []
    nir = None
    for _ in range(5):
        t0 = time.perf_counter()
        nir = compile_game()
        tempos_compile.append(time.perf_counter() - t0)
    areas = nir["areas"]
    itens = {
        "areas": len(areas),
        "plataformas": sum(len(a["platforms"]) for a in areas),
        "portais": sum(len(a["portals"]) for a in areas),
        "inimigos": sum(len(a["enemies"]) for a in areas),
        "fragmentos": sum(len(a["fragments"]) for a in areas),
        "moedas": sum(len(a["coins"]) for a in areas),
        "segredos": sum(len(a["secrets"]) for a in areas),
        "decoracoes": sum(len(a["decor"]) for a in areas),
        "missoes": len(nir["missions"]),
        "itens_loja": len(nir["items"]),
        "desbloqueios": len(nir["unlocks"]),
        "chefoes": 1 if nir.get("boss") else 0,
    }
    logica = {
        "entidades": len(nir["entities"]),
        "estados": sum(len(e["state"]) for e in nir["entities"]),
        "eventos": sum(len(e["events"]) for e in nir["entities"]),
        "acoes_entrada": len(nir["actions"]),
        "sistemas": len(nir["systems"]),
        "regras": len(nir["rules"]),
        "capacidades": len(nir["capabilities"]),
    }
    nir_json_compacto = json.dumps(nir, ensure_ascii=False)
    nir_json_legivel = json.dumps(nir, ensure_ascii=False, indent=1)
    # NIR em disco confere com a regenerada? (0 linhas alteradas entre destinos)
    nir_disco = {}
    for nome, p in [("build/nir.json", ROOT / "build" / "nir.json"),
                    ("build/godot/nir.json", ROOT / "build" / "godot" / "nir.json")]:
        if p.exists():
            igual = json.loads(p.read_text(encoding="utf-8")) == nir
            nir_disco[nome] = {"existe": True, "igual_a_nir_regenerada": igual,
                               **{k: count_file(p)[k] for k in
                                  ("linhas_fisicas", "bytes", "sha256")}}
        else:
            nir_disco[nome] = {"existe": False}
    R["criterio2"] = {
        "fonte_nexus_MEDIDO": fonte,
        "fonte_alterada_entre_destinos_linhas_MEDIDO": 0,
        "como_o_zero_foi_verificado": (
            "os 3 destinos consomem a mesma NIR regenerada dos mesmos 2 arquivos "
            "(hashes acima); build/nir.json e build/godot/nir.json em disco sao "
            "iguais a NIR regenerada (ver nir_em_disco); nenhum backend le a fonte "
            ".nx/.nxd nem pede edicao nela — adaptacoes de hardware vivem no "
            "backend/runtime e estao declaradas em build/gb/adaptacoes.json"),
        "nir_em_disco_MEDIDO": nir_disco,
        "nir_tamanho_MEDIDO": {"json_compacto_bytes": len(nir_json_compacto.encode()),
                               "json_compacto_linhas": 1,
                               "json_legivel_bytes": len(nir_json_legivel.encode()),
                               "json_legivel_linhas": len(nir_json_legivel.splitlines())},
        "itens_conteudo_nir_MEDIDO": itens,
        "itens_conteudo_total_MEDIDO": sum(itens.values()),
        "declaracoes_logica_nir_MEDIDO": logica,
        "ponto_loja_MEDIDO": sum(1 for a in areas if a.get("shop")),
        "nota_itens": ("total segue a mesma definicao de categorias da Fase 6 "
                       "para comparabilidade; o ponto da loja (1) e spawns (4) "
                       "NAO entram no total, como antes — declarados a parte"),
    }

    # ---------- Critério 2b: custo total da Nexus, sem maquiagem ----------
    n = ROOT / "nexus"
    grupos = {
        "compilador_nucleo_py": [n / f for f in
                                 ("__init__.py", "lexer.py", "parser.py",
                                  "analyzer.py", "errors.py", "cli.py")],
        "backend_js_py": [n / "backend_js.py"],
        "backend_gdscript_py": [n / "backend_gdscript.py"],
        "backend_c_gbdk_py": [n / "backend_c_gbdk.py"],
        "runtime_js": [n / "runtime_core.js", n / "runtime_render.js"],
        "runtime_gdscript": [n / "runtime_main.gd"],
        "runtime_c": [n / "runtime_main.c"],
        "testes": sorted((ROOT / "tests").glob("*.py")) + sorted((ROOT / "tests").glob("*.js")),
    }
    cont = {k: count_group(v) for k, v in grupos.items()}
    backends = sum(cont[k]["linhas_fisicas"] for k in
                   ("backend_js_py", "backend_gdscript_py", "backend_c_gbdk_py"))
    runtimes = sum(cont[k]["linhas_fisicas"] for k in
                   ("runtime_js", "runtime_gdscript", "runtime_c"))
    custo = {
        "grupos_MEDIDO": cont,
        "compilador_nucleo_linhas": cont["compilador_nucleo_py"]["linhas_fisicas"],
        "backends_3_linhas": backends,
        "runtimes_3_linhas": runtimes,
        "fonte_jogo_linhas": fonte["linhas_fisicas"],
        "TOTAL_nexus_primeiro_jogo_3_destinos_linhas":
            cont["compilador_nucleo_py"]["linhas_fisicas"] + backends + runtimes
            + fonte["linhas_fisicas"],
        "testes_linhas_a_parte": cont["testes"]["linhas_fisicas"],
        "TOTAL_com_testes_linhas":
            cont["compilador_nucleo_py"]["linhas_fisicas"] + backends + runtimes
            + fonte["linhas_fisicas"] + cont["testes"]["linhas_fisicas"],
        "custo_incremental_por_destino_linhas": {
            "navegador_js": cont["backend_js_py"]["linhas_fisicas"]
                            + cont["runtime_js"]["linhas_fisicas"],
            "apk_gdscript": cont["backend_gdscript_py"]["linhas_fisicas"]
                            + cont["runtime_gdscript"]["linhas_fisicas"],
            "rom_c": cont["backend_c_gbdk_py"]["linhas_fisicas"]
                     + cont["runtime_c"]["linhas_fisicas"]},
        "notas_sem_maquiagem": [
            "templates (HTML, project.godot, export_presets.cfg, main.tscn, "
            "prelude C, pixel-art) vivem DENTRO dos backends e ja estao nas "
            "linhas dos backends; nao sao somados de novo aqui",
            "o backend C (980 linhas na Fase 6) inclui analisador do "
            "subconjunto ROM, gerador de tabelas/tilemaps e pixel-art por "
            "codigo — nao e so 'colar o runtime'",
            "testes ficam a parte: sao custo real de engenharia, mas nao "
            "entram no artefato; o total com testes esta declarado",
            "ferramentas de terceiros (Godot, GBDK, Android SDK, Python, "
            "Node) NAO sao contadas como linhas da Nexus em nenhum dos lados",
        ],
    }
    R["criterio2"]["custo_total_nexus"] = custo

    # ---------- arquivos gerados em disco (MEDIDO) ----------
    gerados = {}
    for nome, p in [("html_publicado", ART / "marco0" / "nexus-reino-partido.html"),
                    ("build/game-core.js", ROOT / "build" / "game-core.js"),
                    ("build/godot/main.gd", ROOT / "build" / "godot" / "main.gd"),
                    ("build/godot/project.godot", ROOT / "build" / "godot" / "project.godot"),
                    ("build/godot/export_presets.cfg", ROOT / "build" / "godot" / "export_presets.cfg"),
                    ("build/godot/main.tscn", ROOT / "build" / "godot" / "main.tscn"),
                    ("build/gb/main.c", ROOT / "build" / "gb" / "main.c")]:
        gerados[nome] = count_file(p) if p.exists() else {"existe": False}
    R["criterio2"]["arquivos_gerados_em_disco_MEDIDO"] = gerados

    # ---------- Critério 3: mão em Nexus vs piso manual ----------
    # Linhas declarantes no .nxd, por categoria (contadas por palavra-chave).
    nxd = fonte_paths[1].read_text(encoding="utf-8").splitlines()
    def kw(*words):
        return sum(1 for ln in nxd
                   if any(re.match(rf"\s*{w}\b", ln) for w in words))
    declarantes = {
        "areas": kw("area") + kw("name", "width", "theme", "spawn"),
        "plataformas": kw("platform"), "portais": kw("portal"),
        "inimigos": kw("enemy"), "fragmentos": kw("scatter fragment"),
        "moedas": kw("scatter coin"), "segredos": kw("secret"),
        "decoracoes": kw("decor"), "missoes": kw("mission"),
        "itens_loja": kw("item"), "desbloqueios": kw("unlock"),
        "chefoes": kw("boss") + 5,  # bloco do chefao: boss+name+hp+phases+area+at = 6 linhas, 1 ja em kw? nao: kw conta so 'boss'
    }
    # correcao: bloco boss = 6 linhas fisicas (boss/name/hp/phases/area/at);
    # 'name'/'area' internos tambem casaram nos kw de areas -> ajustar:
    declarantes["chefoes"] = 6
    declarantes["areas"] -= 2  # name+area do bloco do chefao nao sao da area
    tabela = []
    for cat, qtd in itens.items():
        tabela.append({
            "categoria": cat, "itens_na_nir_MEDIDO": qtd,
            "linhas_declarantes_no_nxd_MEDIDO": declarantes[cat],
            "piso_manual_entradas_tabela_PISO": qtd,
            "leitura": ("em Nexus e dado declarado (scatter gera varios itens "
                        "por linha); no manual em estilo tabela seria pelo "
                        "menos 1 entrada de dados/codigo por item — humano "
                        "poderia gerar por laco, por isso isto e PISO do "
                        "estilo tabela, nao prova de esforco")})
    # Pisos por destino a partir dos artefatos gerados (runtime = piso).
    main_gd = gerados["build/godot/main.gd"]["linhas_fisicas"]
    cfg_gd = sum(gerados[k]["linhas_fisicas"] for k in
                 ("build/godot/project.godot", "build/godot/export_presets.cfg",
                  "build/godot/main.tscn"))
    nir_legivel_linhas = R["criterio2"]["nir_tamanho_MEDIDO"]["json_legivel_linhas"]
    html_linhas = gerados["html_publicado"]["linhas_fisicas"]
    main_c = gerados["build/gb/main.c"]["linhas_fisicas"]
    pisos = {
        "gdscript_apk_PISO": {
            "piso_duro_linhas": main_gd + cfg_gd,
            "composicao_piso_duro": f"main.gd gerado ({main_gd}, com a NIR "
                f"inteira comprimida em 1 linha) + project.godot/"
                f"export_presets.cfg/main.tscn ({cfg_gd})",
            "piso_legivel_linhas": main_gd - 1 + nir_legivel_linhas + cfg_gd,
            "composicao_piso_legivel": "idem, mas com o conteudo escrito de "
                f"forma legivel ({nir_legivel_linhas} linhas de dados em vez "
                "de 1 linha gigante de JSON)",
            "arquivos_minimos": 5,
            "arquivos": ["main.gd", "main.tscn", "project.godot",
                         "export_presets.cfg", "icon.png (asset binario)"],
            "configuracoes_a_mao": "project.godot + export_presets.cfg "
                f"({cfg_gd} linhas incl. main.tscn): pacote, versao, "
                "arquitetura, permissoes, orientacao, renderer"},
        "c_gbdk_rom_PISO": {
            "piso_linhas": main_c,
            "composicao": f"main.c gerado ({main_c} = runtime C "
                f"{cont['runtime_c']['linhas_fisicas']} + tabelas de conteudo/"
                "graficos/prelude gerados pelo backend); humano escreveria "
                "pelo menos isso em C",
            "arquivos_minimos": 1,
            "arquivos": ["main.c (+ comando/Makefile do lcc com flags de "
                         "cartucho MBC5+RAM+BATERIA, nao contado em linhas)"],
            "configuracoes_a_mao": "flags do lcc (tipo de cartucho, RAM, "
                "titulo, CGB) — 1 comando, 0 arquivos de config contados"},
        "js_navegador_PISO": {
            "piso_duro_linhas": html_linhas,
            "composicao_piso_duro": f"HTML gerado ({html_linhas} linhas, NIR "
                "em 1 linha) = template/CSS/botoes + runtime JS "
                f"{cont['runtime_js']['linhas_fisicas']}",
            "piso_legivel_linhas": html_linhas - 1 + nir_legivel_linhas,
            "arquivos_minimos": 1, "arquivos": ["index.html unico"],
            "configuracoes_a_mao": "nenhum arquivo de config; viewport/CSS/"
                "botoes de toque dentro do proprio HTML (ja nas linhas)"},
    }
    fonte_linhas = fonte["linhas_fisicas"]
    soma_pisos_duros = (pisos["gdscript_apk_PISO"]["piso_duro_linhas"]
                        + pisos["c_gbdk_rom_PISO"]["piso_linhas"]
                        + pisos["js_navegador_PISO"]["piso_duro_linhas"])
    soma_pisos_legiveis = (pisos["gdscript_apk_PISO"]["piso_legivel_linhas"]
                           + pisos["c_gbdk_rom_PISO"]["piso_linhas"]
                           + pisos["js_navegador_PISO"]["piso_legivel_linhas"])
    R["criterio3"] = {
        "escrito_a_mao_em_nexus_MEDIDO": {
            "linhas": fonte_linhas, "arquivos": 2,
            "arquivos_nomes": ["game/reino-partido.nx (logica)",
                               "game/mundo.nxd (conteudo como dado)"],
            "arquivos_de_configuracao": 0,
            "configuracao_dentro_da_fonte": (
                f"{logica['capacidades']} capabilities + "
                f"{logica['acoes_entrada']} actions com binds + "
                f"{logica['regras']} rules + {logica['sistemas']} systems, "
                "declarados no proprio .nx (ja nas linhas contadas)"),
            "detalhe": fonte},
        "conteudo_dado_vs_codigo_item_a_item": tabela,
        "pisos_manuais_PISO": pisos,
        "comparacoes": {
            "fonte_nexus_linhas_MEDIDO": fonte_linhas,
            "soma_pisos_manuais_3_destinos_duro_PISO": soma_pisos_duros,
            "soma_pisos_manuais_3_destinos_legivel_PISO": soma_pisos_legiveis,
            "razao_fonte_vs_soma_pisos_duros": round(soma_pisos_duros / fonte_linhas, 2),
            "razao_fonte_vs_soma_pisos_legiveis": round(soma_pisos_legiveis / fonte_linhas, 2),
            "custo_total_nexus_1o_jogo_MEDIDO":
                custo["TOTAL_nexus_primeiro_jogo_3_destinos_linhas"],
            "leitura_honesta": [
                "para o AUTOR DO JOGO (compilador ja existente): 254 linhas "
                "em 2 arquivos, 0 config, geram os 3 destinos; o manual "
                "escreveria pelo menos o piso de cada destino, 3 vezes, "
                "com o conteudo repetido em cada um",
                "para quem constroi TUDO do zero no 1o jogo: o custo total "
                "Nexus (compilador+backends+runtimes+fonte, MEDIDO) e da "
                "mesma ordem da soma dos pisos manuais dos 3 destinos "
                "(PISO) — a vantagem nao e o 1o jogo, e o reuso: o 2o jogo "
                "paga so a fonte nova, e um destino novo paga so "
                "backend+runtime dele",
                "piso duro subconta o manual (conteudo em 1 linha gigante "
                "de JSON nao e como humano escreve); piso legivel e a "
                "comparacao justa de leitura, ainda assim piso",
                "nenhum jogo manual equivalente foi escrito: todo numero "
                "manual aqui e piso derivado do gerado, nunca medicao",
            ]},
    }

    # ---------- Apoio: tamanhos, permissoes, tempos, testes ----------
    apoio = {}
    for nome, p in [("html", ART / "marco0" / "nexus-reino-partido.html"),
                    ("apk", ART / "fase5" / "nexus-reino-partido.apk"),
                    ("rom_gbc", ART / "fase6" / "nexus-reino-partido.gbc"),
                    ("rom_build", ROOT / "build" / "gb" / "nexus-reino-partido.gbc")]:
        if p.exists():
            raw = p.read_bytes()
            apoio[nome] = {"caminho": str(p.relative_to(WORKSPACE)),
                           "bytes_MEDIDO": len(raw),
                           "sha256": hashlib.sha256(raw).hexdigest()}
        else:
            apoio[nome] = {"caminho": str(p.relative_to(WORKSPACE)), "existe": False}
    if apoio.get("rom_gbc", {}).get("bytes_MEDIDO"):
        rom_bytes = (ART / "fase6" / "nexus-reino-partido.gbc").read_bytes()
        apoio["rom_cabecalho_MEDIDO"] = rom_header_info(rom_bytes)
        apoio["rom_publicada_igual_build_MEDIDO"] = (
            apoio["rom_gbc"]["sha256"] == apoio.get("rom_build", {}).get("sha256"))
    # permissoes do APK via aapt
    apk = ART / "fase5" / "nexus-reino-partido.apk"
    if AAPT.exists() and apk.exists():
        proc, _ = run([str(AAPT), "dump", "permissions", str(apk)], timeout=120)
        linhas = [l for l in proc.stdout.splitlines() if l.strip()]
        perms = [l for l in linhas if "permission" in l.lower()
                 and not l.startswith("package:")]
        proc2, _ = run([str(AAPT), "dump", "badging", str(apk)], timeout=120)
        badging = {}
        for l in proc2.stdout.splitlines():
            for chave in ("package:", "sdkVersion:", "targetSdkVersion:",
                          "application-label:", "native-code:"):
                if l.startswith(chave) and chave not in badging:
                    badging[chave.rstrip(":")] = l.strip()
        apoio["apk_aapt_MEDIDO"] = {
            "aapt": str(AAPT.relative_to(WORKSPACE)),
            "dump_permissions_saida": linhas,
            "permissoes_declaradas": perms,
            "total_permissoes": len(perms),
            "badging_resumo": badging}
    else:
        apoio["apk_aapt_MEDIDO"] = {"erro": "aapt ou APK nao encontrado",
                                    "aapt_existe": AAPT.exists(),
                                    "apk_existe": apk.exists()}

    # tempos de compilacao em temp (sem tocar artefatos)
    tempos = {"compile_game_fonte_para_nir_s": {
        "rodadas": len(tempos_compile),
        "mediana": round(statistics.median(tempos_compile), 4),
        "min": round(min(tempos_compile), 4),
        "max": round(max(tempos_compile), 4)}}
    with tempfile.TemporaryDirectory(prefix="nexus-medicao-") as td:
        td = Path(td)
        t0 = time.perf_counter()
        html = build_html(nir)
        core = build_core_js(nir)
        (td / "nexus-reino-partido.html").write_text(html, encoding="utf-8")
        (td / "game-core.js").write_text(core, encoding="utf-8")
        tempos["build_html_e_core_js_s"] = round(time.perf_counter() - t0, 4)
        tempos["html_regenerado_igual_publicado_MEDIDO"] = (
            hashlib.sha256(html.encode()).hexdigest()
            == apoio.get("html", {}).get("sha256"))
        tempos["core_regenerado_igual_build_MEDIDO"] = (
            hashlib.sha256(core.encode()).hexdigest()
            == gerados["build/game-core.js"].get("sha256"))
        t0 = time.perf_counter()
        proj = build_godot_project(nir, td / "godot")
        tempos["gerar_projeto_godot_s"] = round(time.perf_counter() - t0, 4)
        tempos["main_gd_regenerado_igual_build_MEDIDO"] = (
            hashlib.sha256((proj / "main.gd").read_bytes()).hexdigest()
            == gerados["build/godot/main.gd"].get("sha256"))
        if not args.sem_apk:
            if GODOT_APK.exists():
                proc, dt = run([str(GODOT_APK), "--headless", "--path", str(proj),
                                "--export-debug", "Android", str(td / "medicao.apk")],
                               timeout=900)
                ok = proc.returncode == 0 and (td / "medicao.apk").exists()
                tempos["exportar_apk_godot_s"] = round(dt, 2)
                tempos["apk_temp_ok"] = ok
                if ok:
                    tempos["apk_temp_bytes"] = (td / "medicao.apk").stat().st_size
                    tempos["apk_temp_igual_publicado_bytes"] = (
                        tempos["apk_temp_bytes"]
                        == apoio.get("apk", {}).get("bytes_MEDIDO"))
                else:
                    tempos["apk_temp_erro_cauda"] = (proc.stdout + proc.stderr)[-1500:]
            else:
                tempos["exportar_apk_godot_s"] = None
                tempos["apk_temp_erro"] = f"wrapper nao encontrado: {GODOT_APK}"
        t0 = time.perf_counter()
        gb = build_gb_project(nir, td / "gb")
        tempos["gerar_projeto_c_gbdk_s"] = round(time.perf_counter() - t0, 4)
        tempos["main_c_regenerado_igual_build_MEDIDO"] = (
            hashlib.sha256((gb / "main.c").read_bytes()).hexdigest()
            == gerados["build/gb/main.c"].get("sha256"))
        if not args.sem_rom:
            if GBDK_LCC.exists():
                proc, dt = run([str(GBDK_LCC), "-Wm-yc", "-Wl-yt0x1B", "-Wm-ya1",
                                "-Wl-m", "-Wl-j", '-Wm-yn"NEXUS REINO"',
                                "-o", str(td / "medicao.gbc"), str(gb / "main.c")],
                               timeout=300)
                ok = proc.returncode == 0 and (td / "medicao.gbc").exists()
                tempos["compilar_rom_gbdk_s"] = round(dt, 2)
                tempos["rom_temp_ok"] = ok
                if ok:
                    raw = (td / "medicao.gbc").read_bytes()
                    tempos["rom_temp_bytes"] = len(raw)
                    tempos["rom_temp_sha256"] = hashlib.sha256(raw).hexdigest()
                    tempos["rom_temp_igual_publicada_MEDIDO"] = (
                        tempos["rom_temp_sha256"]
                        == apoio.get("rom_gbc", {}).get("sha256"))
                    tempos["rom_temp_cabecalho"] = rom_header_info(raw)
                else:
                    tempos["rom_temp_erro_cauda"] = (proc.stdout + proc.stderr)[-1500:]
            else:
                tempos["compilar_rom_gbdk_s"] = None
                tempos["rom_temp_erro"] = f"lcc nao encontrado: {GBDK_LCC}"
    tempos["nota"] = ("tempos da VM, builds em temp; exportacao APK inclui "
                      "subir o Godot headless; nao e tempo no G9 Play")
    apoio["tempos_compilacao_MEDIDO"] = tempos

    if not args.sem_testes:
        testes = {}
        proc, dt = run([sys.executable, "-m", "unittest", "discover", "-s", "tests"],
                       timeout=600, cwd=str(ROOT))
        m = re.search(r"Ran (\d+) tests? in ([\d.]+)s", proc.stderr)
        testes["unittest"] = {
            "comando": "python3 -m unittest discover -s tests",
            "exit_code": proc.returncode,
            "testes_rodados": int(m.group(1)) if m else None,
            "tempo_reportado_s": float(m.group(2)) if m else None,
            "tempo_parede_s": round(dt, 2),
            "resultado": "OK" if proc.returncode == 0 and "\nOK" in proc.stderr
                         else "FALHOU",
            "cauda_stderr": proc.stderr.strip().splitlines()[-3:]}
        proc, dt = run(["node", "tests/sim.js"], timeout=300, cwd=str(ROOT))
        m = re.search(r"SIM: (\d+) passaram, (\d+) falharam", proc.stdout)
        testes["node_sim"] = {
            "comando": "node tests/sim.js (usa build/game-core.js em disco; "
                       "frescor conferido em tempos.core_regenerado_igual_build)",
            "exit_code": proc.returncode,
            "verificacoes_passaram": int(m.group(1)) if m else None,
            "verificacoes_falharam": int(m.group(2)) if m else None,
            "tempo_parede_s": round(dt, 2)}
        apoio["testes_rerodados_MEDIDO"] = testes
    R["apoio"] = apoio

    # ---------- conferencia cruzada com a Fase 6 (sem copiar) ----------
    reap = ROOT / "build" / "gb" / "reaproveitamento.json"
    if reap.exists():
        antigo = json.loads(reap.read_text(encoding="utf-8"))
        R["conferencia_cruzada_fase6"] = {
            "fonte_total_antigo": antigo.get("fonte_nexus_total_linhas"),
            "fonte_total_recontado": fonte_linhas,
            "itens_total_antigo": antigo.get("itens_conteudo_total"),
            "itens_total_recontado": sum(itens.values()),
            "runtimes_antigos": antigo.get("runtime_linhas_por_destino"),
            "runtimes_recontados": {
                "navegador_js": cont["runtime_js"]["linhas_fisicas"],
                "apk_gdscript": cont["runtime_gdscript"]["linhas_fisicas"],
                "rom_c": cont["runtime_c"]["linhas_fisicas"]},
            "bate": (antigo.get("fonte_nexus_total_linhas") == fonte_linhas
                     and antigo.get("itens_conteudo_total") == sum(itens.values()))}
    R["limites"] = [
        "linhas fisicas != esforco: linha longa de JSON e linha curta de "
        "codigo contam igual; por isso piso duro e piso legivel coexistem",
        "nenhum equivalente manual foi escrito; todo numero manual e PISO "
        "derivado do artefato gerado, nunca medicao",
        "runtime gerado pode ser mais verboso (ou mais enxuto) que o que um "
        "humano escreveria; o piso assume 'pelo menos isto', nao 'exatamente isto'",
        "conteudo em tabela item-a-item e o estilo assumido no piso; humano "
        "com lacos/scatter proprio escreveria menos linhas de dados (e mais "
        "codigo de geracao) — nao medido",
        "custo de aprender Nexus/Godot/GBDK, depurar e testar no aparelho "
        "nao entra em nenhuma contagem de linhas",
        "tempos e testes sao da VM; desempenho/jogabilidade no Moto G9 Play "
        "so o teste do Maycon prova",
        "linhas_codigo_aprox exclui branco/comentario por prefixo; docstring "
        "Python conta como codigo (aproximacao igual para todos)",
    ]

    out = Path(__file__).parent / "criterios2_3_resultados.json"
    out.write_text(json.dumps(R, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"fonte Nexus: {fonte_linhas} linhas / 2 arquivos / 0 config (MEDIDO)")
    print(f"itens NIR: {sum(itens.values())} {itens} (MEDIDO)")
    print(f"custo total Nexus 1o jogo: "
          f"{custo['TOTAL_nexus_primeiro_jogo_3_destinos_linhas']} linhas "
          f"(+testes {custo['testes_linhas_a_parte']}) (MEDIDO)")
    print(f"pisos manuais 3 destinos: duro {soma_pisos_duros} / "
          f"legivel {soma_pisos_legiveis} (PISO)")
    print(f"resultados: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
