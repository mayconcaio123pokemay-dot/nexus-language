"""Testes do compilador Nexus: parser, analisador, erros plantados, backend.

Rodar a partir de ./:
  python3 -m unittest discover -s tests -v
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from nexus.parser import parse_code, parse_data
from nexus.analyzer import analyze
from nexus.backend_js import build_html, build_core_js
from nexus.cli import compile_game
from nexus.errors import NexusError

VALID_CODE = '''
game "Teste" version 1
capability save
action jump bind touch "PULAR" key "Space"
entity Player {
  state hp: int = 100 saved
  state target: Entity? = none
  on attack { check target
    use target }
  on hurt(amount: int) { set hp = hp - amount }
}
system Physics { gravity 1800 }
'''

VALID_DATA = '''
area hub {
  name "Hub"
  width 2000
  theme "hub"
  spawn 100 440
  platform 0 520 2000 90
  platform 300 430 200 24
  platform 700 340 200 24
  enemy patrol at 500 470 hp 30
  enemy chaser at 800 470 hp 30
  enemy shooter at 1100 470 hp 30
  enemy flyer at 900 250 hp 30
  fragment at 350 380
}
boss guardiao {
  name "Guardião"
  hp 900
  phases 3
  area hub
  at 1700 430
}
mission kind main id "principal" title "Principal" goal_fragments 1
mission kind side id "s1" title "S1" goal_coins 10
mission kind side id "s2" title "S2" goal_enemies 5
mission kind side id "s3" title "S3" goal_secrets 1
mission kind side id "s4" title "S4" goal_areas 1
mission kind side id "s5" title "S5" goal_purchases 1
item id "pocao" name "Poção" price 25 effect potion amount 1
unlock id "double_jump" name "Pulo Duplo" level 2 xp 60
unlock id "dash" name "Dash" level 3 xp 160
unlock id "nova" name "Nova" level 4 xp 300
'''


def compile_snippets(code=VALID_CODE, data=VALID_DATA):
    return analyze(parse_code(code, "teste.nx"), parse_data(data, "teste.nxd"),
                   "teste.nx", "teste.nxd")


class TestParserEAnalisador(unittest.TestCase):
    def test_codigo_valido_compila_para_nir(self):
        nir = compile_snippets()
        self.assertEqual(nir["game"], "Teste")
        self.assertEqual(nir["entities"][0]["name"], "Player")
        self.assertEqual(nir["systems"]["Physics"]["gravity"], 1800)
        self.assertEqual(len(nir["areas"]), 1)

    def test_jogo_real_compila(self):
        nir = compile_game()
        self.assertEqual(len(nir["areas"]), 4)
        self.assertEqual(sum(len(a["fragments"]) for a in nir["areas"]), 30)
        self.assertEqual(sum(len(a["enemies"]) for a in nir["areas"]), 29)
        self.assertEqual(sum(len(a["secrets"]) for a in nir["areas"]), 6)
        self.assertEqual(nir["boss"]["phases"], 3)

    def test_backend_gera_html_offline_unico(self):
        nir = compile_game()
        html = build_html(nir)
        self.assertIn("REINO PARTIDO", html)
        self.assertIn('data-action="jump"', html)      # toque grande
        self.assertIn("localStorage", html)            # save
        self.assertIn("AudioContext", html)            # som gerado por código
        self.assertNotIn("http://", html)              # offline, sem externo
        self.assertNotIn("https://", html)
        self.assertGreater(len(html.encode()), 40_000)

    def test_backend_gera_nucleo_para_node(self):
        core = build_core_js(compile_game())
        self.assertIn("class GameCore", core)
        self.assertIn("module.exports", core)


# Suíte de erros plantados (Critério 1): cada um precisa falhar com o código
# certo E com as 4 partes do erro que ensina em português.
PLANTED = [
    ("texto sem fechar aspas", 'game "Teste version 1', None, "E001"),
    ("símbolo estranho", VALID_CODE + "\n@\n", None, "E002"),
    ("declaração incompleta", 'game "Teste"', None, "E003"),
    ("palavra desconhecida", "banana split", None, "E004"),
    ("entidade sem fechar", "entity Player {\n state hp: int = 1", None, "E005"),
    ("comando desconhecido no evento",
     VALID_CODE.replace("use target", "fly target"), None, "E006"),
    ("linha de conteúdo desconhecida", None,
     VALID_DATA.replace("fragment at", "banana at"), "E007"),
    ("capacidade inexistente",
     VALID_CODE.replace("capability save", "capability teleporte"), None, "E010"),
    ("ação duplicada",
     VALID_CODE + '\naction jump bind touch "P" key "Space"', None, "E011"),
    ("ação sem controle",
     VALID_CODE.replace('action jump bind touch "PULAR" key "Space"', "action jump"),
     None, "E012"),
    ("entidade duplicada",
     VALID_CODE + "\nentity Player { state hp: int = 1 }", None, "E013"),
    ("tipo inexistente",
     VALID_CODE.replace("state hp: int", "state hp: inteiro"), None, "E014"),
    ("none sem declarar opcional",
     VALID_CODE.replace("state target: Entity? = none", "state target: Entity = none"),
     None, "E015"),
    ("save de entidade",
     VALID_CODE.replace("state target: Entity? = none",
                        "state target: Entity? = none saved"), None, "E016"),
    ("evento inexistente",
     VALID_CODE.replace("on attack", "on explode"), None, "E017"),
    ("set em estado inexistente",
     VALID_CODE.replace("set hp = hp - amount", "set mana = mana - amount"),
     None, "E018"),
    ("usar opcional sem verificar",
     VALID_CODE.replace("check target\n    use target", "use target"), None, "E019"),
    ("gravidade impossível",
     VALID_CODE.replace("gravity 1800", "gravity 0"), None, "E020"),
    ("portal para área inexistente", None,
     VALID_DATA.replace("fragment at 350 380",
                        "portal narnia at 900 450\n  fragment at 350 380"), "E023"),
    ("inimigo de tipo inexistente", None,
     VALID_DATA.replace("enemy patrol", "enemy dragao"), "E024"),
    ("fragmentos não fecham a regra",
     VALID_CODE + "\nrule fragments_total = 30", None, "E025"),
    ("chefão com fases de menos", None,
     VALID_DATA.replace("phases 3", "phases 2"), "E028"),
    ("missão duplicada", None,
     VALID_DATA.replace('id "s5"', 'id "s1"'), "E029"),
    ("preço zero na loja", None,
     VALID_DATA.replace("price 25", "price 0"), "E031"),
    # Fase 8: as 5 categorias que a Fase 7 mediu como não detectadas
    ("variável não declarada em expressão",
     VALID_CODE.replace("set hp = hp - amount", "set hp = hp - mana"),
     None, "E033"),
    ("tipo errado literal (texto em int)",
     VALID_CODE.replace("state hp: int = 100", 'state hp: int = "cem"'),
     None, "E034"),
    ("divisão por zero literal",
     VALID_CODE.replace("set hp = hp - amount", "set hp = hp / 0"),
     None, "E035"),
    ("spawn com 1 coordenada só", None,
     VALID_DATA.replace("spawn 100 440", "spawn 100"), "E036"),
    ("fragmento fora dos limites da área", None,
     VALID_DATA.replace("fragment at 350 380", "fragment at 99999 380"), "E037"),
    ("moeda fora dos limites da área", None,
     VALID_DATA.replace("fragment at 350 380",
                        "fragment at 350 380\n  coin at -50 380"), "E037"),
    ("spawn fora dos limites da área", None,
     VALID_DATA.replace("spawn 100 440", "spawn 99999 440"), "E037"),
    ("texto atribuído a estado int",
     VALID_CODE.replace("set hp = hp - amount", 'set hp = "cem"'),
     None, "E034"),
]


class TestErrosPlantados(unittest.TestCase):
    def test_suite_completa(self):
        self.assertGreaterEqual(len(PLANTED), 20)
        for name, code, data, expected in PLANTED:
            with self.subTest(erro=name):
                with self.assertRaises(NexusError) as ctx:
                    compile_snippets(code or VALID_CODE, data or VALID_DATA)
                e = ctx.exception
                self.assertEqual(e.code, expected, f"{name}: {e}")
                msg = str(e)
                for part in ("O que aconteceu:", "Causa provável:",
                             "Correção sugerida:"):
                    self.assertIn(part, msg)


if __name__ == "__main__":
    unittest.main()
