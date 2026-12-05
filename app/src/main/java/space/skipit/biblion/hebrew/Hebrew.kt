package space.skipit.biblion.hebrew

import java.text.Normalizer

/**
 * Textul ebraic (WLC, cu vocale): aceleasi reguli ca tools/hebrew.py, ca bucatile de pe
 * ecran sa corespunda cuvintelor din baza (lema + analiza + prefixe pentru fiecare).
 */
object Hebrew {
    const val MAQAF = '־'
    const val PASEQ = '׀'
    const val SOF_PASUQ = '׃'

    /** Prefixele din OSHB (codul din fata lemei), cu sensul lor. */
    val PREFIX_RO: Map<Char, String> = mapOf(
        'c' to "și",
        'b' to "în, cu",
        'l' to "la, pentru",
        'k' to "ca, precum",
        'm' to "din, de la",
        'd' to "articolul (cel, cea)",
        'i' to "oare? (întrebare)",
        's' to "care",
    )

    fun isLetter(ch: Char) = ch in 'א'..'ת'

    /** Vocale, dagheș, meteg, punctele lui ש si accentele (te'amim). */
    fun isPoint(ch: Char) = ch in '֑'..'ׇ' && Character.getType(ch) == Character.NON_SPACING_MARK.toInt()

    private fun nfc(s: String) = Normalizer.normalize(s, Normalizer.Form.NFC)

    /** Cuvintele OSHB: bucatile dintre spatii si maqaf care contin o litera. */
    fun splitWords(text: String): List<String> =
        nfc(text).replace(MAQAF, ' ').replace(SOF_PASUQ, ' ').replace(PASEQ, ' ')
            .split(' ').filter { w -> w.any(::isLetter) }

    /** Desparte prefixele (cate o consoana cu semnele ei pentru fiecare cod); ultima parte e restul. */
    fun splitPrefixes(word: String, prefixes: String): List<String> {
        val w = nfc(word)
        val parts = ArrayList<String>()
        var i = 0
        repeat(prefixes.length) {
            while (i < w.length && !isLetter(w[i])) i++
            var j = i + 1
            while (j < w.length && isPoint(w[j])) j++
            j = minOf(j, w.length)
            parts += if (parts.isEmpty()) w.substring(0, j) else w.substring(i, j)
            i = j
        }
        parts += if (parts.isEmpty()) w else w.substring(minOf(i, w.length))
        return parts
    }

    /**
     * Sensul unui prefix, cu analiza lui din OSHB: „Rd” = prepozitie cu articolul ascuns in vocala
     * (לָאוֹר „la lumină”); un „d” analizat „Ti” e de fapt he-ul de intrebare.
     */
    fun prefixMeaning(code: Char, morphSegment: String?): String = when {
        code == 'd' && morphSegment == "Ti" -> PREFIX_RO.getValue('i')
        code in "blk" && morphSegment == "Rd" -> PREFIX_RO.getValue(code) + " + articolul"
        else -> PREFIX_RO[code] ?: ""
    }

    private const val FINALS = "ךםןףץ"
    private const val PLAIN = "כמנפצ"

    private fun base(ch: Char): Char = FINALS.indexOf(ch).let { if (it >= 0) PLAIN[it] else ch }

    /** כ מ נ פ צ de la sfarsitul fiecarui cuvant devin ך ם ן ף ץ (tastatura nu are formele finale). */
    fun withFinals(text: String): String {
        val sb = StringBuilder(text)
        for (i in sb.indices) {
            val k = PLAIN.indexOf(sb[i])
            val f = FINALS.indexOf(sb[i])
            if (k < 0 && f < 0) continue
            // sfarsitul cuvantului: dupa litera (si semnele ei) nu mai urmeaza alta litera
            var j = i + 1
            while (j < sb.length && isPoint(sb[j])) j++
            val end = j >= sb.length || !isLetter(sb[j])
            if (k >= 0 && end) sb.setCharAt(i, FINALS[k])
            if (f >= 0 && !end) sb.setCharAt(i, PLAIN[f]) // ex. dupa „spațiu” si ⌫ s-a scris mai departe
        }
        return sb.toString()
    }

    private fun words(text: String, keep: (Char) -> Boolean): String =
        nfc(text).replace(MAQAF, ' ').split(Regex("\\s+"))
            .map { w -> w.filter(keep).map(::base).joinToString("") }
            .filter { it.isNotEmpty() }.joinToString(" ")

    /** Doar literele (formele finale ca cele obisnuite); spatiile si maqaf-ul devin un spatiu. */
    fun consonants(text: String): String = words(text, ::isLetter)

    /** Semnele care schimba sunetul: vocalele si șva (05B0-05BB), dagheș (05BC), punctele lui ש, qamaț qatan. */
    private fun soundMark(ch: Char) = ch in 'ְ'..'ּ' || ch == 'ׁ' || ch == 'ׂ' || ch == 'ׇ'

    // qamaț qatan si holam-ul pentru vav se scriu cu tastele obisnuite (qamaț, holam)
    private fun strict(text: String): String =
        nfc(words(Normalizer.normalize(text, Normalizer.Form.NFD), { isLetter(it) || soundMark(it) })
            .replace('ׇ', 'ָ').replace('ֺ', 'ֹ'))

    /**
     * Raspunsul scris e corect? Modul obisnuit compara doar literele; modul strict si vocalele,
     * dagheș-ul si punctele lui ש (fara meteg si accente). Ordinea semnelor apasate nu conteaza.
     */
    fun matches(input: String, expected: String, strict: Boolean): Boolean =
        if (strict) strict(input) == strict(expected) else consonants(input) == consonants(expected)

    /** O bucata de pe ecran: textul ei; daca e cuvant, indexul lui in verset si forma fara semne de punctuatie. */
    data class Piece(val text: String, val word: Int?, val form: String)

    /**
     * Versetul impartit pentru afisare: grupurile dintre spatii (afisate cu spatiu intre ele), fiecare
     * cu bucatile lui (despartite de maqaf, care ramane vizibil la capatul bucatii dinainte).
     */
    fun chunks(text: String): List<List<Piece>> {
        var index = 0
        return nfc(text).split(' ').filter { it.isNotEmpty() }.map { chunk ->
            val raw = ArrayList<String>()
            var start = 0
            for ((k, ch) in chunk.withIndex()) {
                if (ch == MAQAF) { raw += chunk.substring(start, k + 1); start = k + 1 }
            }
            if (start < chunk.length) raw += chunk.substring(start)
            raw.map { t ->
                val form = t.filter { isLetter(it) || isPoint(it) }
                if (form.any(::isLetter)) Piece(t, index++, form) else Piece(t, null, "")
            }
        }
    }
}
