"""Parser da Nexus mínima (Marco 0).

Sintaxe regular, palavras-chave em inglês, pensada para teclado de celular
e para IA gerar certo: poucas formas, sempre na mesma ordem.

Código (.nx):
  game "Título" version 1
  capability save
  action jump bind touch "PULAR" key "Space"
  rule fragments_total = 30
  entity Player {
    state hp: int = 100 saved
    state target: Entity? = none
    on jump { emit particles "jump" }
    on hurt(amount: int) { set hp = hp - amount }
  }
  system Physics { gravity 1800 }

Conteúdo como dado (.nxd): blocos area/boss com uma linha por item,
e linhas mission/item/unlock com pares chave valor.
"""
from .lexer import tokenize, Token
from .errors import err

KNOWN_EVENTS = {"start", "jump", "land", "hurt", "attack", "dash", "special",
                "collect", "enter", "timer", "tap", "die", "levelup", "buy",
                "open", "toggle", "submit", "search"}


class Cursor:
    def __init__(self, tokens, filename):
        self.toks = [t for t in tokens]
        self.i = 0
        self.file = filename

    def peek(self):
        return self.toks[self.i]

    def next(self):
        t = self.toks[self.i]
        if t.kind != "EOF":
            self.i += 1
        return t

    def skip_newlines(self):
        while self.peek().kind == "NEWLINE":
            self.next()

    def at_eof(self):
        self.skip_newlines()
        return self.peek().kind == "EOF"

    def expect(self, kind, what_pt):
        self.skip_newlines()
        t = self.peek()
        if t.kind != kind:
            raise err("E003", f"{self.file}, linha {t.line}",
                      f"esperava {what_pt}, mas encontrei {t.value!r}.",
                      "a declaração ficou incompleta ou fora de ordem.",
                      f"complete a declaração com {what_pt} na posição indicada.")
        return self.next()

    def expect_ident(self, value=None):
        self.skip_newlines()
        t = self.peek()
        if t.kind != "IDENT" or (value and t.value != value):
            want = f"a palavra {value!r}" if value else "um nome"
            raise err("E003", f"{self.file}, linha {t.line}",
                      f"esperava {want}, mas encontrei {t.value!r}.",
                      "a declaração ficou incompleta ou fora de ordem.",
                      f"escreva {want} nessa posição.")
        return self.next()

    def value(self):
        """Literal: número, texto, true/false/none ou nome."""
        self.skip_newlines()
        t = self.next()
        if t.kind == "NUMBER":
            return float(t.value) if "." in t.value else int(t.value), t
        if t.kind == "STRING":
            return t.value, t
        if t.kind == "IDENT":
            if t.value == "true":
                return True, t
            if t.value == "false":
                return False, t
            if t.value == "none":
                return None, t
            return t.value, t
        raise err("E003", f"{self.file}, linha {t.line}",
                  f"esperava um valor, mas encontrei {t.value!r}.",
                  "faltou o valor depois do sinal ou da palavra-chave.",
                  "escreva um número, um texto entre aspas, true, false ou none.")


def parse_code(source: str, filename: str) -> dict:
    cur = Cursor(tokenize(source, filename), filename)
    prog = {"game": None, "version": 1, "capabilities": [], "actions": [],
            "rules": {}, "entities": [], "systems": [],
            "app": None, "screens": []}
    while not cur.at_eof():
        kw = cur.peek()
        if kw.kind != "IDENT":
            raise err("E004", f"{filename}, linha {kw.line}",
                      f"a declaração começa com {kw.value!r}, que a Nexus não conhece.",
                      "toda declaração começa com uma palavra-chave: game, app, screen, capability, action, rule, entity ou system.",
                      "comece a linha com uma dessas palavras-chave.")
        word = kw.value
        if word == "game":
            cur.next()
            title, _ = cur.value()
            cur.expect_ident("version")
            version, _ = cur.value()
            prog["game"], prog["version"] = title, version
        elif word == "app":
            cur.next()
            title, _ = cur.value()
            cur.expect_ident("version")
            version, _ = cur.value()
            cur.expect_ident("package")
            package, _ = cur.value()
            prog["app"] = {"title": title, "version": version,
                           "package": package, "line": kw.line}
            prog["game"], prog["version"] = title, version
        elif word == "screen":
            prog["screens"].append(_parse_screen(cur, filename))
        elif word == "capability":
            cur.next()
            name = cur.expect_ident()
            prog["capabilities"].append({"name": name.value, "line": name.line})
        elif word == "action":
            cur.next()
            name = cur.expect_ident()
            binds = {}
            if cur.peek().kind == "IDENT" and cur.peek().value == "bind":
                cur.next()
            # sem bind: o analisador ensina (E012) em vez de erro seco de sintaxe
            while cur.peek().kind == "IDENT" and cur.peek().value in ("touch", "key", "pad"):
                kind = cur.next().value
                val, _ = cur.value()
                binds[kind] = val
            prog["actions"].append({"name": name.value, "binds": binds, "line": name.line})
        elif word == "rule":
            cur.next()
            name = cur.expect_ident()
            cur.expect("=", "o sinal =")
            val, _ = cur.value()
            prog["rules"][name.value] = {"value": val, "line": name.line}
        elif word == "entity":
            prog["entities"].append(_parse_entity(cur, filename))
        elif word == "system":
            cur.next()
            name = cur.expect_ident()
            cur.expect("{", "a chave { que abre o sistema")
            settings = {}
            while True:
                cur.skip_newlines()
                if cur.peek().kind == "}":
                    cur.next(); break
                if cur.peek().kind == "EOF":
                    raise err("E005", f"{filename}, linha {name.line}",
                              f"o sistema {name.value} não foi fechado.",
                              "faltou a chave } no fim do bloco.",
                              f"feche o sistema {name.value} com }} numa linha própria.")
                key = cur.expect_ident()
                val, _ = cur.value()
                settings[key.value] = {"value": val, "line": key.line}
            prog["systems"].append({"name": name.value, "settings": settings, "line": name.line})
        else:
            raise err("E004", f"{filename}, linha {kw.line}",
                      f"a palavra {word!r} não começa nenhuma declaração da Nexus.",
                      "toda declaração começa com: game, app, screen, capability, action, rule, entity ou system.",
                      "troque o começo da linha por uma dessas palavras-chave.")
    return prog


def _parse_screen(cur, filename):
    """Nexus App: tela declarada como dado, componentes por linha.

      screen fragmentos {
        title "Coleção de Fragmentos"
        icon "◆"
        list fragments checkable
        search true
        filter area
        nav painel missoes
      }
    """
    cur.expect_ident("screen")
    name = cur.expect_ident()
    screen = {"id": name.value, "line": name.line, "title": name.value,
              "icon": "◆", "shows": [], "lists": [], "forms": [],
              "search": False, "filter": None, "nav": [], "_lines": []}
    for ln in _block_lines(cur, filename, "a tela", name.value, name.line):
        h, a = ln["head"], ln["args"]
        screen["_lines"].append(ln)
        if h == "title" and a: screen["title"] = a[0]
        elif h == "icon" and a: screen["icon"] = a[0]
        elif h == "shows": screen["shows"].extend(a)
        elif h == "list":
            screen["lists"].append({"kind": a[0] if a else "",
                                    "checkable": "checkable" in a[1:],
                                    "line": ln["line"]})
        elif h == "form": screen["forms"].extend(a)
        elif h == "search": screen["search"] = bool(a and a[0] is True)
        elif h == "filter": screen["filter"] = a[0] if a else None
        elif h == "nav": screen["nav"].extend(a)
        else:
            raise err("E007", f"{filename}, linha {ln['line']}, tela {name.value}",
                      f"o componente {h!r} não existe numa tela Nexus App.",
                      "numa tela existem: title, icon, shows, list, form, search, filter e nav.",
                      "reescreva a linha com um desses componentes.")
    return screen


def _parse_entity(cur, filename):
    cur.expect_ident("entity")
    name = cur.expect_ident()
    cur.expect("{", "a chave { que abre a entidade")
    ent = {"name": name.value, "line": name.line, "state": [], "events": []}
    while True:
        cur.skip_newlines()
        t = cur.peek()
        if t.kind == "}":
            cur.next(); break
        if t.kind == "EOF":
            raise err("E005", f"{filename}, linha {name.line}",
                      f"a entidade {name.value} não foi fechada.",
                      "faltou a chave } no fim do bloco da entidade.",
                      f"feche a entidade {name.value} com }} numa linha própria.")
        if t.kind == "IDENT" and t.value == "state":
            cur.next()
            field = cur.expect_ident()
            cur.expect(":", "os dois pontos : antes do tipo")
            typ = cur.expect_ident()
            optional = False
            if cur.peek().kind == "?":
                cur.next(); optional = True
            cur.expect("=", "o sinal = antes do valor inicial")
            val, val_tok = cur.value()
            saved = False
            if cur.peek().kind == "IDENT" and cur.peek().value == "saved":
                cur.next(); saved = True
            ent["state"].append({"name": field.value, "type": typ.value,
                                 "optional": optional, "initial": val,
                                 "initial_kind": val_tok.kind,
                                 "saved": saved, "line": field.line})
        elif t.kind == "IDENT" and t.value == "on":
            cur.next()
            ev = cur.expect_ident()
            params = []
            if cur.peek().kind == "(":
                cur.next()
                while cur.peek().kind != ")":
                    p = cur.expect_ident()
                    cur.expect(":", "os dois pontos : antes do tipo do parâmetro")
                    pt = cur.expect_ident()
                    params.append({"name": p.value, "type": pt.value})
                    if cur.peek().kind == ",":
                        cur.next()
                cur.expect(")", "o parêntese ) que fecha os parâmetros")
            cur.expect("{", "a chave { que abre o evento")
            body = _parse_statements(cur, filename, name.value, ev.value)
            ent["events"].append({"name": ev.value, "params": params,
                                  "body": body, "line": ev.line})
        else:
            raise err("E004", f"{filename}, linha {t.line}, entidade {name.value}",
                      f"dentro de uma entidade só existem state e on, mas encontrei {t.value!r}.",
                      "estado se declara com state e comportamento com on evento.",
                      "reescreva a linha começando com state ou on.")
    return ent


def _parse_statements(cur, filename, entity, event):
    body = []
    while True:
        cur.skip_newlines()
        t = cur.peek()
        if t.kind == "}":
            cur.next(); break
        if t.kind == "EOF":
            raise err("E005", f"{filename}, entidade {entity}, evento on {event}",
                      "o evento não foi fechado.",
                      "faltou a chave } no fim do bloco do evento.",
                      "feche o evento com } numa linha própria.")
        if t.kind == "IDENT" and t.value == "set":
            cur.next()
            field = cur.expect_ident()
            cur.expect("=", "o sinal = da atribuição")
            expr = _parse_expr(cur, filename)
            body.append({"op": "set", "field": field.value, "expr": expr, "line": field.line})
        elif t.kind == "IDENT" and t.value == "emit":
            cur.next()
            what = cur.expect_ident()
            val, _ = cur.value()
            body.append({"op": "emit", "what": what.value, "value": val, "line": what.line})
        elif t.kind == "IDENT" and t.value == "use":
            cur.next()
            field = cur.expect_ident()
            body.append({"op": "use", "field": field.value, "line": field.line})
        elif t.kind == "IDENT" and t.value == "check":
            cur.next()
            field = cur.expect_ident()
            body.append({"op": "check", "field": field.value, "line": field.line})
        else:
            raise err("E006", f"{filename}, linha {t.line}, entidade {entity}, evento on {event}",
                      f"o comando {t.value!r} não existe dentro de um evento.",
                      "dentro de on evento os comandos são: set, emit, check e use.",
                      "reescreva a linha com um desses comandos.")
    return body


def _parse_expr(cur, filename):
    """Expressão simples: valor [operador valor]."""
    left, lt = cur.value()
    node = {"kind": "value", "value": left, "value_kind": lt.kind, "line": lt.line}
    cur.skip_newlines()
    if cur.peek().kind in ("+", "-", "*", "/"):
        op = cur.next().kind
        right, rt = cur.value()
        node = {"kind": "binop", "op": op,
                "left": node, "right": {"kind": "value", "value": right,
                                        "value_kind": rt.kind, "line": rt.line}}
    return node


# ---------------------------------------------------------------- conteúdo-dado
def parse_data(source: str, filename: str) -> dict:
    """Conteúdo como dado (.nxd): áreas, missões, itens de loja, chefão, desbloqueios."""
    cur = Cursor(tokenize(source, filename), filename)
    data = {"areas": [], "missions": [], "items": [], "boss": None, "unlocks": []}
    while not cur.at_eof():
        kw = cur.peek()
        if kw.kind != "IDENT":
            raise err("E004", f"{filename}, linha {kw.line}",
                      f"o conteúdo começa com {kw.value!r}, que a Nexus não conhece.",
                      "conteúdo começa com: area, mission, item, boss ou unlock.",
                      "comece a linha com uma dessas palavras-chave.")
        word = kw.value
        if word == "area":
            data["areas"].append(_parse_area(cur, filename))
        elif word == "boss":
            data["boss"] = _parse_boss(cur, filename)
        elif word in ("mission", "item", "unlock"):
            cur.next()
            fields = _parse_kv_line(cur)
            fields["_line"] = kw.line
            data[{"mission": "missions", "item": "items", "unlock": "unlocks"}[word]].append(fields)
        else:
            raise err("E004", f"{filename}, linha {kw.line}",
                      f"a palavra {word!r} não começa nenhum conteúdo da Nexus.",
                      "conteúdo começa com: area, mission, item, boss ou unlock.",
                      "troque o começo da linha por uma dessas palavras-chave.")
    return data


def _parse_kv_line(cur):
    fields = {}
    while cur.peek().kind not in ("NEWLINE", "EOF"):
        key = cur.expect_ident()
        val, _ = cur.value()
        fields[key.value] = val
    return fields


def _block_lines(cur, filename, what, name, line):
    cur.expect("{", f"a chave {{ que abre {what} {name}")
    lines = []
    while True:
        # consome até o fim da linha
        if cur.peek().kind == "NEWLINE":
            cur.next(); continue
        t = cur.peek()
        if t.kind == "}":
            cur.next(); break
        if t.kind == "EOF":
            raise err("E005", f"{filename}, linha {line}",
                      f"{what} {name} não foi fechado.",
                      "faltou a chave } no fim do bloco.",
                      f"feche {what} {name} com }} numa linha própria.")
        head = cur.expect_ident()
        args = []
        while cur.peek().kind not in ("NEWLINE", "EOF", "}"):
            val, _ = cur.value()
            args.append(val)
        lines.append({"head": head.value, "args": args, "line": head.line})
    return lines


def _parse_area(cur, filename):
    cur.expect_ident("area")
    name = cur.expect_ident()
    area = {"id": name.value, "line": name.line, "name": name.value, "width": 2400,
            "theme": name.value, "spawn": [120, 440], "platforms": [], "portals": [],
            "enemies": [], "fragments": [], "coins": [], "secrets": [],
            "_spawn_line": name.line, "_spawn_count": 2,
            "_fragment_lines": [], "_coin_lines": [],
            "shop": None, "decor": []}
    for ln in _block_lines(cur, filename, "a área", name.value, name.line):
        h, a = ln["head"], ln["args"]
        if h == "name": area["name"] = a[0]
        elif h == "width": area["width"] = a[0]
        elif h == "theme": area["theme"] = a[0]
        elif h == "spawn":
            area["spawn"] = a[:2]
            area["_spawn_line"], area["_spawn_count"] = ln["line"], len(a)
        elif h == "platform": area["platforms"].append(a[:4])
        elif h == "portal": area["portals"].append({"to": a[0], "x": a[2], "y": a[3], "line": ln["line"]})
        elif h == "enemy": area["enemies"].append({"type": a[0], "x": a[2], "y": a[3],
                                                   "hp": a[5] if len(a) > 5 else 30, "line": ln["line"]})
        elif h == "fragment":
            area["fragments"].append(a[1:3] if a and a[0] == "at" else a[:2])
            area["_fragment_lines"].append(ln["line"])
        elif h == "coin":
            area["coins"].append(a[1:3] if a and a[0] == "at" else a[:2])
            area["_coin_lines"].append(ln["line"])
        elif h == "secret": area["secrets"].append({"x": a[1], "y": a[2], "name": a[4] if len(a) > 4 else "Segredo"})
        elif h == "shop": area["shop"] = a[1:3]
        elif h == "decor": area["decor"].append({"kind": a[0], "x": a[2], "y": a[3]})
        elif h == "scatter":
            # scatter <tipo> <qtd> x <inicio> step <passo> y <altura> wave <onda>
            kind, count = a[0], int(a[1])
            kv = {a[i]: a[i + 1] for i in range(2, len(a) - 1, 2)}
            import math
            for i in range(count):
                x = kv.get("x", 200) + i * kv.get("step", 240)
                y = kv.get("y", 380) + int(math.sin(i * 1.7) * kv.get("wave", 0))
                target = {"fragment": area["fragments"], "coin": area["coins"]}.get(kind)
                if target is None:
                    raise err("E007", f"{filename}, linha {ln['line']}, área {name.value}",
                              f"scatter não sabe espalhar {kind!r}.",
                              "scatter espalha fragment e coin em fileira com onda.",
                              "use scatter fragment ou scatter coin.")
                target.append([x, y])
                area["_fragment_lines" if kind == "fragment" else "_coin_lines"].append(ln["line"])
        else:
            raise err("E007", f"{filename}, linha {ln['line']}, área {name.value}",
                      f"a linha de conteúdo {h!r} não existe numa área.",
                      "numa área existem: name, width, theme, spawn, platform, portal, enemy, fragment, coin, secret, shop, decor e scatter.",
                      "reescreva a linha com uma dessas palavras.")
    return area


def _parse_boss(cur, filename):
    cur.expect_ident("boss")
    name = cur.expect_ident()
    boss = {"id": name.value, "line": name.line, "name": name.value, "hp": 900,
            "phases": 3, "area": None, "x": 2000, "y": 440}
    for ln in _block_lines(cur, filename, "o chefão", name.value, name.line):
        h, a = ln["head"], ln["args"]
        if h in ("name", "hp", "phases", "area"):
            boss[h] = a[0]
        elif h == "at":
            boss["x"], boss["y"] = a[0], a[1]
        else:
            raise err("E007", f"{filename}, linha {ln['line']}, chefão {name.value}",
                      f"a linha de conteúdo {h!r} não existe num chefão.",
                      "num chefão existem: name, hp, phases, area e at.",
                      "reescreva a linha com uma dessas palavras.")
    return boss
