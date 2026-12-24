"""Backend Kotlin (Destino 3): NIR do Nexus App -> projeto Android Kotlin
completo -> APK instalável.

A fonte é app/companheiro.nx (telas/entidades Nexus App) + o mesmo
conteúdo-dado do jogo (game/mundo.nxd). O backend gera:
  build/kotlin-app/  projeto Gradle (AGP + Kotlin, Views puras, sem
                     AndroidX/Compose: zero dependência externa nova)
  Mundo.kt           conteúdo do mundo gerado da NIR (áreas, fragmentos,
                     missões, itens, segredos, desbloqueios, chefão, telas)
  MainActivity.kt    runtime Nexus App (nexus/runtime_main.kt)
  ícone próprio      desenhado por código (fragmento dourado partido)
Permissões: nenhuma. Save local versionado em SharedPreferences.
Build offline com o cache Gradle/Maven local já provado neste ambiente.
"""
import os
import shutil
import subprocess
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parent
PROJECT_DIR = ROOT / "build" / "kotlin-app"
APK_OUT = (ROOT.parent / "your_files" / "nexus-language" / "destino3"
           / "nexus-companheiro.apk")
TOOLCHAIN = ROOT.parent / "tools" / "central-total" / "apk-playstore"
JDK = ROOT.parent / "tools" / "rea-stack" / "jdk-25"

AGP_VERSION = "9.4.1"
KOTLIN_VERSION = "2.2.10"
COMPILE_SDK = 37
TARGET_SDK = 35
MIN_SDK = 24


def _kt_str(s):
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"').replace("$", "\\$") + '"'


def _kt_list_str(items):
    return "listOf(" + ", ".join(_kt_str(i) for i in items) + ")"


def gerar_mundo_kt(nir):
    """Conteúdo-dado do jogo virando dado Kotlin tipado, gerado da NIR."""
    areas = nir["areas"]
    total_frag = sum(len(a["fragments"]) for a in areas)
    total_coins = sum(len(a["coins"]) for a in areas)
    total_enemies = sum(len(a["enemies"]) for a in areas)
    total_secrets = sum(len(a["secrets"]) for a in areas)
    por_tipo = Counter(e["type"] for a in areas for e in a["enemies"])
    boss = nir["boss"] or {}
    area_nome = {a["id"]: a["name"] for a in areas}
    linhas = [
        "// GERADO pelo compilador Nexus (backend Kotlin) a partir da NIR:",
        "// app/companheiro.nx + game/mundo.nxd — não editar à mão.",
        f"package {nir['app']['package']}",
        "",
        "data class AreaMundo(",
        "    val id: String, val nome: String, val tema: String, val largura: Int,",
        "    val fragmentos: List<IntArray>, val moedas: Int,",
        "    val inimigos: List<String>, val segredos: List<Array<String>>,",
        "    val portais: List<String>, val temLoja: Boolean)",
        "",
        "object Mundo {",
        f"    const val TOTAL_FRAGMENTOS = {total_frag}",
        f"    const val TOTAL_MOEDAS = {total_coins}",
        f"    const val TOTAL_INIMIGOS = {total_enemies}",
        f"    const val TOTAL_SEGREDOS = {total_secrets}",
        f"    const val CHEFAO_NOME = {_kt_str(boss.get('name', ''))}",
        f"    const val CHEFAO_AREA = {_kt_str(area_nome.get(boss.get('area'), boss.get('area', '')))}",
        f"    const val CHEFAO_HP = {int(boss.get('hp', 0))}",
        f"    const val CHEFAO_FASES = {int(boss.get('phases', 0))}",
        "",
        "    // telas declaradas em app/companheiro.nx: id, título, ícone",
        "    val TELAS: List<Array<String>> = listOf(",
    ]
    for sc in nir.get("screens", []):
        linhas.append(f"        arrayOf({_kt_str(sc['id'])}, {_kt_str(sc['title'])}, "
                      f"{_kt_str(sc['icon'])}),")
    linhas += ["    )", "", "    val AREAS: List<AreaMundo> = listOf("]
    for a in areas:
        frags = ", ".join(f"intArrayOf({int(x)}, {int(y)})" for x, y in a["fragments"])
        inimigos = _kt_list_str([e["type"] for e in a["enemies"]])
        segredos = ", ".join(
            f"arrayOf({_kt_str(s['name'])}, {_kt_str(int(s['x']))}, {_kt_str(int(s['y']))})"
            for s in a["secrets"])
        portais = _kt_list_str([area_nome.get(p["to"], p["to"]) for p in a["portals"]])
        linhas.append(
            f"        AreaMundo({_kt_str(a['id'])}, {_kt_str(a['name'])}, "
            f"{_kt_str(a['theme'])}, {int(a['width'])},")
        linhas.append(f"            listOf({frags}), {len(a['coins'])},")
        linhas.append(f"            {inimigos},")
        linhas.append(f"            listOf({segredos}), {portais}, "
                      f"{'true' if a.get('shop') else 'false'}),")
    linhas += ["    )", "",
               "    // missões: id, tipo (main/side), título",
               "    val MISSOES: List<Array<String>> = listOf("]
    for m in nir["missions"]:
        linhas.append(f"        arrayOf({_kt_str(m['id'])}, {_kt_str(m['kind'])}, "
                      f"{_kt_str(m['title'])}),")
    linhas += ["    )", "",
               "    // itens da loja: id, nome, preço, efeito, quantidade",
               "    val ITENS: List<Array<String>> = listOf("]
    for it in nir["items"]:
        linhas.append(f"        arrayOf({_kt_str(it['id'])}, {_kt_str(it['name'])}, "
                      f"{_kt_str(int(it['price']))}, {_kt_str(it['effect'])}, "
                      f"{_kt_str(it['amount'])}),")
    linhas += ["    )", "",
               "    // desbloqueios: id, nome, nível, xp",
               "    val DESBLOQUEIOS: List<Array<String>> = listOf("]
    for u in nir["unlocks"]:
        linhas.append(f"        arrayOf({_kt_str(u['id'])}, {_kt_str(u['name'])}, "
                      f"{_kt_str(int(u['level']))}, {_kt_str(int(u['xp']))}),")
    linhas += ["    )", "",
               "    val INIMIGOS_POR_TIPO: List<Pair<String, Int>> = listOf("]
    for tipo in ("patrol", "chaser", "shooter", "flyer"):
        if por_tipo.get(tipo):
            linhas.append(f"        {_kt_str(tipo)} to {por_tipo[tipo]},")
    linhas += ["    )", "}", ""]
    return "\n".join(linhas)


def _desenhar_icone(tamanho):
    """Ícone próprio gerado por código: fragmento dourado partido sobre
    noite roxa, com coroa — desenhado pixel a pixel, sem asset externo."""
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (tamanho, tamanho), (24, 18, 43))
    d = ImageDraw.Draw(img)
    s = tamanho / 512.0
    def P(x, y):
        return (x * s, y * s)
    # halo
    d.ellipse([P(56, 56), P(456, 456)], fill=(42, 32, 72))
    d.ellipse([P(86, 86), P(426, 426)], outline=(255, 201, 71), width=max(2, int(10 * s)))
    # fragmento (losango) partido em dois
    d.polygon([P(256, 110), P(238, 256), P(256, 402), P(150, 256)], fill=(255, 201, 71))
    d.polygon([P(274, 110), P(362, 256), P(274, 402), P(256, 256)], fill=(255, 159, 67))
    d.line([P(256, 110), P(256, 402)], fill=(24, 18, 43), width=max(2, int(14 * s)))
    # brilho
    d.ellipse([P(196, 176), P(232, 212)], fill=(255, 240, 200))
    # estrelas
    for (x, y, r) in [(120, 130, 10), (392, 120, 8), (110, 380, 8), (400, 390, 10), (330, 80, 6)]:
        d.ellipse([P(x - r, y - r), P(x + r, y + r)], fill=(190, 178, 220))
    return img


def build_kotlin_project(nir):
    app = nir["app"]
    package = app["package"]
    title = app["title"]
    version = int(app["version"])
    if PROJECT_DIR.exists():
        shutil.rmtree(PROJECT_DIR)
    java_dir = PROJECT_DIR / "app" / "src" / "main" / "java" / Path(*package.split("."))
    res_dir = PROJECT_DIR / "app" / "src" / "main" / "res"
    java_dir.mkdir(parents=True)
    (res_dir / "values").mkdir(parents=True)

    (PROJECT_DIR / "settings.gradle").write_text(
        "rootProject.name = 'nexus-companheiro'\ninclude ':app'\n", encoding="utf-8")
    (PROJECT_DIR / "build.gradle").write_text(f"""// Gerado pelo compilador Nexus (backend Kotlin) — não editar à mão.
buildscript {{
    repositories {{ google(); mavenCentral() }}
    dependencies {{
        classpath 'com.android.tools.build:gradle:{AGP_VERSION}'
        classpath 'org.jetbrains.kotlin:kotlin-gradle-plugin:{KOTLIN_VERSION}'
    }}
}}
allprojects {{ repositories {{ google(); mavenCentral() }} }}
""", encoding="utf-8")
    (PROJECT_DIR / "gradle.properties").write_text(
        "org.gradle.jvmargs=-Xmx2g\nandroid.useAndroidX=false\n", encoding="utf-8")
    (PROJECT_DIR / "app" / "build.gradle").write_text(f"""// Gerado pelo compilador Nexus (backend Kotlin) — não editar à mão.
apply plugin: 'com.android.application'
// AGP 9 já traz suporte Kotlin embutido: aplicar o plugin
// org.jetbrains.kotlin.android por cima conflita (extensão 'kotlin' duplicada).

android {{
    namespace = '{package}'
    compileSdk = {COMPILE_SDK}
    defaultConfig {{
        applicationId '{package}'
        minSdk = {MIN_SDK}
        targetSdk = {TARGET_SDK}
        versionCode = {version}
        versionName = '{version}.0'
    }}
    buildTypes {{
        release {{ minifyEnabled = false }}
    }}
    compileOptions {{
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }}
}}

dependencies {{
    implementation 'org.jetbrains.kotlin:kotlin-stdlib:{KOTLIN_VERSION}'
}}
""", encoding="utf-8")
    (PROJECT_DIR / "app" / "src" / "main" / "AndroidManifest.xml").write_text(f"""<?xml version="1.0" encoding="utf-8"?>
<!-- Gerado pelo compilador Nexus: zero permissões (sem internet, sem
     anúncio, sem rastreamento). Save é local, no aparelho. -->
<manifest xmlns:android="http://schemas.android.com/apk/res/android">
    <application
        android:label="{title}"
        android:icon="@mipmap/ic_launcher"
        android:theme="@style/TemaNexus"
        android:allowBackup="true"
        android:supportsRtl="true">
        <activity
            android:name=".MainActivity"
            android:exported="true"
            android:configChanges="orientation|screenSize|keyboardHidden">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>
    </application>
</manifest>
""", encoding="utf-8")
    (res_dir / "values" / "styles.xml").write_text("""<?xml version="1.0" encoding="utf-8"?>
<resources>
    <style name="TemaNexus" parent="android:Theme.Material.NoActionBar">
        <item name="android:windowBackground">#18122B</item>
        <item name="android:statusBarColor">#18122B</item>
        <item name="android:navigationBarColor">#18122B</item>
        <item name="android:colorAccent">#FFC947</item>
    </style>
</resources>
""", encoding="utf-8")

    runtime = (HERE / "runtime_main.kt").read_text(encoding="utf-8")
    (java_dir / "MainActivity.kt").write_text(
        runtime.replace("__PACKAGE__", package), encoding="utf-8")
    (java_dir / "Mundo.kt").write_text(gerar_mundo_kt(nir), encoding="utf-8")

    for pasta, tamanho in [("mipmap-mdpi", 48), ("mipmap-hdpi", 72),
                           ("mipmap-xhdpi", 96), ("mipmap-xxhdpi", 144),
                           ("mipmap-xxxhdpi", 192)]:
        destino = res_dir / pasta
        destino.mkdir(parents=True, exist_ok=True)
        _desenhar_icone(tamanho).save(destino / "ic_launcher.png")

    # wrapper Gradle da toolchain já provada (reuso de ferramenta)
    wrapper_src = TOOLCHAIN / "capacitor-teste" / "android"
    shutil.copy(wrapper_src / "gradlew", PROJECT_DIR / "gradlew")
    os.chmod(PROJECT_DIR / "gradlew", 0o755)
    wrapper_dst = PROJECT_DIR / "gradle" / "wrapper"
    wrapper_dst.mkdir(parents=True)
    shutil.copy(wrapper_src / "gradle" / "wrapper" / "gradle-wrapper.jar",
                wrapper_dst / "gradle-wrapper.jar")
    shutil.copy(wrapper_src / "gradle" / "wrapper" / "gradle-wrapper.properties",
                wrapper_dst / "gradle-wrapper.properties")
    (PROJECT_DIR / "local.properties").write_text(
        f"sdk.dir={TOOLCHAIN / 'android-sdk'}\n", encoding="utf-8")
    return PROJECT_DIR


def export_app_apk(nir):
    build_kotlin_project(nir)
    env = dict(os.environ)
    env.update({
        "JAVA_HOME": str(JDK),
        "GRADLE_USER_HOME": str(TOOLCHAIN / "gradle-home"),
        "ANDROID_USER_HOME": str(TOOLCHAIN / "android-home"),
        "ANDROID_HOME": str(TOOLCHAIN / "android-sdk"),
        "GRADLE_OPTS": "-Djava.net.preferIPv4Stack=true",
    })
    cmd = ["./gradlew", "assembleDebug", "--no-daemon", "--offline",
           "-Djava.net.preferIPv4Stack=true",
           "--init-script", str(TOOLCHAIN / "maven-local.init.gradle")]
    proc = subprocess.run(cmd, cwd=PROJECT_DIR, env=env,
                          capture_output=True, text=True, timeout=1200)
    if proc.returncode != 0:
        tail = "\n".join((proc.stdout + proc.stderr).splitlines()[-40:])
        raise RuntimeError(f"Gradle falhou (código {proc.returncode}):\n{tail}")
    apk_gerado = (PROJECT_DIR / "app" / "build" / "outputs" / "apk"
                  / "debug" / "app-debug.apk")
    APK_OUT.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(apk_gerado, APK_OUT)
    return APK_OUT
