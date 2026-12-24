"""Testes do Destino 3: Nexus App -> backend Kotlin -> projeto Android."""
import unittest
from pathlib import Path

from nexus.parser import parse_code, parse_data
from nexus.analyzer import analyze
from nexus.errors import NexusError
from nexus.backend_kotlin import build_kotlin_project, gerar_mundo_kt
from nexus.cli import compile_app, compile_game

ROOT = Path(__file__).resolve().parent.parent


def analisar_app(codigo):
    prog = parse_code(codigo, "teste.nx")
    data = parse_data((ROOT / "game" / "mundo.nxd").read_text(encoding="utf-8"),
                      "mundo.nxd")
    return analyze(prog, data, "teste.nx", "mundo.nxd")


BASE = 'app "Teste" version 1 package "com.maycon.teste"\ncapability save\n'


class TestDestino3(unittest.TestCase):
    def test_app_real_compila_com_conteudo_do_jogo(self):
        nir = compile_app()
        self.assertEqual(nir["app"]["package"], "com.maycon.nexuscompanheiro")
        self.assertEqual(len(nir["screens"]), 9)
        self.assertEqual(len(nir["areas"]), 4)
        self.assertEqual(sum(len(a["fragments"]) for a in nir["areas"]), 30)
        self.assertEqual(sum(len(a["coins"]) for a in nir["areas"]), 64)
        self.assertEqual(sum(len(a["enemies"]) for a in nir["areas"]), 29)
        self.assertEqual(sum(len(a["secrets"]) for a in nir["areas"]), 6)
        self.assertEqual(len(nir["missions"]), 6)
        self.assertEqual(len(nir["items"]), 5)
        self.assertEqual(len(nir["unlocks"]), 3)

    def test_nir_do_jogo_nao_mudou(self):
        # destino novo não pode mudar a NIR dos destinos já provados
        nir = compile_game()
        self.assertNotIn("app", nir)
        self.assertNotIn("screens", nir)

    def test_mundo_kt_tem_conteudo_real(self):
        kt = gerar_mundo_kt(compile_app())
        for trecho in ["TOTAL_FRAGMENTOS = 30", "TOTAL_MOEDAS = 64",
                       "TOTAL_INIMIGOS = 29", "TOTAL_SEGREDOS = 6",
                       "Vila do Reino Partido", "Floresta dos Ecos",
                       "Caverna do Coração Fundo", "Castelo do Guardião Partido",
                       "Guardião do Reino Partido", "Sino Escondido da Vila",
                       "Poção de Vida", "Pulo Duplo"]:
            self.assertIn(trecho, kt)

    def test_projeto_android_gerado(self):
        proj = build_kotlin_project(compile_app())
        manifest = (proj / "app/src/main/AndroidManifest.xml").read_text()
        self.assertIn("Companheiro do Reino Partido", manifest)
        self.assertNotIn("uses-permission", manifest)  # zero permissões
        main = (proj / "app/src/main/java/com/maycon/nexuscompanheiro"
                / "MainActivity.kt").read_text()
        for trecho in ["telaPainel", "telaFragmentos", "telaMissoes",
                       "telaLoja", "telaSegredos", "telaAnotacoes",
                       "telaEstatisticas", "SharedPreferences", "save_version"]:
            self.assertIn(trecho, main)
        for pasta in ["mipmap-mdpi", "mipmap-xxxhdpi"]:
            self.assertTrue((proj / "app/src/main/res" / pasta
                             / "ic_launcher.png").exists())

    def test_erros_que_ensinam_do_app(self):
        casos = [
            ("E038", BASE + 'screen painel {\n title "A"\n}\n'
                            'screen painel {\n title "B"\n}\n'),
            ("E039", BASE + 'screen painel {\n title "A"\n list dragones\n}\n'),
            ("E039", BASE + 'screen painel {\n title "A"\n shows magia\n}\n'),
            ("E040", BASE + 'screen painel {\n title "A"\n nav nowhere\n}\n'),
            ("E041", BASE),
            ("E042", 'app "Teste" version 1 package "Pacote Errado"\n'
                     'screen painel {\n title "A"\n}\n'),
        ]
        for codigo, fonte in casos:
            with self.subTest(codigo=codigo):
                with self.assertRaises(NexusError) as ctx:
                    analisar_app(fonte)
                self.assertEqual(ctx.exception.code, codigo)
                texto = str(ctx.exception)
                for parte in ["O que aconteceu:", "Causa provável:",
                              "Correção sugerida:"]:
                    self.assertIn(parte, texto)


if __name__ == "__main__":
    unittest.main()
