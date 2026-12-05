package space.skipit.biblion.ui.common

import androidx.compose.material3.LocalTextStyle
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.AnnotatedString
import androidx.compose.ui.text.ParagraphStyle
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextDirection
import space.skipit.biblion.data.Language
import space.skipit.biblion.ui.theme.Gentium
import space.skipit.biblion.ui.theme.fontOf
import space.skipit.biblion.ui.theme.gsp

/** Limba invatata acum (data de MainActivity pentru toata navigarea limbii). */
val LocalLanguage = androidx.compose.runtime.staticCompositionLocalOf { Language.GRC }

/** Ebraica e limba invatata acum. */
@Composable
fun hebrewNow(): Boolean = LocalLanguage.current == Language.HE

/** Directia textului in limba originala: ebraica de la dreapta la stanga, greaca neschimbata. */
@Composable
fun scriptDirection(): TextDirection = if (hebrewNow()) TextDirection.Rtl else TextDirection.Unspecified

/** Text romanesc care poate contine ebraica: in ebraica, bucatile ebraice primesc Ezra SIL. */
@Composable
fun mixed(text: String): AnnotatedString =
    if (hebrewNow()) withScript(text, fontOf(Language.HE)) else AnnotatedString(text)

/** Fontul textelor in limba originala pentru limba invatata acum (Gentium sau Ezra SIL). */
@Composable
fun scriptFont(): FontFamily = fontOf(LocalLanguage.current)

private fun isHebrew(ch: Char) = ch in '֐'..'׿' || ch in 'יִ'..'ﭏ'

/**
 * Bucatile de text ebraic dintr-un text amestecat (ex. „בּ se citește b”). Doua cuvinte ebraice
 * despartite doar de spatii raman o singura bucata, ca sa se citeasca impreuna de la dreapta la stanga.
 */
fun scriptRuns(text: String): List<IntRange> {
    // ◌ urmat de un semn ebraic („◌ַ”) e parte din bucata ebraica: semnul se deseneaza pe cerc
    fun hebrewAt(k: Int) = isHebrew(text[k]) ||
        (text[k] == '◌' && k + 1 < text.length && text[k + 1] in '֑'..'ׇ')
    val out = ArrayList<IntRange>()
    var i = 0
    while (i < text.length) {
        if (!hebrewAt(i)) { i++; continue }
        val start = i
        var end = i
        var j = i
        while (j < text.length) {
            if (hebrewAt(j)) { end = j; j++ }
            else if (text[j] == ' ') j++
            else break
        }
        out += start..end
        i = end + 1
    }
    return out
}

/** Pune fontul ebraic pe bucatile ebraice dintr-un text deja formatat (ex. cu **bold**). */
fun AnnotatedString.withScript(hebrewFont: FontFamily): AnnotatedString {
    val runs = scriptRuns(text)
    if (runs.isEmpty()) return this
    return buildAnnotatedString {
        append(this@withScript)
        for (r in runs) addStyle(SpanStyle(fontFamily = hebrewFont), r.first, r.last + 1)
        // textul e romanesc: de la stanga la dreapta chiar daca incepe cu ebraica (bucata ebraica ramane RTL)
        addStyle(ParagraphStyle(textDirection = TextDirection.Ltr), 0, length)
    }
}

/** Textul romanesc cu ebraica in Ezra SIL (teoria, „de ce”, sensul, randul de jos). */
fun withScript(text: String, hebrewFont: FontFamily): AnnotatedString = AnnotatedString(text).withScript(hebrewFont)

/**
 * Text in limba originala: greaca cu Gentium; ebraica cu Ezra SIL, de la dreapta la stanga
 * (aliniata la dreapta) si cu randuri mai inalte, ca vocalele de sus si de jos sa nu se taie.
 */
@Composable
fun ScriptText(
    text: String,
    language: Language,
    size: Int,
    modifier: Modifier = Modifier,
    color: Color = Color.Unspecified,
) {
    if (language == Language.HE) {
        val fs = gsp(size)
        Text(
            text, modifier, color = color, fontFamily = fontOf(language), fontSize = fs,
            lineHeight = fs * 1.5f,
            style = LocalTextStyle.current.copy(textDirection = TextDirection.Rtl, textAlign = TextAlign.Start),
        )
    } else {
        Text(text, modifier, color = color, fontFamily = Gentium, fontSize = gsp(size))
    }
}

