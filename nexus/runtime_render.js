// Runtime Nexus (apresentação) — canvas, toque, teclado e WebAudio.
// Só roda no navegador; o núcleo (runtime_core.js) não conhece DOM.
"use strict";
(function () {
  if (typeof document === "undefined") return;
  const core = new GameCore(NIR);
  const canvas = document.getElementById("game");
  const ctx = canvas.getContext("2d");
  const input = {};
  let W = 960, H = 540;
  function resize() {
    W = canvas.width = Math.min(window.innerWidth, 1280);
    H = canvas.height = Math.min(window.innerHeight, 720);
  }
  window.addEventListener("resize", resize); resize();

  // ---------- áudio gerado por código (WebAudio, sem arquivo externo) ----------
  let AC = null, musicTimer = null, chordStep = 0;
  const CHORDS = {
    hub: [262, 330, 392], floresta: [294, 370, 440],
    caverna: [220, 262, 330], castelo: [196, 247, 294],
  };
  function audio() {
    if (!AC) {
      AC = new (window.AudioContext || window.webkitAudioContext)();
      musicTimer = setInterval(playChord, 1900);
    }
    if (AC.state === "suspended") AC.resume();
  }
  function tone(freq, dur, type, vol, slide) {
    if (!AC) return;
    const o = AC.createOscillator(), g = AC.createGain();
    o.type = type || "sine"; o.frequency.value = freq;
    if (slide) o.frequency.exponentialRampToValueAtTime(slide, AC.currentTime + dur);
    g.gain.setValueAtTime(vol || 0.08, AC.currentTime);
    g.gain.exponentialRampToValueAtTime(0.0001, AC.currentTime + dur);
    o.connect(g).connect(AC.destination);
    o.start(); o.stop(AC.currentTime + dur);
  }
  function playChord() {
    if (!AC || core.screen !== "playing") return;
    const chord = CHORDS[core.area().theme] || CHORDS.hub;
    const root = chord[chordStep % chord.length];
    tone(root, 1.8, "triangle", 0.035);
    tone(root * 1.5, 1.8, "sine", 0.022);
    tone(root * 2, 0.9, "sine", 0.014);
    chordStep++;
  }
  const SFX = {
    jump: () => tone(420, 0.16, "square", 0.04, 760),
    doublejump: () => tone(620, 0.16, "square", 0.04, 980),
    dash: () => tone(900, 0.14, "sawtooth", 0.03, 300),
    swing: () => tone(700, 0.09, "sawtooth", 0.025, 240),
    hit: () => tone(190, 0.12, "square", 0.06, 90),
    enemy_down: () => tone(320, 0.3, "square", 0.06, 60),
    coin: () => tone(1180, 0.1, "sine", 0.05, 1560),
    fragment: () => { tone(880, 0.2, "sine", 0.07); setTimeout(() => tone(1320, 0.3, "sine", 0.07), 90); },
    secret: () => { tone(660, 0.2, "triangle", 0.07); setTimeout(() => tone(990, 0.35, "triangle", 0.07), 120); },
    hurt: () => tone(160, 0.2, "sawtooth", 0.07, 80),
    levelup: () => [523, 659, 784, 1046].forEach((f, i) => setTimeout(() => tone(f, 0.25, "triangle", 0.07), i * 110)),
    buy: () => tone(990, 0.15, "sine", 0.06, 1320),
    deny: () => tone(140, 0.18, "square", 0.05),
    portal: () => tone(300, 0.4, "sine", 0.06, 900),
    nova: () => tone(200, 0.45, "sawtooth", 0.08, 1400),
    boss_phase: () => tone(98, 0.7, "sawtooth", 0.1, 65),
    victory: () => [523, 659, 784, 1046, 1318].forEach((f, i) => setTimeout(() => tone(f, 0.4, "triangle", 0.08), i * 160)),
    potion: () => tone(520, 0.25, "sine", 0.06, 780),
  };

  // ---------- entrada: teclado + botões de toque grandes ----------
  const KEYMAP = {
    ArrowLeft: "left", KeyA: "left", ArrowRight: "right", KeyD: "right",
    Space: "jump", ArrowUp: "jump", KeyW: "jump", KeyJ: "attack", KeyX: "attack",
    KeyK: "dash", ShiftLeft: "dash", KeyL: "special", KeyC: "special",
    KeyE: "interact", KeyQ: "potion", KeyM: "map", KeyP: "pause", Escape: "pause",
    Enter: "confirm", Digit1: "travel1", Digit2: "travel2", Digit3: "travel3", Digit4: "travel4",
  };
  window.addEventListener("keydown", e => {
    audio();
    const a = KEYMAP[e.code];
    if (a) { input[a] = true; if (a === "jump") input.jumpPressed = true; e.preventDefault(); }
  });
  window.addEventListener("keyup", e => {
    const a = KEYMAP[e.code];
    if (a) input[a] = false;
  });
  document.querySelectorAll("[data-action]").forEach(btn => {
    const a = btn.getAttribute("data-action");
    const on = e => { e.preventDefault(); audio(); input[a] = true; if (a === "jump") input.jumpPressed = true; btn.classList.add("on"); };
    const off = e => { e.preventDefault(); input[a] = false; btn.classList.remove("on"); };
    btn.addEventListener("touchstart", on, { passive: false });
    btn.addEventListener("touchend", off, { passive: false });
    btn.addEventListener("mousedown", on);
    btn.addEventListener("mouseup", off);
    btn.addEventListener("mouseleave", off);
  });
  canvas.addEventListener("touchstart", e => { e.preventDefault(); audio(); input.confirm = true; }, { passive: false });
  canvas.addEventListener("mousedown", () => { audio(); input.confirm = true; });

  // save: continuar / novo jogo na tela de título
  let hasSave = false;
  try { hasSave = !!localStorage.getItem(SAVE_KEY); } catch (e) {}
  window.nexusContinue = function () {
    audio();
    if (core.loadFrom(localStorage)) { core.screen = "playing"; core.say("Save carregado. Bom retorno, herói!"); }
  };
  window.nexusNew = function () {
    audio();
    try { localStorage.removeItem(SAVE_KEY); } catch (e) {}
    core.reset(); core.screen = "playing"; hasSave = false;
  };
  window.nexusBuy = function (id) { audio(); core.buy(id); renderShop(); };
  window.nexusCloseShop = function () { core.screen = "playing"; };
  window.nexusTravel = function (id) { audio(); if (core.travelTo(id)) syncOverlays(); };

  const shopEl = document.getElementById("shop");
  const mapEl = document.getElementById("map");
  const titleEl = document.getElementById("title");
  function renderShop() {
    const p = core.player;
    shopEl.innerHTML = "<h2>Loja da Vila — suas moedas: " + p.coins + "</h2>" +
      core.nir.items.map(it =>
        '<button class="shopitem" onclick="nexusBuy(\'' + it.id + '\')">' +
        it.name + " — " + it.price + " moedas</button>").join("") +
      '<button class="shopitem close" onclick="nexusCloseShop()">Fechar (USAR)</button>';
  }
  function renderMap() {
    mapEl.innerHTML = "<h2>Mapa do Reino Partido</h2><p>Toque numa área visitada para viajar.</p>" +
      core.nir.areas.map((a, i) => {
        const known = core.visited.has(a.id);
        return '<button class="shopitem" ' + (known ? "" : "disabled") +
          ' onclick="nexusTravel(\'' + a.id + '\')">' + (i + 1) + ". " +
          (known ? a.name : "???") + (core.areaId === a.id ? " (você está aqui)" : "") + "</button>";
      }).join("");
  }
  let lastScreen = "";
  function syncOverlays() {
    if (core.screen === lastScreen) return;
    lastScreen = core.screen;
    titleEl.style.display = core.screen === "title" ? "flex" : "none";
    shopEl.style.display = core.screen === "shop" ? "flex" : "none";
    mapEl.style.display = core.screen === "map" ? "flex" : "none";
    if (core.screen === "shop") renderShop();
    if (core.screen === "map") renderMap();
    document.getElementById("btn-continue").style.display = hasSave ? "block" : "none";
  }

  // ---------- desenho ----------
  const THEMES = {
    hub:      { sky: ["#2b4a7a", "#7fb2e5"], far: "#3d5a80", near: "#2e4a3a", ground: "#4a7c59", plat: "#6b8f71", accent: "#ffd75e" },
    floresta: { sky: ["#123524", "#3f7d53"], far: "#1d4a32", near: "#14351f", ground: "#2f5d3a", plat: "#477a52", accent: "#a7f3c9" },
    caverna:  { sky: ["#0d0a24", "#2a2160"], far: "#1c1745", near: "#120e33", ground: "#37306e", plat: "#4a4390", accent: "#8be9ff" },
    castelo:  { sky: ["#2a1030", "#6e2a4a"], far: "#401a3a", near: "#2a1028", ground: "#4a2a44", plat: "#6e4460", accent: "#ff9d5c" },
  };
  function rr(x, y, w, h, r) {
    ctx.beginPath();
    ctx.moveTo(x + r, y); ctx.arcTo(x + w, y, x + w, y + h, r);
    ctx.arcTo(x + w, y + h, x, y + h, r); ctx.arcTo(x, y + h, x, y, r);
    ctx.arcTo(x, y, x + w, y, r); ctx.closePath();
  }
  function draw() {
    const a = core.area(), th = THEMES[a.theme] || THEMES.hub, p = core.player;
    const camX = Math.max(0, Math.min(a.width - W, p.x + 17 - W / 2));
    const camY = Math.max(-140, Math.min(80, p.y - H * 0.55));
    const g = ctx.createLinearGradient(0, 0, 0, H);
    g.addColorStop(0, th.sky[0]); g.addColorStop(1, th.sky[1]);
    ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
    // lua/sol + estrelas/folhas (camada distante, parallax)
    ctx.fillStyle = "rgba(255,244,200,.9)";
    ctx.beginPath(); ctx.arc(W * 0.82 - camX * 0.05, 84, 34, 0, 7); ctx.fill();
    ctx.fillStyle = "rgba(255,255,255,.55)";
    for (let i = 0; i < 70; i++) {
      const sx = ((i * 173) % 1600) - camX * 0.12, sy = (i * 97) % 300;
      ctx.fillRect(((sx % W) + W) % W, sy, 2, 2);
    }
    // montanhas/torres distantes
    ctx.fillStyle = th.far;
    for (let i = -1; i < 8; i++) {
      const bx = i * 260 - (camX * 0.3 % 260), bh = 170 + ((i * 53) % 90);
      ctx.beginPath(); ctx.moveTo(bx, H); ctx.lineTo(bx + 130, H - bh); ctx.lineTo(bx + 260, H); ctx.fill();
    }
    // camada próxima: árvores/colunas
    ctx.fillStyle = th.near;
    for (let i = -1; i < 10; i++) {
      const bx = i * 190 - (camX * 0.55 % 190);
      ctx.fillRect(bx + 80, H - 300, 16, 300);
      ctx.beginPath(); ctx.arc(bx + 88, H - 320, 62, 0, 7); ctx.fill();
    }
    ctx.save();
    ctx.translate(-camX, -camY);
    // plataformas
    for (const pl of a.platforms) {
      ctx.fillStyle = th.ground; rr(pl[0], pl[1], pl[2], pl[3], 8); ctx.fill();
      ctx.fillStyle = th.plat; rr(pl[0], pl[1], pl[2], 12, 6); ctx.fill();
      ctx.fillStyle = "rgba(0,0,0,.18)";
      for (let x = pl[0] + 18; x < pl[0] + pl[2] - 10; x += 46) ctx.fillRect(x, pl[1] + 22, 22, 5);
    }
    // decoração declarada no conteúdo-dado
    for (const d of a.decor) {
      ctx.fillStyle = th.near;
      if (d.kind === "house") { ctx.fillRect(d.x, d.y - 110, 130, 110); ctx.fillStyle = th.accent; ctx.beginPath(); ctx.moveTo(d.x - 12, d.y - 110); ctx.lineTo(d.x + 65, d.y - 168); ctx.lineTo(d.x + 142, d.y - 110); ctx.fill(); }
      else if (d.kind === "tree") { ctx.fillRect(d.x, d.y - 120, 18, 120); ctx.beginPath(); ctx.arc(d.x + 9, d.y - 150, 56, 0, 7); ctx.fill(); }
      else if (d.kind === "crystal") { ctx.fillStyle = th.accent; ctx.beginPath(); ctx.moveTo(d.x, d.y); ctx.lineTo(d.x + 22, d.y - 120); ctx.lineTo(d.x + 46, d.y); ctx.fill(); }
      else if (d.kind === "tower") { ctx.fillRect(d.x, d.y - 230, 90, 230); ctx.fillRect(d.x - 10, d.y - 252, 110, 26); }
      else if (d.kind === "lamp") { ctx.fillRect(d.x, d.y - 96, 8, 96); ctx.fillStyle = "#ffe9a3"; ctx.beginPath(); ctx.arc(d.x + 4, d.y - 106, 13, 0, 7); ctx.fill(); }
      else if (d.kind === "banner") { ctx.fillRect(d.x, d.y - 180, 8, 180); ctx.fillStyle = "#c93b5e"; ctx.fillRect(d.x + 8, d.y - 180, 56, 84); }
    }
    // loja
    if (a.shop) {
      ctx.fillStyle = "#7a4a21"; ctx.fillRect(a.shop[0] - 56, a.shop[1] - 30, 150, 80);
      ctx.fillStyle = "#c93b5e"; ctx.beginPath();
      ctx.moveTo(a.shop[0] - 68, a.shop[1] - 30); ctx.lineTo(a.shop[0] + 19, a.shop[1] - 96);
      ctx.lineTo(a.shop[0] + 106, a.shop[1] - 30); ctx.fill();
      ctx.fillStyle = "#fff"; ctx.font = "bold 17px system-ui"; ctx.textAlign = "center";
      ctx.fillText("LOJA", a.shop[0] + 19, a.shop[1] + 8);
      ctx.font = "13px system-ui"; ctx.fillText("USAR para abrir", a.shop[0] + 19, a.shop[1] + 72);
    }
    // portais
    for (const portal of a.portals) {
      const dest = core.nir.areas.find(x => x.id === portal.to);
      const pulse = 1 + Math.sin(core.time * 4) * 0.06;
      ctx.save(); ctx.translate(portal.x, portal.y); ctx.scale(pulse, pulse);
      const pg = ctx.createRadialGradient(0, 0, 4, 0, 0, 52);
      pg.addColorStop(0, "rgba(255,255,255,.95)"); pg.addColorStop(0.55, "rgba(139,233,255,.75)");
      pg.addColorStop(1, "rgba(80,60,220,0)");
      ctx.fillStyle = pg; ctx.beginPath(); ctx.ellipse(0, 0, 34, 56, 0, 0, 7); ctx.fill();
      ctx.restore();
      ctx.fillStyle = "#fff"; ctx.font = "bold 14px system-ui"; ctx.textAlign = "center";
      ctx.fillText("→ " + (dest ? dest.name : portal.to), portal.x, portal.y - 72);
      ctx.font = "12px system-ui"; ctx.fillText("USAR", portal.x, portal.y + 76);
    }
    // fragmentos, moedas, segredos
    for (const f of core.fragments) {
      if (f.taken) continue;
      const bob = Math.sin(core.time * 3 + f.x) * 6;
      ctx.save(); ctx.translate(f.x + 11, f.y + 11 + bob); ctx.rotate(core.time * 2);
      ctx.fillStyle = "#8be9ff"; ctx.fillRect(-9, -9, 18, 18);
      ctx.fillStyle = "#e6fbff"; ctx.fillRect(-4, -4, 8, 8);
      ctx.restore();
    }
    for (const c of core.coins) {
      if (c.taken) continue;
      const bob = Math.sin(core.time * 4 + c.x * 0.1) * 4;
      ctx.fillStyle = "#ffd75e"; ctx.beginPath(); ctx.arc(c.x + 9, c.y + 9 + bob, 9, 0, 7); ctx.fill();
      ctx.fillStyle = "#c9930a"; ctx.beginPath(); ctx.arc(c.x + 9, c.y + 9 + bob, 5, 0, 7); ctx.fill();
    }
    for (const s of core.secrets) {
      if (s.found) continue;
      ctx.fillStyle = "rgba(255,215,94," + (0.35 + Math.sin(core.time * 5) * 0.2) + ")";
      ctx.beginPath(); ctx.arc(s.x + 15, s.y + 15, 15, 0, 7); ctx.fill();
      ctx.fillStyle = "#fff3c4"; ctx.font = "bold 18px system-ui"; ctx.textAlign = "center";
      ctx.fillText("?", s.x + 15, s.y + 22);
    }
    // inimigos por tipo de IA
    const ECOLOR = { patrol: "#e07a3f", chaser: "#d63b5e", shooter: "#7a4ae0", flyer: "#3fa7e0" };
    for (const e of core.enemies) {
      if (!e.alive) continue;
      ctx.fillStyle = e.flash > 0 ? "#ffffff" : ECOLOR[e.type];
      if (e.type === "flyer") {
        const flap = Math.sin(core.time * 16 + e.t) * 12;
        ctx.beginPath(); ctx.ellipse(e.x - 6, e.y + 14 - flap, 22, 9, -0.5, 0, 7); ctx.fill();
        ctx.beginPath(); ctx.ellipse(e.x + 42, e.y + 14 - flap, 22, 9, 0.5, 0, 7); ctx.fill();
      }
      rr(e.x, e.y, e.w, e.h, 10); ctx.fill();
      ctx.fillStyle = "#14141f";
      ctx.beginPath(); ctx.arc(e.x + 12, e.y + 18, 4, 0, 7); ctx.arc(e.x + 25, e.y + 18, 4, 0, 7); ctx.fill();
      ctx.fillRect(e.x + 11, e.y + 30, 15, 4);
      if (e.hp < e.maxHp) {
        ctx.fillStyle = "rgba(0,0,0,.5)"; ctx.fillRect(e.x, e.y - 12, e.w, 6);
        ctx.fillStyle = "#ff5e78"; ctx.fillRect(e.x, e.y - 12, e.w * Math.max(0, e.hp / e.maxHp), 6);
      }
    }
    // chefão
    const b = core.boss;
    if (b && b.alive && b.areaId === core.areaId) {
      ctx.fillStyle = b.flash > 0 ? "#fff" : ["#8a2be2", "#c2185b", "#e53935"][b.phase - 1];
      rr(b.x, b.y, b.w, b.h, 16); ctx.fill();
      ctx.fillStyle = "#2a1030";
      ctx.beginPath(); ctx.moveTo(b.x + 8, b.y + 4); ctx.lineTo(b.x + 22, b.y - 34); ctx.lineTo(b.x + 36, b.y + 4); ctx.fill();
      ctx.beginPath(); ctx.moveTo(b.x + 48, b.y + 4); ctx.lineTo(b.x + 62, b.y - 34); ctx.lineTo(b.x + 76, b.y + 4); ctx.fill();
      ctx.fillStyle = "#ffe082";
      ctx.beginPath(); ctx.arc(b.x + 28, b.y + 38, 7, 0, 7); ctx.arc(b.x + 56, b.y + 38, 7, 0, 7); ctx.fill();
      ctx.fillStyle = "#14141f"; ctx.fillRect(b.x + 24, b.y + 66, 36, 8);
      ctx.fillStyle = "#fff"; ctx.font = "bold 15px system-ui"; ctx.textAlign = "center";
      ctx.fillText(b.name + " — fase " + b.phase, b.x + 42, b.y - 48);
    }
    // projéteis e partículas
    for (const pr of core.projectiles) {
      ctx.fillStyle = pr.color; ctx.beginPath(); ctx.arc(pr.x + 6, pr.y + 6, 7, 0, 7); ctx.fill();
    }
    for (const pt of core.particles) {
      ctx.globalAlpha = Math.max(0, pt.life);
      ctx.fillStyle = pt.color; ctx.beginPath(); ctx.arc(pt.x, pt.y, pt.r, 0, 7); ctx.fill();
    }
    ctx.globalAlpha = 1;
    // jogador
    const blink = p.invuln > 0 && Math.floor(core.time * 14) % 2 === 0;
    if (!blink) {
      const run = Math.abs(p.vx) > 30 && p.onGround ? Math.sin(core.time * 16) * 7 : 0;
      ctx.fillStyle = "#26355e";
      ctx.fillRect(p.x + 5, p.y + 34, 10, 18 + run * 0.4);
      ctx.fillRect(p.x + 20, p.y + 34, 10, 18 - run * 0.4);
      ctx.fillStyle = "#2e7dd6"; rr(p.x + 2, p.y + 14, 30, 26, 8); ctx.fill();
      ctx.fillStyle = "#f2c79b"; ctx.beginPath(); ctx.arc(p.x + 17, p.y + 10, 11, 0, 7); ctx.fill();
      ctx.fillStyle = "#ffd75e"; ctx.fillRect(p.x + 6, p.y - 4, 22, 7); // coroa partida
      ctx.fillStyle = "#14141f";
      ctx.beginPath(); ctx.arc(p.x + 17 + p.facing * 5, p.y + 10, 2.6, 0, 7); ctx.fill();
      // espada
      const swing = p.atkCd > 0.18 ? -0.9 : 0.35;
      ctx.save(); ctx.translate(p.x + 17 + p.facing * 14, p.y + 26);
      ctx.rotate(p.facing * swing);
      ctx.fillStyle = "#dfe9ff"; ctx.fillRect(0, -3, p.facing * 34, 6);
      ctx.restore();
      ctx.fillStyle = "#c93b5e"; // capa
      ctx.beginPath(); ctx.moveTo(p.x + 17 - p.facing * 12, p.y + 16);
      ctx.lineTo(p.x + 17 - p.facing * 30, p.y + 44 + run * 0.5);
      ctx.lineTo(p.x + 17 - p.facing * 6, p.y + 42); ctx.fill();
    }
    ctx.restore();

    drawHud(th);
    if (core.screen === "paused") overlay("PAUSA", "PAUSA ou toque para continuar");
    if (core.screen === "end") overlay("O REINO RESPIRA DE NOVO!",
      "Você derrotou o Guardião com " + core.collectedFragments.size + " fragmentos e " +
      core.foundSecrets.size + " segredos. Continue explorando ou feche — o save guardou tudo.");
  }

  function overlay(title, sub) {
    ctx.fillStyle = "rgba(8,8,20,.62)"; ctx.fillRect(0, 0, W, H);
    ctx.fillStyle = "#fff"; ctx.textAlign = "center";
    ctx.font = "bold 40px system-ui"; ctx.fillText(title, W / 2, H / 2 - 14);
    ctx.font = "17px system-ui"; wrapText(sub, W / 2, H / 2 + 26, W - 80, 24);
  }
  function wrapText(text, x, y, maxW, lh) {
    const words = text.split(" "); let line = "", yy = y;
    for (const w of words) {
      if (ctx.measureText(line + w).width > maxW) { ctx.fillText(line, x, yy); line = ""; yy += lh; }
      line += w + " ";
    }
    ctx.fillText(line, x, yy);
  }

  function drawHud(th) {
    const p = core.player;
    ctx.fillStyle = "rgba(8,10,24,.55)"; rr(12, 12, 300, 92, 12); ctx.fill();
    ctx.fillStyle = "#fff"; ctx.font = "bold 15px system-ui"; ctx.textAlign = "left";
    ctx.fillText("Nv " + p.level + "  XP " + p.xp, 24, 36);
    ctx.fillStyle = "rgba(255,255,255,.25)"; rr(24, 44, 200, 14, 7); ctx.fill();
    ctx.fillStyle = "#ff5e78"; rr(24, 44, 200 * Math.max(0, p.hp / p.max_hp), 14, 7); ctx.fill();
    ctx.fillStyle = "#fff"; ctx.font = "12px system-ui";
    ctx.fillText("Vida " + Math.ceil(p.hp) + "/" + p.max_hp, 232, 56);
    ctx.fillStyle = "rgba(255,255,255,.25)"; rr(24, 64, 200, 10, 5); ctx.fill();
    ctx.fillStyle = "#8be9ff"; rr(24, 64, 200 * Math.max(0, p.energy / p.maxEnergy), 10, 5); ctx.fill();
    ctx.fillStyle = "#fff";
    ctx.fillText("Energia", 232, 74);
    ctx.font = "bold 16px system-ui";
    ctx.fillText("◆ " + core.collectedFragments.size + "/" + core.nir.rules.fragments_total +
      "   ● " + p.coins + "   🧪 " + p.potions, 24, 96);
    // área + missões
    ctx.fillStyle = "rgba(8,10,24,.55)"; rr(W - 332, 12, 320, 118, 12); ctx.fill();
    ctx.fillStyle = th.accent; ctx.font = "bold 16px system-ui";
    ctx.fillText(core.area().name, W - 318, 38);
    ctx.fillStyle = "#fff"; ctx.font = "13px system-ui";
    core.missions().slice(0, 4).forEach((m, i) => {
      ctx.fillText((m.done ? "✔ " : "• ") + m.title + " (" + m.progress + "/" + m.goal + ")",
        W - 318, 60 + i * 19);
    });
    const un = core.unlocks();
    ctx.font = "12px system-ui"; ctx.fillStyle = "rgba(255,255,255,.85)";
    ctx.fillText("Habilidades: " +
      core.nir.unlocks.map(u => (un[u.id] ? "✔" : "🔒") + u.name).join("  "), 14, H - 12);
    if (core.boss && core.boss.alive && core.boss.areaId === core.areaId) {
      ctx.fillStyle = "rgba(8,10,24,.6)"; rr(W / 2 - 260, H - 64, 520, 34, 10); ctx.fill();
      ctx.fillStyle = "#ff3860";
      rr(W / 2 - 248, H - 54, 496 * Math.max(0, core.boss.hp / core.boss.maxHp), 14, 7); ctx.fill();
      ctx.fillStyle = "#fff"; ctx.font = "bold 13px system-ui"; ctx.textAlign = "center";
      ctx.fillText(core.boss.name + " — fase " + core.boss.phase + "/3", W / 2, H - 68 + 2);
      ctx.textAlign = "left";
    }
    if (core.toastT > 0) {
      ctx.fillStyle = "rgba(8,10,24,.72)"; rr(W / 2 - 320, 116, 640, 42, 12); ctx.fill();
      ctx.fillStyle = "#ffe9a3"; ctx.font = "bold 17px system-ui"; ctx.textAlign = "center";
      ctx.fillText(core.toast, W / 2, 143); ctx.textAlign = "left";
    }
  }

  // ---------- laço principal + autosave ----------
  let last = performance.now(), saveT = 0;
  function frame(now) {
    requestAnimationFrame(frame);
    let dt = Math.min(0.033, (now - last) / 1000);
    last = now;
    input.jumpHeld = !!input.jump;
    core.step(dt, input);
    input.jumpPressed = false;
    input.confirm = false;
    for (const ev of core.events.splice(0)) {
      if (SFX[ev.type]) SFX[ev.type]();
      if (ev.type === "hurt" && navigator.vibrate) navigator.vibrate(60);
    }
    saveT += dt;
    if (saveT > 4 && core.screen === "playing") {
      saveT = 0;
      if (core.saveTo(localStorage)) hasSave = true;
    }
    syncOverlays();
    draw();
  }
  syncOverlays();
  requestAnimationFrame(frame);
})();
