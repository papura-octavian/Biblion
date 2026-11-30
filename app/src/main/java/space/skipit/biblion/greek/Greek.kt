package space.skipit.biblion.greek

import java.text.Normalizer

/** Unelte pentru textul grecesc: comparare (tolerant / strict), sigma finala, diacritice. */
object Greek {
    const val SMOOTH = '̓'
    const val ROUGH = '̔'
    const val ACUTE = '́'
    const val GRAVE = '̀'
    const val CIRCUMFLEX = '͂'
    const val IOTA_SUB = 'ͅ'
    const val DIAERESIS = '̈'

    private val punct = Regex("[\\p{P}\\u00B7\\u0387\\u037E]")

    fun nfc(s: String): String = Normalizer.normalize(s, Normalizer.Form.NFC)
    fun nfd(s: String): String = Normalizer.normalize(s, Normalizer.Form.NFD)

    /** Fara accente, respiratii, iota subscris; litere mici; ς -> σ; fara punctuatie. */
    fun bare(s: String): String =
        nfc(nfd(s).filterNot { Character.getType(it) == Character.NON_SPACING_MARK.toInt() })
            .lowercase().replace('ς', 'σ').replace(punct, "").trim().replace(Regex("\\s+"), " ")

    /** Comparatie stricta: tine cont de accente si respiratii (gravul = acutul). */
    fun strict(s: String): String =
        nfc(nfd(s).replace(GRAVE, ACUTE)).lowercase().replace('ς', 'σ').replace(punct, "").trim()
            .replace(Regex("\\s+"), " ")

    fun matches(input: String, expected: String, strictMode: Boolean): Boolean =
        if (strictMode) strict(input) == strict(expected) else bare(input) == bare(expected)

    /** σ la final de cuvant devine ς. */
    fun finalSigma(s: String): String = s.replace(Regex("σ(?=\\s|$|[\\p{P}])"), "ς")

    private val groupOf = mapOf(
        DIAERESIS to 0,
        SMOOTH to 1, ROUGH to 1,
        ACUTE to 2, GRAVE to 2, CIRCUMFLEX to 2,
        IOTA_SUB to 3,
    )

    /**
     * Adauga (sau scoate, daca exista deja) un semn diacritic pe ultima litera,
     * pastrand ordinea canonica: diereza, respiratie, accent, iota subscris.
     */
    fun toggleMark(text: String, mark: Char): String {
        if (text.isEmpty()) return text
        val base = text.dropLast(1)
        val last = nfd(text.last().toString())
        if (last.isEmpty() || !last[0].isLetter()) return text
        val letter = last[0]
        val marks = last.drop(1).toMutableList()
        val g = groupOf[mark] ?: return text
        val existing = marks.firstOrNull { groupOf[it] == g }
        marks.removeAll { groupOf[it] == g }
        if (existing != mark) marks += mark
        marks.sortBy { groupOf[it] ?: 9 }
        return base + nfc(letter + marks.joinToString(""))
    }
}
