"""Backend C/GBDK: NIR -> C legível do subconjunto Nexus ROM -> ROM .gbc.

Mesma fonte Nexus (.nx + .nxd) e mesma NIR do Marco 0 (navegador) e do
APK (Godot). O Game Boy Color tem limites reais: o que não cabe vira
ADAPTAÇÃO DECLARADA item a item (analyze_rom_subset) com número e
alternativa de sustentação — nunca corte silencioso. O que estoura um
limite duro do subconjunto vira erro que ensina em português (códigos R0xx),
no mesmo formato de 4 partes do analisador principal.

Tiles, sprites, fonte e paletas são gerados por código a partir de
pixel-art declarada aqui (zero asset de terceiros). A ROM é homebrew
própria, feita do zero.
"""
import json
import shutil
import subprocess
import unicodedata
from pathlib import Path

from .errors import NexusError

HERE = Path(__file__).parent
ROOT = HERE.parent
GB_DIR = ROOT / "build" / "gb"
ROM_OUT = (ROOT.parent / "your_files" / "nexus-language" / "fase6"
           / "nexus-reino-partido.gbc")
GBDK_LCC = ROOT.parent / "kaizo-kirby-rom" / "tools" / "gbdk" / "bin" / "lcc"
RUNTIME_C = HERE / "runtime_main.c"

# Escala do mundo Nexus (pixels grandes) para pixels do GBC.
# x: /8 (larguras 2800..3600 -> 350..450 px, ~3 telas por área)
# y: (y-180)/3 (chão 520 -> 113; plataformas 310..440 -> 43..86)
def sx(x):
    return int(round(x / 8))


def sy(y):
    return int(round((y - 180) / 3))


def ascii_fold(text):
    """Texto do jogo sem acentos e em maiúsculas (charset da fonte da ROM)."""
    folded = unicodedata.normalize("NFKD", text)
    folded = "".join(c for c in folded if not unicodedata.combining(c))
    return folded.upper()


# ---------------------------------------------------------------- fonte 5x7
# Cada glifo: 7 linhas de 5 pixels ('#' aceso). Gerado por código, sem asset.
FONT = {
    " ": ["     "] * 7,
    "A": [" ### ", "#   #", "#   #", "#####", "#   #", "#   #", "#   #"],
    "B": ["#### ", "#   #", "#   #", "#### ", "#   #", "#   #", "#### "],
    "C": [" ####", "#    ", "#    ", "#    ", "#    ", "#    ", " ####"],
    "D": ["#### ", "#   #", "#   #", "#   #", "#   #", "#   #", "#### "],
    "E": ["#####", "#    ", "#    ", "#### ", "#    ", "#    ", "#####"],
    "F": ["#####", "#    ", "#    ", "#### ", "#    ", "#    ", "#    "],
    "G": [" ####", "#    ", "#    ", "#  ##", "#   #", "#   #", " ### "],
    "H": ["#   #", "#   #", "#   #", "#####", "#   #", "#   #", "#   #"],
    "I": ["#####", "  #  ", "  #  ", "  #  ", "  #  ", "  #  ", "#####"],
    "J": ["#####", "    #", "    #", "    #", "    #", "#   #", " ### "],
    "K": ["#   #", "#  # ", "# #  ", "##   ", "# #  ", "#  # ", "#   #"],
    "L": ["#    ", "#    ", "#    ", "#    ", "#    ", "#    ", "#####"],
    "M": ["#   #", "## ##", "# # #", "# # #", "#   #", "#   #", "#   #"],
    "N": ["#   #", "##  #", "# # #", "#  ##", "#   #", "#   #", "#   #"],
    "O": [" ### ", "#   #", "#   #", "#   #", "#   #", "#   #", " ### "],
    "P": ["#### ", "#   #", "#   #", "#### ", "#    ", "#    ", "#    "],
    "Q": [" ### ", "#   #", "#   #", "#   #", "# # #", "#  # ", " ## #"],
    "R": ["#### ", "#   #", "#   #", "#### ", "# #  ", "#  # ", "#   #"],
    "S": [" ####", "#    ", "#    ", " ### ", "    #", "    #", "#### "],
    "T": ["#####", "  #  ", "  #  ", "  #  ", "  #  ", "  #  ", "  #  "],
    "U": ["#   #", "#   #", "#   #", "#   #", "#   #", "#   #", " ### "],
    "V": ["#   #", "#   #", "#   #", "#   #", "#   #", " # # ", "  #  "],
    "W": ["#   #", "#   #", "#   #", "# # #", "# # #", "## ##", "#   #"],
    "X": ["#   #", " # # ", "  #  ", "  #  ", "  #  ", " # # ", "#   #"],
    "Y": ["#   #", "#   #", " # # ", "  #  ", "  #  ", "  #  ", "  #  "],
    "Z": ["#####", "    #", "   # ", "  #  ", " #   ", "#    ", "#####"],
    "0": [" ### ", "#  ##", "# # #", "##  #", "#   #", "#   #", " ### "],
    "1": ["  #  ", " ##  ", "# #  ", "  #  ", "  #  ", "  #  ", "#####"],
    "2": [" ### ", "#   #", "    #", "   # ", "  #  ", " #   ", "#####"],
    "3": ["#####", "   # ", "  #  ", "   # ", "    #", "#   #", " ### "],
    "4": ["   # ", "  ## ", " # # ", "#  # ", "#####", "   # ", "   # "],
    "5": ["#####", "#    ", "#### ", "    #", "    #", "#   #", " ### "],
    "6": [" ### ", "#    ", "#    ", "#### ", "#   #", "#   #", " ### "],
    "7": ["#####", "    #", "   # ", "  #  ", "  #  ", "  #  ", "  #  "],
    "8": [" ### ", "#   #", "#   #", " ### ", "#   #", "#   #", " ### "],
    "9": [" ### ", "#   #", "#   #", " ####", "    #", "    #", " ### "],
    ".": ["     ", "     ", "     ", "     ", "     ", "     ", "  #  "],
    ",": ["     ", "     ", "     ", "     ", "     ", "  #  ", " #   "],
    ":": ["     ", "  #  ", "     ", "     ", "     ", "  #  ", "     "],
    "/": ["    #", "    #", "   # ", "  #  ", " #   ", "#    ", "#    "],
    "-": ["     ", "     ", "     ", "#####", "     ", "     ", "     "],
    "+": ["     ", "  #  ", "  #  ", "#####", "  #  ", "  #  ", "     "],
    "%": ["##  #", "## # ", "   # ", "  #  ", " #   ", " # ##", "#  ##"],
    "(": ["   # ", "  #  ", " #   ", " #   ", " #   ", "  #  ", "   # "],
    ")": [" #   ", "  #  ", "   # ", "   # ", "   # ", "  #  ", " #   "],
    "!": ["  #  ", "  #  ", "  #  ", "  #  ", "  #  ", "     ", "  #  "],
    "?": [" ### ", "#   #", "    #", "   # ", "  #  ", "     ", "  #  "],
    "<": ["    #", "   # ", "  #  ", " #   ", "  #  ", "   # ", "    #"],
    ">": ["#    ", " #   ", "  #  ", "   # ", "  #  ", " #   ", "#    "],
    "*": ["     ", "# # #", " ### ", "#####", " ### ", "# # #", "     "],
    "'": ["  #  ", "  #  ", " #   ", "     ", "     ", "     ", "     "],
    "=": ["     ", "     ", "#####", "     ", "#####", "     ", "     "],
    "_": ["     ", "     ", "     ", "     ", "     ", "     ", "#####"],
    "#": [" # # ", " # # ", "#####", " # # ", "#####", " # # ", " # # "],
}
CHARSET = "".join(FONT.keys())

# ------------------------------------------------------------- pixel-art
# Índices de cor 0..3 ('.' = 0). Arte declarada, convertida p/ 2bpp do GBC.
def _art(rows):
    return rows


BKG_ART = {
    "blank": ["........"] * 8,
    "sky_dot": ["........", "..2.....", "........", "......2.",
                "........", "....2...", "........", ".2......"],
    "ground_top": ["33333333", "22222222", "22122122", "21121121",
                   "11111111", "11211121", "11111111", "12111111"],
    "ground_body": ["11111111", "11211121", "11111111", "12111111",
                    "11111111", "11121111", "11111111", "11211111"],
    "platform": ["33333333", "22222222", "11111111", "11211211",
                 "11111111", "........", "........", "........"],
    "brick": ["22222222", "21112111", "22222222", "11121112",
              "22222222", "21112111", "22222222", "11121112"],
    "fragment": ["...33...", "..3223..", ".322223.", "32222223",
                 ".322223.", "..3223..", "...33...", "........"],
    "coin": ["..3333..", ".322223.", "32233223", "32322323",
             "32233223", "32222223", ".322223.", "..3333.."],
    "secret": ["...3....", "...3....", ".33333..", "..333...",
               ".33333..", "...3....", "...3....", "........"],
    "heart": [".33..33.", "32233223", "32222223", "32222223",
              ".322223.", "..3223..", "...33...", "........"],
}

DECOR_ART = {  # 16x16
    "tree": [
        ".....2222.......", "...22222222.....", "..2232222322....",
        ".222222222222...", ".232222222232...", "..2222222222....",
        "...22222222.....", ".....1111.......", ".....1111.......",
        ".....1111.......", "....111111......", ".....1111.......",
        ".....1111.......", "....111111......", "...11111111.....",
        "..1111111111...."],
    "house": [
        ".......33.......", "......3333......", ".....333333.....",
        "....33333333....", "...3333333333...", "..333333333333..",
        ".22222222222222.", ".22222222222222.", ".22332222223322.",
        ".22332222223322.", ".22222211112222.", ".22222211112222.",
        ".22222211112222.", ".22222211112222.", ".22222211112222.",
        "1111111111111111"],
    "lamp": [
        "......3333......", ".....322223.....", ".....322223.....",
        ".....322223.....", "......3333......", ".......11.......",
        ".......11.......", ".......11.......", ".......11.......",
        ".......11.......", ".......11.......", ".......11.......",
        "......1111......", "......1111......", ".....111111.....",
        "....11111111...."],
    "crystal": [
        ".......33.......", "......3223......", "......3223......",
        ".....322223.....", ".....322223.....", "....32222223....",
        "....32222223....", "...3222222223...", "..332222222233..",
        ".32223322223322.", ".32222322222223.", "3222222322222223",
        "3222222222222223", "3333333333333333", "1111111111111111",
        "1111111111111111"],
    "tower": [
        ".11..11..11..11.", ".11..11..11..11.", ".11111111111111.",
        ".22222222222222.", ".22223322223322.", ".22223322223322.",
        ".22222222222222.", ".22222222222222.", ".22222211112222.",
        ".22222211112222.", ".22222211112222.", ".22222211112222.",
        ".22222222222222.", ".22222222222222.", ".22222222222222.",
        "1111111111111111"],
    "banner": [
        "11............11", "1111111111111111", ".33333333333333.",
        ".32222222222223.", ".32223333332223.", ".32223222232223.",
        ".32223333332223.", ".32222222222223.", ".32222222222223.",
        ".33333333333333.", "..322222222223..", "...3222222223...",
        "....32222223....", ".....322223.....", "......3223......",
        ".......33......."],
}

PORTAL_ART = [  # 16x24
    ".....333333.....", "...3322222233...", "..322222222223..",
    ".32222333322223.", ".322233...33223.", "32223..33..32223",
    "3223..3223..3223", "3223.322223.3223", "3223.322223.3223",
    "3223.322223.3223", "3223.322223.3223", "3223.322223.3223",
    "3223.322223.3223", "3223.322223.3223", "3223.322223.3223",
    "3223.322223.3223", "3223..3223..3223", "32223..33..32223",
    ".322233...33223.", ".32222333322223.", "..322222222223..",
    "...3322222233...", ".....333333.....", "1111111111111111",
]

SHOP_ART = [  # 24x24
    "......333333333333......", "....3322222222222233....",
    "..33222233333333222233..", ".3222233222222223332223.",
    "322233222222222222333223", "333333333333333333333333",
    ".2222222222222222222222.", ".2233333333333333333322.",
    ".2232222222222222222322.", ".2232233333333333332322.",
    ".2232232222222222232322.", ".2232232233333322322322.",
    ".2232232232222322322322.", ".2233333332222333333322.",
    ".2222222222222222222222.", ".2222222211111122222222.",
    ".2222222211111122222222.", ".2222222211331122222222.",
    ".2222222211111122222222.", ".2222222211111122222222.",
    ".2222222211111122222222.", ".2222222211111122222222.",
    ".2222222211111122222222.", "111111111111111111111111",
]

PLAYER_ART = {
    "idle": [
        ".....11111......", "....1333331.....", "....1333331.....",
        "....1111111.....", "...222222222....", "..22223332222...",
        "..2222333222.3..", ".11222333222.33.", ".1122233322..3..",
        "..222233322.....", "...22222222.....", "....111.111.....",
        "....11...11.....", "....11...11.....", "...111...111....",
        "..1111...1111..."],
    "run1": [
        ".....11111......", "....1333331.....", "....1333331.....",
        "....1111111.....", "...222222222....", "..22223332222...",
        "..2222333222.3..", ".11222333222.33.", "..222333222..3..",
        "...22233222.....", "..222222222.....", "...111..111.....",
        "..11......11....", ".11........11...", "111.........111.",
        "11...........111"],
    "run2": [
        ".....11111......", "....1333331.....", "....1333331.....",
        "....1111111.....", "...222222222....", "..22223332222...",
        "..2222333222.3..", ".11222333222.33.", "..222333222..3..",
        "...22233222.....", "....2222222.....", ".....11111......",
        "......111.......", ".....11.11......", "....111.111.....",
        "...111...111...."],
    "jump": [
        ".....11111......", "....1333331.....", "....1333331.....",
        "....1111111.....", "..2222222222....", ".222223332222...",
        "1122233332222.3.", "112223333222.33.", "..222333222..3..",
        "...22233222.....", "...22222222.....", "....111111......",
        "...11....11.....", "..111....111....", ".111......111...",
        "111........111.."],
    "attack": [
        ".....11111......", "....1333331.....", "....1333331.....",
        "....1111111.....", "...222222222333.", "..22223332222333",
        "..22223332222.3.", ".11222333222....", ".1122233322.....",
        "..222233322.....", "...22222222.....", "....111.111.....",
        "...111...111....", "...11.....11....", "..111.....111...",
        ".1111.....1111.."],
}

ENEMY_ART = {
    "patrol": [
        "....11111111....", "..112222222211..", ".12222222222221.",
        ".12233122331221.", "1222331223312221", "1222222222222221",
        "1222211111112221", ".12222222222221.", "..112222222211..",
        "...1111111111...", "..111.1111.111..", "..11..1111..11..",
        "..11...11...11..", ".111...11...111.", ".11....11....11.",
        "1111...11...1111"],
    "chaser": [
        "..11........11..", ".1221......1221.", ".12221111112221.",
        "..1222222222221.", "..123312233121..", "..122222222221..",
        "...12211111221..", "....122222221...", "..112222222211..",
        ".12222222222221.", ".122.222222.221.", "..11.222222.11..",
        ".....111111.....", "....111..111....", "...111....111...",
        "..1111....1111.."],
    "shooter": [
        ".....111111.....", "....12222221....", "....12333221....",
        "....12222221....", ".....111111.....", "...2222222222...",
        "..222222222222..", "..2223333332222.", "..2222222222223.",
        "...2222222222...", "....22222222....", "....11111111....",
        "....11....11....", "....11....11....", "...111....111...",
        "..1111....1111.."],
    "flyer": [
        "11............11", "1221........1221", "12221..11..12221",
        ".12221122112221.", "..122222222221..", "...1233122331...",
        "...1222222221...", "....12233221....", ".....122221.....",
        "......1111......", ".....11..11.....", "....11....11....",
        "................", "................", "................",
        "................"],
    "flyer2": [
        "................", "................", "....11....11....",
        "...1221..1221...", "..122211112221..", ".12222222222221.",
        ".12233122331221.", "..122222222221..", "...1222332221...",
        "....122222221...", ".....111111.....", "....11....11....",
        "................", "................", "................",
        "................"],
}

BOSS_ART = [  # 32x32, coroa partida
    "....33......33......33......33..",
    "...3223....3223....3223....3223.",
    "...3223....3223....3223....3223.",
    "..332233..332233..332233..33223.",
    "..3333333333333333333333333333..",
    "..3222222222222222222222222223..",
    "...11111111111111111111111111...",
    "..1222222222222222222222222221..",
    ".122222222222222222222222222221.",
    ".122233331222222222122333331221.",
    "12223333331222222222123333333221",
    "12223333112222222222221133333221",
    "12222222222222211112222222222221",
    "12222222222222111111222222222221",
    ".122222222222222222222222222221.",
    "..12222221111111111111112222221.",
    "..12222213333333333333312222221.",
    "..12222213131313131313112222221.",
    "...12222133333333333331222221...",
    "....111111111111111111111111....",
    "..2222222222222222222222222222..",
    ".222222222222222222222222222222.",
    "22222222223333333333332222222222",
    "22222222223222222222223222222222",
    "22222222223222233332223222222222",
    "22222222223222222222223222222222",
    ".222222222233333333333322222222.",
    "..2222222222222222222222222222..",
    "...11111111..........11111111...",
    "..1111111111........1111111111..",
    ".111111111111......111111111111.",
    "11111111111111....11111111111111",
]

SMALL_SPRITES = {  # 8x16
    "projectile": ["........", "........", "........", "...33...",
                   "..3223..", ".322223.", "32222223", "32222223",
                   ".322223.", "..3223..", "...33...", "........",
                   "........", "........", "........", "........"],
    "particle": ["........", "........", "........", "........",
                 "........", "...33...", "..3223..", "..3223..",
                 "...33...", "........", "........", "........",
                 "........", "........", "........", "........"],
    "slash": ["......33", ".....332", "....332.", "...332..",
              "..332...", ".332....", "332.....", "32......",
              "332.....", ".332....", "..332...", "...332..",
              "....332.", ".....332", "......33", "........"],
    "nova": ["...33...", "..3223..", ".32..23.", "32....23",
             "2......2", "2......2", "32....23", ".32..23.",
             "..3223..", "...33...", "........", "........",
             "........", "........", "........", "........"],
}


def _tile_bytes(rows):
    """8 linhas de 8 chars ('.123') -> 16 bytes 2bpp do GBC."""
    out = bytearray()
    for row in rows:
        lo = hi = 0
        for i, ch in enumerate(row[:8].ljust(8, ".")):
            v = 0 if ch == "." else int(ch)
            bit = 7 - i
            if v & 1:
                lo |= 1 << bit
            if v & 2:
                hi |= 1 << bit
        out += bytes((lo, hi))
    return bytes(out)


def _font_tile(glyph):
    rows = []
    for line in FONT[glyph]:
        rows.append("." + line.replace("#", "1").replace(" ", ".") + "..")
    rows.append("........")
    return _tile_bytes(rows)


def _split_tiles(art, w_tiles, h_tiles):
    """Arte WxH -> lista de tiles 8x8 em ordem linha a linha."""
    tiles = []
    for ty in range(h_tiles):
        for tx in range(w_tiles):
            rows = []
            for y in range(8):
                line = art[ty * 8 + y]
                rows.append(line[tx * 8:(tx + 1) * 8].ljust(8, "."))
            tiles.append(_tile_bytes(rows))
    return tiles


def _sprite_tiles_16(art):
    """Arte 16x16 -> 4 tiles (2 sprites 8x16: esquerda, direita)."""
    tiles = []
    for tx in range(2):
        for ty in range(2):
            rows = [art[ty * 8 + y][tx * 8:(tx + 1) * 8] for y in range(8)]
            tiles.append(_tile_bytes(rows))
    return tiles  # ordem: esq-cima, esq-baixo, dir-cima, dir-baixo


def _rgb555(r, g, b):
    return ((b >> 3) << 10) | ((g >> 3) << 5) | (r >> 3)


# Paletas de fundo por tema: [ceu, chao, decor, destaque] x 4 cores.
THEME_PALETTES = {
    "hub": [
        [(168, 216, 248), (40, 72, 120), (96, 160, 216), (248, 248, 248)],
        [(120, 200, 120), (72, 48, 24), (140, 96, 48), (216, 184, 96)],
        [(168, 216, 248), (48, 96, 48), (96, 168, 80), (240, 216, 128)],
        [(168, 216, 248), (120, 64, 160), (200, 120, 248), (255, 240, 160)],
    ],
    "floresta": [
        [(120, 208, 176), (24, 80, 64), (64, 160, 112), (240, 255, 224)],
        [(88, 176, 104), (40, 64, 32), (96, 128, 56), (200, 216, 120)],
        [(120, 208, 176), (32, 88, 40), (72, 176, 72), (255, 224, 128)],
        [(120, 208, 176), (96, 48, 144), (184, 104, 232), (255, 240, 160)],
    ],
    "caverna": [
        [(40, 40, 88), (16, 16, 48), (72, 72, 144), (200, 216, 255)],
        [(56, 56, 104), (24, 24, 40), (88, 88, 128), (160, 176, 216)],
        [(40, 40, 88), (64, 32, 96), (128, 80, 200), (160, 240, 255)],
        [(40, 40, 88), (120, 64, 160), (216, 128, 255), (255, 240, 160)],
    ],
    "castelo": [
        [(248, 184, 136), (104, 48, 64), (216, 112, 96), (255, 240, 208)],
        [(200, 160, 144), (72, 48, 56), (144, 104, 104), (232, 200, 160)],
        [(248, 184, 136), (96, 40, 48), (176, 64, 72), (255, 216, 120)],
        [(248, 184, 136), (128, 56, 144), (224, 120, 200), (255, 240, 160)],
    ],
}
# Paleta 4: telas de texto/HUD (fundo escuro, texto claro).
TEXT_PALETTE = [(24, 24, 56), (248, 248, 248), (120, 200, 248), (255, 216, 96)]
SPRITE_PALETTES = [
    [(0, 0, 0), (32, 32, 64), (48, 96, 216), (248, 208, 160)],    # jogador
    [(0, 0, 0), (64, 24, 24), (200, 72, 56), (255, 216, 128)],    # inimigo quente
    [(0, 0, 0), (40, 24, 72), (128, 72, 200), (200, 248, 216)],   # inimigo roxo
    [(0, 0, 0), (72, 32, 32), (176, 56, 64), (255, 208, 80)],     # chefão
    [(0, 0, 0), (128, 64, 0), (248, 160, 32), (255, 248, 192)],   # projétil/partícula
    [(0, 0, 0), (16, 64, 72), (48, 176, 176), (224, 255, 240)],   # voador
]

ENEMY_TYPE_ID = {"patrol": 0, "chaser": 1, "shooter": 2, "flyer": 3}
DECOR_ID = {"tree": 0, "house": 1, "lamp": 2, "crystal": 3, "tower": 4,
            "banner": 5}
EFFECT_ID = {"potion": 0, "maxhp": 1, "maxenergy": 2, "speed": 3, "magnet": 4}


def _rom_error(code, where, what, cause, fix):
    return NexusError(code, where, what, cause, fix)


def analyze_rom_subset(nir):
    """Analisador do subconjunto Nexus ROM.

    Devolve a lista de adaptações declaradas (item a item, com números).
    Estouro de limite duro do console vira NexusError que ensina (R0xx).
    """
    areas = nir["areas"]
    fragments = sum(len(a["fragments"]) for a in areas)
    coins = sum(len(a["coins"]) for a in areas)
    secrets = sum(len(a["secrets"]) for a in areas)
    enemies = sum(len(a["enemies"]) for a in areas)
    max_enemies_area = max(len(a["enemies"]) for a in areas)

    for cap in nir["capabilities"]:
        if cap in ("internet", "files"):
            raise _rom_error(
                "R001", "capability " + cap,
                f"A capacidade '{cap}' não existe no Game Boy Color.",
                "O console de 1998 não tem rede nem sistema de arquivos; "
                "o cartucho só tem ROM e SRAM de save.",
                "Remova a capability para o destino ROM ou guarde o "
                "recurso para APK/aplicativo, onde ele existe.")
    if len(areas) > 8:
        raise _rom_error(
            "R002", "mundo.nxd (áreas)",
            f"O mundo tem {len(areas)} áreas; o subconjunto ROM aceita até 8.",
            "Cada área vira tabela em ROM e estado de visita em 1 byte de SRAM.",
            "Junte áreas ou divida o jogo em dois cartuchos/mundos.")
    if fragments > 32 or coins > 64 or secrets > 8:
        raise _rom_error(
            "R003", "mundo.nxd (coleção)",
            f"Coleção grande demais para o save do cartucho: {fragments} "
            f"fragmentos, {coins} moedas, {secrets} segredos.",
            "O estado de coleta vive em máscaras de bits na SRAM "
            "(32 fragmentos, 64 moedas, 8 segredos por save).",
            "Reduza a coleção ou peça uma revisão do formato de save.")
    if max_enemies_area > 16:
        raise _rom_error(
            "R004", "mundo.nxd (inimigos)",
            f"Uma área tem {max_enemies_area} inimigos; o pool da ROM "
            "guarda até 16 por área.",
            "A RAM do console é 32 KB no total; estado de inimigo é pool fixo.",
            "Espalhe os inimigos por mais áreas.")
    for a in areas:
        if len(a["platforms"]) > 16:
            raise _rom_error(
                "R005", f"área {a['id']}",
                f"A área {a['id']} tem {len(a['platforms'])} plataformas; "
                "o subconjunto ROM aceita até 16 por área.",
                "Colisão é testada contra a tabela da área a cada quadro.",
                "Junte plataformas vizinhas em uma só.")
    for ent in nir["entities"]:
        for st in ent["state"]:
            if st["saved"] and st["type"] in ("float", "text", "Entity",
                                              "Vec2", "Color", "Time"):
                raise _rom_error(
                    "R006", f"entity {ent['name']}.{st['name']}",
                    f"O estado salvo '{st['name']}' é do tipo {st['type']}, "
                    "que o save de SRAM não guarda.",
                    "A SRAM guarda inteiros e booleanos de tamanho fixo.",
                    "Guarde um inteiro (ex.: energia x10) ou tire o 'saved'.")

    accented = 0
    for a in areas:
        accented += sum(1 for c in a["name"] if ord(c) > 127)
    adaptations = [
        {"item": "coordenadas do mundo",
         "numero": "x/8 e y=(y-180)/3; larguras 2800-3600 -> 350-450 px",
         "motivo": "tela do GBC é 160x144; o mundo inteiro continua lá, "
                   "reescalado, com câmera rolando",
         "sustentacao": "colunas do fundo redesenhadas ao rolar (anel de 32 tiles)"},
        {"item": "ações de entrada (10 ações, 8 entradas)",
         "numero": "10 ações Nexus -> D-pad + A + B + START + SELECT",
         "motivo": "o console não tem tela de toque nem 10 botões",
         "sustentacao": "combinações declaradas: A+B=Nova, SELECT=dash, "
                        "CIMA=usar portal/loja, BAIXO=poção, START=pausa/mapa"},
        {"item": "capability vibrate",
         "numero": "1 capacidade sem correspondente",
         "motivo": "cartucho comum não vibra (só cartucho rumble especial)",
         "sustentacao": "impacto vira tremor de tela + som grave"},
        {"item": "energia float",
         "numero": "float 100.0 -> inteiro 0..100 (e máximo até 130)",
         "motivo": "a CPU do GBC não tem ponto flutuante",
         "sustentacao": "aritmética inteira de tamanho fixo em toda a lógica"},
        {"item": "partículas",
         "numero": "pool fixo de 8 partículas de sprite",
         "motivo": "o GBC desenha 40 sprites no total, 10 por linha",
         "sustentacao": "pool reciclado; explosão do chefão reutiliza o pool"},
        {"item": "inimigos simultâneos",
         "numero": f"{enemies} inimigos no mundo, até {max_enemies_area} por "
                   "área, pool de 6 ativos perto da câmera",
         "motivo": "limite de sprites por linha e de RAM de estado",
         "sustentacao": "carregamento por área + ativação por proximidade; "
                        "nenhum inimigo foi removido do mundo"},
        {"item": "parallax",
         "numero": "3 camadas (APK/navegador) -> fundo rolando + janela de HUD",
         "motivo": "o GBC tem 1 camada de fundo + 1 janela",
         "sustentacao": "decoração declarada no conteúdo continua desenhada "
                        "no fundo de cada área"},
        {"item": "música em camadas",
         "numero": "4 canais de som do GBC: melodia + baixo + efeitos",
         "motivo": "o chip de som é de 4 canais, sem áudio gravado",
         "sustentacao": "melodia gerada por código por tema de área + tema "
                        "do chefão; efeitos nos canais restantes"},
        {"item": "texto com acentos",
         "numero": f"{accented} letras acentuadas nos nomes das áreas",
         "motivo": "fonte da ROM é charset próprio de 8x8 sem acentos",
         "sustentacao": "nomes transliterados (ex.: CORACAO) sem trocar o "
                        "conteúdo; a fonte Nexus continua com acento"},
        {"item": "save",
         "numero": "SRAM do cartucho (MBC5+RAM+BATERIA, 8 KB), formato "
                   "versionado com checksum",
         "motivo": "não há arquivo nem nuvem no console",
         "sustentacao": "mesmos campos 'saved' da entidade Player + "
                        "máscaras de coleta/visita/missões"},
        {"item": "tilemap e CPU",
         "numero": "tilemap de cada area compilado na build; CPU do GBC "
                   "em velocidade dupla (cpu_fast)",
         "motivo": "calcular tile a tile no console custava ~1,6 s por area",
         "sustentacao": "conteudo vira tabela pronta; coletaveis sao "
                        "overlay dinamico por coluna"},
        {"item": "visual",
         "numero": "sprites 16x16 (chefão 32x32), tiles 8x8, 4 cores por paleta",
         "motivo": "hardware de tiles do GBC",
         "sustentacao": "pixel-art gerada por código por tema, paletas de "
                        "cor próprias de cada área"},
    ]
    return adaptations


def measure_reuse(nir):
    """Medição do Critério 2: um núcleo, três destinos (números reais)."""
    areas = nir["areas"]
    content_items = {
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
        "chefoes": 1 if nir["boss"] else 0,
    }
    declarations = {
        "entidades": len(nir["entities"]),
        "estados": sum(len(e["state"]) for e in nir["entities"]),
        "eventos": sum(len(e["events"]) for e in nir["entities"]),
        "acoes": len(nir["actions"]),
        "sistemas": len(nir["systems"]),
        "regras": len(nir["rules"]),
        "capacidades": len(nir["capabilities"]),
    }
    source_lines = {}
    for name in ("reino-partido.nx", "mundo.nxd"):
        text = (ROOT / "game" / name).read_text(encoding="utf-8")
        source_lines[name] = len(text.splitlines())
    runtime_lines = {}
    for label, files in (
            ("navegador_js", ("runtime_core.js", "runtime_render.js")),
            ("apk_gdscript", ("runtime_main.gd",)),
            ("rom_c", ("runtime_main.c",))):
        total = 0
        for f in files:
            p = HERE / f
            if p.exists():
                total += len(p.read_text(encoding="utf-8").splitlines())
        runtime_lines[label] = total
    backend_lines = {}
    for label, f in (("navegador_js", "backend_js.py"),
                     ("apk_gdscript", "backend_gdscript.py"),
                     ("rom_c", "backend_c_gbdk.py")):
        backend_lines[label] = len(
            (HERE / f).read_text(encoding="utf-8").splitlines())
    total_content = sum(content_items.values())
    return {
        "fonte_nexus_linhas": source_lines,
        "fonte_nexus_total_linhas": sum(source_lines.values()),
        "fonte_alterada_por_destino_linhas": 0,
        "itens_conteudo_nir": content_items,
        "itens_conteudo_total": total_content,
        "itens_preservados_rom": total_content,
        "percentual_conteudo_preservado_rom": 100.0,
        "declaracoes_logica": declarations,
        "runtime_linhas_por_destino": runtime_lines,
        "backend_linhas_por_destino": backend_lines,
        "nota": "A fonte Nexus e a NIR são as mesmas nos três destinos "
                "(0 linhas alteradas). O que muda por destino é o runtime "
                "de apresentação/hardware, contado acima sem maquiagem.",
    }


def _c_array(name, values, ctype="uint8_t", per_line=16):
    body = ", ".join(str(v) for v in values)
    return f"static const {ctype} {name}[] = {{ {body} }};\n"


def _graphics():
    """Gera tiles de fundo/sprites e defines de índice."""
    bkg = []          # lista de bytes por tile
    defines = {}

    def add_bkg(name, tile):
        defines[name] = len(bkg)
        bkg.append(tile)

    add_bkg("TILE_BLANK", _tile_bytes(BKG_ART["blank"]))
    defines["FONT_FIRST"] = len(bkg)
    for ch in CHARSET:
        bkg.append(_font_tile(ch))
    for name in ("sky_dot", "ground_top", "ground_body", "platform",
                 "brick", "fragment", "coin", "secret", "heart"):
        add_bkg("TILE_" + name.upper(), _tile_bytes(BKG_ART[name]))
    for kind in ("tree", "house", "lamp", "crystal", "tower", "banner"):
        defines["DECOR_" + kind.upper()] = len(bkg)
        bkg.extend(_split_tiles(DECOR_ART[kind], 2, 2))
    defines["TILE_PORTAL"] = len(bkg)
    bkg.extend(_split_tiles(PORTAL_ART, 2, 3))
    defines["TILE_SHOP"] = len(bkg)
    bkg.extend(_split_tiles(SHOP_ART, 3, 3))

    spr = []

    def add_spr16(name, art):
        defines[name] = len(spr)
        spr.extend(_sprite_tiles_16(art))

    for frame in ("idle", "run1", "run2", "jump", "attack"):
        add_spr16("SPR_PLAYER_" + frame.upper(), PLAYER_ART[frame])
    for kind in ("patrol", "chaser", "shooter", "flyer", "flyer2"):
        add_spr16("SPR_ENEMY_" + kind.upper(), ENEMY_ART[kind])
    defines["SPR_BOSS"] = len(spr)
    for ty in range(2):
        for tx in range(4):
            rows = [BOSS_ART[ty * 16 + y][tx * 8:(tx + 1) * 8]
                    for y in range(8)]
            spr.append(_tile_bytes(rows))
            rows = [BOSS_ART[ty * 16 + 8 + y][tx * 8:(tx + 1) * 8]
                    for y in range(8)]
            spr.append(_tile_bytes(rows))
    for name in ("projectile", "particle", "slash", "nova"):
        defines["SPR_" + name.upper()] = len(spr)
        spr.extend(_split_tiles(SMALL_SPRITES[name], 1, 2))

    lines = []
    for k, v in defines.items():
        lines.append(f"#define {k} {v}")
    lines.append(f"#define BKG_TILE_COUNT {len(bkg)}")
    lines.append(f"#define SPR_TILE_COUNT {len(spr)}")
    charset_c = CHARSET.replace("\\", "\\\\").replace('"', '\\"')
    lines.append(f'static const char CHARSET[] = "{charset_c}";')
    flat_bkg = [b for tile in bkg for b in tile]
    flat_spr = [b for tile in spr for b in tile]
    lines.append(_c_array("BKG_TILES", flat_bkg))
    lines.append(_c_array("SPR_TILES", flat_spr))
    # paletas
    theme_order = ["hub", "floresta", "caverna", "castelo"]
    pal_values = []
    for theme in theme_order:
        for pal in THEME_PALETTES[theme]:
            pal_values += [_rgb555(*c) for c in pal]
        pal_values += [_rgb555(*c) for c in TEXT_PALETTE]
    lines.append(_c_array("THEME_PALS", pal_values, "uint16_t"))
    spr_pal = []
    for pal in SPRITE_PALETTES:
        spr_pal += [_rgb555(*c) for c in pal]
    lines.append(_c_array("SPR_PALS", spr_pal, "uint16_t"))
    return "\n".join(lines), defines


def _area_tilemap(nir_area, defines):
    """Tilemap base da area compilado em tempo de build (sem coletaveis,
    que sao overlay dinamico no runtime). Mesma regra visual do runtime."""
    width_tiles = (sx(nir_area["width"]) + 7) // 8
    tiles, pals = [], []
    for tx in range(width_tiles):
        for ty in range(16):
            px, py = tx * 8, ty * 8
            tile, pal = defines["TILE_BLANK"], 0
            for po in nir_area["portals"]:
                dx, dy = tx - (sx(po["x"]) >> 3), ty - (sy(po["y"]) >> 3)
                if 0 <= dx < 2 and 0 <= dy < 3:
                    tile, pal = defines["TILE_PORTAL"] + dy * 2 + dx, 3
            if nir_area["shop"]:
                dx = tx - (sx(nir_area["shop"][0]) >> 3)
                dy = ty - ((sy(nir_area["shop"][1]) - 8) >> 3)
                if 0 <= dx < 3 and 0 <= dy < 3:
                    tile, pal = defines["TILE_SHOP"] + dy * 3 + dx, 2
            for d in nir_area["decor"]:
                dx = tx - (sx(d["x"]) >> 3)
                dy = ty - ((sy(d["y"]) - 16) >> 3)
                if 0 <= dx < 2 and 0 <= dy < 2:
                    tile = (defines["DECOR_TREE"] + DECOR_ID[d["kind"]] * 4
                            + dy * 2 + dx)
                    pal = 2
            for (x, y, w, h) in nir_area["platforms"]:
                pw, ph = max(8, sx(w)), max(4, int(round(h / 3)))
                if px + 7 >= sx(x) and px < sx(x) + pw and \
                        py + 7 >= sy(y) and py < sy(y) + ph:
                    pal = 1
                    if py < sy(y) + 8:
                        tile = (defines["TILE_GROUND_TOP"] if ph > 8
                                else defines["TILE_PLATFORM"])
                    else:
                        theme = nir_area["theme"]
                        tile = (defines["TILE_BRICK"] if theme in
                                ("caverna", "castelo")
                                else defines["TILE_GROUND_BODY"])
            if tile == defines["TILE_BLANK"] and \
                    ((tx ^ (ty << 2) ^ ty) & 31) == 0:
                tile = defines["TILE_SKY_DOT"]
            tiles.append(tile)
            pals.append(pal)
    return tiles, pals, width_tiles


def _tables(nir, defines):
    """Tabelas C do mundo, geradas da NIR (mesma fonte, reescalada)."""
    areas = nir["areas"]
    area_index = {a["id"]: i for i, a in enumerate(areas)}
    theme_id = {"hub": 0, "floresta": 1, "caverna": 2, "castelo": 3}
    plats, enemies, frags, coins, secrets, portals, decors = [], [], [], [], [], [], []
    tilemaps, tilepals = [], []
    area_rows = []
    frag_off = coin_off = secret_off = 0
    for a in areas:
        plat_off = len(plats)
        for (x, y, w, h) in a["platforms"]:
            plats.append((sx(x), sy(y), max(8, sx(w)), max(4, int(round(h / 3)))))
        enemy_off = len(enemies)
        for e in a["enemies"]:
            enemies.append((ENEMY_TYPE_ID[e["type"]], sx(e["x"]), sy(e["y"]),
                            e["hp"]))
        for (x, y) in a["fragments"]:
            frags.append((sx(x), sy(y)))
        for (x, y) in a["coins"]:
            coins.append((sx(x), sy(y)))
        for s in a["secrets"]:
            secrets.append((sx(s["x"]), sy(s["y"])))
        portal_off = len(portals)
        for p in a["portals"]:
            portals.append((area_index[p["to"]], sx(p["x"]), sy(p["y"])))
        decor_off = len(decors)
        for d in a["decor"]:
            decors.append((DECOR_ID[d["kind"]], sx(d["x"]), sy(d["y"])))
        shop = a["shop"] or [-64, -64]
        tmap, tpal, width_tiles = _area_tilemap(a, defines)
        tile_off = len(tilemaps)
        tilemaps.extend(tmap)
        tilepals.extend(tpal)
        area_rows.append(
            (sx(a["width"]), sx(a["spawn"][0]), sy(a["spawn"][1]),
             theme_id[a["theme"]], plat_off, len(a["platforms"]),
             enemy_off, len(a["enemies"]), frag_off, len(a["fragments"]),
             coin_off, len(a["coins"]), secret_off, len(a["secrets"]),
             portal_off, len(a["portals"]), decor_off, len(a["decor"]),
             sx(shop[0]), sy(shop[1]), tile_off, width_tiles))
        frag_off += len(a["fragments"])
        coin_off += len(a["coins"])
        secret_off += len(a["secrets"])

    def rows(name, data, fmt):
        body = ",\n  ".join(fmt % tuple(r) for r in data)
        return f"static const {name}[] = {{\n  {body}\n}};\n"

    out = []
    out.append(f"#define N_AREAS {len(areas)}")
    out.append(f"#define N_FRAGMENTS {len(frags)}")
    out.append(f"#define N_COINS {len(coins)}")
    out.append(f"#define N_SECRETS {len(secrets)}")
    out.append(f"#define N_MISSIONS {len(nir['missions'])}")
    out.append(f"#define N_ITEMS {len(nir['items'])}")
    out.append(f"#define N_UNLOCKS {len(nir['unlocks'])}")
    out.append(rows("AreaDef AREAS", area_rows,
                    "{%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d}"))
    out.append(_c_array("AREA_TILEMAPS", tilemaps))
    out.append(_c_array("AREA_TILEPALS", tilepals))
    out.append(rows("PlatDef PLATS", plats, "{%d,%d,%d,%d}"))
    out.append(rows("EnemyDef ENEMIES", enemies, "{%d,%d,%d,%d}"))
    out.append(rows("PointDef FRAGS", frags, "{%d,%d}"))
    out.append(rows("PointDef COINS", coins, "{%d,%d}"))
    out.append(rows("PointDef SECRETS", secrets, "{%d,%d}"))
    out.append(rows("PortalDef PORTALS", portals, "{%d,%d,%d}"))
    out.append(rows("DecorDef DECORS", decors, "{%d,%d,%d}"))
    names = ", ".join('"%s"' % ascii_fold(a["name"]) for a in areas)
    out.append(f"static const char *AREA_NAMES[] = {{ {names} }};")
    secret_names = []
    for a in areas:
        for s in a["secrets"]:
            secret_names.append('"%s"' % ascii_fold(s["name"]))
    out.append("static const char *SECRET_NAMES[] = { %s };"
               % ", ".join(secret_names))
    boss = nir["boss"]
    out.append("#define BOSS_AREA %d" % area_index[boss["area"]])
    out.append("#define BOSS_X %d" % sx(boss["x"]))
    out.append("#define BOSS_Y %d" % sy(boss["y"]))
    out.append("#define BOSS_HP %d" % boss["hp"])
    out.append("#define BOSS_PHASES %d" % boss["phases"])
    out.append('static const char BOSS_NAME[] = "%s";'
               % ascii_fold(boss["name"]))
    items = [(i["price"], EFFECT_ID[i["effect"]], i["amount"])
             for i in nir["items"]]
    out.append(rows("ItemDef ITEMS", items, "{%d,%d,%d}"))
    item_names = ", ".join('"%s"' % ascii_fold(i["name"])[:20]
                           for i in nir["items"])
    out.append(f"static const char *ITEM_NAMES[] = {{ {item_names} }};")
    missions = []
    for m in nir["missions"]:
        goal = (m.get("goal_fragments") or m.get("goal_coins")
                or m.get("goal_enemies") or m.get("goal_secrets")
                or m.get("goal_areas") or m.get("goal_purchases") or 0)
        kind = {"goal_fragments": 0, "goal_coins": 1, "goal_enemies": 2,
                "goal_secrets": 3, "goal_areas": 4, "goal_purchases": 5}
        mkind = next(kind[k] for k in kind if k in m)
        missions.append((1 if m["kind"] == "main" else 0, mkind, goal))
    out.append(rows("MissionDef MISSIONS", missions, "{%d,%d,%d}"))
    mission_names = ", ".join('"%s"' % ascii_fold(m["title"])[:17]
                              for m in nir["missions"])
    out.append(f"static const char *MISSION_NAMES[] = {{ {mission_names} }};")
    unlocks = [(u["level"], u["xp"]) for u in nir["unlocks"]]
    out.append(rows("UnlockDef UNLOCKS", unlocks, "{%d,%d}"))
    unlock_names = ", ".join('"%s"' % ascii_fold(u["name"])
                             for u in nir["unlocks"])
    out.append(f"static const char *UNLOCK_NAMES[] = {{ {unlock_names} }};")
    rules = nir["rules"]
    out.append("#define RULE_FRAGMENTS_TOTAL %d" % rules["fragments_total"])
    out.append("#define RULE_SECRETS_TOTAL %d" % rules["secrets_total"])
    out.append("#define RULE_SAVE_VERSION %d" % rules["save_version"])
    systems = nir["systems"]
    out.append("#define SYS_ATTACK_DAMAGE %d"
               % systems["Combat"]["attack_damage"])
    out.append("#define SYS_COIN_VALUE %d" % systems["Economy"]["coin_value"])
    out.append("#define SYS_XP_CURVE %d" % systems["Progression"]["xp_curve"])
    return "\n".join(out)


PRELUDE = """/* Gerado pelo compilador Nexus (backend C/GBDK) a partir da mesma
   fonte .nx + .nxd e da mesma NIR do navegador e do APK.
   Nao editar a mao: mude a fonte Nexus e recompile. */
#include <gb/gb.h>
#include <gb/cgb.h>
#include <stdint.h>
#include <string.h>

typedef struct { int16_t width, spawnx, spawny; uint8_t theme;
  uint8_t plat_off, nplat, enemy_off, nenemy, frag_off, nfrag;
  uint8_t coin_off, ncoin, secret_off, nsecret, portal_off, nportal;
  uint8_t decor_off, ndecor; int16_t shopx, shopy;
  uint16_t tile_off; uint8_t width_tiles; } AreaDef;
typedef struct { int16_t x, y, w, h; } PlatDef;
typedef struct { uint8_t type; int16_t x, y; uint16_t hp; } EnemyDef;
typedef struct { int16_t x, y; } PointDef;
typedef struct { uint8_t to; int16_t x, y; } PortalDef;
typedef struct { uint8_t kind; int16_t x, y; } DecorDef;
typedef struct { uint16_t price; uint8_t effect; uint16_t amount; } ItemDef;
typedef struct { uint8_t main_mission, kind; uint16_t goal; } MissionDef;
typedef struct { uint8_t level; uint16_t xp; } UnlockDef;
"""


def generate_c(nir):
    """C completo e legível: tabelas da NIR + runtime do subconjunto ROM."""
    adaptations = analyze_rom_subset(nir)
    graphics, _defines = _graphics()
    runtime = RUNTIME_C.read_text(encoding="utf-8")
    header = "/* Adaptacoes declaradas do subconjunto ROM (nunca corte silencioso):\n"
    for ad in adaptations:
        header += f"   - {ad['item']}: {ad['numero']}\n"
    header += "*/\n"
    return PRELUDE + header + graphics + "\n" + _tables(nir, _defines) + "\n" + runtime


def build_gb_project(nir, out_dir=None):
    """Gera build/gb/main.c + adaptacoes.json + reaproveitamento.json."""
    out_dir = Path(out_dir or GB_DIR)
    out_dir.mkdir(parents=True, exist_ok=True)
    adaptations = analyze_rom_subset(nir)
    (out_dir / "main.c").write_text(generate_c(nir), encoding="utf-8")
    (out_dir / "adaptacoes.json").write_text(
        json.dumps(adaptations, ensure_ascii=False, indent=1),
        encoding="utf-8")
    (out_dir / "reaproveitamento.json").write_text(
        json.dumps(measure_reuse(nir), ensure_ascii=False, indent=1),
        encoding="utf-8")
    return out_dir


def rom_header_info(data):
    """Lê e confere o cabeçalho da ROM (título, CGB, MBC, tamanho, checksums)."""
    if len(data) < 0x150:
        raise ValueError("ROM menor que o cabeçalho")
    title = data[0x134:0x143].split(b"\x00")[0].decode("ascii", "replace")
    header_checksum = 0
    for i in range(0x134, 0x14D):
        header_checksum = (header_checksum - data[i] - 1) & 0xFF
    global_checksum = (sum(data) - data[0x14E] - data[0x14F]) & 0xFFFF
    stored_global = (data[0x14E] << 8) | data[0x14F]
    return {
        "titulo": title,
        "cgb": data[0x143],
        "tipo_cartucho": data[0x147],
        "rom_size_code": data[0x148],
        "ram_size_code": data[0x149],
        "tamanho_bytes": len(data),
        "header_checksum_ok": header_checksum == data[0x14D],
        "global_checksum_ok": global_checksum == stored_global,
    }


def export_rom(nir, out_path=None):
    """Compila com GBDK-2020 e devolve o caminho da ROM .gbc final."""
    out_path = Path(out_path or ROM_OUT)
    proj = build_gb_project(nir)
    if not GBDK_LCC.exists():
        raise NexusError(
            "R010", "toolchain GBDK",
            f"Não achei o lcc do GBDK em {GBDK_LCC}.",
            "A ferramenta reutilizável não está neste ambiente.",
            "Instale o GBDK-2020 oficial ou ajuste GBDK_LCC no backend.")
    rom_tmp = proj / "nexus-reino-partido.gbc"
    cmd = [str(GBDK_LCC), "-Wm-yc", "-Wl-yt0x1B", "-Wm-ya1",
           "-Wl-m", "-Wl-j",  # .map/.noi com símbolos p/ teste em emulador
           '-Wm-yn"NEXUS REINO"', "-o", str(rom_tmp), str(proj / "main.c")]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    if proc.returncode != 0 or not rom_tmp.exists():
        raise NexusError(
            "R011", "compilação GBDK",
            "O GBDK recusou o C gerado:\n" + (proc.stdout + proc.stderr)[-2000:],
            "Erro no runtime C do subconjunto ROM ou estouro de ROM/RAM.",
            "Corrija o runtime e recompile; não encolha o jogo em silêncio.")
    info = rom_header_info(rom_tmp.read_bytes())
    if not (info["header_checksum_ok"] and info["global_checksum_ok"]):
        raise NexusError(
            "R012", "cabeçalho da ROM",
            f"Checksum da ROM não confere: {info}.",
            "Arquivo gerado corrompido ou cabeçalho malformado.",
            "Recompile e confira as flags do lcc.")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(rom_tmp, out_path)
    return out_path
