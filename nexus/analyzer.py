"""Analisador da Nexus: tipos graduais, null safety, capacidades e conteúdo.

Toda falha vira erro que ensina em português (ver errors.py).
"""
from .errors import err
from .parser import KNOWN_EVENTS

KNOWN_TYPES = {"int", "float", "bool", "text", "Entity", "Vec2", "Color", "Time"}
SAVABLE_TYPES = {"int", "float", "bool", "text"}
KNOWN_CAPABILITIES = {"save", "audio", "vibrate", "internet", "files", "notify"}
KNOWN_ENEMIES = {"patrol", "chaser", "shooter", "flyer"}


def _tipo_literal(value, kind):
    """Nome em português do tipo de um literal, para o erro que ensina."""
    if kind == "STRING":
        return "texto"
    if isinstance(value, bool):
        return "bool (true/false)"
    if isinstance(value, int):
        return "int"
    if isinstance(value, float):
        return "float"
    if value is None:
        return "none"
    return "nome"


def _literal_combina(tipo, value, kind):
    """True/False se o literal combina com o tipo; None = não dá para julgar."""
    if value is None:
        return True  # none é tratado pela regra de opcional (E015)
    if tipo == "int":
        return isinstance(value, int) and not isinstance(value, bool)
    if tipo == "float":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if tipo == "bool":
        return isinstance(value, bool)
    if tipo == "text":
        return kind == "STRING"
    if tipo == "Entity":
        return kind == "IDENT"
    return None  # Vec2/Color/Time: formato próprio, sem falso positivo


def _checar_expressao(expr, fields, params, ent_name, ev_name, code_file):
    """Fase 8: variável não declarada (E033), tipo errado (E034) e
    divisão por zero literal (E035) detectados na compilação."""
    nodes = [expr] if expr["kind"] == "value" else [expr["left"], expr["right"]]
    for node in nodes:
        where = (f"{code_file}, linha {node['line']}, entidade {ent_name}, "
                 f"evento on {ev_name}")
        if node.get("value_kind") == "IDENT":
            nome = node["value"]
            if nome not in fields and nome not in params:
                declarados = ", ".join(sorted(set(fields) | set(params))) or "nenhum"
                raise err("E033", where,
                          f"a variável {nome!r} foi usada na expressão, mas não existe: "
                          f"não foi declarada nesta entidade nem é parâmetro do evento.",
                          "provavelmente é erro de digitação ou faltou declarar o estado; "
                          f"o que existe aqui é: {declarados}.",
                          f"declare um estado com state {nome}: int = 0 em {ent_name}, "
                          "ou corrija o nome para um dos declarados.")
        elif node.get("value_kind") == "STRING":
            raise err("E034", where,
                      f"um texto ({node['value']!r}) entrou numa conta de números e "
                      "não pode ser somado, subtraído, multiplicado nem dividido.",
                      "expressão de set é conta com estado e parâmetro numéricos; "
                      "texto entre aspas é outro tipo.",
                      "troque o texto por um número ou pelo nome de um estado numérico.")
        elif isinstance(node["value"], bool):
            raise err("E034", where,
                      "um valor true/false entrou numa conta de números e não pode "
                      "ser usado como número.",
                      "bool é verdadeiro/falso, não quantidade.",
                      "troque por um número ou por um estado int/float.")
    if expr["kind"] == "binop" and expr["op"] == "/":
        right = expr["right"]
        if (right.get("value_kind") == "NUMBER"
                and isinstance(right["value"], (int, float))
                and right["value"] == 0):
            where = (f"{code_file}, linha {right['line']}, entidade {ent_name}, "
                     f"evento on {ev_name}")
            raise err("E035", where,
                      "a expressão divide por zero, e divisão por zero não tem resultado.",
                      "o divisor é o literal 0 escrito no código, então o erro já dá "
                      "para ver na compilação, antes de o jogo rodar.",
                      "troque o 0 por um divisor diferente de zero; se o divisor vier "
                      "de variável, garanta antes que ela nunca vale zero.")


def analyze(prog: dict, data: dict, code_file: str, data_file: str) -> dict:
    """Valida código + conteúdo e devolve a NIR (representação intermediária)."""
    # capacidades
    caps = []
    for c in prog["capabilities"]:
        if c["name"] not in KNOWN_CAPABILITIES:
            raise err("E010", f"{code_file}, linha {c['line']}",
                      f"a capacidade {c['name']!r} não existe.",
                      "capacidade é o que o jogo pode fazer no aparelho, declarado para pedir só a permissão necessária.",
                      "use uma destas: save, audio, vibrate, internet ou files.")
        caps.append(c["name"])

    # ações
    seen_actions = set()
    for a in prog["actions"]:
        if a["name"] in seen_actions:
            raise err("E011", f"{code_file}, linha {a['line']}",
                      f"a ação {a['name']!r} foi declarada duas vezes.",
                      "cada ação (jump, attack, dash...) tem uma declaração só, para o controle não ficar ambíguo.",
                      f"apague a segunda declaração de action {a['name']} ou junte os binds numa só.")
        seen_actions.add(a["name"])
        if not a["binds"]:
            raise err("E012", f"{code_file}, linha {a['line']}",
                      f"a ação {a['name']!r} não está ligada a nenhum controle.",
                      "ação sem bind existe no código, mas o jogador não consegue apertar nada para usá-la.",
                      f'escreva: action {a["name"]} bind touch "{a["name"].upper()}" key "Space".')

    # entidades
    seen_entities = set()
    for ent in prog["entities"]:
        if ent["name"] in seen_entities:
            raise err("E013", f"{code_file}, linha {ent['line']}",
                      f"a entidade {ent['name']!r} foi declarada duas vezes.",
                      "cada entidade do mundo vivo tem um nome único, como cada personagem tem o seu.",
                      f"renomeie uma das entidades {ent['name']} ou junte as duas declarações.")
        seen_entities.add(ent["name"])
        fields = {}
        for st in ent["state"]:
            where = f"{code_file}, linha {st['line']}, entidade {ent['name']}"
            if st["type"] not in KNOWN_TYPES:
                raise err("E014", where,
                          f"o tipo {st['type']!r} do estado {st['name']} não existe.",
                          "os tipos da Nexus são: int, float, bool, text, Entity, Vec2, Color e Time.",
                          f"troque {st['type']} por um desses tipos.")
            if st["initial"] is None and not st["optional"]:
                raise err("E015", where,
                          f"o estado {st['name']} começou vazio (none), mas não foi declarado como podendo faltar.",
                          "na Nexus nada é nulo sem declarar: quem pode faltar leva ? no tipo.",
                          f"escreva state {st['name']}: {st['type']}? = none, ou dê um valor inicial de verdade.")
            combina = _literal_combina(st["type"], st["initial"],
                                       st.get("initial_kind"))
            if combina is False:
                raise err("E034", where,
                          f"o estado {st['name']} é do tipo {st['type']}, mas o valor "
                          f"inicial {st['initial']!r} é {_tipo_literal(st['initial'], st.get('initial_kind'))} "
                          "e não pode entrar nesse tipo.",
                          "tipo declarado é contrato: int guarda número inteiro, text "
                          "guarda texto entre aspas, bool guarda true/false.",
                          f"troque o valor inicial por um do tipo {st['type']} "
                          f"(ex.: state {st['name']}: {st['type']} = "
                          f"{ {'int': '100', 'float': '100.0', 'bool': 'false', 'text': chr(34)+'nome'+chr(34)}.get(st['type'], 'valor') }), "
                          "ou mude o tipo declarado.")
            if st["saved"] and st["type"] not in SAVABLE_TYPES:
                raise err("E016", where,
                          f"o estado {st['name']} é do tipo {st['type']} e foi marcado como saved.",
                          "save guarda número, texto e verdadeiro/falso; entidade e vetor são reconstruídos ao carregar.",
                          f"salve um dado simples de {st['name']} (ex.: o nome ou a posição em dois int) e reconstrua o resto.")
            fields[st["name"]] = st
        for ev in ent["events"]:
            where = f"{code_file}, linha {ev['line']}, entidade {ent['name']}"
            if ev["name"] not in KNOWN_EVENTS:
                raise err("E017", where,
                          f"o evento on {ev['name']} não existe.",
                          "comportamento acontece respondendo a evento conhecido do mundo vivo.",
                          "use um destes: " + ", ".join(sorted(KNOWN_EVENTS)) + ".")
            checked = set()
            params = {p["name"] for p in ev["params"]}
            for prm in ev["params"]:
                if prm["type"] not in KNOWN_TYPES:
                    raise err("E014", where,
                              f"o tipo {prm['type']!r} do parâmetro {prm['name']} não existe.",
                              "os tipos da Nexus são: int, float, bool, text, Entity, Vec2, Color e Time.",
                              f"troque {prm['type']} por um desses tipos.")
            for st in ev["body"]:
                w2 = f"{code_file}, linha {st['line']}, entidade {ent['name']}, evento on {ev['name']}"
                if st["op"] == "check":
                    if st["field"] not in fields:
                        raise err("E018", w2,
                                  f"check {st['field']} aponta para um estado que a entidade {ent['name']} não tem.",
                                  "só dá para verificar estado declarado com state dentro da própria entidade.",
                                  f"declare um estado {st['field']} em {ent['name']} ou corrija o nome.")
                    checked.add(st["field"])
                elif st["op"] == "use":
                    f = fields.get(st["field"])
                    if f is None:
                        raise err("E018", w2,
                                  f"use {st['field']} aponta para um estado que a entidade {ent['name']} não tem.",
                                  "só dá para usar estado declarado com state dentro da própria entidade.",
                                  f"declare state {st['field']} em {ent['name']} ou corrija o nome.")
                    if f["optional"] and st["field"] not in checked:
                        raise err("E019", w2,
                                  f"o estado {st['field']} pode não existir e foi usado sem verificar antes.",
                                  "é o erro clássico do chefão atacando sem alvo: o alvo saiu da área e ficou vazio.",
                                  f"escreva check {st['field']} antes de use {st['field']}, e declare o que acontece quando ele falta.")
                elif st["op"] == "set":
                    if st["field"] not in fields:
                        raise err("E018", w2,
                                  f"set {st['field']} tenta mudar um estado que a entidade {ent['name']} não tem.",
                                  "só dá para mudar estado declarado com state dentro da própria entidade.",
                                  f"declare um estado {st['field']} em {ent['name']} ou corrija o nome.")
                    _checar_expressao(st["expr"], fields, params,
                                      ent["name"], ev["name"], code_file)
                    # literal solto atribuído a estado de outro tipo (E034)
                    alvo = fields[st["field"]]
                    if st["expr"]["kind"] == "value":
                        node = st["expr"]
                        if node.get("value_kind") != "IDENT":
                            combina = _literal_combina(alvo["type"], node["value"],
                                                       node.get("value_kind"))
                            if combina is False:
                                raise err("E034", w2,
                                          f"set {st['field']} recebe {_tipo_literal(node['value'], node.get('value_kind'))} "
                                          f"({node['value']!r}), mas o estado é do tipo {alvo['type']} "
                                          "e não pode guardar esse valor.",
                                          "tipo declarado é contrato também na atribuição.",
                                          f"troque o valor por um do tipo {alvo['type']}, "
                                          "ou mude o tipo declarado do estado.")

    # sistemas
    for sys_ in prog["systems"]:
        for key, cfg in sys_["settings"].items():
            if key == "gravity" and not (0 < cfg["value"] <= 4000):
                raise err("E020", f"{code_file}, linha {cfg['line']}, sistema {sys_['name']}",
                          f"a gravidade {cfg['value']} está fora do mundo possível.",
                          "gravidade zero ou negativa faz tudo flutuar para sempre; acima de 4000 o pulo morre.",
                          "use um valor entre 800 e 2400 para plataforma 2D (o Marco 0 usa 1800).")

    _analyze_app(prog, code_file)

    _analyze_data(prog, data, data_file)

    # metadados internos do analisador não entram na NIR: o jogo gerado
    # continua byte a byte o mesmo, só a detecção ficou mais estrita.
    for ent in prog["entities"]:
        for ev in ent["events"]:
            for st in ev["body"]:
                expr = st.get("expr")
                if expr:
                    for node in ([expr] if expr["kind"] == "value"
                                 else [expr["left"], expr["right"]]):
                        node.pop("value_kind", None)
    for area in data["areas"]:
        for chave in [k for k in area if k.startswith("_")]:
            del area[chave]

    # NIR: o mundo vivo em forma neutra, sem conhecer destino nenhum
    nir = {
        "game": prog["game"], "version": prog["version"],
        "capabilities": caps,
        "actions": [{"name": a["name"], "binds": a["binds"]} for a in prog["actions"]],
        "rules": {k: v["value"] for k, v in prog["rules"].items()},
        "entities": [{"name": e["name"],
                      "state": [{k: s[k] for k in ("name", "type", "optional", "initial", "saved")}
                                for s in e["state"]],
                      "events": [{"name": ev["name"], "params": ev["params"], "body": ev["body"]}
                                 for ev in e["events"]]}
                     for e in prog["entities"]],
        "systems": {s["name"]: {k: v["value"] for k, v in s["settings"].items()}
                    for s in prog["systems"]},
        "areas": data["areas"], "missions": data["missions"], "items": data["items"],
        "boss": data["boss"], "unlocks": data["unlocks"],
    }
    if prog.get("app") is not None or prog.get("screens"):
        # destino aplicativo: só entra na NIR do app; a NIR do jogo
        # continua byte a byte a mesma dos destinos já provados.
        nir["app"] = prog.get("app")
        nir["screens"] = [{k: v for k, v in sc.items() if not k.startswith("_")}
                          for sc in prog.get("screens", [])]
    return nir


def _analyze_data(prog, data, data_file):
    area_ids = {a["id"] for a in data["areas"]}
    if len(area_ids) != len(data["areas"]):
        raise err("E021", data_file, "duas áreas têm o mesmo nome.",
                  "cada área do mundo tem um nome único para o portal saber para onde vai.",
                  "renomeie uma das áreas repetidas.")
    total_fragments = 0
    enemy_types = set()
    for area in data["areas"]:
        total_fragments += len(area["fragments"])
        largura = area["width"]
        if area.get("_spawn_count", 2) != 2 or len(area["spawn"]) != 2 or \
                not all(isinstance(v, (int, float)) and not isinstance(v, bool)
                        for v in area["spawn"]):
            raise err("E036", f"{data_file}, linha {area.get('_spawn_line', area['line'])}, área {area['id']}",
                      f"o spawn da área {area['id']} tem {area.get('_spawn_count', len(area['spawn']))} "
                      "coordenada(s), mas posição precisa de 2 coordenadas: x e y.",
                      "spawn é o ponto onde o jogador nasce: sem o y, não dá para "
                      "saber a altura; com coordenada a mais, sobra número sem sentido.",
                      "escreva spawn x y, por exemplo spawn 140 440.")
        sx, sy = area["spawn"]
        if not (0 <= sx <= largura) or sy < 0:
            raise err("E037", f"{data_file}, linha {area.get('_spawn_line', area['line'])}, área {area['id']}",
                      f"o spawn ({sx}, {sy}) está fora dos limites da área {area['id']}, "
                      f"que vai de x 0 até x {largura}.",
                      "jogador nascendo fora da área cai no vazio ou nasce preso na parede.",
                      f"mova o spawn para dentro da área, com x entre 0 e {largura} e y positivo.")
        for rotulo, itens, linhas in (
                ("fragmento", area["fragments"], area.get("_fragment_lines", [])),
                ("moeda", area["coins"], area.get("_coin_lines", []))):
            for i, pos in enumerate(itens):
                linha = linhas[i] if i < len(linhas) else area["line"]
                if len(pos) != 2 or not all(
                        isinstance(v, (int, float)) and not isinstance(v, bool)
                        for v in pos):
                    raise err("E036", f"{data_file}, linha {linha}, área {area['id']}",
                              f"um(a) {rotulo} da área {area['id']} tem {len(pos)} "
                              "coordenada(s), mas posição precisa de 2 coordenadas: x e y.",
                              "coletável sem x e y não tem lugar no mundo.",
                              f"escreva {rotulo} com x e y, por exemplo fragment at 350 380.")
                x, y = pos
                if not (0 <= x <= largura) or y < 0:
                    raise err("E037", f"{data_file}, linha {linha}, área {area['id']}",
                              f"um(a) {rotulo} em ({x}, {y}) está fora dos limites da "
                              f"área {area['id']}, que vai de x 0 até x {largura}.",
                              "coletável fora da área nunca pode ser pegado, e a "
                              "coleção registrada nunca fecha a conta.",
                              f"mova o(a) {rotulo} para dentro da área, com x entre "
                              f"0 e {largura} e y positivo, ou aumente o width da área.")
        if len(area["platforms"]) < 3:
            raise err("E022", f"{data_file}, linha {area['line']}, área {area['id']}",
                      f"a área {area['id']} tem só {len(area['platforms'])} plataforma(s).",
                      "área de jogo gigantesco precisa de chão, caminho e altura para explorar.",
                      "adicione plataformas com platform x y largura altura.")
        for p in area["portals"]:
            if p["to"] not in area_ids:
                raise err("E023", f"{data_file}, linha {p['line']}, área {area['id']}",
                          f"o portal leva para a área {p['to']!r}, que não existe.",
                          "portal sem destino jogaria o jogador no vazio.",
                          "aponte o portal para uma área declarada: " + ", ".join(sorted(area_ids)) + ".")
        for e in area["enemies"]:
            enemy_types.add(e["type"])
            if e["type"] not in KNOWN_ENEMIES:
                raise err("E024", f"{data_file}, linha {e['line']}, área {area['id']}",
                          f"o inimigo do tipo {e['type']!r} não existe.",
                          "os tipos de inimigo da Nexus Jogo têm IA própria declarada.",
                          "use um destes: patrol, chaser, shooter ou flyer.")
    declared = prog["rules"].get("fragments_total", {}).get("value")
    if declared is not None and total_fragments != declared:
        raise err("E025", data_file,
                  f"o mundo tem {total_fragments} fragmentos, mas a regra declara {declared}.",
                  "coleção registrada precisa fechar a conta, senão o jogador nunca completa.",
                  f"ajuste os fragment/scatter das áreas para somar {declared}, ou corrija a regra.")
    missing = KNOWN_ENEMIES - enemy_types
    if missing:
        raise err("E026", data_file,
                  "faltam tipos de inimigo no mundo: " + ", ".join(sorted(missing)) + ".",
                  "a fatia de prova exige as 4 IAs funcionando ao mesmo tempo.",
                  "adicione enemy " + sorted(missing)[0] + " em alguma área.")
    boss = data["boss"]
    if boss is None:
        raise err("E027", data_file, "o mundo não tem chefão declarado.",
                  "a missão principal da fatia termina num chefão com fases.",
                  "declare boss com name, hp, phases, area e at.")
    if boss["phases"] < 3:
        raise err("E028", f"{data_file}, linha {boss['line']}, chefão {boss['id']}",
                  f"o chefão tem só {boss['phases']} fase(s).",
                  "chefão da Nexus muda de padrão ao perder vida: no mínimo 3 fases.",
                  "declare phases 3 ou mais e padrões diferentes por fase.")
    if boss["area"] not in area_ids:
        raise err("E023", f"{data_file}, linha {boss['line']}, chefão {boss['id']}",
                  f"o chefão mora na área {boss['area']!r}, que não existe.",
                  "chefão sem área nunca aparece para o jogador.",
                  "aponte area para uma área declarada: " + ", ".join(sorted(area_ids)) + ".")
    seen_missions = set()
    for m in data["missions"]:
        if m.get("id") in seen_missions:
            raise err("E029", f"{data_file}, linha {m['_line']}",
                      f"a missão {m.get('id')!r} foi declarada duas vezes.",
                      "cada missão tem um id único para o progresso não misturar.",
                      "renomeie uma das missões repetidas.")
        seen_missions.add(m.get("id"))
    mains = [m for m in data["missions"] if m.get("kind") == "main"]
    sides = [m for m in data["missions"] if m.get("kind") == "side"]
    if len(mains) != 1 or len(sides) < 5:
        raise err("E030", data_file,
                  f"o mundo tem {len(mains)} missão(ões) principal(is) e {len(sides)} secundária(s).",
                  "a fatia de prova exige 1 principal e pelo menos 5 secundárias.",
                  "declare mission kind main uma vez e mission kind side pelo menos 5 vezes.")
    for item in data["items"]:
        if not isinstance(item.get("price"), (int, float)) or item["price"] <= 0:
            raise err("E031", f"{data_file}, linha {item['_line']}",
                      f"o item {item.get('id')!r} tem preço {item.get('price')!r}.",
                      "loja com preço zero ou negativo quebra a economia do jogo.",
                      "declare price com um número positivo de moedas.")
    levels = [u.get("level") for u in data["unlocks"]]
    if len(data["unlocks"]) < 3 or levels != sorted(levels) or len(set(levels)) != len(levels):
        raise err("E032", data_file,
                  "os desbloqueios de habilidade não formam uma progressão válida.",
                  "progressão precisa de pelo menos 3 habilidades, em níveis crescentes e diferentes.",
                  "declare unlock em níveis crescentes, por exemplo level 2, level 3 e level 4.")


KNOWN_SHOWS = {"progress", "areas", "boss", "stats", "level", "collection"}
KNOWN_LISTS = {"fragments", "missions", "items", "secrets", "areas",
               "unlocks", "enemies", "notes", "goals"}
KNOWN_FORMS = {"notes", "goals", "progress"}
KNOWN_FILTERS = {"area", "kind", "status"}


def _analyze_app(prog, code_file):
    """Nexus App (destino 3): tela/componente/lista/formulário/navegação
    validados com erro que ensina, códigos E038-E042."""
    import re as _re
    app = prog.get("app")
    screens = prog.get("screens", [])
    if app is None and not screens:
        return
    if app is not None:
        pkg = str(app.get("package", ""))
        if not _re.fullmatch(r"[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+", pkg):
            raise err("E042", f"{code_file}, linha {app['line']}",
                      f"o pacote {pkg!r} do aplicativo não é um nome de pacote Android válido.",
                      "pacote Android é minúsculo, com pontos separando as partes, "
                      "ex.: com.maycon.nexuscompanheiro; é a identidade do app no aparelho.",
                      "escreva package com um nome nesse formato, sem espaços nem maiúsculas.")
        if not screens:
            raise err("E041", f"{code_file}, linha {app['line']}",
                      "o aplicativo foi declarado, mas não tem nenhuma tela.",
                      "aplicativo sem screen abre em branco: tela é a entidade "
                      "que o usuário vê e toca.",
                      "declare pelo menos uma tela, ex.: screen painel { title \"Painel\" shows progress }.")
    seen = set()
    for sc in screens:
        where = f"{code_file}, linha {sc['line']}, tela {sc['id']}"
        if sc["id"] in seen:
            raise err("E038", where,
                      f"a tela {sc['id']!r} foi declarada duas vezes.",
                      "cada tela tem um nome único para a navegação saber para onde vai.",
                      f"renomeie uma das telas {sc['id']} ou junte os componentes numa só.")
        seen.add(sc["id"])
        for comp in sc["shows"]:
            if comp not in KNOWN_SHOWS:
                raise err("E039", where,
                          f"o componente shows {comp!r} não existe no Nexus App.",
                          "shows mostra um painel pronto do mundo vivo: " +
                          ", ".join(sorted(KNOWN_SHOWS)) + ".",
                          "troque por um desses painéis ou declare uma list.")
        for lst in sc["lists"]:
            if lst["kind"] not in KNOWN_LISTS:
                raise err("E039", f"{code_file}, linha {lst['line']}, tela {sc['id']}",
                          f"a lista {lst['kind']!r} não existe no Nexus App.",
                          "list mostra uma coleção do conteúdo-dado: " +
                          ", ".join(sorted(KNOWN_LISTS)) + ".",
                          "troque por uma dessas coleções.")
        for form in sc["forms"]:
            if form not in KNOWN_FORMS:
                raise err("E039", where,
                          f"o formulário {form!r} não existe no Nexus App.",
                          "form guarda entrada do usuário salva no aparelho: " +
                          ", ".join(sorted(KNOWN_FORMS)) + ".",
                          "troque por um desses formulários.")
        if sc.get("filter") is not None and sc["filter"] not in KNOWN_FILTERS:
            raise err("E039", where,
                      f"o filtro {sc['filter']!r} não existe no Nexus App.",
                      "filter recorta a lista por: " + ", ".join(sorted(KNOWN_FILTERS)) + ".",
                      "troque por um desses filtros ou apague a linha filter.")
    for sc in screens:
        for target in sc["nav"]:
            if target not in seen:
                raise err("E040", f"{code_file}, linha {sc['line']}, tela {sc['id']}",
                          f"a navegação leva para a tela {target!r}, que não existe.",
                          "botão de navegação sem destino deixaria o usuário preso ou o app fecharia.",
                          "aponte nav para uma tela declarada: " + ", ".join(sorted(seen)) + ".")
