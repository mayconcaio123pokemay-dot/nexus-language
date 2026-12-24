"""Testes do backend C/GBDK do compilador Nexus (Fase 6 ROM).

Confere o subconjunto Nexus ROM a partir da NIR real
(nexus.cli.compile_game): adaptações declaradas, erros que ensinam
(R0xx), C gerado, medição de reaproveitamento, projeto GBDK numa pasta
temporária e leitura do cabeçalho da ROM. NÃO compila ROM aqui (lento);
a ROM real, se existir, é só lida e conferida.

Rodar a partir de ./:
  python3 -m unittest tests.test_backend_c_gbdk -v
"""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from nexus.backend_c_gbdk import (
    analyze_rom_subset,
    build_gb_project,
    generate_c,
    measure_reuse,
    rom_header_info,
)
from nexus.cli import compile_game
from nexus.errors import NexusError

ROM_REAL = (Path(__file__).resolve().parents[2] / "your_files"
            / "nexus-language" / "fase6" / "nexus-reino-partido.gbc")


def rom_sintetica():
    """ROM mínima válida de 32 KB, com checksums calculados no teste."""
    data = bytearray(32768)
    titulo = b"NEXUS REINO"
    data[0x134:0x134 + len(titulo)] = titulo
    data[0x143] = 0x80   # CGB: só Game Boy Color
    data[0x147] = 0x1B   # MBC5 + RAM + bateria
    data[0x148] = 0x00   # ROM 32 KB
    data[0x149] = 0x02   # RAM 8 KB
    checksum = 0
    for i in range(0x134, 0x14D):
        checksum = (checksum - data[i] - 1) & 0xFF
    data[0x14D] = checksum
    global_checksum = sum(data) & 0xFFFF
    data[0x14E] = (global_checksum >> 8) & 0xFF
    data[0x14F] = global_checksum & 0xFF
    return bytes(data)


class TestBackendCGbdk(unittest.TestCase):
    """NIR real compilada uma vez; projeto gerado em pasta temporária."""

    @classmethod
    def setUpClass(cls):
        cls.nir = compile_game()
        cls.adaptacoes = analyze_rom_subset(cls.nir)
        cls.codigo_c = generate_c(cls.nir)
        cls.reaproveitamento = measure_reuse(cls.nir)
        cls._tmp = tempfile.TemporaryDirectory(prefix="nexus-gb-test-")
        # Subpasta ainda inexistente: build_gb_project precisa criá-la.
        cls.project_dir = Path(cls._tmp.name) / "gb"
        cls.returned = build_gb_project(cls.nir, cls.project_dir)

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    # ------------------------------------------------------- adaptações
    def test_adaptacoes_declaradas_com_numero_motivo_e_sustentacao(self):
        self.assertGreaterEqual(len(self.adaptacoes), 8)
        for adaptacao in self.adaptacoes:
            with self.subTest(item=adaptacao.get("item")):
                for campo in ("item", "numero", "motivo", "sustentacao"):
                    self.assertIn(campo, adaptacao)
                    self.assertIsInstance(adaptacao[campo], str)
                    self.assertTrue(adaptacao[campo].strip(),
                                    f"campo {campo} vazio em {adaptacao}")

    # ------------------------------------------------------------ erros
    def test_capability_internet_gera_erro_r001_que_ensina(self):
        nir = copy.deepcopy(self.nir)
        nir["capabilities"].append("internet")
        with self.assertRaises(NexusError) as ctx:
            analyze_rom_subset(nir)
        erro = ctx.exception
        self.assertEqual(erro.code, "R001")
        # As 4 partes em português: onde, o que, causa e correção.
        for parte in (erro.where, erro.what, erro.cause, erro.fix):
            self.assertIsInstance(parte, str)
            self.assertTrue(parte.strip())
        self.assertIn("internet", erro.where)
        self.assertIn("não existe no Game Boy Color", erro.what)
        texto = str(erro)
        for rotulo in ("[R001]", "O que aconteceu:", "Causa provável:",
                       "Correção sugerida:"):
            with self.subTest(rotulo=rotulo):
                self.assertIn(rotulo, texto)

    def test_fragmentos_acima_do_limite_geram_erro_r003(self):
        nir = copy.deepcopy(self.nir)
        total = sum(len(a["fragments"]) for a in nir["areas"])
        # Infla a coleção até passar do teto de 32 fragmentos do save.
        nir["areas"][0]["fragments"].extend(
            [(0, 0)] * (33 - total))
        self.assertGreater(
            sum(len(a["fragments"]) for a in nir["areas"]), 32)
        with self.assertRaises(NexusError) as ctx:
            analyze_rom_subset(nir)
        self.assertEqual(ctx.exception.code, "R003")

    # ---------------------------------------------------------- código C
    def test_generate_c_tem_tabelas_da_nir(self):
        tabelas = [
            "AREAS",
            "ENEMIES",
            "#define BOSS_HP 900",
            "#define N_FRAGMENTS 30",
            "#define N_COINS 64",
        ]
        for marcador in tabelas:
            with self.subTest(marcador=marcador):
                self.assertIn(marcador, self.codigo_c)

    def test_generate_c_tem_runtime(self):
        for marcador in ("void main", "save_game", "boss_update"):
            with self.subTest(marcador=marcador):
                self.assertIn(marcador, self.codigo_c)

    # --------------------------------------------------- reaproveitamento
    def test_measure_reuse_conteudo_preservado_sem_alterar_a_fonte(self):
        medicao = self.reaproveitamento
        self.assertEqual(
            medicao["percentual_conteudo_preservado_rom"], 100.0)
        self.assertEqual(
            medicao["fonte_alterada_por_destino_linhas"], 0)
        self.assertGreater(medicao["itens_conteudo_total"], 100)
        self.assertEqual(medicao["itens_preservados_rom"],
                         medicao["itens_conteudo_total"])

    # ------------------------------------------------------------ projeto
    def test_build_gb_project_gera_arquivos_validos(self):
        self.assertEqual(Path(self.returned), self.project_dir)
        esperados = {"main.c", "adaptacoes.json", "reaproveitamento.json"}
        gerados = {p.name for p in self.project_dir.iterdir() if p.is_file()}
        self.assertEqual(gerados, esperados)
        for nome in sorted(esperados):
            with self.subTest(arquivo=nome):
                arquivo = self.project_dir / nome
                self.assertTrue(arquivo.is_file(), f"faltou {nome}")
                self.assertGreater(arquivo.stat().st_size, 0,
                                   f"{nome} foi gerado vazio")

        main_c = (self.project_dir / "main.c").read_text(encoding="utf-8")
        self.assertIn("void main", main_c)
        self.assertEqual(main_c, self.codigo_c)

        adaptacoes = json.loads(
            (self.project_dir / "adaptacoes.json").read_text(
                encoding="utf-8"))
        self.assertEqual(adaptacoes, self.adaptacoes)
        self.assertGreaterEqual(len(adaptacoes), 8)

        reaproveitamento = json.loads(
            (self.project_dir / "reaproveitamento.json").read_text(
                encoding="utf-8"))
        self.assertEqual(reaproveitamento, self.reaproveitamento)
        self.assertEqual(
            reaproveitamento["percentual_conteudo_preservado_rom"], 100.0)

    # --------------------------------------------------------- cabeçalho
    def test_rom_header_info_em_cabecalho_sintetico_valido(self):
        info = rom_header_info(rom_sintetica())
        self.assertEqual(info["titulo"], "NEXUS REINO")
        self.assertEqual(info["cgb"], 0x80)
        self.assertEqual(info["tipo_cartucho"], 0x1B)
        self.assertEqual(info["rom_size_code"], 0)
        self.assertEqual(info["ram_size_code"], 2)
        self.assertEqual(info["tamanho_bytes"], 32768)
        self.assertTrue(info["header_checksum_ok"])
        self.assertTrue(info["global_checksum_ok"])

    @unittest.skipUnless(ROM_REAL.is_file(),
                         f"ROM real não existe em {ROM_REAL}")
    def test_rom_real_cabecalho_confere(self):
        info = rom_header_info(ROM_REAL.read_bytes())
        self.assertEqual(info["titulo"], "NEXUS REINO")
        self.assertEqual(info["tipo_cartucho"], 0x1B)
        self.assertTrue(info["header_checksum_ok"])
        self.assertTrue(info["global_checksum_ok"])
        self.assertEqual(info["tamanho_bytes"], 32768)


if __name__ == "__main__":
    unittest.main()
