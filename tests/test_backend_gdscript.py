"""Testes do backend GDScript/Godot do compilador Nexus (Fase 5).

Gera o projeto Godot numa pasta temporária a partir da NIR real
(nexus.cli.compile_game) e confere os arquivos gerados sem tocar em
build/godot/ nem exportar APK.

Rodar a partir de ./:
  python3 -m unittest tests.test_backend_gdscript -v
"""
import json
import re
import struct
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from nexus.backend_gdscript import (
    APP_NAME,
    PACKAGE,
    build_godot_project,
    make_icon_png,
)
from nexus.cli import compile_game

EXPECTED_FILES = {
    "project.godot",
    "main.tscn",
    "main.gd",
    "export_presets.cfg",
    "icon.png",
    "nir.json",
}

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def parse_cfg(text):
    """Lê linhas ativas chave=valor de um .cfg/.godot (ignora seções/comentários)."""
    entries = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith((";", "#", "[")):
            continue
        if "=" in line:
            key, _, value = line.partition("=")
            entries[key.strip()] = value.strip()
    return entries


def png_dimensions(data):
    """(largura, altura) do chunk IHDR de um PNG em bytes."""
    return struct.unpack(">II", data[16:24])


class TestBackendGdscript(unittest.TestCase):
    """Projeto gerado uma única vez, numa pasta temporária isolada."""

    @classmethod
    def setUpClass(cls):
        cls.nir = compile_game()
        cls._tmp = tempfile.TemporaryDirectory(prefix="nexus-godot-test-")
        # Subpasta ainda inexistente: build_godot_project precisa criá-la.
        cls.project_dir = Path(cls._tmp.name) / "godot"
        cls.returned = build_godot_project(cls.nir, cls.project_dir)
        cls.main_gd = (cls.project_dir / "main.gd").read_text(encoding="utf-8")
        cls.project_godot = (cls.project_dir / "project.godot").read_text(
            encoding="utf-8")
        cls.export_presets = (cls.project_dir / "export_presets.cfg").read_text(
            encoding="utf-8")
        cls.icon_png = (cls.project_dir / "icon.png").read_bytes()

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    # ------------------------------------------------------------ constantes
    def test_constantes_do_app(self):
        self.assertEqual(PACKAGE, "com.maycon.nexusreinopartido")
        self.assertEqual(APP_NAME, "Nexus: Reino Partido")

    # ------------------------------------------------------------ arquivos
    def test_gera_os_seis_arquivos_na_pasta_temporaria(self):
        self.assertEqual(Path(self.returned), self.project_dir)
        gerados = {p.name for p in self.project_dir.iterdir() if p.is_file()}
        self.assertEqual(gerados, EXPECTED_FILES)
        for nome in sorted(EXPECTED_FILES):
            with self.subTest(arquivo=nome):
                arquivo = self.project_dir / nome
                self.assertTrue(arquivo.is_file(), f"faltou {nome}")
                self.assertGreater(arquivo.stat().st_size, 0,
                                   f"{nome} foi gerado vazio")

    def test_main_tscn_aponta_para_main_gd(self):
        tscn = (self.project_dir / "main.tscn").read_text(encoding="utf-8")
        self.assertIn('path="res://main.gd"', tscn)

    # ------------------------------------------------------------ main.gd
    def test_main_gd_tem_todos_os_sistemas(self):
        sistemas = {
            "chefão/fases": [
                "func damage_boss",
                "func update_boss",
                'boss["phase"] = new_phase',
                "entrou na fase",
                "phase == 3",
            ],
            "loja": [
                "func buy(",
                'screen = "shop"',
                "LOJA — USAR",
                'nir.get("items"',
            ],
            "missões": [
                "func missions()",
                'nir.get("missions"',
            ],
            "segredos": [
                "found_secrets",
                "Segredo descoberto",
                'a["secrets"]',
            ],
            "save": [
                'const SAVE_PATH := "user://nexus-reino-partido-save.json"',
                "func save_game()",
                "func load_game()",
                "FileAccess.open(SAVE_PATH, FileAccess.WRITE)",
            ],
            "toque": [
                "func touch_buttons()",
                "func draw_touch()",
                "InputEventScreenTouch",
                "touch_actions",
            ],
        }
        for sistema, marcadores in sistemas.items():
            for marcador in marcadores:
                with self.subTest(sistema=sistema, marcador=marcador):
                    self.assertIn(marcador, self.main_gd)

    def test_nir_embutida_no_main_gd(self):
        # O placeholder do runtime tem de ter sido substituído pela NIR real.
        self.assertNotIn("__NIR_JSON__", self.main_gd)
        m = re.search(r'const NIR_JSON := """(.*?)"""', self.main_gd, re.DOTALL)
        self.assertIsNotNone(m, "const NIR_JSON não encontrada no main.gd")
        embutida = json.loads(m.group(1))
        self.assertEqual(len(embutida["areas"]), 4)
        self.assertEqual(
            sum(len(a["fragments"]) for a in embutida["areas"]), 30)
        self.assertEqual(
            sum(len(a["enemies"]) for a in embutida["areas"]), 29)
        # Embutida inteira, sem truncar: idêntica à NIR compilada e ao nir.json.
        self.assertEqual(embutida, self.nir)
        nir_json = json.loads(
            (self.project_dir / "nir.json").read_text(encoding="utf-8"))
        self.assertEqual(nir_json, self.nir)

    # ------------------------------------------------------------ export
    def test_export_presets_package_e_arquiteturas(self):
        cfg = parse_cfg(self.export_presets)
        self.assertEqual(cfg.get("package/unique_name"),
                         '"com.maycon.nexusreinopartido"')
        self.assertEqual(cfg.get("package/name"), f'"{APP_NAME}"')
        self.assertEqual(cfg.get("architectures/arm64-v8a"), "true")
        for outra in ("architectures/armeabi-v7a",
                      "architectures/x86",
                      "architectures/x86_64"):
            with self.subTest(arquitetura=outra):
                self.assertEqual(cfg.get(outra), "false")

    def test_export_presets_sem_permissoes(self):
        cfg = parse_cfg(self.export_presets)
        # custom_permissions presente e vazio.
        self.assertEqual(cfg.get("permissions/custom_permissions"),
                         "PackedStringArray()")
        # Nenhuma outra linha permissions/ ativa além do custom_permissions.
        ativas = [
            linha.strip()
            for linha in self.export_presets.splitlines()
            if linha.strip().startswith("permissions/")
        ]
        self.assertEqual(
            ativas,
            ["permissions/custom_permissions=PackedStringArray()"],
            f"linhas permissions/ ativas inesperadas: {ativas}",
        )

    # ------------------------------------------------------------ ícone
    def test_icon_png_assinatura_e_dimensoes(self):
        self.assertTrue(self.icon_png.startswith(PNG_SIGNATURE),
                        "icon.png não começa com a assinatura PNG")
        self.assertEqual(self.icon_png[12:16], b"IHDR")
        self.assertEqual(png_dimensions(self.icon_png), (192, 192))

    def test_make_icon_png_gera_png_no_tamanho_pedido(self):
        for tamanho in (192, 64):
            with self.subTest(tamanho=tamanho):
                png = make_icon_png(tamanho)
                self.assertTrue(png.startswith(PNG_SIGNATURE))
                self.assertEqual(png_dimensions(png), (tamanho, tamanho))
        # O ícone do projeto é exatamente o gerado em 192x192.
        self.assertEqual(self.icon_png, make_icon_png(192))

    # ------------------------------------------------------------ project.godot
    def test_project_godot_nome_do_app_e_etc2_astc(self):
        cfg = parse_cfg(self.project_godot)
        self.assertEqual(cfg.get("config/name"), '"Nexus: Reino Partido"')
        self.assertEqual(
            cfg.get("textures/vram_compression/import_etc2_astc"), "true")
        self.assertEqual(cfg.get("run/main_scene"), '"res://main.tscn"')
        self.assertEqual(cfg.get("config/icon"), '"res://icon.png"')


if __name__ == "__main__":
    unittest.main()
