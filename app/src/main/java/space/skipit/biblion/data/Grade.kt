package space.skipit.biblion.data

/**
 * Nota unui test, pe scara de la scoala (1-10): procentul de raspunsuri corecte din prima
 * incercare, inmultit cu 10 si rotunjit la jumatate de punct. Nota doar arata cat stii:
 * testul terminat conteaza ca facut oricum.
 */
object Grade {
    fun of(correct: Int, total: Int): Double {
        if (total <= 0) return 1.0
        val g = Math.round(correct * 20.0 / total) / 2.0
        return g.coerceIn(1.0, 10.0)
    }

    /**
     * Cel mai bun rezultat pastrat: maximul doar daca testul are acelasi numar de exercitii;
     * daca testul s-a schimbat (actualizare), conteaza doar runda noua.
     */
    fun bestCorrect(oldCorrect: Int?, oldTotal: Int?, correct: Int, total: Int): Int =
        if (oldCorrect != null && oldTotal == total) maxOf(oldCorrect, correct) else correct

    /** „8”, „8,5” */
    fun label(g: Double): String =
        if (g % 1.0 == 0.0) g.toInt().toString() else g.toString().replace('.', ',')

    /** O parte a testului: cate exercitii din ea au iesit din prima. */
    data class Part(val name: String, val correct: Int, val total: Int)

    private val order = listOf("Citirea", "Sensul cuvintelor", "Ascultarea", "Scrisul", "Gramatica și propozițiile")

    private fun partOf(kind: String): String = when (kind) {
        "letter", "upper", "read" -> "Citirea"
        "hear", "listen", "listen_build", "audio_letter", "match_audio", "pic_listen" -> "Ascultarea"
        "type" -> "Scrisul"
        "gr_ro", "ro_gr", "match", "pic_choose", "pic_what" -> "Sensul cuvintelor"
        else -> "Gramatica și propozițiile"
    }

    /** Rezultatele (tipul exercitiului, corect din prima) pe parti, in ordinea fixa; partile goale lipsesc. */
    fun parts(results: List<Pair<String, Boolean>>): List<Part> {
        val by = results.groupBy { partOf(it.first) }
        return order.mapNotNull { name ->
            by[name]?.let { r -> Part(name, r.count { it.second }, r.size) }
        }
    }
}
