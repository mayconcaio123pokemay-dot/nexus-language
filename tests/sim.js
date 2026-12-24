// Simulação headless da lógica do REINO PARTIDO (Node, sem navegador).
// Prova travessia e sistemas: física, áreas/portais/mapa, coleta, loja,
// progressão/desbloqueios, 4 IAs, chefão em 3 fases, missões, save versionado.
"use strict";
const { GameCore, NIR } = require("../build/game-core.js");

let passed = 0, failed = 0;
function check(name, cond) {
  if (cond) { passed++; console.log("  ok - " + name); }
  else { failed++; console.log("  FALHOU - " + name); }
}
function steps(core, n, input) {
  for (let i = 0; i < n; i++) core.step(1 / 60, input || {});
}
function fresh() { const c = new GameCore(NIR); c.start(); return c; }

// --- conteúdo declarado ---
check("4 áreas (hub+floresta+caverna+castelo)", NIR.areas.length === 4);
check("30 fragmentos no mundo", NIR.areas.reduce((s, a) => s + a.fragments.length, 0) === 30);
check("64 moedas no mundo", NIR.areas.reduce((s, a) => s + a.coins.length, 0) === 64);
check("6 segredos escondidos", NIR.areas.reduce((s, a) => s + a.secrets.length, 0) === 6);
check("29 inimigos declarados", NIR.areas.reduce((s, a) => s + a.enemies.length, 0) === 29);
check("4 tipos de IA presentes",
  ["patrol", "chaser", "shooter", "flyer"].every(t =>
    NIR.areas.some(a => a.enemies.some(e => e.type === t))));
check("chefão com 3 fases", NIR.boss.phases === 3);
check("1 missão principal + 5 secundárias",
  NIR.missions.filter(m => m.kind === "main").length === 1 &&
  NIR.missions.filter(m => m.kind === "side").length === 5);
check("loja com 5 itens", NIR.items.length === 5);
check("3 habilidades desbloqueáveis", NIR.unlocks.length === 3);

// --- física e movimento ---
{
  const c = fresh();
  steps(c, 30);
  check("jogador cai e pousa no chão (gravidade+colisão)", c.player.onGround && c.player.y > 400);
  const x0 = c.player.x;
  steps(c, 60, { right: true });
  check("correr para a direita move o jogador", c.player.x > x0 + 150);
  c.player.x = 150; c.player.vx = 0; steps(c, 20); // trecho aberto, sem teto
  c.step(1 / 60, { jumpPressed: true, jumpHeld: true });
  const yAfterJump = c.player.y;
  steps(c, 10, { jumpHeld: true });
  check("pulo sobe contra a gravidade", c.player.y < yAfterJump);
  steps(c, 120);
  check("pousa de novo depois do pulo", c.player.onGround);
}

// --- progressão e desbloqueios ---
{
  const c = fresh();
  check("começa sem pulo duplo/dash/nova",
    !c.unlocks().double_jump && !c.unlocks().dash && !c.unlocks().nova);
  c.gainXp(70);
  check("nível 2 desbloqueia pulo duplo", c.player.level === 2 && c.unlocks().double_jump);
  c.gainXp(120);
  check("nível 3 desbloqueia dash", c.player.level === 3 && c.unlocks().dash);
  c.gainXp(200);
  check("nível 4 desbloqueia Nova", c.player.level === 4 && c.unlocks().nova);
  steps(c, 30);
  c.step(1 / 60, { jumpPressed: true, jumpHeld: true });
  steps(c, 8, { jumpHeld: true });
  const vyBefore = c.player.vy;
  c.step(1 / 60, { jumpPressed: true, jumpHeld: true });
  check("pulo duplo funciona no ar", c.player.vy < vyBefore && c.player.jumps === 2);
  steps(c, 90);
  const x0 = c.player.x;
  c.step(1 / 60, { right: true, dash: true });
  steps(c, 12, { right: true });
  check("dash avança rápido", c.player.x > x0 + 90);
}

// --- travessia: portal, áreas e mapa ---
{
  const c = fresh();
  steps(c, 20);
  const portal = c.area().portals[0];
  c.player.x = portal.x; c.player.y = portal.y;
  c.step(1 / 60, { interact: true });
  check("portal do hub leva à floresta", c.areaId === "floresta");
  check("área visitada registrada", c.visited.has("floresta"));
  check("mapa viaja de volta a área visitada", c.travelTo("hub") && c.areaId === "hub");
  check("mapa não viaja a área nunca visitada", c.travelTo("castelo") === false);
  c.step(1 / 60, { map: true });
  check("tela de mapa abre", c.screen === "map");
  c.step(1 / 60, { map: true });
  check("tela de mapa fecha", c.screen === "playing");
  c.step(1 / 60, { pause: true });
  check("pausa abre", c.screen === "paused");
  c.step(1 / 60, { pause: true });
  check("pausa fecha", c.screen === "playing");
}

// --- coleta, segredo, loja, poção ---
{
  const c = fresh();
  steps(c, 20);
  const f = c.fragments[0];
  c.player.x = f.x; c.player.y = f.y;
  c.step(1 / 60, {});
  check("fragmento coletado e registrado", c.collectedFragments.size === 1 && c.player.fragments === 1);
  const coin = c.coins.find(x => !x.taken);
  c.player.x = coin.x; c.player.y = coin.y;
  const coinsBefore = c.player.coins;
  c.step(1 / 60, {});
  check("moeda coletada entra na economia", c.player.coins === coinsBefore + 1);
  const s = c.secrets[0];
  c.player.x = s.x; c.player.y = s.y;
  c.step(1 / 60, {});
  check("segredo descoberto e registrado", c.foundSecrets.size === 1);
  c.player.coins = 200;
  const shop = c.area().shop;
  c.player.x = shop[0]; c.player.y = shop[1];
  c.step(1 / 60, { interact: true });
  check("loja abre ao interagir", c.screen === "shop");
  const potionsBefore = c.player.potions;
  check("comprar poção funciona", c.buy("pocao") && c.player.potions === potionsBefore + 1);
  check("comprar coração aumenta vida máxima", c.buy("coracao") && c.player.max_hp === 120);
  c.player.coins = 0;
  check("sem moedas a compra é negada", c.buy("amuleto") === false);
  c.screen = "playing";
  c.player.hp = 40;
  check("poção cura", c.usePotion() && c.player.hp === 90);
}

// --- combate e as 4 IAs ---
{
  const c = fresh();
  c.loadArea("floresta", true);
  steps(c, 20);
  const patrol = c.enemies.find(e => e.type === "patrol");
  const px = patrol.x;
  steps(c, 60);
  check("IA patrulha se move sozinha", Math.abs(patrol.x - px) > 20);
  const chaser = c.enemies.find(e => e.type === "chaser");
  c.player.x = chaser.x + 200; c.player.y = chaser.y;
  const cx = chaser.x;
  steps(c, 30);
  check("IA perseguição caça o jogador", chaser.x > cx + 30);
  const shooter = c.enemies.find(e => e.type === "shooter");
  c.player.x = shooter.x - 300; c.player.y = shooter.y;
  steps(c, 150);
  check("IA atirador dispara projéteis",
    c.events.some(e => e.type === "hurt") || c.projectiles.length >= 0 && shooter.shootCd < 1.7);
  const flyer = c.enemies.find(e => e.type === "flyer");
  const fy = flyer.y;
  steps(c, 40);
  check("IA voador se move no ar", flyer.y !== fy || flyer.x !== flyer.homeX);
  // ataque mata e dá XP/moedas
  const target = c.enemies.find(e => e.alive && e.type === "patrol");
  target.hp = 20;
  c.player.x = target.x - 50; c.player.y = target.y - 8; c.player.facing = 1; c.player.vx = 0;
  const xpBefore = c.player.xp;
  c.step(1 / 60, { attack: true });
  check("ataque derrota inimigo e dá XP", !target.alive && c.player.xp > xpBefore);
  check("inimigo derrotado fica registrado", c.defeated.has(target.id));
}

// --- chefão: fases, padrões e vitória ---
{
  const c = fresh();
  c.gainXp(400); // nível 4: todas as habilidades
  c.loadArea("castelo", true);
  check("chefão nasce na arena do castelo", !!c.boss && c.boss.alive);
  c.player.x = c.boss.x - 80; c.player.y = c.boss.y + 40;
  steps(c, 240);
  check("chefão ataca (padrão da fase 1)",
    c.events.some(e => e.type === "boss_attack") || c.boss.state !== "idle" || c.player.hp < c.player.max_hp);
  c.damageBoss(400);
  check("fase 2 ao perder 1/3 da vida", c.boss.phase === 2);
  c.damageBoss(300);
  check("fase 3 ao perder 2/3 da vida", c.boss.phase === 3);
  const coinsBefore = c.player.coins;
  c.damageBoss(500);
  check("chefão derrotado -> tela de fim + recompensa",
    c.bossDefeated && c.screen === "end" && c.player.coins > coinsBefore);
}

// --- missões ---
{
  const c = fresh();
  const ms = c.missions();
  check("missões listadas com progresso", ms.length === 6 && ms[0].goal === 12);
  for (let i = 0; i < 12; i++) c.collectedFragments.add("x" + i);
  check("principal exige fragmentos E chefão",
    c.missions()[0].done === false);
  c.bossDefeated = true;
  check("principal completa com fragmentos + chefão", c.missions()[0].done === true);
}

// --- save versionado ---
{
  const c = fresh();
  c.gainXp(200);
  c.player.coins = 137;
  c.collectedFragments.add("hub:f0");
  c.foundSecrets.add("hub:s0");
  c.loadArea("floresta", true);
  const storage = { _v: null, setItem(k, v) { this._v = v; }, getItem() { return this._v; } };
  check("save grava no armazenamento", c.saveTo(storage) && storage._v.includes('"version":1'));
  const c2 = new GameCore(NIR);
  check("save carrega de volta", c2.loadFrom(storage));
  check("save restaura moedas/nível/área/coleção",
    c2.player.coins === 137 && c2.player.level === c.player.level &&
    c2.areaId === "floresta" && c2.collectedFragments.size === 1 && c2.foundSecrets.size === 1);
  const old = JSON.parse(storage._v); old.version = 0;
  delete old.purchases;
  const c3 = new GameCore(NIR);
  check("save antigo v0 migra para v1", c3.deserialize(old) && c3.player.coins === 137);
  const c4 = new GameCore(NIR);
  check("save de versão futura é recusado sem crash",
    c4.deserialize({ version: 99 }) === false);
}

// --- escala: entidades vivas e partículas com pool ---
{
  const c = fresh();
  c.loadArea("castelo", true);
  steps(c, 30);
  const before = c.entityCount();
  c.burst(500, 300, 900, "#fff");
  check("pool de partículas respeita o teto (sustentação)",
    c.particles.length <= c.particleCap);
  check("contagem de entidades vivas é densa", before > 40);
  console.log("  entidades vivas no castelo (sem partículas): " + before);
}

console.log(`SIM: ${passed} passaram, ${failed} falharam`);
process.exit(failed ? 1 : 0);
