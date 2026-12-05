package space.skipit.biblion.ui.common

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.RowScope
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalLayoutDirection
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.LayoutDirection
import androidx.compose.ui.unit.dp
import androidx.compose.runtime.CompositionLocalProvider
import space.skipit.biblion.hebrew.Hebrew
import space.skipit.biblion.ui.theme.EzraSil
import space.skipit.biblion.ui.theme.Gentium
import space.skipit.biblion.ui.theme.gsp

/**
 * Tastatura ebraica integrata (nu depinde de tastatura telefonului).
 * Asezarea israeliana standard, fara formele finale: „spațiu” le pune singur la sfarsitul cuvantului.
 * Semnele (vocale, șva, dagheș, punctele lui ש) se pun DUPA litera.
 */
@Composable
fun HebrewKeyboard(text: String, onChange: (String) -> Unit, modifier: Modifier = Modifier) {
    val rows = listOf("קראטופ", "שדגכעיחל", "זסבהנמצת").map { r -> r.map { it.toString() } }
    // patah, qamaț, segol, țere, hiriq, holam, qubuț / șva, hataf patah, hataf segol, hataf qamaț, dagheș, șin, sin
    val marks = listOf("ִֵֶַָֹֻ", "ְֱֲֳּׁׂ")
    fun type(s: String) = onChange(text + s)
    fun mark(m: Char) {
        // un semn are sens doar dupa o litera (sau dupa alt semn al ei)
        val last = text.lastOrNull() ?: return
        if (Hebrew.isLetter(last) || Hebrew.isPoint(last)) onChange(text + m)
    }
    // tastele se aseaza de la dreapta la stanga, ca pe tastatura israeliana
    CompositionLocalProvider(LocalLayoutDirection provides LayoutDirection.Rtl) {
        Column(
            modifier.fillMaxWidth().padding(horizontal = 4.dp, vertical = 6.dp),
            verticalArrangement = Arrangement.spacedBy(6.dp),
        ) {
            for (row in marks) {
                Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                    for (m in row) Key("◌$m", accent = true) { mark(m) }
                }
            }
            Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) { rows[0].forEach { k -> Key(k) { type(k) } } }
            Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) { rows[1].forEach { k -> Key(k) { type(k) } } }
            Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                rows[2].forEach { k -> Key(k) { type(k) } }
                Key("⌫", weight = 1.5f) { if (text.isNotEmpty()) onChange(text.dropLast(1)) }
            }
            Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                Key("spațiu", weight = 5f, small = true) { onChange(Hebrew.withFinals(text) + " ") }
                Key("șterge tot", weight = 2.5f, small = true) { onChange("") }
            }
        }
    }
}

@Composable
private fun RowScope.Key(
    label: String,
    weight: Float = 1f,
    accent: Boolean = false,
    small: Boolean = false,
    onClick: () -> Unit,
) {
    Surface(
        onClick = onClick,
        shape = RoundedCornerShape(8.dp),
        color = if (accent) MaterialTheme.colorScheme.secondaryContainer else MaterialTheme.colorScheme.surfaceContainerHigh,
        modifier = Modifier.weight(weight).height(46.dp),
        tonalElevation = 1.dp,
    ) {
        Text(
            label,
            fontFamily = if (small) Gentium else EzraSil,
            fontSize = if (small) gsp(15) else gsp(22),
            textAlign = TextAlign.Center,
            color = if (accent) MaterialTheme.colorScheme.onSecondaryContainer else Color.Unspecified,
            modifier = Modifier.fillMaxWidth().padding(top = if (small) 12.dp else 4.dp),
        )
    }
}
