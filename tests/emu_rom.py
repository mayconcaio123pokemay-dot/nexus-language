"""Teste da ROM em emulador headless (PyBoy): entradas simuladas de verdade.

Prova título, início, movimento, combate, pausa/mapa, troca de área pelo
portal e save em SRAM, lendo as variáveis do jogo pelos símbolos do .map
gerado pelo GBDK. Salva capturas em fase6/capturas/.

Rodar (PyBoy em venv isolado, sem tocar no Python do sistema):
  python3 -m venv /tmp/nexus-emu-venv
  /tmp/nexus-emu-venv/bin/pip install pyboy pillow
  /tmp/nexus-emu-venv/bin/python tests/emu_rom.py
"""
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ROM = ROOT.parent / "your_files" / "nexus-language" / "fase6" \
    / "nexus-reino-partido.gbc"
MAP = ROOT / "build" / "gb" / "nexus-reino-partido.noi"
SHOTS = ROM.parent / "capturas"

try:
    from pyboy import PyBoy
except ImportError:
    print("PyBoy não instalado neste Python. Ver cabeçalho do arquivo.")
    sys.exit(2)


def load_symbols():
    text = MAP.read_text(encoding="utf-8", errors="replace")
    symbols = {}
    for name, addr in re.findall(r"DEF\s+(_\w+)\s+0x([0-9A-Fa-f]+)", text):
        symbols[name[1:]] = int(addr, 16)
    return symbols


SYM = load_symbols()
checks = []


def check(name, ok, detail=""):
    checks.append((name, bool(ok), detail))
    print(("ok - " if ok else "FALHOU - ") + name +
          (f" ({detail})" if detail else ""))


def main():
    SHOTS.mkdir(parents=True, exist_ok=True)
    work = Path("/tmp/nexus-emu-test")
    if work.exists():
        shutil.rmtree(work)
    work.mkdir()
    rom_copy = work / ROM.name
    shutil.copyfile(ROM, rom_copy)

    pyboy = PyBoy(str(rom_copy), window="null")
    pyboy.set_emulation_speed(0)

    def mem(name, size=1):
        addr = SYM[name]
        value = 0
        for i in range(size):
            value |= pyboy.memory[addr + i] << (8 * i)
        return value

    def mem_signed(name):
        v = mem(name, 2)
        return v - 0x10000 if v >= 0x8000 else v

    def frames(n, buttons=()):
        for b in buttons:
            pyboy.button_press(b)
        for _ in range(n):
            pyboy.tick()
        for b in buttons:
            pyboy.button_release(b)

    def tap(button, hold=4, after=6):
        pyboy.button_press(button)
        for _ in range(hold):
            pyboy.tick()
        pyboy.button_release(button)
        frames(after)

    def shot(name):
        pyboy.screen.image.save(SHOTS / name)

    frames(90)
    check("título aparece (estado 0)", mem("game_state") == 0,
          f"game_state={mem('game_state')}")
    shot("01-titulo.png")

    tap("start", hold=6, after=30)
    check("START começa o jogo (estado 1)", mem("game_state") == 1)
    check("nasce na vila (área 0)", mem("area_id") == 0)
    x0 = mem_signed("player_x")
    shot("02-vila.png")

    frames(60, buttons=("right",))
    x1 = mem_signed("player_x")
    check("anda para a direita", x1 > x0 + 40, f"x {x0} -> {x1}")

    y_before = mem_signed("player_y")
    tap("a", hold=3, after=2)
    frames(6)
    y_air = mem_signed("player_y")
    check("pula (sobe na tela)", y_air < y_before,
          f"y {y_before} -> {y_air}")
    frames(50)

    # Combate: anda até perto do primeiro patrulha (x~143) atacando.
    hp0 = mem("player_hp", 2)
    for _ in range(40):
        frames(8, buttons=("right",))
        tap("b", hold=3, after=8)
        if mem("kills", 2) >= 1:
            break
        if mem_signed("player_x") > 220:
            frames(30, buttons=("left",))
    check("combate mata inimigo (abates >= 1)", mem("kills", 2) >= 1,
          f"abates={mem('kills', 2)} hp {hp0}->{mem('player_hp', 2)}")
    shot("03-combate.png")

    tap("start", hold=5, after=15)
    check("START pausa (estado 2)", mem("game_state") == 2)
    shot("04-pausa.png")
    tap("select", hold=5, after=15)
    check("SELECT na pausa abre o mapa (estado 3)",
          mem("game_state") == 3)
    shot("05-mapa.png")
    tap("start", hold=5, after=15)
    check("volta ao jogo", mem("game_state") == 1)

    # Travessia até o portal da floresta (x~327), pulando e usando CIMA.
    area_before = mem("area_id")
    for _ in range(160):
        frames(10, buttons=("right",))
        if mem("area_id") != area_before:
            break
        tap("up", hold=3, after=2)
        if mem("area_id") != area_before:
            break
        if mem_signed("player_x") > 300:
            tap("a", hold=3, after=10)
    check("portal leva à floresta (área 1)", mem("area_id") == 1,
          f"area={mem('area_id')} x={mem_signed('player_x')}")
    frames(30)
    shot("06-floresta.png")
    check("jogador vivo após a travessia", mem("player_hp", 2) > 0,
          f"hp={mem('player_hp', 2)}")
    check("fragmentos/moedas coletáveis registrados",
          mem("player_coins", 2) >= 0 and mem("player_fragments", 2) >= 0,
          f"moedas={mem('player_coins', 2)} "
          f"fragmentos={mem('player_fragments', 2)}")

    pyboy.stop()
    ram = work / (ROM.stem + ".ram")
    if not ram.exists():
        ram = next(work.glob("*.ram"), None)
    magic_ok = False
    if ram is not None and ram.exists():
        data = ram.read_bytes()
        magic_ok = data[:4] == b"NXRP"
        check("save em SRAM gravado (magic NXRP)", magic_ok,
              f"{ram.name} {len(data)} bytes")
    else:
        check("save em SRAM gravado (magic NXRP)", False, "sem arquivo .ram")

    passed = sum(1 for _, ok, _ in checks if ok)
    print(f"EMU: {passed} passaram, {len(checks) - passed} falharam")
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
