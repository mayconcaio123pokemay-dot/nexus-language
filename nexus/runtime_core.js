// Runtime Nexus (núcleo) — gerado junto da NIR pelo backend JavaScript.
// Mundo vivo: entidades com estado, comportamento por evento, conteúdo-dado.
// Sem DOM aqui: este núcleo roda no navegador e no Node (testes headless).
"use strict";

const SAVE_KEY = "nexus-reino-partido-save";
const SAVE_VERSION = 1;

function clamp(v, a, b) { return v < a ? a : (v > b ? b : v); }
function overlap(a, b) {
  return a.x < b.x + b.w && a.x + a.w > b.x && a.y < b.y + b.h && a.y + a.h > b.y;
}

class GameCore {
  constructor(nir) {
    this.nir = nir;
    this.gravity = (nir.systems.Physics && nir.systems.Physics.gravity) || 1800;
    this.attackDamage = (nir.systems.Combat && nir.systems.Combat.attack_damage) || 34;
    this.screen = "title"; // title | playing | paused | map | shop | end
    this.time = 0;
    this.events = [];
    this.particles = [];           // pool com teto: sustentação de escala
    this.particleCap = 600;
    this.projectiles = [];         // pool com teto
    this.projectileCap = 120;
    this.toast = "";
    this.toastT = 0;
    this.reset();
  }

  reset() {
    const p = {};
    const playerEnt = this.nir.entities.find(e => e.name === "Player");
    for (const s of playerEnt.state) p[s.name] = s.initial;
    this.player = Object.assign({
      x: 140, y: 440, w: 34, h: 52, vx: 0, vy: 0, facing: 1,
      onGround: false, jumps: 0, dashT: 0, dashCd: 0, atkCd: 0,
      specialCd: 0, invuln: 0, maxEnergy: 100, speedBonus: 0, magnet: false,
    }, p);
    this.areaId = "hub";
    this.visited = new Set(["hub"]);
    this.collectedFragments = new Set();
    this.collectedCoins = new Set();
    this.foundSecrets = new Set();
    this.defeated = new Set();
    this.purchases = 0;
    this.coinsCollected = 0;
    this.enemiesDefeated = 0;
    this.boss = null;
    this.bossDefeated = false;
    this.loadArea("hub", true);
  }

  area() { return this.nir.areas.find(a => a.id === this.areaId); }

  // Carregamento por partes: só a área atual vive em memória como entidade ativa.
  loadArea(id, atSpawn) {
    this.areaId = id;
    this.visited.add(id);
    const a = this.area();
    if (atSpawn) { this.player.x = a.spawn[0]; this.player.y = a.spawn[1]; }
    this.player.vx = 0; this.player.vy = 0;
    this.enemies = a.enemies.map((e, i) => ({
      id: id + ":" + i, type: e.type, x: e.x, y: e.y, w: 36, h: 44,
      vx: 0, vy: 0, hp: e.hp, maxHp: e.hp, homeX: e.x, homeY: e.y,
      dir: 1, t: Math.random() * 6, shootCd: 1 + Math.random(),
      alive: !this.defeated.has(id + ":" + i), flash: 0,
    }));
    this.fragments = a.fragments.map((f, i) => ({
      id: id + ":f" + i, x: f[0], y: f[1], w: 22, h: 22,
      taken: this.collectedFragments.has(id + ":f" + i),
    }));
    this.coins = a.coins.map((c, i) => ({
      id: id + ":c" + i, x: c[0], y: c[1], w: 18, h: 18,
      taken: this.collectedCoins.has(id + ":c" + i),
    }));
    this.secrets = a.secrets.map((s, i) => ({
      id: id + ":s" + i, x: s.x, y: s.y, w: 30, h: 30, name: s.name,
      found: this.foundSecrets.has(id + ":s" + i),
    }));
    this.projectiles.length = 0;
    if (this.nir.boss && this.nir.boss.area === id && !this.bossDefeated) {
      const b = this.nir.boss;
      this.boss = this.boss && this.boss.areaId === id ? this.boss : {
        areaId: id, name: b.name, x: b.x, y: b.y, w: 84, h: 104,
        vx: 0, vy: 0, hp: b.hp, maxHp: b.hp, phase: 1, t: 0,
        state: "idle", stateT: 2, flash: 0, alive: true,
      };
    } else if (this.boss && this.boss.areaId !== id) {
      // chefão fica na área dele; sair da arena não apaga a luta
    }
    this.emit("area", id);
  }

  emit(type, data) { this.events.push({ type, data }); }

  unlocks() {
    const u = {};
    for (const un of this.nir.unlocks) u[un.id] = this.player.level >= un.level;
    return u;
  }

  gainXp(n) {
    const p = this.player;
    p.xp += n;
    const thresholds = this.nir.unlocks.map(u => u.xp);
    let lvl = 1;
    for (const t of thresholds) if (p.xp >= t) lvl++;
    if (lvl > p.level) {
      p.level = lvl;
      p.hp = Math.min(p.max_hp, p.hp + 40);
      const un = this.nir.unlocks.find(u => u.level === lvl);
      this.say("Nível " + lvl + "!" + (un ? " Nova habilidade: " + un.name : ""));
      this.burst(p.x + 17, p.y + 20, 40, "#ffd75e");
      this.emit("levelup", lvl);
    }
  }

  say(msg) { this.toast = msg; this.toastT = 3.2; }

  burst(x, y, n, color) {
    for (let i = 0; i < n; i++) {
      if (this.particles.length >= this.particleCap) this.particles.shift();
      const a = Math.random() * Math.PI * 2, sp = 60 + Math.random() * 260;
      this.particles.push({ x, y, vx: Math.cos(a) * sp, vy: Math.sin(a) * sp - 80,
                            life: 0.5 + Math.random() * 0.6, color, r: 2 + Math.random() * 3 });
    }
  }

  start() { if (this.screen === "title") { this.screen = "playing"; this.emit("start"); } }

  travelTo(id) {
    if (!this.visited.has(id)) return false;
    this.loadArea(id, true);
    this.screen = "playing";
    this.say(this.area().name);
    return true;
  }

  buy(itemId) {
    const item = this.nir.items.find(i => i.id === itemId);
    const p = this.player;
    if (!item || p.coins < item.price) { this.emit("deny"); return false; }
    p.coins -= item.price;
    this.purchases++;
    if (item.effect === "potion") p.potions += item.amount;
    else if (item.effect === "maxhp") { p.max_hp += item.amount; p.hp += item.amount; }
    else if (item.effect === "maxenergy") { p.maxEnergy += item.amount; p.energy = p.maxEnergy; }
    else if (item.effect === "speed") p.speedBonus += item.amount;
    else if (item.effect === "magnet") p.magnet = true;
    this.say("Comprou: " + item.name);
    this.emit("buy", itemId);
    return true;
  }

  usePotion() {
    const p = this.player;
    if (p.potions > 0 && p.hp < p.max_hp) {
      p.potions--; p.hp = Math.min(p.max_hp, p.hp + 50);
      this.burst(p.x + 17, p.y + 26, 18, "#7dff8a");
      this.emit("potion");
      return true;
    }
    return false;
  }

  hurtPlayer(dmg, fromX) {
    const p = this.player;
    if (p.invuln > 0 || this.screen !== "playing") return;
    p.hp -= dmg;
    p.invuln = 0.9;
    p.vx = (p.x < fromX ? -1 : 1) * 260;
    p.vy = -320;
    this.burst(p.x + 17, p.y + 26, 14, "#ff6b6b");
    this.emit("hurt", dmg);
    if (p.hp <= 0) {
      p.hp = p.max_hp;
      p.coins = Math.max(0, p.coins - 10);
      this.say("Você caiu... e acordou na entrada da área. (-10 moedas)");
      const a = this.area();
      p.x = a.spawn[0]; p.y = a.spawn[1]; p.vx = 0; p.vy = 0;
      this.emit("respawn");
    }
  }

  missions() {
    const progress = {
      fragments: this.collectedFragments.size,
      coins: this.coinsCollected,
      enemies: this.enemiesDefeated,
      secrets: this.foundSecrets.size,
      areas: this.visited.size,
      purchases: this.purchases,
    };
    return this.nir.missions.map(m => {
      const rawKey = Object.keys(m).find(k => k.startsWith("goal_"));
      const goalKey = rawKey.slice(5);
      const goal = m[rawKey];
      let done = progress[goalKey] >= goal;
      if (m.kind === "main") done = done && this.bossDefeated;
      return { id: m.id, kind: m.kind, title: m.title,
               progress: Math.min(progress[goalKey], goal), goal, done,
               bossDefeated: this.bossDefeated };
    });
  }

  entityCount() {
    const a = this.area();
    return a.platforms.length + this.enemies.filter(e => e.alive).length +
      this.fragments.filter(f => !f.taken).length +
      this.coins.filter(c => !c.taken).length + this.secrets.length +
      this.particles.length + this.projectiles.length + (this.boss && this.boss.alive ? 1 : 0) + 1;
  }

  step(dt, input) {
    input = input || {};
    this.time += dt;
    if (this.toastT > 0) this.toastT -= dt;
    if (this.screen === "title") { if (input.confirm || input.jump) this.start(); return; }
    if (input.pause && (this.screen === "playing" || this.screen === "paused")) {
      this.screen = this.screen === "playing" ? "paused" : "playing"; return;
    }
    if (input.map && (this.screen === "playing" || this.screen === "map")) {
      this.screen = this.screen === "playing" ? "map" : "playing"; return;
    }
    if (this.screen === "map") {
      const ids = this.nir.areas.map(a => a.id);
      for (let i = 0; i < ids.length; i++)
        if (input["travel" + (i + 1)]) this.travelTo(ids[i]);
      return;
    }
    if (this.screen === "shop") {
      if (input.interact || input.pause) this.screen = "playing";
      return;
    }
    if (this.screen !== "playing") return;

    const p = this.player, a = this.area(), un = this.unlocks();
    p.invuln = Math.max(0, p.invuln - dt);
    p.atkCd = Math.max(0, p.atkCd - dt);
    p.dashCd = Math.max(0, p.dashCd - dt);
    p.specialCd = Math.max(0, p.specialCd - dt);
    p.energy = Math.min(p.maxEnergy, p.energy + 14 * dt);

    const speed = 330 + p.speedBonus;
    if (p.dashT > 0) {
      p.dashT -= dt;
      p.vx = p.facing * 780;
      this.burst(p.x + 17, p.y + 30, 2, "#8be9ff");
    } else {
      if (input.left) { p.vx = -speed; p.facing = -1; }
      else if (input.right) { p.vx = speed; p.facing = 1; }
      else p.vx *= p.onGround ? 0.7 : 0.92;
    }
    if (input.dash && un.dash && p.dashCd <= 0 && p.energy >= 20) {
      p.dashT = 0.16; p.dashCd = 0.7; p.energy -= 20; p.invuln = Math.max(p.invuln, 0.2);
      this.emit("dash");
    }
    if (input.jumpPressed) {
      if (p.onGround) { p.vy = -780; p.jumps = 1; p.onGround = false; this.emit("jump"); }
      else if (un.double_jump && p.jumps < 2) {
        p.vy = -700; p.jumps = 2; this.burst(p.x + 17, p.y + 52, 12, "#c9b8ff");
        this.emit("doublejump");
      }
    }
    if (!input.jumpHeld && p.vy < -300) p.vy = -300; // altura de pulo variável
    p.vy = Math.min(1150, p.vy + this.gravity * dt);

    this.moveAndCollide(p, dt, a);
    p.x = clamp(p.x, 0, a.width - p.w);
    if (p.y > 900) { p.y = a.spawn[1]; p.x = a.spawn[0]; p.vy = 0; }

    if (input.attack && p.atkCd <= 0) {
      p.atkCd = 0.32;
      this.emit("swing");
      const hit = { x: p.facing > 0 ? p.x + p.w : p.x - 52, y: p.y - 6, w: 52, h: 64 };
      for (const e of this.enemies) if (e.alive && overlap(hit, e)) this.damageEnemy(e, this.attackDamage);
      if (this.boss && this.boss.alive && this.boss.areaId === this.areaId && overlap(hit, this.boss))
        this.damageBoss(this.attackDamage);
    }
    if (input.special && un.nova && p.specialCd <= 0 && p.energy >= 45) {
      p.specialCd = 1.2; p.energy -= 45;
      this.burst(p.x + 17, p.y + 26, 70, "#ff9df5");
      this.emit("nova");
      const nova = { x: p.x - 130, y: p.y - 90, w: 294, h: 232 };
      for (const e of this.enemies) if (e.alive && overlap(nova, e)) this.damageEnemy(e, 55);
      if (this.boss && this.boss.alive && this.boss.areaId === this.areaId && overlap(nova, this.boss))
        this.damageBoss(55);
    }
    if (input.potion) this.usePotion();

    // interações: portal e loja
    if (input.interact) {
      for (const portal of a.portals) {
        if (Math.abs(p.x - portal.x) < 70 && Math.abs(p.y - portal.y) < 110) {
          this.loadArea(portal.to, true);
          this.say(this.area().name);
          this.emit("portal", portal.to);
          return;
        }
      }
      if (a.shop && Math.abs(p.x - a.shop[0]) < 90 && Math.abs(p.y - a.shop[1]) < 120) {
        this.screen = "shop"; this.emit("shop"); return;
      }
    }

    this.updateEnemies(dt);
    this.updateBoss(dt);
    this.updateProjectiles(dt);
    this.updatePickups(dt);

    for (const pt of this.particles) {
      pt.life -= dt; pt.x += pt.vx * dt; pt.y += pt.vy * dt; pt.vy += 500 * dt;
    }
    this.particles = this.particles.filter(pt => pt.life > 0);
  }

  moveAndCollide(ent, dt, area) {
    ent.x += ent.vx * dt;
    for (const pl of area.platforms) {
      const r = { x: pl[0], y: pl[1], w: pl[2], h: pl[3] };
      if (overlap(ent, r)) {
        if (ent.vx > 0) ent.x = r.x - ent.w;
        else if (ent.vx < 0) ent.x = r.x + r.w;
      }
    }
    const wasGround = ent.onGround;
    ent.y += ent.vy * dt;
    ent.onGround = false;
    for (const pl of area.platforms) {
      const r = { x: pl[0], y: pl[1], w: pl[2], h: pl[3] };
      if (overlap(ent, r)) {
        if (ent.vy > 0) { ent.y = r.y - ent.h; ent.vy = 0; ent.onGround = true; ent.jumps = 0; }
        else if (ent.vy < 0) { ent.y = r.y + r.h; ent.vy = 0; }
      }
    }
    if (ent === this.player && ent.onGround && !wasGround) this.emit("land");
  }

  damageEnemy(e, dmg) {
    e.hp -= dmg; e.flash = 0.15;
    e.x += this.player.facing * 14;
    this.burst(e.x + 18, e.y + 22, 10, "#ffb86b");
    this.emit("hit", e.type);
    if (e.hp <= 0 && e.alive) {
      e.alive = false;
      this.defeated.add(e.id);
      this.enemiesDefeated++;
      const xp = { patrol: 18, chaser: 26, shooter: 24, flyer: 22 }[e.type] || 20;
      this.player.coins += 4;
      this.burst(e.x + 18, e.y + 22, 30, "#ff8a5e");
      this.emit("enemy_down", e.type);
      this.gainXp(xp);
    }
  }

  damageBoss(dmg) {
    const b = this.boss;
    if (!b || !b.alive) return;
    b.hp -= dmg; b.flash = 0.15;
    this.burst(b.x + 42, b.y + 50, 12, "#ff6b9d");
    this.emit("boss_hit", b.hp);
    const frac = b.hp / b.maxHp;
    const newPhase = frac <= 0.33 ? 3 : (frac <= 0.66 ? 2 : 1);
    if (newPhase > b.phase) {
      b.phase = newPhase;
      this.say("O Guardião entrou na fase " + newPhase + "! O padrão mudou!");
      this.burst(b.x + 42, b.y + 50, 80, "#ff3860");
      this.emit("boss_phase", newPhase);
    }
    if (b.hp <= 0) {
      b.alive = false;
      this.bossDefeated = true;
      this.player.coins += 150;
      this.gainXp(160);
      this.burst(b.x + 42, b.y + 50, 160, "#ffd75e");
      this.say("O Guardião caiu! O Reino Partido respira de novo.");
      this.screen = "end";
      this.emit("victory");
    }
  }

  updateEnemies(dt) {
    const p = this.player, a = this.area();
    for (const e of this.enemies) {
      if (!e.alive) continue;
      e.t += dt;
      e.flash = Math.max(0, e.flash - dt);
      const dx = (p.x + 17) - (e.x + 18), dy = (p.y + 26) - (e.y + 22);
      const dist = Math.hypot(dx, dy);
      if (e.type === "patrol") {
        e.x += e.dir * 70 * dt;
        if (Math.abs(e.x - e.homeX) > 170) e.dir *= -1;
      } else if (e.type === "chaser") {
        if (dist < 420) e.x += Math.sign(dx) * 165 * dt;
        else e.x += Math.sin(e.t * 0.8) * 40 * dt;
      } else if (e.type === "shooter") {
        e.shootCd -= dt;
        if (dist < 560 && e.shootCd <= 0) {
          e.shootCd = 1.7;
          this.shoot(e.x + 18, e.y + 18, dx, dy, 330, 12, "#ff5e78");
        }
      } else if (e.type === "flyer") {
        const tx = dist < 520 ? p.x : e.homeX, ty = (dist < 520 ? p.y - 90 : e.homeY) + Math.sin(e.t * 3) * 26;
        e.x += clamp(tx - e.x, -1, 1) * 150 * dt;
        e.y += clamp(ty - e.y, -1, 1) * 130 * dt;
      }
      if (e.type !== "flyer") {
        e.vy = Math.min(1000, (e.vy || 0) + this.gravity * dt);
        e.y += e.vy * dt;
        for (const pl of a.platforms) {
          const r = { x: pl[0], y: pl[1], w: pl[2], h: pl[3] };
          if (overlap(e, r) && e.vy > 0) { e.y = r.y - e.h; e.vy = 0; }
        }
      }
      if (overlap(p, e)) this.hurtPlayer(e.type === "chaser" ? 16 : 12, e.x);
    }
  }

  shoot(x, y, dx, dy, speed, dmg, color) {
    if (this.projectiles.length >= this.projectileCap) this.projectiles.shift();
    const d = Math.hypot(dx, dy) || 1;
    this.projectiles.push({ x, y, w: 12, h: 12, vx: dx / d * speed, vy: dy / d * speed,
                            dmg, color, life: 3 });
  }

  updateBoss(dt) {
    const b = this.boss;
    if (!b || !b.alive || b.areaId !== this.areaId) return;
    const p = this.player;
    b.t += dt;
    b.flash = Math.max(0, b.flash - dt);
    b.stateT -= dt;
    const dx = (p.x + 17) - (b.x + 42);
    if (b.state === "idle") {
      b.x += Math.sign(dx) * (40 + b.phase * 18) * dt;
      if (b.stateT <= 0) {
        // padrão muda por fase: 1 investida, 2 leque de tiros, 3 tudo + invocação
        b.state = b.phase === 1 ? "charge" : (b.phase === 2 ? "barrage" : (Math.random() < 0.5 ? "charge" : "barrage"));
        b.stateT = b.state === "charge" ? 0.85 : 1.1;
        b.dir = Math.sign(dx) || 1;
        if (b.phase === 3) this.summonMinions();
        this.emit("boss_attack", b.state);
      }
    } else if (b.state === "charge") {
      b.x += b.dir * (430 + b.phase * 70) * dt;
      this.burst(b.x + 42, b.y + 100, 2, "#ff9d5c");
      if (b.stateT <= 0) { b.state = "idle"; b.stateT = Math.max(0.7, 1.9 - b.phase * 0.4); }
    } else if (b.state === "barrage") {
      if (Math.random() < dt * (4 + b.phase * 2)) {
        const dy = (p.y + 26) - (b.y + 40);
        this.shoot(b.x + 42, b.y + 40, dx + (Math.random() - 0.5) * 160, dy, 380, 16, "#ff3860");
      }
      if (b.stateT <= 0) { b.state = "idle"; b.stateT = Math.max(0.7, 1.9 - b.phase * 0.4); }
    }
    b.x = clamp(b.x, 2600, this.area().width - b.w);
    b.vy = Math.min(1000, (b.vy || 0) + this.gravity * dt);
    b.y += b.vy * dt;
    for (const pl of this.area().platforms) {
      const r = { x: pl[0], y: pl[1], w: pl[2], h: pl[3] };
      if (overlap(b, r) && b.vy > 0) { b.y = r.y - b.h; b.vy = 0; }
    }
    if (overlap(p, b)) this.hurtPlayer(22, b.x);
  }

  summonMinions() {
    const alive = this.enemies.filter(e => e.alive).length;
    if (alive > 8) return;
    for (let i = 0; i < 2; i++) {
      this.enemies.push({
        id: "summon:" + this.time.toFixed(2) + ":" + i, type: i ? "flyer" : "chaser",
        x: this.boss.x - 160 + i * 320, y: this.boss.y - 60, w: 36, h: 44,
        vx: 0, vy: 0, hp: 45, maxHp: 45, homeX: this.boss.x, homeY: this.boss.y - 60,
        dir: 1, t: 0, shootCd: 1, alive: true, flash: 0,
      });
    }
    this.say("O Guardião invocou servos!");
  }

  updateProjectiles(dt) {
    const p = this.player;
    for (const pr of this.projectiles) {
      pr.x += pr.vx * dt; pr.y += pr.vy * dt; pr.life -= dt;
      if (overlap(p, pr)) { pr.life = 0; this.hurtPlayer(pr.dmg, pr.x); }
    }
    this.projectiles = this.projectiles.filter(pr => pr.life > 0);
  }

  updatePickups(dt) {
    const p = this.player;
    for (const f of this.fragments) {
      if (!f.taken && overlap(p, f)) {
        f.taken = true;
        this.collectedFragments.add(f.id);
        p.fragments = this.collectedFragments.size;
        this.burst(f.x + 11, f.y + 11, 26, "#8be9ff");
        this.say("Fragmento do Reino! " + p.fragments + " de " + this.nir.rules.fragments_total);
        this.emit("fragment", p.fragments);
        this.gainXp(12);
      }
    }
    for (const c of this.coins) {
      if (c.taken) continue;
      if (p.magnet) {
        const dx = p.x - c.x, dy = p.y - c.y, d = Math.hypot(dx, dy);
        if (d < 190 && d > 1) { c.x += dx / d * 320 * dt; c.y += dy / d * 320 * dt; }
      }
      if (overlap(p, c)) {
        c.taken = true;
        this.collectedCoins.add(c.id);
        this.coinsCollected++;
        p.coins++;
        this.emit("coin", p.coins);
      }
    }
    for (const s of this.secrets) {
      if (!s.found && overlap(p, s)) {
        s.found = true;
        this.foundSecrets.add(s.id);
        p.coins += 30;
        this.burst(s.x + 15, s.y + 15, 44, "#ffd75e");
        this.say("Segredo descoberto: " + s.name + " (+30 moedas)");
        this.emit("secret", s.name);
        this.gainXp(25);
      }
    }
  }

  serialize() {
    const p = this.player;
    return {
      version: SAVE_VERSION,
      areaId: this.areaId,
      visited: [...this.visited],
      player: { hp: p.hp, max_hp: p.max_hp, level: p.level, xp: p.xp, coins: p.coins,
                fragments: p.fragments, potions: p.potions, maxEnergy: p.maxEnergy,
                speedBonus: p.speedBonus, magnet: p.magnet, x: p.x, y: p.y },
      collectedFragments: [...this.collectedFragments],
      collectedCoins: [...this.collectedCoins],
      foundSecrets: [...this.foundSecrets],
      defeated: [...this.defeated],
      purchases: this.purchases, coinsCollected: this.coinsCollected,
      enemiesDefeated: this.enemiesDefeated, bossDefeated: this.bossDefeated,
      bossHp: this.boss ? this.boss.hp : null,
    };
  }

  deserialize(save) {
    if (!save || typeof save !== "object") return false;
    if (save.version === 0) { // migração v0 -> v1: campos novos ganham padrão
      save = Object.assign({ purchases: 0, coinsCollected: 0, enemiesDefeated: 0,
                             bossDefeated: false, foundSecrets: [] }, save, { version: 1 });
    }
    if (save.version !== SAVE_VERSION) return false;
    Object.assign(this.player, save.player);
    this.visited = new Set(save.visited);
    this.collectedFragments = new Set(save.collectedFragments);
    this.collectedCoins = new Set(save.collectedCoins);
    this.foundSecrets = new Set(save.foundSecrets);
    this.defeated = new Set(save.defeated);
    this.purchases = save.purchases || 0;
    this.coinsCollected = save.coinsCollected || 0;
    this.enemiesDefeated = save.enemiesDefeated || 0;
    this.bossDefeated = !!save.bossDefeated;
    this.loadArea(save.areaId || "hub", false);
    if (save.player && typeof save.player.x === "number") {
      this.player.x = save.player.x; this.player.y = save.player.y;
    }
    if (this.boss && save.bossHp) this.boss.hp = save.bossHp;
    return true;
  }

  saveTo(storage) {
    try { storage.setItem(SAVE_KEY, JSON.stringify(this.serialize())); return true; }
    catch (e) { return false; }
  }

  loadFrom(storage) {
    try {
      const raw = storage.getItem(SAVE_KEY);
      return raw ? this.deserialize(JSON.parse(raw)) : false;
    } catch (e) { return false; }
  }
}

if (typeof module !== "undefined" && module.exports) {
  module.exports = { GameCore, SAVE_KEY, SAVE_VERSION };
}
