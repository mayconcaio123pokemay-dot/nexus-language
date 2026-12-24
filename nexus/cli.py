"""Compilador Nexus (Marco 0): .nx + .nxd -> NIR -> HTML jogável.

Uso (um comando, a partir de ./):
  python3 -m nexus.cli build
"""
import json
import sys
from pathlib import Path

from .parser import parse_code, parse_data
from .analyzer import analyze
from .backend_js import build_html, build_core_js
from .backend_gdscript import build_godot_project, export_apk, APK_OUT
from .backend_c_gbdk import build_gb_project, export_rom, rom_header_info
from .backend_kotlin import build_kotlin_project, export_app_apk
from .errors import NexusError

ROOT = Path(__file__).resolve().parent.parent
GAME_DIR = ROOT / "game"
BUILD_DIR = ROOT / "build"
HTML_OUT = ROOT.parent / "your_files" / "nexus-language" / "marco0" / "nexus-reino-partido.html"


def compile_game(code_path=None, data_path=None):
    code_path = Path(code_path or GAME_DIR / "reino-partido.nx")
    data_path = Path(data_path or GAME_DIR / "mundo.nxd")
    prog = parse_code(code_path.read_text(encoding="utf-8"), code_path.name)
    data = parse_data(data_path.read_text(encoding="utf-8"), data_path.name)
    return analyze(prog, data, code_path.name, data_path.name)


APP_DIR = ROOT / "app"


def compile_app():
    """Destino 3: fonte Nexus App + o MESMO conteúdo-dado do jogo."""
    code_path = APP_DIR / "companheiro.nx"
    data_path = GAME_DIR / "mundo.nxd"
    prog = parse_code(code_path.read_text(encoding="utf-8"), code_path.name)
    data = parse_data(data_path.read_text(encoding="utf-8"), data_path.name)
    return analyze(prog, data, code_path.name, data_path.name)


def build():
    nir = compile_game()
    BUILD_DIR.mkdir(exist_ok=True)
    HTML_OUT.parent.mkdir(parents=True, exist_ok=True)
    html = build_html(nir)
    HTML_OUT.write_text(html, encoding="utf-8")
    (BUILD_DIR / "game-core.js").write_text(build_core_js(nir), encoding="utf-8")
    (BUILD_DIR / "nir.json").write_text(
        json.dumps(nir, ensure_ascii=False, indent=1), encoding="utf-8")
    areas = len(nir["areas"])
    fragments = sum(len(a["fragments"]) for a in nir["areas"])
    coins = sum(len(a["coins"]) for a in nir["areas"])
    enemies = sum(len(a["enemies"]) for a in nir["areas"])
    secrets = sum(len(a["secrets"]) for a in nir["areas"])
    print(f"Nexus compilou {nir['game']} v{nir['version']}")
    print(f"  áreas={areas} fragmentos={fragments} moedas={coins} "
          f"inimigos={enemies} segredos={secrets} missões={len(nir['missions'])}")
    print(f"  HTML: {HTML_OUT} ({len(html.encode('utf-8'))} bytes, arquivo único offline)")
    print(f"  núcleo p/ testes: {BUILD_DIR / 'game-core.js'}")
    return nir


def main(argv=None):
    argv = argv if argv is not None else sys.argv[1:]
    cmd = argv[0] if argv else "build"
    try:
        if cmd == "build":
            build()
        elif cmd == "godot":
            nir = compile_game()
            proj = build_godot_project(nir)
            print(f"Projeto Godot gerado da mesma NIR: {proj}")
        elif cmd == "apk":
            nir = compile_game()
            apk = export_apk(nir)
            print(f"Nexus compilou {nir['game']} v{nir['version']} para APK Android")
            print(f"  APK: {apk} ({apk.stat().st_size} bytes, debug arm64)")
        elif cmd == "gb":
            nir = compile_game()
            proj = build_gb_project(nir)
            print(f"Projeto C/GBDK gerado da mesma NIR: {proj}")
        elif cmd == "rom":
            nir = compile_game()
            rom = export_rom(nir)
            info = rom_header_info(rom.read_bytes())
            print(f"Nexus compilou {nir['game']} v{nir['version']} para ROM GBC")
            print(f"  ROM: {rom} ({info['tamanho_bytes']} bytes, "
                  f"título {info['titulo']}, cartucho "
                  f"0x{info['tipo_cartucho']:02X}, checksums OK)")
        elif cmd == "app":
            nir = compile_app()
            proj = build_kotlin_project(nir)
            print(f"Projeto Android Kotlin gerado da NIR do app: {proj}")
            print(f"  telas={len(nir['screens'])} áreas={len(nir['areas'])} "
                  f"fragmentos={sum(len(a['fragments']) for a in nir['areas'])}")
        elif cmd == "app-apk":
            nir = compile_app()
            apk = export_app_apk(nir)
            print(f"Nexus compilou {nir['app']['title']} v{nir['app']['version']} "
                  "para APK Android (Kotlin)")
            print(f"  APK: {apk} ({apk.stat().st_size} bytes, debug, zero permissões)")
        elif cmd == "check-app":
            nir = compile_app()
            print(f"OK: {nir['app']['title']} — {len(nir['screens'])} telas, "
                  "código e conteúdo válidos, nenhum erro.")
        elif cmd == "check":
            nir = compile_game()
            print(f"OK: {nir['game']} — código e conteúdo válidos, nenhum erro.")
        else:
            print("Uso: python3 -m nexus.cli [build|godot|apk|gb|rom|app|app-apk|check|check-app]")
            return 2
    except NexusError as e:
        print(str(e), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
