"""Backend JavaScript: NIR -> HTML único offline + núcleo testável no Node."""
import json
from pathlib import Path

HERE = Path(__file__).parent

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no">
<title>__TITLE__ — Marco 0 Nexus</title>
<style>
  * { box-sizing: border-box; -webkit-tap-highlight-color: transparent; }
  body { margin:0; background:#0b0e1d; color:#fff; font-family:system-ui,sans-serif;
         overflow:hidden; touch-action:none; user-select:none; }
  #game { display:block; margin:0 auto; background:#16213e; }
  .overlay { position:fixed; inset:0; display:flex; flex-direction:column;
             align-items:center; justify-content:center; gap:14px;
             background:rgba(6,8,20,.78); text-align:center; padding:20px; z-index:5; }
  .overlay h1 { font-size:clamp(28px,6vw,52px); margin:0; letter-spacing:1px;
                background:linear-gradient(90deg,#8be9ff,#ffd75e,#ff9df5);
                -webkit-background-clip:text; background-clip:text; color:transparent; }
  .overlay p { max-width:640px; line-height:1.5; margin:0; }
  .bigbtn { font-size:20px; font-weight:700; padding:16px 34px; border:0; border-radius:16px;
            background:linear-gradient(90deg,#2e7dd6,#7a4ae0); color:#fff; cursor:pointer; }
  .shopitem { display:block; width:min(560px,92vw); font-size:17px; font-weight:600;
              padding:15px 18px; margin:5px 0; border:2px solid #3d5a80; border-radius:14px;
              background:#16213e; color:#fff; cursor:pointer; text-align:left; }
  .shopitem:disabled { opacity:.45; }
  .shopitem.close { background:#2e4a3a; text-align:center; }
  #touch { position:fixed; left:0; right:0; bottom:0; display:flex;
           justify-content:space-between; padding:10px; z-index:4; pointer-events:none; }
  .cluster { display:flex; gap:10px; align-items:flex-end; pointer-events:none; }
  .tbtn { pointer-events:auto; min-width:64px; height:64px; padding:0 10px; border-radius:50%;
          border:2px solid rgba(255,255,255,.5); background:rgba(20,28,56,.62);
          color:#fff; font-weight:800; font-size:14px; }
  .tbtn.on { background:rgba(90,160,255,.85); }
  .tbtn.small { min-width:52px; height:52px; font-size:11px; }
</style>
</head>
<body>
<canvas id="game"></canvas>

<div id="title" class="overlay">
  <h1>__TITLE__</h1>
  <p>Fatia de prova da <b>Ω NEXUS LANGUAGE</b>: hub + floresta + caverna + castelo,
     30 fragmentos, 4 tipos de inimigo com IA, chefão de 3 fases, loja, missões e segredos.
     Reúna <b>12 fragmentos</b>, suba de nível, desbloqueie pulo duplo, dash e Nova —
     e derrote o Guardião do Reino Partido.</p>
  <p>Toque: botões na tela. Teclado: setas/A,D mover · Espaço pular · J atacar ·
     K dash · L Nova · E usar · Q poção · M mapa · P pausa.</p>
  <button class="bigbtn" onclick="nexusNew()">▶ Novo jogo</button>
  <button class="bigbtn" id="btn-continue" onclick="nexusContinue()" style="display:none">↻ Continuar (save)</button>
</div>
<div id="shop" class="overlay" style="display:none"></div>
<div id="map" class="overlay" style="display:none"></div>

<div id="touch">
  <div class="cluster">
    <button class="tbtn" data-action="left">◀</button>
    <button class="tbtn" data-action="right">▶</button>
    <button class="tbtn small" data-action="map">MAPA</button>
    <button class="tbtn small" data-action="pause">PAUSA</button>
  </div>
  <div class="cluster">
    <button class="tbtn small" data-action="potion">POÇÃO</button>
    <button class="tbtn small" data-action="interact">USAR</button>
    <button class="tbtn" data-action="special">NOVA</button>
    <button class="tbtn" data-action="dash">DASH</button>
    <button class="tbtn" data-action="attack">ATACAR</button>
    <button class="tbtn" data-action="jump">PULAR</button>
  </div>
</div>

<script>
const NIR = __NIR_JSON__;
__RUNTIME_CORE__
__RUNTIME_RENDER__
</script>
</body>
</html>
"""


def build_html(nir: dict) -> str:
    core = (HERE / "runtime_core.js").read_text(encoding="utf-8")
    render = (HERE / "runtime_render.js").read_text(encoding="utf-8")
    return (HTML_TEMPLATE
            .replace("__TITLE__", nir["game"])
            .replace("__NIR_JSON__", json.dumps(nir, ensure_ascii=False))
            .replace("__RUNTIME_CORE__", core)
            .replace("__RUNTIME_RENDER__", render))


def build_core_js(nir: dict) -> str:
    """Núcleo + NIR, para simulação headless no Node."""
    core = (HERE / "runtime_core.js").read_text(encoding="utf-8")
    return "const NIR = " + json.dumps(nir, ensure_ascii=False) + ";\n" + core + \
        "\nmodule.exports = { GameCore, NIR, SAVE_KEY, SAVE_VERSION };\n"
