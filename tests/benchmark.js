// Medição de sustentação de escala (VM — NÃO é o Moto G9 Play).
// Simula 60s de jogo na área mais densa (castelo + chefão), com partículas
// e projéteis forçados perto do teto dos pools.
"use strict";
const { GameCore, NIR } = require("../build/game-core.js");
const c = new GameCore(NIR);
c.start();
c.gainXp(400);
c.loadArea("castelo", true);
c.player.x = 2900; c.player.y = 440;
const times = [];
let maxEntities = 0;
for (let i = 0; i < 120; i++) c.step(1 / 60, { right: true }); // aquecimento do JIT, fora da medição
for (let i = 0; i < 3600; i++) {
  if (i % 20 === 0) c.burst(c.player.x, c.player.y, 60, "#fff");
  const input = { right: i % 240 < 120, left: i % 240 >= 120,
                  jumpPressed: i % 90 === 0, jumpHeld: i % 90 < 20,
                  attack: i % 40 === 0, dash: i % 200 === 0 };
  const t0 = process.hrtime.bigint();
  c.step(1 / 60, input);
  const t1 = process.hrtime.bigint();
  times.push(Number(t1 - t0) / 1e6);
  maxEntities = Math.max(maxEntities, c.entityCount());
  if (c.screen === "end") c.screen = "playing";
  c.player.hp = c.player.max_hp;
}
times.sort((a, b) => a - b);
const avg = times.reduce((s, t) => s + t, 0) / times.length;
const p95 = times[Math.floor(times.length * 0.95)];
const max = times[times.length - 1];
console.log(JSON.stringify({
  ambiente: "VM da Muse, Node " + process.version + " (NAO e o Moto G9 Play)",
  quadros_simulados: times.length,
  area: "castelo (mais densa, com chefao)",
  entidades_vivas_max: maxEntities,
  pool_particulas_teto: c.particleCap,
  tempo_quadro_medio_ms: +avg.toFixed(3),
  tempo_quadro_p95_ms: +p95.toFixed(3),
  tempo_quadro_max_ms: +max.toFixed(3),
  orcamento_60fps_ms: 16.7,
}, null, 1));
