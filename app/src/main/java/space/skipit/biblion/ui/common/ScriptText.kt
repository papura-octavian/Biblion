package space.skipit.biblion.ui.common

import androidx.compose.material3.LocalTextStyle
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextDirection
import space.skipit.biblion.data.Language
import space.skipit.biblion.ui.theme.Gentium
import space.skipit.biblion.ui.theme.fontOf
import space.skipit.biblion.ui.theme.gsp

/** Limba invatata acum (data de MainActivity pentru toata navigarea limbii). */
val LocalLanguage = androidx.compose.runtime.staticCompositionLocalOf { Language.GRC }

/** Randul gri care tine locul lectiilor ebraice pana in partea 2 (se sterge atunci). */
const val HEBREW_COMING = "Lecțiile de ebraică vin în versiunea următoare."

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

