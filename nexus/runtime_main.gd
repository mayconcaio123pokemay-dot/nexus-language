# Runtime Nexus (backend GDScript/Godot) — gerado pelo compilador Nexus.
# Mundo vivo: entidades com estado, comportamento por evento, conteúdo-dado.
# Mesma NIR do Marco 0 (navegador); aqui ela vira jogo Android de verdade.
# Visual, som e música são gerados por código: zero asset externo.
extends Node2D

const NIR_JSON := """__NIR_JSON__"""
const SAVE_PATH := "user://nexus-reino-partido-save.json"
const SAVE_VERSION := 1
const VIEW_W := 1280.0
const VIEW_H := 720.0

var nir: Dictionary = {}
var gravity := 1800.0
var attack_damage := 34.0
var screen := "title" # title | playing | paused | map | shop | end
var time := 0.0
var toast := ""
var toast_t := 0.0
var player: Dictionary = {}
var area_id := "hub"
var visited := {}
var collected_fragments := {}
var collected_coins := {}
var found_secrets := {}
var defeated := {}
var purchases := 0
var coins_collected := 0
var enemies_defeated := 0
var boss = null
var boss_defeated := false
var enemies: Array = []
var fragments: Array = []
var coins: Array = []
var secrets: Array = []
var particles: Array = []
var projectiles: Array = []
var particle_cap := 600
var projectile_cap := 120
var cam_x := 0.0
var held := {}
var pressed := {}
var touch_actions := {} # índice do toque -> ação
var font: Font
var audio_players: Array = []
var audio_idx := 0
var music_t := 0.0
var music_step := 0
var autosave_t := 0.0
var swing_t := 0.0
var rng := RandomNumberGenerator.new()

const THEMES := {
	"hub": {"sky_top": Color(0.16, 0.35, 0.62), "sky_bot": Color(0.55, 0.78, 0.92),
		"far": Color(0.25, 0.45, 0.55), "near": Color(0.16, 0.38, 0.30),
		"ground": Color(0.30, 0.55, 0.28), "plat": Color(0.45, 0.35, 0.22), "accent": Color(1.0, 0.84, 0.37)},
	"floresta": {"sky_top": Color(0.05, 0.25, 0.22), "sky_bot": Color(0.35, 0.65, 0.45),
		"far": Color(0.08, 0.32, 0.24), "near": Color(0.05, 0.24, 0.16),
		"ground": Color(0.16, 0.42, 0.20), "plat": Color(0.36, 0.26, 0.16), "accent": Color(0.55, 1.0, 0.65)},
	"caverna": {"sky_top": Color(0.03, 0.03, 0.10), "sky_bot": Color(0.16, 0.12, 0.30),
		"far": Color(0.10, 0.09, 0.22), "near": Color(0.07, 0.06, 0.16),
		"ground": Color(0.24, 0.22, 0.34), "plat": Color(0.32, 0.30, 0.44), "accent": Color(0.55, 0.91, 1.0)},
	"castelo": {"sky_top": Color(0.22, 0.08, 0.28), "sky_bot": Color(0.62, 0.30, 0.35),
		"far": Color(0.30, 0.16, 0.34), "near": Color(0.20, 0.10, 0.24),
		"ground": Color(0.36, 0.30, 0.40), "plat": Color(0.48, 0.40, 0.50), "accent": Color(1.0, 0.45, 0.55)},
}

func _ready() -> void:
	rng.randomize()
	nir = JSON.parse_string(NIR_JSON)
	var systems: Dictionary = nir.get("systems", {})
	gravity = float(systems.get("Physics", {}).get("gravity", 1800))
	attack_damage = float(systems.get("Combat", {}).get("attack_damage", 34))
	font = ThemeDB.fallback_font
	for i in 10:
		var ap := AudioStreamPlayer.new()
		add_child(ap)
		audio_players.append(ap)
	reset_game()
	if "--nexus-selftest" in OS.get_cmdline_user_args():
		_selftest()

func reset_game() -> void:
	player = {"x": 140.0, "y": 440.0, "w": 34.0, "h": 52.0, "vx": 0.0, "vy": 0.0,
		"facing": 1.0, "on_ground": false, "jumps": 0, "dash_t": 0.0, "dash_cd": 0.0,
		"atk_cd": 0.0, "special_cd": 0.0, "invuln": 0.0, "max_energy": 100.0,
		"speed_bonus": 0.0, "magnet": false, "hp": 100.0, "max_hp": 100.0,
		"energy": 100.0, "level": 1, "xp": 0, "coins": 0, "fragments": 0, "potions": 2}
	for e in nir.get("entities", []):
		if e.get("name") == "Player":
			for s in e.get("state", []):
				if s.get("initial") != null:
					player[s["name"]] = s["initial"]
	visited = {"hub": true}
	collected_fragments = {}
	collected_coins = {}
	found_secrets = {}
	defeated = {}
	purchases = 0
	coins_collected = 0
	enemies_defeated = 0
	boss = null
	boss_defeated = false
	particles.clear()
	projectiles.clear()
	load_area("hub", true)

func area() -> Dictionary:
	for a in nir.get("areas", []):
		if a["id"] == area_id:
			return a
	return nir["areas"][0]

# Carregamento por partes: só a área atual vive como entidade ativa.
func load_area(id: String, at_spawn: bool) -> void:
	area_id = id
	visited[id] = true
	var a := area()
	if at_spawn:
		player["x"] = float(a["spawn"][0])
		player["y"] = float(a["spawn"][1])
	player["vx"] = 0.0
	player["vy"] = 0.0
	enemies = []
	for i in a["enemies"].size():
		var e: Dictionary = a["enemies"][i]
		enemies.append({"id": id + ":" + str(i), "type": e["type"],
			"x": float(e["x"]), "y": float(e["y"]), "w": 36.0, "h": 44.0,
			"vx": 0.0, "vy": 0.0, "hp": float(e["hp"]), "max_hp": float(e["hp"]),
			"home_x": float(e["x"]), "home_y": float(e["y"]), "dir": 1.0,
			"t": rng.randf() * 6.0, "shoot_cd": 1.0 + rng.randf(),
			"alive": not defeated.has(id + ":" + str(i)), "flash": 0.0})
	fragments = []
	for i in a["fragments"].size():
		var f: Array = a["fragments"][i]
		fragments.append({"id": id + ":f" + str(i), "x": float(f[0]), "y": float(f[1]),
			"w": 22.0, "h": 22.0, "taken": collected_fragments.has(id + ":f" + str(i))})
	coins = []
	for i in a["coins"].size():
		var c: Array = a["coins"][i]
		coins.append({"id": id + ":c" + str(i), "x": float(c[0]), "y": float(c[1]),
			"w": 18.0, "h": 18.0, "taken": collected_coins.has(id + ":c" + str(i))})
	secrets = []
	for i in a["secrets"].size():
		var s: Dictionary = a["secrets"][i]
		secrets.append({"id": id + ":s" + str(i), "x": float(s["x"]), "y": float(s["y"]),
			"w": 30.0, "h": 30.0, "name": s["name"],
			"found": found_secrets.has(id + ":s" + str(i))})
	projectiles.clear()
	var b: Dictionary = nir.get("boss", {})
	if not b.is_empty() and b.get("area") == id and not boss_defeated:
		if boss == null or boss.get("area_id") != id:
			boss = {"area_id": id, "name": b["name"], "x": float(b["x"]), "y": float(b["y"]),
				"w": 84.0, "h": 104.0, "vx": 0.0, "vy": 0.0, "hp": float(b["hp"]),
				"max_hp": float(b["hp"]), "phase": 1, "t": 0.0, "state": "idle",
				"state_t": 2.0, "flash": 0.0, "alive": true, "dir": 1.0}

func unlocks() -> Dictionary:
	var u := {}
	for un in nir.get("unlocks", []):
		u[un["id"]] = int(player["level"]) >= int(un["level"])
	return u

func say(msg: String) -> void:
	toast = msg
	toast_t = 3.2

func burst(x: float, y: float, n: int, color: Color) -> void:
	for i in n:
		if particles.size() >= particle_cap:
			particles.pop_front()
		var ang := rng.randf() * TAU
		var sp := 60.0 + rng.randf() * 260.0
		particles.append({"x": x, "y": y, "vx": cos(ang) * sp,
			"vy": sin(ang) * sp - 80.0, "life": 0.5 + rng.randf() * 0.6,
			"color": color, "r": 2.0 + rng.randf() * 3.0})

func gain_xp(n: int) -> void:
	player["xp"] = int(player["xp"]) + n
	var lvl := 1
	for un in nir.get("unlocks", []):
		if int(player["xp"]) >= int(un["xp"]):
			lvl += 1
	if lvl > int(player["level"]):
		player["level"] = lvl
		player["hp"] = minf(float(player["max_hp"]), float(player["hp"]) + 40.0)
		var nome := ""
		for un in nir.get("unlocks", []):
			if int(un["level"]) == lvl:
				nome = un["name"]
		say("Nível " + str(lvl) + "!" + (" Nova habilidade: " + nome if nome != "" else ""))
		burst(player["x"] + 17, player["y"] + 20, 40, Color(1, 0.84, 0.37))
		sfx(880.0, 0.25, 0.25)

func travel_to(id: String) -> bool:
	if not visited.has(id):
		return false
	load_area(id, true)
	screen = "playing"
	say(area()["name"])
	save_game()
	return true

func buy(item_id: String) -> bool:
	for item in nir.get("items", []):
		if item["id"] == item_id:
			if int(player["coins"]) < int(item["price"]):
				sfx(160.0, 0.15, 0.2)
				return false
			player["coins"] = int(player["coins"]) - int(item["price"])
			purchases += 1
			match item["effect"]:
				"potion":
					player["potions"] = int(player["potions"]) + int(item["amount"])
				"maxhp":
					player["max_hp"] = float(player["max_hp"]) + float(item["amount"])
					player["hp"] = float(player["hp"]) + float(item["amount"])
				"maxenergy":
					player["max_energy"] = float(player["max_energy"]) + float(item["amount"])
					player["energy"] = player["max_energy"]
				"speed":
					player["speed_bonus"] = float(player["speed_bonus"]) + float(item["amount"])
				"magnet":
					player["magnet"] = true
			say("Comprou: " + item["name"])
			sfx(1320.0, 0.18, 0.22)
			save_game()
			return true
	return false

func use_potion() -> bool:
	if int(player["potions"]) > 0 and float(player["hp"]) < float(player["max_hp"]):
		player["potions"] = int(player["potions"]) - 1
		player["hp"] = minf(float(player["max_hp"]), float(player["hp"]) + 50.0)
		burst(player["x"] + 17, player["y"] + 26, 18, Color(0.49, 1, 0.54))
		sfx(660.0, 0.2, 0.2)
		return true
	return false

func hurt_player(dmg: float, from_x: float) -> void:
	if float(player["invuln"]) > 0.0 or screen != "playing":
		return
	player["hp"] = float(player["hp"]) - dmg
	player["invuln"] = 0.9
	player["vx"] = (-260.0 if float(player["x"]) < from_x else 260.0)
	player["vy"] = -320.0
	burst(player["x"] + 17, player["y"] + 26, 14, Color(1, 0.42, 0.42))
	sfx(220.0, 0.18, 0.25)
	if float(player["hp"]) <= 0.0:
		player["hp"] = player["max_hp"]
		player["coins"] = maxi(0, int(player["coins"]) - 10)
		say("Você caiu... e acordou na entrada da área. (-10 moedas)")
		var a := area()
		player["x"] = float(a["spawn"][0])
		player["y"] = float(a["spawn"][1])
		player["vx"] = 0.0
		player["vy"] = 0.0
		save_game()

func missions() -> Array:
	var progress := {"fragments": collected_fragments.size(),
		"coins": coins_collected, "enemies": enemies_defeated,
		"secrets": found_secrets.size(), "areas": visited.size(),
		"purchases": purchases}
	var out: Array = []
	for m in nir.get("missions", []):
		var goal_key := ""
		var goal := 0
		for k in m.keys():
			if String(k).begins_with("goal_"):
				goal_key = String(k).substr(5)
				goal = int(m[k])
		var done: bool = int(progress.get(goal_key, 0)) >= goal
		if m["kind"] == "main":
			done = done and boss_defeated
		out.append({"id": m["id"], "kind": m["kind"], "title": m["title"],
			"progress": mini(int(progress.get(goal_key, 0)), goal),
			"goal": goal, "done": done})
	return out

func entity_count() -> int:
	var n: int = area()["platforms"].size() + secrets.size() + particles.size() + projectiles.size() + 1
	for e in enemies:
		if e["alive"]:
			n += 1
	for f in fragments:
		if not f["taken"]:
			n += 1
	for c in coins:
		if not c["taken"]:
			n += 1
	if boss != null and boss["alive"]:
		n += 1
	return n

func overlap(a: Dictionary, b: Dictionary) -> bool:
	return a["x"] < b["x"] + b["w"] and a["x"] + a["w"] > b["x"] \
		and a["y"] < b["y"] + b["h"] and a["y"] + a["h"] > b["y"]

# ---------------------------------------------------------------- simulação
func step(dt: float, input: Dictionary) -> void:
	time += dt
	if toast_t > 0.0:
		toast_t -= dt
	if swing_t > 0.0:
		swing_t -= dt
	if screen == "title":
		if input.get("confirm", false) or input.get("jump", false):
			screen = "playing"
		return
	if input.get("pause", false) and screen in ["playing", "paused"]:
		screen = "paused" if screen == "playing" else "playing"
		if screen == "paused":
			save_game()
		return
	if input.get("map", false) and screen in ["playing", "map"]:
		screen = "map" if screen == "playing" else "playing"
		return
	if screen == "map":
		var ids: Array = []
		for a in nir["areas"]:
			ids.append(a["id"])
		for i in ids.size():
			if input.get("travel" + str(i + 1), false):
				travel_to(ids[i])
		return
	if screen == "shop":
		if input.get("interact", false) or input.get("pause", false):
			screen = "playing"
		return
	if screen != "playing":
		return
	var p := player
	var a := area()
	var un := unlocks()
	p["invuln"] = maxf(0.0, float(p["invuln"]) - dt)
	p["atk_cd"] = maxf(0.0, float(p["atk_cd"]) - dt)
	p["dash_cd"] = maxf(0.0, float(p["dash_cd"]) - dt)
	p["special_cd"] = maxf(0.0, float(p["special_cd"]) - dt)
	p["energy"] = minf(float(p["max_energy"]), float(p["energy"]) + 14.0 * dt)
	var speed := 330.0 + float(p["speed_bonus"])
	if float(p["dash_t"]) > 0.0:
		p["dash_t"] = float(p["dash_t"]) - dt
		p["vx"] = float(p["facing"]) * 780.0
		burst(p["x"] + 17, p["y"] + 30, 2, Color(0.55, 0.91, 1))
	else:
		if input.get("left", false):
			p["vx"] = -speed
			p["facing"] = -1.0
		elif input.get("right", false):
			p["vx"] = speed
			p["facing"] = 1.0
		else:
			p["vx"] = float(p["vx"]) * (0.7 if p["on_ground"] else 0.92)
	if input.get("dash", false) and un.get("dash", false) and float(p["dash_cd"]) <= 0.0 and float(p["energy"]) >= 20.0:
		p["dash_t"] = 0.16
		p["dash_cd"] = 0.7
		p["energy"] = float(p["energy"]) - 20.0
		p["invuln"] = maxf(float(p["invuln"]), 0.2)
		sfx(520.0, 0.12, 0.18)
	if input.get("jump_pressed", false):
		if p["on_ground"]:
			p["vy"] = -780.0
			p["jumps"] = 1
			p["on_ground"] = false
			sfx(440.0, 0.12, 0.16)
		elif un.get("double_jump", false) and int(p["jumps"]) < 2:
			p["vy"] = -700.0
			p["jumps"] = 2
			burst(p["x"] + 17, p["y"] + 52, 12, Color(0.79, 0.72, 1))
			sfx(620.0, 0.12, 0.16)
	if not input.get("jump_held", false) and float(p["vy"]) < -300.0:
		p["vy"] = -300.0
	p["vy"] = minf(1150.0, float(p["vy"]) + gravity * dt)
	move_and_collide(p, dt, a)
	p["x"] = clampf(float(p["x"]), 0.0, float(a["width"]) - float(p["w"]))
	if float(p["y"]) > 900.0:
		p["x"] = float(a["spawn"][0])
		p["y"] = float(a["spawn"][1])
		p["vy"] = 0.0
	if input.get("attack", false) and float(p["atk_cd"]) <= 0.0:
		p["atk_cd"] = 0.32
		swing_t = 0.18
		sfx(300.0, 0.08, 0.14)
		var hit := {"x": p["x"] + p["w"] if float(p["facing"]) > 0 else p["x"] - 52.0,
			"y": p["y"] - 6.0, "w": 52.0, "h": 64.0}
		for e in enemies:
			if e["alive"] and overlap(hit, e):
				damage_enemy(e, attack_damage)
		if boss != null and boss["alive"] and boss["area_id"] == area_id and overlap(hit, boss):
			damage_boss(attack_damage)
	if input.get("special", false) and un.get("nova", false) and float(p["special_cd"]) <= 0.0 and float(p["energy"]) >= 45.0:
		p["special_cd"] = 1.2
		p["energy"] = float(p["energy"]) - 45.0
		burst(p["x"] + 17, p["y"] + 26, 70, Color(1, 0.62, 0.96))
		sfx(180.0, 0.35, 0.28)
		var nova := {"x": p["x"] - 130.0, "y": p["y"] - 90.0, "w": 294.0, "h": 232.0}
		for e in enemies:
			if e["alive"] and overlap(nova, e):
				damage_enemy(e, 55.0)
		if boss != null and boss["alive"] and boss["area_id"] == area_id and overlap(nova, boss):
			damage_boss(55.0)
	if input.get("potion", false):
		use_potion()
	if input.get("interact", false):
		for portal in a["portals"]:
			if absf(float(p["x"]) - float(portal["x"])) < 70.0 and absf(float(p["y"]) - float(portal["y"])) < 110.0:
				load_area(portal["to"], true)
				say(area()["name"])
				sfx(740.0, 0.2, 0.2)
				save_game()
				return
		if a.get("shop") != null and absf(float(p["x"]) - float(a["shop"][0])) < 90.0 \
				and absf(float(p["y"]) - float(a["shop"][1])) < 120.0:
			screen = "shop"
			return
	update_enemies(dt)
	update_boss(dt)
	update_projectiles(dt)
	update_pickups(dt)
	var alive_particles: Array = []
	for pt in particles:
		pt["life"] = float(pt["life"]) - dt
		pt["x"] = float(pt["x"]) + float(pt["vx"]) * dt
		pt["y"] = float(pt["y"]) + float(pt["vy"]) * dt
		pt["vy"] = float(pt["vy"]) + 500.0 * dt
		if float(pt["life"]) > 0.0:
			alive_particles.append(pt)
	particles = alive_particles

func move_and_collide(ent: Dictionary, dt: float, a: Dictionary) -> void:
	ent["x"] = float(ent["x"]) + float(ent["vx"]) * dt
	for pl in a["platforms"]:
		var r := {"x": float(pl[0]), "y": float(pl[1]), "w": float(pl[2]), "h": float(pl[3])}
		if overlap(ent, r):
			if float(ent["vx"]) > 0.0:
				ent["x"] = r["x"] - float(ent["w"])
			elif float(ent["vx"]) < 0.0:
				ent["x"] = r["x"] + r["w"]
	ent["y"] = float(ent["y"]) + float(ent["vy"]) * dt
	ent["on_ground"] = false
	for pl in a["platforms"]:
		var r := {"x": float(pl[0]), "y": float(pl[1]), "w": float(pl[2]), "h": float(pl[3])}
		if overlap(ent, r):
			if float(ent["vy"]) > 0.0:
				ent["y"] = r["y"] - float(ent["h"])
				ent["vy"] = 0.0
				ent["on_ground"] = true
				ent["jumps"] = 0
			elif float(ent["vy"]) < 0.0:
				ent["y"] = r["y"] + r["h"]
				ent["vy"] = 0.0

func damage_enemy(e: Dictionary, dmg: float) -> void:
	e["hp"] = float(e["hp"]) - dmg
	e["flash"] = 0.15
	e["x"] = float(e["x"]) + float(player["facing"]) * 14.0
	burst(e["x"] + 18, e["y"] + 22, 10, Color(1, 0.72, 0.42))
	sfx(260.0, 0.1, 0.18)
	if float(e["hp"]) <= 0.0 and e["alive"]:
		e["alive"] = false
		defeated[e["id"]] = true
		enemies_defeated += 1
		var xp: int = {"patrol": 18, "chaser": 26, "shooter": 24, "flyer": 22}.get(e["type"], 20)
		player["coins"] = int(player["coins"]) + 4
		burst(e["x"] + 18, e["y"] + 22, 30, Color(1, 0.54, 0.37))
		gain_xp(xp)

func damage_boss(dmg: float) -> void:
	if boss == null or not boss["alive"]:
		return
	boss["hp"] = float(boss["hp"]) - dmg
	boss["flash"] = 0.15
	burst(boss["x"] + 42, boss["y"] + 50, 12, Color(1, 0.42, 0.62))
	sfx(200.0, 0.12, 0.2)
	var frac := float(boss["hp"]) / float(boss["max_hp"])
	var new_phase := 3 if frac <= 0.33 else (2 if frac <= 0.66 else 1)
	if new_phase > int(boss["phase"]):
		boss["phase"] = new_phase
		say("O Guardião entrou na fase " + str(new_phase) + "! O padrão mudou!")
		burst(boss["x"] + 42, boss["y"] + 50, 80, Color(1, 0.22, 0.38))
		sfx(140.0, 0.4, 0.3)
	if float(boss["hp"]) <= 0.0:
		boss["alive"] = false
		boss_defeated = true
		player["coins"] = int(player["coins"]) + 150
		burst(boss["x"] + 42, boss["y"] + 50, 160, Color(1, 0.84, 0.37))
		say("O Guardião caiu! O Reino Partido respira de novo.")
		screen = "end"
		gain_xp(160)
		save_game()

func shoot(x: float, y: float, dx: float, dy: float, speed: float, dmg: float, color: Color) -> void:
	if projectiles.size() >= projectile_cap:
		projectiles.pop_front()
	var d := sqrt(dx * dx + dy * dy)
	if d < 0.001:
		d = 1.0
	projectiles.append({"x": x, "y": y, "w": 12.0, "h": 12.0,
		"vx": dx / d * speed, "vy": dy / d * speed, "dmg": dmg,
		"color": color, "life": 3.0})

func update_enemies(dt: float) -> void:
	var p := player
	var a := area()
	for e in enemies:
		if not e["alive"]:
			continue
		e["t"] = float(e["t"]) + dt
		e["flash"] = maxf(0.0, float(e["flash"]) - dt)
		var dx := (float(p["x"]) + 17.0) - (float(e["x"]) + 18.0)
		var dy := (float(p["y"]) + 26.0) - (float(e["y"]) + 22.0)
		var dist := sqrt(dx * dx + dy * dy)
		match e["type"]:
			"patrol":
				e["x"] = float(e["x"]) + float(e["dir"]) * 70.0 * dt
				if absf(float(e["x"]) - float(e["home_x"])) > 170.0:
					e["dir"] = -float(e["dir"])
			"chaser":
				if dist < 420.0:
					e["x"] = float(e["x"]) + signf(dx) * 165.0 * dt
				else:
					e["x"] = float(e["x"]) + sin(float(e["t"]) * 0.8) * 40.0 * dt
			"shooter":
				e["shoot_cd"] = float(e["shoot_cd"]) - dt
				if dist < 560.0 and float(e["shoot_cd"]) <= 0.0:
					e["shoot_cd"] = 1.7
					shoot(e["x"] + 18, e["y"] + 18, dx, dy, 330.0, 12.0, Color(1, 0.37, 0.47))
			"flyer":
				var tx: float = float(p["x"]) if dist < 520.0 else float(e["home_x"])
				var ty: float = (float(p["y"]) - 90.0 if dist < 520.0 else float(e["home_y"])) \
					+ sin(float(e["t"]) * 3.0) * 26.0
				e["x"] = float(e["x"]) + clampf(tx - float(e["x"]), -1.0, 1.0) * 150.0 * dt
				e["y"] = float(e["y"]) + clampf(ty - float(e["y"]), -1.0, 1.0) * 130.0 * dt
		if e["type"] != "flyer":
			e["vy"] = minf(1000.0, float(e["vy"]) + gravity * dt)
			e["y"] = float(e["y"]) + float(e["vy"]) * dt
			for pl in a["platforms"]:
				var r := {"x": float(pl[0]), "y": float(pl[1]), "w": float(pl[2]), "h": float(pl[3])}
				if overlap(e, r) and float(e["vy"]) > 0.0:
					e["y"] = r["y"] - float(e["h"])
					e["vy"] = 0.0
		if overlap(p, e):
			hurt_player(16.0 if e["type"] == "chaser" else 12.0, float(e["x"]))

func summon_minions() -> void:
	var alive := 0
	for e in enemies:
		if e["alive"]:
			alive += 1
	if alive > 8:
		return
	for i in 2:
		enemies.append({"id": "summon:" + str(time) + ":" + str(i),
			"type": "flyer" if i == 1 else "chaser",
			"x": float(boss["x"]) - 160.0 + i * 320.0, "y": float(boss["y"]) - 60.0,
			"w": 36.0, "h": 44.0, "vx": 0.0, "vy": 0.0, "hp": 45.0, "max_hp": 45.0,
			"home_x": float(boss["x"]), "home_y": float(boss["y"]) - 60.0,
			"dir": 1.0, "t": 0.0, "shoot_cd": 1.0, "alive": true, "flash": 0.0})
	say("O Guardião invocou servos!")

func update_boss(dt: float) -> void:
	if boss == null or not boss["alive"] or boss["area_id"] != area_id:
		return
	var p := player
	boss["t"] = float(boss["t"]) + dt
	boss["flash"] = maxf(0.0, float(boss["flash"]) - dt)
	boss["state_t"] = float(boss["state_t"]) - dt
	var dx := (float(p["x"]) + 17.0) - (float(boss["x"]) + 42.0)
	var phase := int(boss["phase"])
	match boss["state"]:
		"idle":
			boss["x"] = float(boss["x"]) + signf(dx) * (40.0 + phase * 18.0) * dt
			if float(boss["state_t"]) <= 0.0:
				if phase == 1:
					boss["state"] = "charge"
				elif phase == 2:
					boss["state"] = "barrage"
				else:
					boss["state"] = "charge" if rng.randf() < 0.5 else "barrage"
				boss["state_t"] = 0.85 if boss["state"] == "charge" else 1.1
				boss["dir"] = signf(dx) if dx != 0.0 else 1.0
				if phase == 3:
					summon_minions()
		"charge":
			boss["x"] = float(boss["x"]) + float(boss["dir"]) * (430.0 + phase * 70.0) * dt
			burst(boss["x"] + 42, boss["y"] + 100, 2, Color(1, 0.62, 0.36))
			if float(boss["state_t"]) <= 0.0:
				boss["state"] = "idle"
				boss["state_t"] = maxf(0.7, 1.9 - phase * 0.4)
		"barrage":
			if rng.randf() < dt * (4.0 + phase * 2.0):
				var dy := (float(p["y"]) + 26.0) - (float(boss["y"]) + 40.0)
				shoot(boss["x"] + 42, boss["y"] + 40,
					dx + (rng.randf() - 0.5) * 160.0, dy, 380.0, 16.0, Color(1, 0.22, 0.38))
			if float(boss["state_t"]) <= 0.0:
				boss["state"] = "idle"
				boss["state_t"] = maxf(0.7, 1.9 - phase * 0.4)
	boss["x"] = clampf(float(boss["x"]), 2600.0, float(area()["width"]) - float(boss["w"]))
	boss["vy"] = minf(1000.0, float(boss["vy"]) + gravity * dt)
	boss["y"] = float(boss["y"]) + float(boss["vy"]) * dt
	for pl in area()["platforms"]:
		var r := {"x": float(pl[0]), "y": float(pl[1]), "w": float(pl[2]), "h": float(pl[3])}
		if overlap(boss, r) and float(boss["vy"]) > 0.0:
			boss["y"] = r["y"] - float(boss["h"])
			boss["vy"] = 0.0
	if overlap(p, boss):
		hurt_player(22.0, float(boss["x"]))

func update_projectiles(dt: float) -> void:
	var keep: Array = []
	for pr in projectiles:
		pr["x"] = float(pr["x"]) + float(pr["vx"]) * dt
		pr["y"] = float(pr["y"]) + float(pr["vy"]) * dt
		pr["life"] = float(pr["life"]) - dt
		if overlap(player, pr):
			pr["life"] = 0.0
			hurt_player(float(pr["dmg"]), float(pr["x"]))
		if float(pr["life"]) > 0.0:
			keep.append(pr)
	projectiles = keep

func update_pickups(dt: float) -> void:
	var p := player
	for f in fragments:
		if not f["taken"] and overlap(p, f):
			f["taken"] = true
			collected_fragments[f["id"]] = true
			p["fragments"] = collected_fragments.size()
			burst(f["x"] + 11, f["y"] + 11, 26, Color(0.55, 0.91, 1))
			say("Fragmento do Reino! " + str(p["fragments"]) + " de " \
				+ str(int(nir["rules"]["fragments_total"])))
			sfx(990.0, 0.2, 0.22)
			gain_xp(12)
	for c in coins:
		if c["taken"]:
			continue
		if p["magnet"]:
			var dx := float(p["x"]) - float(c["x"])
			var dy := float(p["y"]) - float(c["y"])
			var d := sqrt(dx * dx + dy * dy)
			if d < 190.0 and d > 1.0:
				c["x"] = float(c["x"]) + dx / d * 320.0 * dt
				c["y"] = float(c["y"]) + dy / d * 320.0 * dt
		if overlap(p, c):
			c["taken"] = true
			collected_coins[c["id"]] = true
			coins_collected += 1
			p["coins"] = int(p["coins"]) + 1
			sfx(1560.0, 0.08, 0.12)
	for s in secrets:
		if not s["found"] and overlap(p, s):
			s["found"] = true
			found_secrets[s["id"]] = true
			p["coins"] = int(p["coins"]) + 30
			burst(s["x"] + 15, s["y"] + 15, 44, Color(1, 0.84, 0.37))
			say("Segredo descoberto: " + s["name"] + " (+30 moedas)")
			sfx(1170.0, 0.3, 0.24)
			gain_xp(25)

# ---------------------------------------------------------------- save
func serialize() -> Dictionary:
	var p := player
	return {"version": SAVE_VERSION, "area_id": area_id,
		"visited": visited.keys(),
		"player": {"hp": p["hp"], "max_hp": p["max_hp"], "level": p["level"],
			"xp": p["xp"], "coins": p["coins"], "fragments": p["fragments"],
			"potions": p["potions"], "max_energy": p["max_energy"],
			"speed_bonus": p["speed_bonus"], "magnet": p["magnet"],
			"x": p["x"], "y": p["y"]},
		"collected_fragments": collected_fragments.keys(),
		"collected_coins": collected_coins.keys(),
		"found_secrets": found_secrets.keys(),
		"defeated": defeated.keys(),
		"purchases": purchases, "coins_collected": coins_collected,
		"enemies_defeated": enemies_defeated, "boss_defeated": boss_defeated,
		"boss_hp": boss["hp"] if boss != null else null}

func deserialize(save: Dictionary) -> bool:
	if save.is_empty():
		return false
	if int(save.get("version", -1)) == 0: # migração v0 -> v1
		save["version"] = 1
		for k in ["purchases", "coins_collected", "enemies_defeated"]:
			if not save.has(k):
				save[k] = 0
		if not save.has("boss_defeated"):
			save["boss_defeated"] = false
		if not save.has("found_secrets"):
			save["found_secrets"] = []
	if int(save.get("version", -1)) != SAVE_VERSION:
		return false
	for k in save.get("player", {}).keys():
		player[k] = save["player"][k]
	visited = {}
	for v in save.get("visited", ["hub"]):
		visited[v] = true
	collected_fragments = {}
	for v in save.get("collected_fragments", []):
		collected_fragments[v] = true
	collected_coins = {}
	for v in save.get("collected_coins", []):
		collected_coins[v] = true
	found_secrets = {}
	for v in save.get("found_secrets", []):
		found_secrets[v] = true
	defeated = {}
	for v in save.get("defeated", []):
		defeated[v] = true
	purchases = int(save.get("purchases", 0))
	coins_collected = int(save.get("coins_collected", 0))
	enemies_defeated = int(save.get("enemies_defeated", 0))
	boss_defeated = bool(save.get("boss_defeated", false))
	load_area(String(save.get("area_id", "hub")), false)
	if save.get("player", {}).has("x"):
		player["x"] = float(save["player"]["x"])
		player["y"] = float(save["player"]["y"])
	if boss != null and save.get("boss_hp") != null:
		boss["hp"] = float(save["boss_hp"])
	return true

func save_game() -> bool:
	var f := FileAccess.open(SAVE_PATH, FileAccess.WRITE)
	if f == null:
		return false
	f.store_string(JSON.stringify(serialize()))
	f.close()
	return true

func load_game() -> bool:
	if not FileAccess.file_exists(SAVE_PATH):
		return false
	var f := FileAccess.open(SAVE_PATH, FileAccess.READ)
	if f == null:
		return false
	var parsed = JSON.parse_string(f.get_as_text())
	f.close()
	if typeof(parsed) != TYPE_DICTIONARY:
		return false
	return deserialize(parsed)

func has_save() -> bool:
	return FileAccess.file_exists(SAVE_PATH)

# ---------------------------------------------------------------- áudio por código
func tone(freq: float, dur: float, vol: float, wave := 0) -> AudioStreamWAV:
	var rate := 22050
	var frames := int(rate * dur)
	var data := PackedByteArray()
	data.resize(frames)
	for i in frames:
		var t := float(i) / rate
		var env := 1.0 - float(i) / frames
		var v := sin(TAU * freq * t)
		if wave == 1:
			v = signf(v) * 0.6
		elif wave == 2:
			v = v * 0.7 + sin(TAU * freq * 2.0 * t) * 0.3
		data[i] = int(clampf(128.0 + v * env * vol * 110.0, 0.0, 255.0))
	var stream := AudioStreamWAV.new()
	stream.format = AudioStreamWAV.FORMAT_8_BITS
	stream.mix_rate = rate
	stream.data = data
	return stream

func sfx(freq: float, dur: float, vol: float) -> void:
	if audio_players.is_empty():
		return
	var ap: AudioStreamPlayer = audio_players[audio_idx % audio_players.size()]
	audio_idx += 1
	ap.stream = tone(freq, dur, vol, 2)
	ap.play()

func update_music(dt: float) -> void:
	if screen not in ["playing", "title"]:
		return
	music_t -= dt
	if music_t > 0.0:
		return
	music_t = 0.42
	music_step += 1
	var scales := {"hub": [262.0, 330.0, 392.0, 523.0, 392.0, 330.0],
		"floresta": [294.0, 370.0, 440.0, 587.0, 440.0, 370.0],
		"caverna": [220.0, 262.0, 330.0, 262.0, 196.0, 262.0],
		"castelo": [233.0, 294.0, 349.0, 466.0, 349.0, 294.0]}
	var notes: Array = scales.get(area().get("theme", "hub"), scales["hub"])
	if boss != null and boss["alive"] and boss["area_id"] == area_id:
		notes = [185.0, 185.0, 220.0, 185.0, 247.0, 220.0]
		music_t = 0.3
	var ap: AudioStreamPlayer = audio_players[audio_idx % audio_players.size()]
	audio_idx += 1
	ap.stream = tone(float(notes[music_step % notes.size()]), 0.4, 0.10, 0)
	ap.volume_db = -14.0
	ap.play()
	if music_step % 4 == 0:
		var bass: AudioStreamPlayer = audio_players[audio_idx % audio_players.size()]
		audio_idx += 1
		bass.stream = tone(float(notes[0]) / 2.0, 0.8, 0.12, 0)
		bass.volume_db = -12.0
		bass.play()

# ---------------------------------------------------------------- entrada
func touch_buttons() -> Array:
	# [ação, centro, raio, rótulo] em coordenadas da tela 1280x720
	return [
		["left", Vector2(80, 620), 58.0, "◀"],
		["right", Vector2(215, 620), 58.0, "▶"],
		["map", Vector2(345, 645), 44.0, "MAPA"],
		["pause", Vector2(445, 645), 44.0, "PAUSA"],
		["potion", Vector2(755, 645), 44.0, "POÇÃO"],
		["interact", Vector2(855, 645), 44.0, "USAR"],
		["special", Vector2(965, 620), 54.0, "NOVA"],
		["dash", Vector2(1080, 620), 54.0, "DASH"],
		["attack", Vector2(1185, 520), 56.0, "ATACAR"],
		["jump", Vector2(1185, 645), 60.0, "PULAR"],
	]

func overlay_buttons() -> Array:
	# [id, retângulo, rótulo] das telas de título/loja/mapa/pausa/fim
	var out: Array = []
	if screen == "title":
		out.append(["new", Rect2(440, 470, 400, 76), "▶  Novo jogo"])
		if has_save():
			out.append(["continue", Rect2(440, 562, 400, 76), "↻  Continuar (save)"])
	elif screen == "shop":
		var items: Array = nir.get("items", [])
		for i in items.size():
			var it: Dictionary = items[i]
			out.append(["buy:" + it["id"], Rect2(340, 150 + i * 82, 600, 68),
				it["name"] + "  —  " + str(int(it["price"])) + " moedas"])
		out.append(["close", Rect2(490, 580, 300, 64), "Fechar"])
	elif screen == "map":
		for i in nir["areas"].size():
			var a: Dictionary = nir["areas"][i]
			var label: String = a["name"] if visited.has(a["id"]) else "??? (ainda não visitada)"
			out.append(["travel:" + a["id"], Rect2(390, 170 + i * 92, 500, 74),
				str(i + 1) + ". " + label])
		out.append(["close", Rect2(490, 560, 300, 64), "Voltar"])
	elif screen == "paused":
		out.append(["resume", Rect2(440, 300, 400, 76), "▶  Continuar"])
		out.append(["title", Rect2(440, 392, 400, 76), "Título"])
	elif screen == "end":
		out.append(["continue_playing", Rect2(390, 470, 500, 76), "Continuar explorando"])
		out.append(["title", Rect2(440, 562, 400, 76), "Título"])
	return out

func press_overlay(id: String) -> void:
	sfx(700.0, 0.12, 0.18)
	if id == "new":
		reset_game()
		screen = "playing"
		say(area()["name"])
	elif id == "continue":
		reset_game()
		if load_game():
			screen = "playing"
			say("Save carregado: " + area()["name"])
		else:
			screen = "playing"
	elif id == "resume" or id == "close" or id == "continue_playing":
		screen = "playing"
	elif id == "title":
		save_game()
		screen = "title"
	elif id.begins_with("buy:"):
		buy(id.substr(4))
	elif id.begins_with("travel:"):
		travel_to(id.substr(7))

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventScreenTouch:
		var t := event as InputEventScreenTouch
		var pos := screen_pos(t.position)
		if t.pressed:
			if screen in ["title", "shop", "map", "paused", "end"]:
				for b in overlay_buttons():
					if (b[1] as Rect2).has_point(pos):
						press_overlay(b[0])
						return
			for b in touch_buttons():
				if pos.distance_to(b[1]) <= float(b[2]) + 14.0:
					touch_actions[t.index] = b[0]
					held[b[0]] = true
					pressed[b[0]] = true
					if b[0] == "jump":
						pressed["jump_pressed"] = true
					break
		else:
			if touch_actions.has(t.index):
				held[touch_actions[t.index]] = false
				touch_actions.erase(t.index)
	elif event is InputEventMouseButton:
		var m := event as InputEventMouseButton
		if m.button_index == MOUSE_BUTTON_LEFT:
			var fake := InputEventScreenTouch.new()
			fake.index = 99
			fake.position = m.position
			fake.pressed = m.pressed
			_unhandled_input(fake)
	elif event is InputEventKey:
		var k := event as InputEventKey
		var action := ""
		match k.keycode:
			KEY_LEFT, KEY_A: action = "left"
			KEY_RIGHT, KEY_D: action = "right"
			KEY_SPACE, KEY_W, KEY_UP: action = "jump"
			KEY_J: action = "attack"
			KEY_K: action = "dash"
			KEY_L: action = "special"
			KEY_E: action = "interact"
			KEY_Q: action = "potion"
			KEY_M: action = "map"
			KEY_P, KEY_ESCAPE: action = "pause"
			KEY_ENTER: action = "confirm"
		if k.pressed and not k.echo:
			if screen == "shop" and k.keycode >= KEY_1 and k.keycode <= KEY_5:
				var items: Array = nir.get("items", [])
				var idx := int(k.keycode - KEY_1)
				if idx < items.size():
					buy(items[idx]["id"])
			elif screen == "map" and k.keycode >= KEY_1 and k.keycode <= KEY_4:
				pressed["travel" + str(int(k.keycode - KEY_1) + 1)] = true
			elif screen in ["title", "paused", "end"] and action == "confirm":
				press_overlay("new" if screen == "title" else "resume")
			elif action != "":
				held[action] = true
				pressed[action] = true
				if action == "jump":
					pressed["jump_pressed"] = true
		elif not k.pressed and action != "":
			held[action] = false

func screen_pos(viewport_pos: Vector2) -> Vector2:
	# Converte posição do aparelho para o espaço lógico 1280x720.
	var vp := get_viewport_rect().size
	var scale := minf(vp.x / VIEW_W, vp.y / VIEW_H)
	var offset := (vp - Vector2(VIEW_W, VIEW_H) * scale) / 2.0
	return (viewport_pos - offset) / scale

var accum := 0.0

func _process(delta: float) -> void:
	accum += minf(delta, 0.1)
	var fixed := 1.0 / 60.0
	while accum >= fixed:
		accum -= fixed
		var input := {}
		for a in ["left", "right", "jump", "attack", "dash", "special",
				"interact", "potion", "map", "pause", "confirm"]:
			input[a] = bool(held.get(a, false)) or bool(pressed.get(a, false))
		input["jump_pressed"] = bool(pressed.get("jump_pressed", false))
		input["jump_held"] = bool(held.get("jump", false))
		for i in 4:
			input["travel" + str(i + 1)] = bool(pressed.get("travel" + str(i + 1), false))
		pressed.clear()
		step(fixed, input)
	update_music(delta)
	autosave_t += delta
	if autosave_t > 5.0 and screen == "playing":
		autosave_t = 0.0
		save_game()
	var target := clampf(float(player["x"]) - VIEW_W * 0.42, 0.0,
		maxf(0.0, float(area()["width"]) - VIEW_W))
	cam_x = lerpf(cam_x, target, 0.12)
	queue_redraw()

# ---------------------------------------------------------------- desenho
func theme() -> Dictionary:
	return THEMES.get(area().get("theme", "hub"), THEMES["hub"])

func w2s(x: float, y: float) -> Vector2:
	return Vector2(x - cam_x, y)

func text(s: String, pos: Vector2, size: int, color := Color.WHITE,
		align := HORIZONTAL_ALIGNMENT_LEFT, width := -1.0) -> void:
	draw_string(font, pos, s, align, width, size, color)

func _draw() -> void:
	var th := theme()
	var a := area()
	# céu em faixas + parallax em 3 camadas (determinístico, sem asset)
	for i in 12:
		var c: Color = th["sky_top"].lerp(th["sky_bot"], float(i) / 11.0)
		draw_rect(Rect2(0, i * VIEW_H / 12.0, VIEW_W, VIEW_H / 12.0 + 1), c)
	draw_circle(Vector2(1120 - cam_x * 0.05, 110), 46, Color(1, 0.95, 0.75, 0.9))
	for layer in 3:
		var par: float = [0.15, 0.35, 0.6][layer]
		var col: Color = th["far"] if layer < 2 else th["near"]
		var base := 520.0 - layer * 30.0
		for i in 14:
			var seed := float((i * 37 + layer * 101) % 100) / 100.0
			var x := fmod(i * 220.0 - cam_x * par, 1540.0) - 160.0
			var h := 120.0 + seed * 190.0 - layer * 25.0
			if a["theme"] in ["caverna", "castelo"]:
				draw_rect(Rect2(x, base - h, 90, h), col)
				draw_colored_polygon(PackedVector2Array([
					Vector2(x, base - h), Vector2(x + 45, base - h - 55),
					Vector2(x + 90, base - h)]), col)
			else:
				draw_colored_polygon(PackedVector2Array([
					Vector2(x, base), Vector2(x + 110, base - h),
					Vector2(x + 220, base)]), col)
	# decoração declarada no conteúdo-dado
	for d in a.get("decor", []):
		draw_decor(d, th)
	# plataformas
	for pl in a["platforms"]:
		var r := Rect2(float(pl[0]) - cam_x, float(pl[1]), float(pl[2]), float(pl[3]))
		if r.position.x + r.size.x < -40 or r.position.x > VIEW_W + 40:
			continue
		var col: Color = th["ground"] if float(pl[3]) > 40.0 else th["plat"]
		draw_rect(r, col)
		draw_rect(Rect2(r.position, Vector2(r.size.x, 7)), col.lightened(0.35))
		draw_rect(r, col.darkened(0.4), false, 2.0)
	# loja e portais
	if a.get("shop") != null:
		var sx := float(a["shop"][0]) - cam_x
		var sy := float(a["shop"][1])
		draw_rect(Rect2(sx - 55, sy - 95, 110, 95), Color(0.45, 0.30, 0.18))
		draw_colored_polygon(PackedVector2Array([Vector2(sx - 70, sy - 95),
			Vector2(sx, sy - 150), Vector2(sx + 70, sy - 95)]), Color(0.75, 0.25, 0.30))
		draw_circle(Vector2(sx, sy - 55), 17, Color(1, 0.85, 0.60))
		text("LOJA — USAR", Vector2(sx - 60, sy - 162), 20, Color.WHITE,
			HORIZONTAL_ALIGNMENT_CENTER, 120)
	for portal in a["portals"]:
		var px := float(portal["x"]) - cam_x
		var py := float(portal["y"])
		var pulse := 0.75 + 0.25 * sin(time * 3.0)
		draw_circle(Vector2(px + 25, py + 25), 52 * pulse, Color(0.55, 0.91, 1, 0.25))
		draw_arc(Vector2(px + 25, py + 25), 44, 0, TAU, 40, Color(0.55, 0.91, 1), 5.0)
		draw_arc(Vector2(px + 25, py + 25), 30, time * 2.0, time * 2.0 + 4.2, 32,
			Color(1, 0.62, 0.96), 4.0)
		text("PORTAL — USAR", Vector2(px - 55, py - 42), 19, Color.WHITE,
			HORIZONTAL_ALIGNMENT_CENTER, 160)
	# coletáveis e segredos
	for c in coins:
		if c["taken"]:
			continue
		var bob := sin(time * 4.0 + float(c["x"]) * 0.05) * 4.0
		draw_circle(w2s(c["x"] + 9, c["y"] + 9 + bob), 9, Color(1, 0.84, 0.25))
		draw_arc(w2s(c["x"] + 9, c["y"] + 9 + bob), 9, 0, TAU, 20, Color(0.85, 0.6, 0.1), 2.0)
	for f in fragments:
		if f["taken"]:
			continue
		var bob := sin(time * 3.0 + float(f["x"]) * 0.04) * 6.0
		var cx := float(f["x"]) + 11 - cam_x
		var cy := float(f["y"]) + 11 + bob
		draw_circle(Vector2(cx, cy), 24, Color(0.55, 0.91, 1, 0.22))
		draw_colored_polygon(PackedVector2Array([Vector2(cx, cy - 16),
			Vector2(cx + 11, cy), Vector2(cx, cy + 16), Vector2(cx - 11, cy)]),
			Color(0.55, 0.91, 1))
	for s in secrets:
		if s["found"]:
			continue
		var tw := 0.5 + 0.5 * sin(time * 5.0 + float(s["x"]))
		draw_circle(w2s(s["x"] + 15, s["y"] + 15), 6 + tw * 5, Color(1, 0.84, 0.37, 0.35 + tw * 0.4))
	for e in enemies:
		if e["alive"]:
			draw_enemy(e)
	if boss != null and boss["alive"] and boss["area_id"] == area_id:
		draw_boss()
	for pr in projectiles:
		draw_circle(w2s(pr["x"] + 6, pr["y"] + 6), 8, pr["color"])
		draw_circle(w2s(pr["x"] + 6, pr["y"] + 6), 13, Color(pr["color"], 0.3))
	draw_player()
	for pt in particles:
		draw_circle(w2s(pt["x"], pt["y"]), float(pt["r"]),
			Color(pt["color"], clampf(float(pt["life"]), 0.0, 1.0)))
	draw_hud(th)
	if screen in ["playing", "paused", "map", "shop"]:
		draw_touch()
	if screen != "playing":
		draw_overlay(th)

func draw_decor(d: Dictionary, th: Dictionary) -> void:
	var x := float(d["x"]) - cam_x
	var y := float(d["y"])
	if x < -160 or x > VIEW_W + 160:
		return
	match d["kind"]:
		"tree":
			draw_rect(Rect2(x - 8, y - 90, 16, 90), Color(0.35, 0.24, 0.14))
			draw_circle(Vector2(x, y - 130), 52, th["near"].lightened(0.15))
			draw_circle(Vector2(x - 38, y - 100), 36, th["near"])
			draw_circle(Vector2(x + 38, y - 100), 36, th["near"])
		"house":
			draw_rect(Rect2(x - 60, y - 95, 120, 95), Color(0.72, 0.60, 0.45))
			draw_colored_polygon(PackedVector2Array([Vector2(x - 75, y - 95),
				Vector2(x, y - 155), Vector2(x + 75, y - 95)]), Color(0.65, 0.28, 0.24))
			draw_rect(Rect2(x - 16, y - 58, 32, 58), Color(0.35, 0.22, 0.12))
			draw_rect(Rect2(x + 28, y - 78, 26, 26), Color(1, 0.9, 0.55))
		"crystal":
			draw_colored_polygon(PackedVector2Array([Vector2(x, y - 95),
				Vector2(x + 24, y), Vector2(x - 24, y)]), Color(0.55, 0.91, 1, 0.85))
			draw_colored_polygon(PackedVector2Array([Vector2(x + 34, y - 60),
				Vector2(x + 50, y), Vector2(x + 18, y)]), Color(1, 0.62, 0.96, 0.8))
		"tower":
			draw_rect(Rect2(x - 42, y - 230, 84, 230), th["far"].lightened(0.1))
			for i in 4:
				draw_rect(Rect2(x - 42 + i * 24, y - 252, 16, 24), th["far"].lightened(0.1))
			draw_rect(Rect2(x - 11, y - 180, 22, 34), Color(1, 0.85, 0.45))
		"lamp":
			draw_rect(Rect2(x - 4, y - 105, 8, 105), Color(0.2, 0.2, 0.25))
			draw_circle(Vector2(x, y - 118), 26, Color(1, 0.85, 0.45, 0.3))
			draw_circle(Vector2(x, y - 118), 12, Color(1, 0.9, 0.55))
		"banner":
			draw_rect(Rect2(x - 4, y - 170, 8, 170), Color(0.3, 0.22, 0.14))
			draw_colored_polygon(PackedVector2Array([Vector2(x + 4, y - 170),
				Vector2(x + 72, y - 148), Vector2(x + 4, y - 118)]), Color(0.75, 0.2, 0.35))

func draw_enemy(e: Dictionary) -> void:
	var x := float(e["x"]) - cam_x
	var y := float(e["y"])
	if x < -80 or x > VIEW_W + 80:
		return
	var cols := {"patrol": Color(0.45, 0.75, 0.35), "chaser": Color(0.9, 0.4, 0.25),
		"shooter": Color(0.65, 0.4, 0.9), "flyer": Color(0.35, 0.65, 0.95)}
	var col: Color = cols.get(e["type"], Color.GRAY)
	if float(e["flash"]) > 0.0:
		col = Color.WHITE
	var cx := x + 18
	if e["type"] == "flyer":
		var flap := sin(time * 14.0 + float(e["t"]) * 5.0) * 14.0
		draw_colored_polygon(PackedVector2Array([Vector2(cx, y + 20),
			Vector2(cx - 34, y + 2 - flap), Vector2(cx - 8, y + 30)]), col.darkened(0.2))
		draw_colored_polygon(PackedVector2Array([Vector2(cx, y + 20),
			Vector2(cx + 34, y + 2 - flap), Vector2(cx + 8, y + 30)]), col.darkened(0.2))
	draw_circle(Vector2(cx, y + 24), 21, col)
	draw_circle(Vector2(cx - 7, y + 18), 4.5, Color.WHITE)
	draw_circle(Vector2(cx + 7, y + 18), 4.5, Color.WHITE)
	draw_circle(Vector2(cx - 7, y + 19), 2.2, Color(0.08, 0.08, 0.12))
	draw_circle(Vector2(cx + 7, y + 19), 2.2, Color(0.08, 0.08, 0.12))
	if e["type"] == "shooter":
		draw_rect(Rect2(cx + 12, y + 24, 22, 7), Color(0.25, 0.2, 0.3))
	elif e["type"] == "chaser":
		draw_colored_polygon(PackedVector2Array([Vector2(cx - 14, y + 8),
			Vector2(cx - 20, y - 12), Vector2(cx - 4, y + 4)]), col.darkened(0.35))
		draw_colored_polygon(PackedVector2Array([Vector2(cx + 14, y + 8),
			Vector2(cx + 20, y - 12), Vector2(cx + 4, y + 4)]), col.darkened(0.35))
	# barra de vida
	draw_rect(Rect2(x, y - 12, 36, 6), Color(0, 0, 0, 0.55))
	draw_rect(Rect2(x, y - 12, 36 * clampf(float(e["hp"]) / float(e["max_hp"]), 0, 1), 6),
		Color(0.45, 0.95, 0.45))

func draw_boss() -> void:
	var x := float(boss["x"]) - cam_x
	var y := float(boss["y"])
	var phase := int(boss["phase"])
	var col: Color = [Color(0.45, 0.35, 0.65), Color(0.75, 0.3, 0.45), Color(0.95, 0.22, 0.3)][phase - 1]
	if float(boss["flash"]) > 0.0:
		col = Color.WHITE
	draw_circle(Vector2(x + 42, y + 58), 56, Color(col, 0.25))
	draw_rect(Rect2(x + 8, y + 34, 68, 70), col)
	draw_circle(Vector2(x + 42, y + 30), 32, col.lightened(0.12))
	# coroa partida
	for i in 5:
		var cx := x + 16 + i * 14
		var h := 26.0 if i != 2 else 12.0
		draw_colored_polygon(PackedVector2Array([Vector2(cx, y + 6),
			Vector2(cx + 6, y + 6 - h), Vector2(cx + 12, y + 6)]), Color(1, 0.84, 0.37))
	draw_circle(Vector2(x + 30, y + 28), 6, Color(1, 0.9, 0.4))
	draw_circle(Vector2(x + 54, y + 28), 6, Color(1, 0.9, 0.4))
	draw_rect(Rect2(x + 28, y + 46, 28, 6), Color(0.1, 0.05, 0.1))
	var arm := sin(time * (3.0 + phase)) * 12.0
	draw_line(Vector2(x + 10, y + 55), Vector2(x - 22, y + 82 + arm), col.darkened(0.25), 13.0)
	draw_line(Vector2(x + 74, y + 55), Vector2(x + 106, y + 82 - arm), col.darkened(0.25), 13.0)

func draw_player() -> void:
	var p := player
	var x := float(p["x"]) - cam_x
	var y := float(p["y"])
	var f := float(p["facing"])
	if float(p["invuln"]) > 0.0 and int(time * 18.0) % 2 == 0 and screen == "playing":
		return # pisca ao ser atingido
	# capa
	var wave := sin(time * 8.0) * 5.0
	draw_colored_polygon(PackedVector2Array([
		Vector2(x + 17 - f * 6, y + 14), Vector2(x + 17 - f * 34, y + 44 + wave),
		Vector2(x + 17 - f * 10, y + 50)]), Color(0.72, 0.18, 0.32))
	# pernas (corrida)
	var run := sin(time * 14.0) * 9.0 if absf(float(p["vx"])) > 40.0 and p["on_ground"] else 0.0
	draw_line(Vector2(x + 13, y + 38), Vector2(x + 13 + run, y + 52), Color(0.16, 0.2, 0.38), 8.0)
	draw_line(Vector2(x + 21, y + 38), Vector2(x + 21 - run, y + 52), Color(0.16, 0.2, 0.38), 8.0)
	# corpo e cabeça
	draw_rect(Rect2(x + 7, y + 16, 20, 24), Color(0.15, 0.45, 0.85))
	draw_rect(Rect2(x + 7, y + 16, 20, 7), Color(1, 0.84, 0.37))
	draw_circle(Vector2(x + 17, y + 10), 12, Color(1, 0.82, 0.62))
	draw_arc(Vector2(x + 17, y + 8), 12, PI, TAU, 16, Color(0.25, 0.16, 0.1), 7.0)
	draw_circle(Vector2(x + 17 + f * 5, y + 11), 2.4, Color(0.08, 0.08, 0.12))
	# espada (arco do golpe)
	var hand := Vector2(x + 17 + f * 14, y + 28)
	if swing_t > 0.0:
		var ang := -1.2 + (0.18 - swing_t) / 0.18 * 2.2
		var tip := hand + Vector2(cos(ang) * f, sin(ang)) * 46.0
		draw_arc(hand, 46, -1.2 if f > 0 else PI - 1.0, 1.0 if f > 0 else PI + 1.2,
			20, Color(0.85, 0.95, 1, 0.5), 7.0)
		draw_line(hand, tip, Color(0.9, 0.95, 1), 5.0)
	else:
		draw_line(hand, hand + Vector2(f * 30, 12), Color(0.9, 0.95, 1), 5.0)
	draw_line(hand, hand + Vector2(-f * 7, 3), Color(0.45, 0.3, 0.15), 6.0)

func bar(pos: Vector2, w: float, frac: float, col: Color, label: String) -> void:
	draw_rect(Rect2(pos, Vector2(w, 20)), Color(0, 0, 0, 0.55))
	draw_rect(Rect2(pos + Vector2(2, 2), Vector2((w - 4) * clampf(frac, 0, 1), 16)), col)
	text(label, pos + Vector2(8, 16), 15, Color.WHITE)

func draw_hud(th: Dictionary) -> void:
	if screen == "title":
		return
	var p := player
	draw_rect(Rect2(12, 10, 470, 118), Color(0.03, 0.05, 0.14, 0.62))
	bar(Vector2(24, 20), 300, float(p["hp"]) / float(p["max_hp"]),
		Color(0.9, 0.28, 0.35), "VIDA " + str(int(p["hp"])) + "/" + str(int(p["max_hp"])))
	bar(Vector2(24, 46), 300, float(p["energy"]) / float(p["max_energy"]),
		Color(0.3, 0.65, 1), "ENERGIA " + str(int(p["energy"])))
	var un := unlocks()
	var hab := "Nv " + str(int(p["level"]))
	hab += "  Pulo duplo" + (" ✓" if un.get("double_jump", false) else " (Nv2)")
	hab += "  Dash" + (" ✓" if un.get("dash", false) else " (Nv3)")
	hab += "  Nova" + (" ✓" if un.get("nova", false) else " (Nv4)")
	text(hab, Vector2(24, 92), 17, Color(1, 0.92, 0.65))
	text("◆ " + str(collected_fragments.size()) + "/" + str(int(nir["rules"]["fragments_total"])) \
		+ "   ● " + str(int(p["coins"])) + " moedas   Poções: " + str(int(p["potions"])) \
		+ "   Segredos: " + str(found_secrets.size()) + "/6",
		Vector2(24, 118), 17, Color.WHITE)
	text(area()["name"], Vector2(980, 34), 24, Color.WHITE,
		HORIZONTAL_ALIGNMENT_RIGHT, 280)
	var ms := missions()
	var yy := 62.0
	for m in ms:
		var mark := "✓" if m["done"] else "•"
		var col := Color(0.55, 1, 0.6) if m["done"] else Color(1, 1, 1, 0.85)
		text(mark + " " + m["title"] + " (" + str(m["progress"]) + "/" + str(m["goal"]) + ")",
			Vector2(760, yy), 15, col, HORIZONTAL_ALIGNMENT_RIGHT, 500)
		yy += 21.0
	if boss != null and boss["alive"] and boss["area_id"] == area_id:
		text(boss["name"] + " — fase " + str(int(boss["phase"])) + "/3",
			Vector2(340, 668), 20, Color(1, 0.75, 0.8), HORIZONTAL_ALIGNMENT_CENTER, 600)
		bar(Vector2(340, 678), 600, float(boss["hp"]) / float(boss["max_hp"]),
			Color(0.95, 0.22, 0.38), "")
	if toast_t > 0.0 and toast != "":
		var w := font.get_string_size(toast, HORIZONTAL_ALIGNMENT_LEFT, -1, 22).x + 44
		draw_rect(Rect2((VIEW_W - w) / 2, 138, w, 44), Color(0.03, 0.05, 0.14, 0.78))
		text(toast, Vector2(0, 168), 22, Color(1, 0.94, 0.7),
			HORIZONTAL_ALIGNMENT_CENTER, VIEW_W)

func draw_touch() -> void:
	for b in touch_buttons():
		var center: Vector2 = b[1]
		var r := float(b[2])
		var on: bool = bool(held.get(b[0], false))
		draw_circle(center, r, Color(0.35, 0.63, 1, 0.85) if on else Color(0.08, 0.11, 0.24, 0.55))
		draw_arc(center, r, 0, TAU, 36, Color(1, 1, 1, 0.65), 2.5)
		text(b[3], center + Vector2(-r, 6), 17 if r > 50 else 14, Color.WHITE,
			HORIZONTAL_ALIGNMENT_CENTER, r * 2)

func draw_overlay(th: Dictionary) -> void:
	draw_rect(Rect2(0, 0, VIEW_W, VIEW_H), Color(0.02, 0.03, 0.10, 0.72))
	if screen == "title":
		text("NEXUS: REINO PARTIDO", Vector2(0, 150), 64, Color(0.55, 0.91, 1),
			HORIZONTAL_ALIGNMENT_CENTER, VIEW_W)
		text("Ω NEXUS LANGUAGE — o mesmo núcleo do Marco 0, agora em APK",
			Vector2(0, 198), 24, Color(1, 0.84, 0.37), HORIZONTAL_ALIGNMENT_CENTER, VIEW_W)
		text("Hub + floresta + caverna + castelo · 30 fragmentos · 4 IAs de inimigo ·\n" \
			+ "chefão de 3 fases · loja · missões · segredos · save automático\n\n" \
			+ "Reúna 12 fragmentos, suba de nível (pulo duplo, dash e Nova)\n" \
			+ "e derrote o Guardião do Reino Partido.",
			Vector2(0, 262), 23, Color.WHITE, HORIZONTAL_ALIGNMENT_CENTER, VIEW_W)
	elif screen == "shop":
		text("LOJA DO REINO", Vector2(0, 92), 42, Color(1, 0.84, 0.37),
			HORIZONTAL_ALIGNMENT_CENTER, VIEW_W)
		text("Suas moedas: " + str(int(player["coins"])), Vector2(0, 128), 22,
			Color.WHITE, HORIZONTAL_ALIGNMENT_CENTER, VIEW_W)
	elif screen == "map":
		text("MAPA DO REINO PARTIDO", Vector2(0, 92), 42, Color(0.55, 0.91, 1),
			HORIZONTAL_ALIGNMENT_CENTER, VIEW_W)
		text("Toque numa área já visitada para viajar.", Vector2(0, 130), 21,
			Color.WHITE, HORIZONTAL_ALIGNMENT_CENTER, VIEW_W)
	elif screen == "paused":
		text("PAUSA", Vector2(0, 210), 52, Color.WHITE,
			HORIZONTAL_ALIGNMENT_CENTER, VIEW_W)
		text("O jogo salvou sozinho. Pode fechar e voltar depois.",
			Vector2(0, 258), 21, Color(1, 1, 1, 0.85), HORIZONTAL_ALIGNMENT_CENTER, VIEW_W)
	elif screen == "end":
		text("O REINO RESPIRA DE NOVO!", Vector2(0, 170), 52, Color(1, 0.84, 0.37),
			HORIZONTAL_ALIGNMENT_CENTER, VIEW_W)
		text("O Guardião caiu. Fragmentos: " + str(collected_fragments.size()) + "/30 · " \
			+ "Segredos: " + str(found_secrets.size()) + "/6 · Inimigos derrotados: " \
			+ str(enemies_defeated) + "\nContinue explorando para completar tudo — " \
			+ "o mundo gigantesco continua crescendo nos próximos marcos.",
			Vector2(0, 240), 23, Color.WHITE, HORIZONTAL_ALIGNMENT_CENTER, VIEW_W)
	for b in overlay_buttons():
		var r: Rect2 = b[1]
		var disabled := false
		if String(b[0]).begins_with("buy:"):
			for item in nir["items"]:
				if item["id"] == String(b[0]).substr(4) \
						and int(player["coins"]) < int(item["price"]):
					disabled = true
		if String(b[0]).begins_with("travel:") \
				and not visited.has(String(b[0]).substr(7)):
			disabled = true
		draw_rect(r, Color(0.10, 0.14, 0.30, 0.55) if disabled else Color(0.16, 0.32, 0.62, 0.95))
		draw_rect(r, Color(0.55, 0.91, 1, 0.8), false, 2.5)
		text(b[2], r.position + Vector2(0, r.size.y / 2 + 8), 22,
			Color(1, 1, 1, 0.45) if disabled else Color.WHITE,
			HORIZONTAL_ALIGNMENT_CENTER, r.size.x)

# ---------------------------------------------------------------- autoteste headless
func _selftest() -> void:
	var counts := [0, 0] # [passaram, falharam] — array p/ lambda enxergar
	var check := func(cond: bool, name: String) -> void:
		if cond:
			counts[0] += 1
			print("  ok - ", name)
		else:
			counts[1] += 1
			print("  FALHOU - ", name)
	var total_frag := 0
	var total_coins := 0
	var total_enemies := 0
	var total_secrets := 0
	var types := {}
	for a in nir["areas"]:
		total_frag += a["fragments"].size()
		total_coins += a["coins"].size()
		total_enemies += a["enemies"].size()
		total_secrets += a["secrets"].size()
		for e in a["enemies"]:
			types[e["type"]] = true
	check.call(nir["areas"].size() == 4, "4 áreas na NIR")
	check.call(total_frag == 30, "30 fragmentos")
	check.call(total_coins == 64, "64 moedas")
	check.call(total_enemies == 29, "29 inimigos")
	check.call(types.size() == 4, "4 tipos de IA")
	check.call(total_secrets == 6, "6 segredos")
	check.call(nir["missions"].size() == 6, "missão principal + 5 secundárias")
	check.call(nir["items"].size() == 5, "loja de 5 itens")
	check.call(nir["unlocks"].size() == 3, "3 desbloqueios")
	screen = "playing"
	var x0 := float(player["x"])
	for i in 90:
		step(1.0 / 60.0, {"right": true, "jump_held": true})
	check.call(float(player["x"]) > x0 + 100.0, "personagem corre e física responde")
	player["level"] = 4
	player["xp"] = 300
	check.call(unlocks()["double_jump"] and unlocks()["dash"] and unlocks()["nova"],
		"desbloqueios por nível")
	for i in 30:
		step(1.0 / 60.0, {})
	player["on_ground"] = true
	step(1.0 / 60.0, {"jump_pressed": true, "jump_held": true})
	check.call(float(player["vy"]) < 0.0, "pulo")
	step(1.0 / 60.0, {"jump_pressed": true, "jump_held": true})
	check.call(int(player["jumps"]) == 2, "pulo duplo desbloqueado")
	var e0 := float(player["energy"])
	step(1.0 / 60.0, {"dash": true})
	check.call(float(player["energy"]) < e0, "dash gasta energia")
	player["coins"] = 500
	check.call(buy("pocao"), "comprar na loja")
	check.call(not buy("inexistente"), "item inexistente não compra")
	check.call(travel_to("hub"), "viagem pelo mapa para área visitada")
	visited["castelo"] = true
	check.call(travel_to("castelo"), "viagem para o castelo")
	check.call(boss != null and boss["alive"], "chefão presente no castelo")
	check.call(entity_count() > 20, "entidades vivas densas no castelo: " + str(entity_count()))
	damage_boss(400.0)
	check.call(int(boss["phase"]) == 2, "chefão muda para fase 2")
	damage_boss(350.0)
	check.call(int(boss["phase"]) == 3, "chefão muda para fase 3")
	for i in 240:
		step(1.0 / 60.0, {})
	check.call(screen == "playing", "simulação do castelo sem travar")
	damage_boss(1000.0)
	check.call(boss_defeated and screen == "end", "derrotar o chefão abre o fim")
	check.call(save_game(), "save gravado")
	var coins_before := int(player["coins"])
	reset_game()
	check.call(load_game(), "save carregado")
	check.call(int(player["coins"]) == coins_before and boss_defeated,
		"save preserva moedas e vitória")
	var v0 := {"version": 0, "area_id": "hub", "visited": ["hub"],
		"player": {"coins": 7}, "collected_fragments": [],
		"collected_coins": [], "defeated": []}
	check.call(deserialize(v0) and int(player["coins"]) == 7, "migração de save v0")
	print("NEXUS_SELFTEST: ", counts[0], " passaram, ", counts[1], " falharam")
	get_tree().quit(0 if counts[1] == 0 else 1)
