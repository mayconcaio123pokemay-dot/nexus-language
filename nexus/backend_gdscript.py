"""Backend GDScript/Godot: NIR -> projeto Godot completo -> APK Android.

Mesma fonte Nexus (.nx + .nxd) e mesma NIR do Marco 0. O backend gera o
projeto em build/godot/ e, no comando `apk`, exporta com a toolchain já
provada neste ambiente (wrapper godot-apk da central de ferramentas).
"""
import json
import struct
import subprocess
import zlib
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parent
PROJECT_DIR = ROOT / "build" / "godot"
APK_OUT = (ROOT.parent / "your_files" / "nexus-language" / "fase5"
           / "nexus-reino-partido.apk")
GODOT_APK = ROOT.parent / "tools" / "bin" / "godot-apk"

PACKAGE = "com.maycon.nexusreinopartido"
APP_NAME = "Nexus: Reino Partido"
VERSION_CODE = 1
VERSION_NAME = "1.0"

PROJECT_GODOT = """; Engine configuration file.
; Gerado pelo compilador Nexus (backend GDScript/Godot) — não editar à mão.

config_version=5

[application]

config/name="{app_name}"
run/main_scene="res://main.tscn"
config/features=PackedStringArray("4.8", "GL Compatibility")
config/icon="res://icon.png"

[display]

window/size/viewport_width=1280
window/size/viewport_height=720
window/stretch/mode="canvas_items"
window/stretch/aspect="keep"
window/handheld/orientation=0

[rendering]

renderer/rendering_method="gl_compatibility"
renderer/rendering_method.mobile="gl_compatibility"
textures/vram_compression/import_etc2_astc=true
environment/defaults/default_clear_color=Color(0.04, 0.05, 0.12, 1)
"""

MAIN_TSCN = """[gd_scene load_steps=2 format=3 uid="uid://nexusreinopartido"]

[ext_resource type="Script" path="res://main.gd" id="1"]

[node name="Main" type="Node2D"]
script = ExtResource("1")
"""

EXPORT_PRESETS = """[preset.0]

name="Android"
platform="Android"
runnable=true
dedicated_server=false
custom_features=""
export_filter="all_resources"
include_filter=""
exclude_filter=""
export_path="{export_path}"
encryption_include_filters=""
encryption_exclude_filters=""
encrypt_pck=false
encrypt_directory=false
script_export_mode=2

[preset.0.options]

custom_template/debug=""
custom_template/release=""
variant/extensions_support=false
variant/thread_support=false
gradle_build/use_gradle_build=false
gradle_build/gradle_build_directory=""
gradle_build/android_source_template=""
gradle_build/compress_native_libraries=false
gradle_build/export_format=0
gradle_build/min_sdk=""
gradle_build/target_sdk=""
architectures/armeabi-v7a=false
architectures/arm64-v8a=true
architectures/x86=false
architectures/x86_64=false
version/code={version_code}
version/name="{version_name}"
package/unique_name="{package}"
package/name="{app_name}"
package/signed=true
package/app_category=2
package/retain_data_on_uninstall=false
package/exclude_from_recents=false
package/show_in_android_tv=false
package/show_in_launcher=true
package/show_as_launcher_app=false
launcher_icons/main_192x192="res://icon.png"
launcher_icons/adaptive_foreground_432x432=""
launcher_icons/adaptive_background_432x432=""
launcher_icons/adaptive_monochrome_432x432=""
graphics/opengl_debug=false
shader_baker/enabled=false
xr_features/xr_mode=0
screen/immersive_mode=true
screen/support_small=true
screen/support_normal=true
screen/support_large=true
screen/support_xlarge=true
user_data_backup/allow=false
command_line/extra_args=""
apk_expansion/enable=false
apk_expansion/SALT=""
apk_expansion/public_key=""
permissions/custom_permissions=PackedStringArray()
"""


def make_icon_png(size=192):
    """Ícone próprio gerado por código: cristal partido sobre céu do reino."""
    rows = []
    for y in range(size):
        row = bytearray()
        for x in range(size):
            # céu em degradê
            t = y / size
            r = int(18 + 70 * t)
            g = int(28 + 60 * t)
            b = int(70 + 90 * (1 - t))
            # montanhas
            horizon = size * 0.78 - abs(x - size * 0.25) * 0.35
            horizon2 = size * 0.82 - abs(x - size * 0.8) * 0.4
            if y > min(horizon, horizon2):
                r, g, b = 28, 62, 48
            # cristal (losango) partido no centro
            cx, cy = size / 2, size * 0.44
            d = abs(x - cx) / (size * 0.20) + abs(y - cy) / (size * 0.34)
            if d < 1.0:
                if x < cx - 2:
                    r, g, b = 110, 220, 255
                elif x > cx + 2:
                    r, g, b = 255, 150, 240
                else:
                    r, g, b = 255, 215, 94  # a fenda dourada do reino partido
            # brilho
            if (x - size * 0.8) ** 2 + (y - size * 0.18) ** 2 < (size * 0.07) ** 2:
                r, g, b = 255, 242, 190
            row += bytes((r, g, b))
        rows.append(b"\x00" + bytes(row))
    raw = b"".join(rows)

    def chunk(kind, data):
        c = struct.pack(">I", len(data)) + kind + data
        return c + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def build_godot_project(nir, project_dir=PROJECT_DIR):
    """Gera o projeto Godot completo a partir da NIR. Retorna a pasta."""
    project_dir = Path(project_dir)
    project_dir.mkdir(parents=True, exist_ok=True)
    runtime = (HERE / "runtime_main.gd").read_text(encoding="utf-8")
    main_gd = runtime.replace("__NIR_JSON__",
                              json.dumps(nir, ensure_ascii=False))
    (project_dir / "main.gd").write_text(main_gd, encoding="utf-8")
    (project_dir / "main.tscn").write_text(MAIN_TSCN, encoding="utf-8")
    (project_dir / "project.godot").write_text(
        PROJECT_GODOT.format(app_name=APP_NAME), encoding="utf-8")
    (project_dir / "export_presets.cfg").write_text(
        EXPORT_PRESETS.format(export_path=str(APK_OUT), package=PACKAGE,
                              app_name=APP_NAME, version_code=VERSION_CODE,
                              version_name=VERSION_NAME), encoding="utf-8")
    (project_dir / "icon.png").write_bytes(make_icon_png(192))
    (project_dir / "nir.json").write_text(
        json.dumps(nir, ensure_ascii=False, indent=1), encoding="utf-8")
    return project_dir


def export_apk(nir, apk_out=APK_OUT):
    """Gera o projeto e exporta o APK debug arm64 com a toolchain provada."""
    project_dir = build_godot_project(nir)
    apk_out = Path(apk_out)
    apk_out.parent.mkdir(parents=True, exist_ok=True)
    if not GODOT_APK.exists():
        raise RuntimeError(f"toolchain não encontrada: {GODOT_APK}")
    proc = subprocess.run(
        [str(GODOT_APK), "--headless", "--path", str(project_dir),
         "--export-debug", "Android", str(apk_out)],
        capture_output=True, text=True, timeout=900)
    if proc.returncode != 0 or not apk_out.exists():
        raise RuntimeError(
            "exportação do APK falhou (código "
            f"{proc.returncode}):\n{proc.stdout[-4000:]}\n{proc.stderr[-2000:]}")
    return apk_out
