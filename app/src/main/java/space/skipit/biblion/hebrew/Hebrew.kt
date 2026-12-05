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
