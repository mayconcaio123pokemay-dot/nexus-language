// COMPANHEIRO DO REINO PARTIDO — runtime Nexus App em Kotlin (Views puras,
// sem AndroidX/Compose: zero dependência externa nova, zero permissão).
// Gerado pelo backend Kotlin da Nexus a partir de app/companheiro.nx +
// game/mundo.nxd (o mesmo conteúdo-dado do jogo). Estado salvo de verdade
// em SharedPreferences versionado; telas/sistemas interligados.
package __PACKAGE__

import android.app.Activity
import android.content.Context
import android.content.SharedPreferences
import android.graphics.Color
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.os.Bundle
import android.text.Editable
import android.text.TextWatcher
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.ProgressBar
import android.widget.ScrollView
import android.widget.TextView
import org.json.JSONArray
import org.json.JSONObject

class MainActivity : Activity() {
    private lateinit var prefs: SharedPreferences
    private var telaAtual = "painel"
    private var busca = ""
    private var filtroArea = "todas"
    private var filtroTipo = "todas"
    private lateinit var conteudo: LinearLayout
    private lateinit var barraNav: LinearLayout
    private var listaBox: LinearLayout? = null
    private var renderLista: (() -> Unit)? = null

    // paleta do reino partido: noite roxa, ouro do fragmento, verde da vila
    private val fundo = Color.rgb(24, 18, 43)
    private val cartao = Color.rgb(42, 32, 72)
    private val cartao2 = Color.rgb(55, 42, 92)
    private val ouro = Color.rgb(255, 201, 71)
    private val texto = Color.rgb(245, 240, 255)
    private val suave = Color.rgb(190, 178, 220)
    private val verde = Color.rgb(92, 214, 141)
    private val vermelho = Color.rgb(255, 107, 107)

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        prefs = getSharedPreferences("nexus_companheiro", Context.MODE_PRIVATE)
        migrarSave()
        val raiz = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundColor(fundo)
        }
        val cabecalho = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(16), dp(14), dp(16), dp(6))
        }
        cabecalho.addView(rotulo("◆ COMPANHEIRO DO REINO PARTIDO", 20f, ouro, true))
        cabecalho.addView(rotulo(
            "Acompanhe sua jornada: fragmentos, missões, loja, segredos e metas — salvo no aparelho, sem internet.",
            13f, suave, false))
        raiz.addView(cabecalho)
        // navegação horizontal por chips gerados das telas declaradas na Nexus
        val navH = android.widget.HorizontalScrollView(this)
        barraNav = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            setPadding(dp(10), dp(6), dp(10), dp(6))
        }
        navH.addView(barraNav)
        raiz.addView(navH)
        conteudo = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(12), dp(6), dp(12), dp(24))
        }
        val scroll = ScrollView(this)
        scroll.addView(conteudo)
        raiz.addView(scroll, LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f))
        setContentView(raiz)
        montarNav()
        mostrar(telaAtual)
    }

    private fun migrarSave() {
        val v = prefs.getInt("save_version", 0)
        if (v < 1) {
            // v0 -> v1: nasce o save versionado do Companheiro
            prefs.edit().putInt("save_version", 1).apply()
        }
    }

    // ------------------------------------------------------------ estado
    private fun conjunto(chave: String): MutableSet<String> =
        HashSet(prefs.getStringSet(chave, emptySet()) ?: emptySet())

    private fun gravarConjunto(chave: String, valor: Set<String>) {
        prefs.edit().putStringSet(chave, HashSet(valor)).apply()
    }

    private fun alternar(chave: String, id: String): Boolean {
        val s = conjunto(chave)
        val ligado = if (s.contains(id)) { s.remove(id); false } else { s.add(id); true }
        gravarConjunto(chave, s)
        return ligado
    }

    private fun inteiro(chave: String, padrao: Int = 0) = prefs.getInt(chave, padrao)
    private fun gravarInteiro(chave: String, valor: Int) =
        prefs.edit().putInt(chave, valor).apply()

    private fun fragMarcados() = conjunto("frag_marcados").size
    private fun segredosAchados() = conjunto("segredos").size
    private fun areasVisitadas() = conjunto("areas_visitadas").size
    private fun itensComprados() = conjunto("itens").size

    private fun progressoMissao(id: String): Pair<Int, Int> = when (id) {
        "principal" -> Pair(minOf(fragMarcados(), 12) + if (prefs.getBoolean("boss_down", false)) 0 else 0, 12)
        "moedas" -> Pair(minOf(inteiro("coins"), 40), 40)
        "cacador" -> Pair(minOf(inteiro("enemies_down"), 15), 15)
        "segredos" -> Pair(minOf(segredosAchados(), 3), 3)
        "explorador" -> Pair(areasVisitadas(), 4)
        "cliente" -> Pair(minOf(maxOf(inteiro("purchases"), itensComprados()), 3), 3)
        else -> Pair(0, 1)
    }

    private fun missaoCompleta(id: String): Boolean {
        if (conjunto("missoes_feitas").contains(id)) return true
        if (id == "principal") return fragMarcados() >= 12 && prefs.getBoolean("boss_down", false)
        val (atual, meta) = progressoMissao(id)
        return atual >= meta
    }

    // ------------------------------------------------------------ peças de tela
    private fun dp(v: Int) = (v * resources.displayMetrics.density).toInt()

    private fun rotulo(t: String, tam: Float, cor: Int, negrito: Boolean): TextView =
        TextView(this).apply {
            text = t; textSize = tam; setTextColor(cor)
            if (negrito) setTypeface(typeface, Typeface.BOLD)
            setPadding(0, dp(2), 0, dp(2))
        }

    private fun cartaoView(): LinearLayout = LinearLayout(this).apply {
        orientation = LinearLayout.VERTICAL
        background = GradientDrawable().apply {
            setColor(cartao); cornerRadius = dp(14).toFloat()
        }
        setPadding(dp(14), dp(12), dp(14), dp(12))
        layoutParams = LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT,
            ViewGroup.LayoutParams.WRAP_CONTENT).apply { bottomMargin = dp(10) }
    }

    private fun botao(t: String, destaque: Boolean = false, aoTocar: () -> Unit): Button =
        Button(this).apply {
            text = t; isAllCaps = false; textSize = 14f
            setTextColor(if (destaque) fundo else texto)
            background = GradientDrawable().apply {
                setColor(if (destaque) ouro else cartao2)
                cornerRadius = dp(12).toFloat()
            }
            setPadding(dp(14), dp(8), dp(14), dp(8))
            layoutParams = LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT,
                ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                rightMargin = dp(8); bottomMargin = dp(8)
            }
            setOnClickListener { aoTocar() }
        }

    private fun linhaBotoes(vararg botoes: Button): LinearLayout =
        LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            botoes.forEach { addView(it) }
        }

    private fun barraProgresso(atual: Int, total: Int): LinearLayout {
        val caixa = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        val pct = if (total == 0) 0 else atual * 100 / total
        caixa.addView(rotulo("$atual de $total  ($pct%)", 13f, suave, false))
        caixa.addView(ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal).apply {
            max = maxOf(total, 1); progress = atual
            progressDrawable.setTint(ouro)
            layoutParams = LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(14))
        })
        return caixa
    }

    private fun linhaMarcavel(titulo: String, detalhe: String, marcado: Boolean,
                              aoAlternar: () -> Unit): LinearLayout {
        val linha = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            setPadding(0, dp(6), 0, dp(6))
        }
        val caixa = TextView(this).apply {
            text = if (marcado) "☑" else "☐"
            textSize = 24f
            setTextColor(if (marcado) verde else suave)
            setPadding(0, 0, dp(10), 0)
            setOnClickListener { aoAlternar() }
        }
        val textos = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        textos.addView(rotulo(titulo, 15f, if (marcado) verde else texto, marcado))
        if (detalhe.isNotEmpty()) textos.addView(rotulo(detalhe, 12f, suave, false))
        textos.setOnClickListener { aoAlternar() }
        linha.addView(caixa)
        linha.addView(textos, LinearLayout.LayoutParams(0,
            ViewGroup.LayoutParams.WRAP_CONTENT, 1f))
        return linha
    }

    private fun campoBusca(dica: String, aoMudar: () -> Unit): EditText =
        EditText(this).apply {
            hint = dica; setText(busca); setSelection(busca.length)
            setTextColor(texto); setHintTextColor(suave); textSize = 15f
            background = GradientDrawable().apply {
                setColor(cartao); cornerRadius = dp(12).toFloat()
            }
            setPadding(dp(14), dp(10), dp(14), dp(10))
            layoutParams = LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT).apply { bottomMargin = dp(10) }
            addTextChangedListener(object : TextWatcher {
                override fun afterTextChanged(s: Editable?) {
                    val novo = s?.toString() ?: ""
                    if (novo != busca) { busca = novo; atualizarLista() }
                }
                override fun beforeTextChanged(s: CharSequence?, a: Int, b: Int, c: Int) {}
                override fun onTextChanged(s: CharSequence?, a: Int, b: Int, c: Int) {}
            })
        }

    private fun campoTexto(dica: String, linhas: Int = 1): EditText =
        EditText(this).apply {
            hint = dica; setTextColor(texto); setHintTextColor(suave); textSize = 15f
            minLines = linhas
            background = GradientDrawable().apply {
                setColor(cartao2); cornerRadius = dp(12).toFloat()
            }
            setPadding(dp(14), dp(10), dp(14), dp(10))
            layoutParams = LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT).apply { bottomMargin = dp(8) }
        }

    private fun atualizarLista() {
        val box = listaBox ?: return
        box.removeAllViews()
        renderLista?.invoke()
    }

    private fun novaLista(render: (LinearLayout) -> Unit) {
        val box = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        listaBox = box
        renderLista = { render(box) }
        conteudo.addView(box)
        atualizarLista()
    }

    private fun combina(textoBusca: String): Boolean =
        busca.isBlank() || textoBusca.lowercase().contains(busca.lowercase())

    // ------------------------------------------------------------ navegação
    private fun montarNav() {
        barraNav.removeAllViews()
        for (tela in Mundo.TELAS) {
            val id = tela[0]; val titulo = tela[1]; val icone = tela[2]
            barraNav.addView(botao("$icone $titulo", id == telaAtual) { mostrar(id) })
        }
    }

    private fun mostrar(id: String) {
        telaAtual = id
        montarNav()
        desenhar()
    }

    private fun desenhar() {
        listaBox = null; renderLista = null
        conteudo.removeAllViews()
        when (telaAtual) {
            "painel" -> telaPainel()
            "areas" -> telaAreas()
            "fragmentos" -> telaFragmentos()
            "missoes" -> telaMissoes()
            "loja" -> telaLoja()
            "segredos" -> telaSegredos()
            "progresso" -> telaProgresso()
            "anotacoes" -> telaAnotacoes()
            "estatisticas" -> telaEstatisticas()
            else -> telaPainel()
        }
    }

    private fun tituloTela(t: String) {
        conteudo.addView(rotulo(t, 22f, ouro, true))
    }

    // ------------------------------------------------------------ telas
    private fun telaPainel() {
        tituloTela("🏰 Painel da Jornada")
        val c = cartaoView()
        c.addView(rotulo("Nível ${inteiro("level", 1)}  ·  XP ${inteiro("xp")}  ·  " +
            "🪙 ${inteiro("coins")} moedas", 16f, texto, true))
        c.addView(rotulo("◆ Fragmentos", 14f, suave, true))
        c.addView(barraProgresso(fragMarcados(), Mundo.TOTAL_FRAGMENTOS))
        c.addView(rotulo("🔎 Segredos", 14f, suave, true))
        c.addView(barraProgresso(segredosAchados(), Mundo.TOTAL_SEGREDOS))
        c.addView(rotulo("🗺 Áreas visitadas", 14f, suave, true))
        c.addView(barraProgresso(areasVisitadas(), Mundo.AREAS.size))
        val missoesFeitas = Mundo.MISSOES.count { missaoCompleta(it[0]) }
        c.addView(rotulo("⚔ Missões completas", 14f, suave, true))
        c.addView(barraProgresso(missoesFeitas, Mundo.MISSOES.size))
        c.addView(rotulo(
            if (prefs.getBoolean("boss_down", false))
                "👑 ${Mundo.CHEFAO_NOME}: DERROTADO! O reino respira de novo."
            else
                "👑 ${Mundo.CHEFAO_NOME} espera no ${Mundo.CHEFAO_AREA} " +
                "(${Mundo.CHEFAO_HP} de vida, ${Mundo.CHEFAO_FASES} fases).",
            14f, if (prefs.getBoolean("boss_down", false)) verde else vermelho, true))
        conteudo.addView(c)

        val form = cartaoView()
        form.addView(rotulo("✏ Atualizar meu progresso no jogo", 16f, ouro, true))
        form.addView(rotulo("Marque aqui como você está no jogo; fica salvo no aparelho.",
            12f, suave, false))
        form.addView(passo("Nível", "level", 1, 1, 99))
        form.addView(passo("XP", "xp", 0, 10, 99999))
        form.addView(passo("Moedas", "coins", 0, 5, 99999))
        form.addView(passo("Inimigos derrotados", "enemies_down", 0, 1, 9999))
        form.addView(passo("Itens comprados", "purchases", 0, 1, 999))
        form.addView(linhaMarcavel("Derrotei o Guardião do Reino Partido",
            "missão principal: 12 fragmentos + chefão",
            prefs.getBoolean("boss_down", false)) {
            prefs.edit().putBoolean("boss_down",
                !prefs.getBoolean("boss_down", false)).apply()
            desenhar()
        })
        conteudo.addView(form)

        val atalhos = cartaoView()
        atalhos.addView(rotulo("Ir para", 16f, ouro, true))
        atalhos.addView(linhaBotoes(
            botao("◆ Fragmentos") { mostrar("fragmentos") },
            botao("⚔ Missões") { mostrar("missoes") },
            botao("🛒 Loja") { mostrar("loja") }))
        atalhos.addView(linhaBotoes(
            botao("🔎 Segredos") { mostrar("segredos") },
            botao("✏ Anotações") { mostrar("anotacoes") },
            botao("📊 Estatísticas") { mostrar("estatisticas") }))
        conteudo.addView(atalhos)
    }

    private fun passo(rotuloNome: String, chave: String, padrao: Int,
                      passoQtd: Int, maximo: Int): LinearLayout {
        val linha = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            setPadding(0, dp(4), 0, dp(4))
        }
        linha.addView(rotulo("$rotuloNome: ${inteiro(chave, padrao)}", 15f, texto, false),
            LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f))
        linha.addView(botao("−") {
            gravarInteiro(chave, maxOf(0, inteiro(chave, padrao) - passoQtd)); desenhar()
        })
        linha.addView(botao("+", true) {
            gravarInteiro(chave, minOf(maximo, inteiro(chave, padrao) + passoQtd)); desenhar()
        })
        return linha
    }

    private fun telaAreas() {
        tituloTela("🗺 Áreas do Reino")
        conteudo.addView(campoBusca("Buscar área…") { })
        novaLista { box -> cartoesAreas().forEach { box.addView(it) } }
    }

    private fun cartoesAreas(): List<View> {
        val visitadas = conjunto("areas_visitadas")
        val frags = conjunto("frag_marcados")
        return Mundo.AREAS.filter { combina(it.nome + " " + it.tema) }.map { area ->
            val c = cartaoView()
            val fragArea = area.fragmentos.indices.count { frags.contains("${area.id}:$it") }
            val tipos = area.inimigos.groupingBy { it }.eachCount()
                .entries.joinToString(" · ") { "${nomeInimigo(it.key)} ×${it.value}" }
            c.addView(rotulo("${iconeArea(area.tema)} ${area.nome}", 18f, ouro, true))
            c.addView(rotulo(
                "Largura ${area.largura} · ◆ $fragArea/${area.fragmentos.size} fragmentos · " +
                "🪙 ${area.moedas} moedas · 🔎 ${area.segredos.size} segredo(s)",
                13f, suave, false))
            c.addView(rotulo("Inimigos (${area.inimigos.size}): $tipos", 13f, texto, false))
            if (area.portais.isNotEmpty())
                c.addView(rotulo("Portais para: ${area.portais.joinToString(", ")}",
                    13f, suave, false))
            if (area.temLoja)
                c.addView(rotulo("🛒 Tem a loja do reino nesta área.", 13f, verde, true))
            c.addView(barraProgresso(fragArea, area.fragmentos.size))
            c.addView(linhaMarcavel("Já visitei esta área", "",
                visitadas.contains(area.id)) {
                alternar("areas_visitadas", area.id); desenhar()
            })
            c
        }
    }

    private fun nomeInimigo(tipo: String) = when (tipo) {
        "patrol" -> "Patrulha"; "chaser" -> "Perseguidor"
        "shooter" -> "Atirador"; "flyer" -> "Voador"; else -> tipo
    }

    private fun iconeArea(tema: String) = when (tema) {
        "hub" -> "🏘"; "floresta" -> "🌲"; "caverna" -> "💎"; "castelo" -> "🏰"
        else -> "🗺"
    }

    private fun telaFragmentos() {
        tituloTela("◆ Coleção de Fragmentos")
        val resumo = cartaoView()
        resumo.addView(barraProgresso(fragMarcados(), Mundo.TOTAL_FRAGMENTOS))
        resumo.addView(rotulo("Marque cada fragmento que você já pegou no jogo. " +
            "A posição é a do mundo real do REINO PARTIDO.", 12f, suave, false))
        conteudo.addView(resumo)
        conteudo.addView(campoBusca("Buscar fragmento ou área…") { desenhar() })
        val chips = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
        chips.addView(botao("Todas", filtroArea == "todas") {
            filtroArea = "todas"; desenhar() })
        for (area in Mundo.AREAS) {
            chips.addView(botao(area.nome.substringBefore(" "), filtroArea == area.id) {
                filtroArea = area.id; desenhar() })
        }
        val chipsScroll = android.widget.HorizontalScrollView(this)
        chipsScroll.addView(chips)
        conteudo.addView(chipsScroll)
        novaLista { box -> listaFragmentos(box) }
    }

    private fun listaFragmentos(box: LinearLayout) {
        val marcados = conjunto("frag_marcados")
        for (area in Mundo.AREAS) {
            if (filtroArea != "todas" && filtroArea != area.id) continue
            val visiveis = area.fragmentos.indices.filter { i ->
                combina("fragmento ${i + 1} ${area.nome}")
            }
            if (visiveis.isEmpty()) continue
            val c = cartaoView()
            c.addView(rotulo("${iconeArea(area.tema)} ${area.nome}", 16f, ouro, true))
            for (i in visiveis) {
                val pos = area.fragmentos[i]
                val id = "${area.id}:$i"
                c.addView(linhaMarcavel("◆ Fragmento ${i + 1} de ${area.nome}",
                    "posição no mundo: x ${pos[0]}, y ${pos[1]}",
                    marcados.contains(id)) {
                    alternar("frag_marcados", id); desenhar()
                })
            }
            box.addView(c)
        }
    }

    private fun telaMissoes() {
        tituloTela("⚔ Missões")
        conteudo.addView(campoBusca("Buscar missão…") { desenhar() })
        val chips = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
        chips.addView(botao("Todas", filtroTipo == "todas") { filtroTipo = "todas"; desenhar() })
        chips.addView(botao("Principal", filtroTipo == "main") { filtroTipo = "main"; desenhar() })
        chips.addView(botao("Secundárias", filtroTipo == "side") { filtroTipo = "side"; desenhar() })
        conteudo.addView(chips)
        novaLista { box -> listaMissoes(box) }
    }

    private fun listaMissoes(box: LinearLayout) {
        for (m in Mundo.MISSOES) {
            val id = m[0]; val tipo = m[1]; val titulo = m[2]
            if (filtroTipo != "todas" && filtroTipo != tipo) continue
            if (!combina(titulo)) continue
            val c = cartaoView()
            val completa = missaoCompleta(id)
            c.addView(rotulo(
                (if (tipo == "main") "👑 PRINCIPAL" else "⭐ Secundária") +
                if (completa) "  ·  COMPLETA ✓" else "",
                12f, if (completa) verde else ouro, true))
            c.addView(rotulo(titulo, 16f, texto, true))
            val (atual, meta) = progressoMissao(id)
            c.addView(barraProgresso(atual, meta))
            if (id == "principal")
                c.addView(rotulo("Fragmentos: ${fragMarcados()}/12 · Chefão: " +
                    if (prefs.getBoolean("boss_down", false)) "derrotado ✓" else "ainda de pé",
                    13f, suave, false))
            c.addView(linhaMarcavel("Marcar como feita (manual)", "",
                conjunto("missoes_feitas").contains(id)) {
                alternar("missoes_feitas", id); desenhar()
            })
            box.addView(c)
        }
    }

    private fun telaLoja() {
        tituloTela("🛒 Loja do Reino")
        val resumo = cartaoView()
        val comprados = conjunto("itens")
        val gasto = Mundo.ITENS.filter { comprados.contains(it[0]) }
            .sumOf { it[2].toInt() }
        val total = Mundo.ITENS.sumOf { it[2].toInt() }
        resumo.addView(rotulo("Você tem 🪙 ${inteiro("coins")} moedas · já gastou " +
            "$gasto de $total moedas na coleção da loja.", 14f, texto, true))
        resumo.addView(barraProgresso(comprados.size, Mundo.ITENS.size))
        conteudo.addView(resumo)
        conteudo.addView(campoBusca("Buscar item…") { })
        novaLista { box -> listaLoja(box) }
    }

    private fun listaLoja(box: LinearLayout) {
        val comprados = conjunto("itens")
        for (item in Mundo.ITENS) {
            if (!combina(item[1])) continue
            val c = cartaoView()
            val tem = comprados.contains(item[0])
            c.addView(rotulo(item[1], 16f, texto, true))
            c.addView(rotulo("Preço: 🪙 ${item[2]} moedas · efeito: ${efeitoItem(item[3], item[4])}",
                13f, suave, false))
            if (!tem && inteiro("coins") >= item[2].toInt())
                c.addView(rotulo("✓ Você já tem moedas para este item!", 13f, verde, true))
            c.addView(linhaMarcavel("Já comprei este item", "", tem) {
                alternar("itens", item[0]); desenhar()
            })
            box.addView(c)
        }
    }

    private fun efeitoItem(efeito: String, qtd: String) = when (efeito) {
        "potion" -> "+$qtd poção de vida"
        "maxhp" -> "+$qtd de vida máxima"
        "maxenergy" -> "+$qtd de energia máxima"
        "speed" -> "+$qtd de velocidade"
        "magnet" -> "ímã de moedas"
        else -> efeito
    }

    private fun telaSegredos() {
        tituloTela("🔎 Segredos")
        val mostrarNomes = prefs.getBoolean("spoiler_segredos", false)
        val resumo = cartaoView()
        resumo.addView(barraProgresso(segredosAchados(), Mundo.TOTAL_SEGREDOS))
        resumo.addView(linhaMarcavel("Mostrar os nomes dos segredos (spoiler)", "",
            mostrarNomes) {
            prefs.edit().putBoolean("spoiler_segredos", !mostrarNomes).apply(); desenhar()
        })
        conteudo.addView(resumo)
        conteudo.addView(campoBusca("Buscar segredo ou área…") { })
        novaLista { box -> listaSegredos(box) }
    }

    private fun listaSegredos(box: LinearLayout) {
        val mostrarNomes = prefs.getBoolean("spoiler_segredos", false)
        val achados = conjunto("segredos")
        for (area in Mundo.AREAS) {
            if (area.segredos.isEmpty()) continue
            val c = cartaoView()
            c.addView(rotulo("${iconeArea(area.tema)} ${area.nome}", 16f, ouro, true))
            area.segredos.forEachIndexed { i, segredo ->
                val nome = segredo[0]
                if (!combina("$nome ${area.nome}")) return@forEachIndexed
                val id = "${area.id}:$i"
                val achou = achados.contains(id)
                c.addView(linhaMarcavel(
                    if (mostrarNomes || achou) "🔎 $nome" else "🔎 Segredo escondido ${i + 1}",
                    "posição no mundo: x ${segredo[1]}, y ${segredo[2]}",
                    achou) {
                    alternar("segredos", id); desenhar()
                })
            }
            box.addView(c)
        }
    }

    private fun telaProgresso() {
        tituloTela("⭐ Progressão e Chefão")
        val nivel = inteiro("level", 1)
        val c = cartaoView()
        c.addView(rotulo("Nível atual: $nivel · XP: ${inteiro("xp")}", 16f, texto, true))
        val proximo = Mundo.DESBLOQUEIOS.firstOrNull { nivel < it[2].toInt() }
        c.addView(rotulo(
            if (proximo == null) "Todas as habilidades desbloqueadas! 🎉"
            else "Próxima habilidade: ${proximo[1]} no nível ${proximo[2]} (${proximo[3]} XP).",
            14f, suave, false))
        conteudo.addView(c)
        val manuais = conjunto("desbloqueios")
        for (d in Mundo.DESBLOQUEIOS) {
            val card = cartaoView()
            val peloNivel = nivel >= d[2].toInt()
            val tem = peloNivel || manuais.contains(d[0])
            card.addView(rotulo("⭐ ${d[1]}", 16f, if (tem) verde else texto, true))
            card.addView(rotulo("Desbloqueia no nível ${d[2]} · ${d[3]} XP" +
                if (peloNivel) " · desbloqueada pelo seu nível ✓" else "",
                13f, suave, false))
            card.addView(linhaMarcavel("Já tenho esta habilidade", "", tem) {
                alternar("desbloqueios", d[0]); desenhar()
            })
            conteudo.addView(card)
        }
        val chefao = cartaoView()
        chefao.addView(rotulo("👑 ${Mundo.CHEFAO_NOME}", 18f, vermelho, true))
        chefao.addView(rotulo("Mora no ${Mundo.CHEFAO_AREA} · ${Mundo.CHEFAO_HP} de vida · " +
            "${Mundo.CHEFAO_FASES} fases que mudam de padrão.", 14f, texto, false))
        chefao.addView(rotulo("Fase 1: golpes de espada · Fase 2: projéteis e saltos · " +
            "Fase 3: invoca ajuda e acelera. Reúna 12 fragmentos antes da luta!",
            13f, suave, false))
        chefao.addView(linhaMarcavel("Derrotei o Guardião", "",
            prefs.getBoolean("boss_down", false)) {
            prefs.edit().putBoolean("boss_down",
                !prefs.getBoolean("boss_down", false)).apply(); desenhar()
        })
        conteudo.addView(chefao)
        val inimigos = cartaoView()
        inimigos.addView(rotulo("⚔ Inimigos do reino (${Mundo.TOTAL_INIMIGOS})", 16f, ouro, true))
        for ((tipo, qtd) in Mundo.INIMIGOS_POR_TIPO) {
            inimigos.addView(rotulo("${nomeInimigo(tipo)}: $qtd no mundo — ${dicaInimigo(tipo)}",
                13f, texto, false))
        }
        inimigos.addView(rotulo("Você já derrotou ${inteiro("enemies_down")} inimigo(s) " +
            "(missão Caçador pede 15).", 13f, suave, false))
        conteudo.addView(inimigos)
    }

    private fun dicaInimigo(tipo: String) = when (tipo) {
        "patrol" -> "anda de um lado para o outro; pule por cima ou ataque de frente."
        "chaser" -> "persegue você; use dash para atravessar."
        "shooter" -> "atira de longe; aproxime-se entre os tiros."
        "flyer" -> "voa em onda; ataque no ponto baixo do voo."
        else -> ""
    }

    private fun telaAnotacoes() {
        tituloTela("✏ Anotações e Metas")
        conteudo.addView(campoBusca("Buscar anotação ou meta…") { })
        val formNota = cartaoView()
        formNota.addView(rotulo("Nova anotação da jornada", 16f, ouro, true))
        val tituloNota = campoTexto("Título (ex.: fragmento difícil da caverna)")
        val corpoNota = campoTexto("Escreva aqui o que você descobriu…", 3)
        formNota.addView(tituloNota); formNota.addView(corpoNota)
        formNota.addView(botao("Salvar anotação", true) {
            val t = tituloNota.text.toString().trim()
            val b = corpoNota.text.toString().trim()
            if (t.isNotEmpty() || b.isNotEmpty()) {
                val arr = JSONArray(prefs.getString("notas", "[]"))
                arr.put(JSONObject().put("titulo", t.ifEmpty { "Sem título" })
                    .put("corpo", b).put("quando", System.currentTimeMillis()))
                prefs.edit().putString("notas", arr.toString()).apply()
                desenhar()
            }
        })
        conteudo.addView(formNota)

        val formMeta = cartaoView()
        formMeta.addView(rotulo("Nova meta própria", 16f, ouro, true))
        val textoMeta = campoTexto("Meta (ex.: zerar a floresta sem morrer)")
        formMeta.addView(textoMeta)
        formMeta.addView(botao("Salvar meta", true) {
            val t = textoMeta.text.toString().trim()
            if (t.isNotEmpty()) {
                val arr = JSONArray(prefs.getString("metas", "[]"))
                arr.put(JSONObject().put("texto", t).put("feita", false))
                prefs.edit().putString("metas", arr.toString()).apply()
                desenhar()
            }
        })
        conteudo.addView(formMeta)

        novaLista { box -> listaAnotacoes(box) }
    }

    private fun listaAnotacoes(box: LinearLayout) {
        val notas = JSONArray(prefs.getString("notas", "[]"))
        if (notas.length() > 0) {
            box.addView(rotulo("📓 Minhas anotações (${notas.length()})", 16f, ouro, true))
            for (i in notas.length() - 1 downTo 0) {
                val nota = notas.getJSONObject(i)
                val t = nota.optString("titulo"); val b = nota.optString("corpo")
                if (!combina("$t $b")) continue
                val c = cartaoView()
                c.addView(rotulo(t, 15f, texto, true))
                if (b.isNotEmpty()) c.addView(rotulo(b, 13f, suave, false))
                c.addView(botao("Apagar") {
                    val novo = JSONArray()
                    for (j in 0 until notas.length()) if (j != i) novo.put(notas.get(j))
                    prefs.edit().putString("notas", novo.toString()).apply()
                    desenhar()
                })
                box.addView(c)
            }
        }
        val metas = JSONArray(prefs.getString("metas", "[]"))
        if (metas.length() > 0) {
            val feitas = (0 until metas.length()).count {
                metas.getJSONObject(it).optBoolean("feita")
            }
            box.addView(rotulo("🎯 Minhas metas ($feitas de ${metas.length()} feitas)",
                16f, ouro, true))
            for (i in 0 until metas.length()) {
                val meta = metas.getJSONObject(i)
                val t = meta.optString("texto")
                if (!combina(t)) continue
                val c = cartaoView()
                c.addView(linhaMarcavel(t, "", meta.optBoolean("feita")) {
                    meta.put("feita", !meta.optBoolean("feita"))
                    prefs.edit().putString("metas", metas.toString()).apply()
                    desenhar()
                })
                c.addView(botao("Apagar meta") {
                    val novo = JSONArray()
                    for (j in 0 until metas.length()) if (j != i) novo.put(metas.get(j))
                    prefs.edit().putString("metas", novo.toString()).apply()
                    desenhar()
                })
                box.addView(c)
            }
        }
        if (notas.length() == 0 && metas.length() == 0) {
            val c = cartaoView()
            c.addView(rotulo("Nenhuma anotação ainda. Escreva a primeira descoberta " +
                "da sua jornada aqui em cima — fica salva no aparelho.", 14f, suave, false))
            box.addView(c)
        }
    }

    private fun telaEstatisticas() {
        tituloTela("📊 Estatísticas da Jornada")
        val c = cartaoView()
        val frags = fragMarcados(); val segs = segredosAchados()
        val areas = areasVisitadas(); val itens = itensComprados()
        val missoes = Mundo.MISSOES.count { missaoCompleta(it[0]) }
        fun pct(a: Int, t: Int) = if (t == 0) 0 else a * 100 / t
        // conclusão geral ponderada dos sistemas do companheiro
        val geral = (pct(frags, Mundo.TOTAL_FRAGMENTOS) + pct(segs, Mundo.TOTAL_SEGREDOS) +
            pct(areas, Mundo.AREAS.size) + pct(itens, Mundo.ITENS.size) +
            pct(missoes, Mundo.MISSOES.size) +
            if (prefs.getBoolean("boss_down", false)) 100 else 0) / 6
        c.addView(rotulo("🏆 Conclusão do companheiro: $geral%", 20f, ouro, true))
        c.addView(barraProgresso(geral, 100))
        c.addView(rotulo("◆ Fragmentos: $frags/${Mundo.TOTAL_FRAGMENTOS} (${pct(frags, Mundo.TOTAL_FRAGMENTOS)}%)", 14f, texto, false))
        c.addView(rotulo("🔎 Segredos: $segs/${Mundo.TOTAL_SEGREDOS} (${pct(segs, Mundo.TOTAL_SEGREDOS)}%)", 14f, texto, false))
        c.addView(rotulo("🗺 Áreas visitadas: $areas/${Mundo.AREAS.size}", 14f, texto, false))
        c.addView(rotulo("🛒 Itens da loja: $itens/${Mundo.ITENS.size}", 14f, texto, false))
        c.addView(rotulo("⚔ Missões completas: $missoes/${Mundo.MISSOES.size}", 14f, texto, false))
        c.addView(rotulo("⭐ Nível ${inteiro("level", 1)} · XP ${inteiro("xp")} · " +
            "🪙 ${inteiro("coins")} moedas · inimigos derrotados ${inteiro("enemies_down")}",
            14f, texto, false))
        c.addView(rotulo("👑 Chefão: " +
            if (prefs.getBoolean("boss_down", false)) "derrotado ✓" else "ainda de pé",
            14f, texto, false))
        val notas = JSONArray(prefs.getString("notas", "[]")).length()
        val metas = JSONArray(prefs.getString("metas", "[]"))
        val metasFeitas = (0 until metas.length()).count {
            metas.getJSONObject(it).optBoolean("feita")
        }
        c.addView(rotulo("📓 Anotações: $notas · 🎯 Metas: $metasFeitas/${metas.length()} feitas",
            14f, texto, false))
        conteudo.addView(c)

        val porArea = cartaoView()
        porArea.addView(rotulo("◆ Fragmentos por área", 16f, ouro, true))
        val marcados = conjunto("frag_marcados")
        for (area in Mundo.AREAS) {
            val n = area.fragmentos.indices.count { marcados.contains("${area.id}:$it") }
            porArea.addView(rotulo("${iconeArea(area.tema)} ${area.nome}: $n/${area.fragmentos.size}",
                14f, texto, false))
            porArea.addView(barraProgresso(n, area.fragmentos.size))
        }
        conteudo.addView(porArea)

        val mundo = cartaoView()
        mundo.addView(rotulo("🌍 O mundo do REINO PARTIDO (conteúdo real do jogo)",
            16f, ouro, true))
        mundo.addView(rotulo("${Mundo.AREAS.size} áreas · ${Mundo.TOTAL_FRAGMENTOS} fragmentos · " +
            "${Mundo.TOTAL_MOEDAS} moedas · ${Mundo.TOTAL_INIMIGOS} inimigos de " +
            "${Mundo.INIMIGOS_POR_TIPO.size} tipos · ${Mundo.TOTAL_SEGREDOS} segredos · " +
            "${Mundo.MISSOES.size} missões · ${Mundo.ITENS.size} itens · " +
            "${Mundo.DESBLOQUEIOS.size} habilidades · 1 chefão de ${Mundo.CHEFAO_FASES} fases.",
            13f, suave, false))
        conteudo.addView(mundo)
    }
}
