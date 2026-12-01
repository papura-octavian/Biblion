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
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import space.skipit.biblion.greek.Greek
import space.skipit.biblion.ui.theme.Gentium
import space.skipit.biblion.ui.theme.gsp

/**
 * Tastatura greceasca integrata (nu depinde de tastatura telefonului).
 * Asezare dupa tastatura greceasca standard; diacriticele se pun DUPA litera.
 */
@Composable
fun GreekKeyboard(text: String, onChange: (String) -> Unit, modifier: Modifier = Modifier) {
    val rows = listOf(
        "ςερτυθιοπ".map { it.toString() },
        "ασδφγηξκλ".map { it.toString() },
        "ζχψωβνμ".map { it.toString() },
    )
    fun type(s: String) = onChange(text + s)
    Column(
        modifier.fillMaxWidth().padding(horizontal = 4.dp, vertical = 6.dp),
        verticalArrangement = Arrangement.spacedBy(6.dp),
    ) {
        // diacritice: spirit lin, spirit aspru, acut, grav, circumflex, iota subscris, diereza
        Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) {
            val marks = listOf(
                // fiecare semn arata pe o litera-exemplu; se aplica pe ultima litera scrisa
                "ἀ" to Greek.SMOOTH, "ἁ" to Greek.ROUGH, "ά" to Greek.ACUTE, "ὰ" to Greek.GRAVE,
                "ᾶ" to Greek.CIRCUMFLEX, "ᾳ" to Greek.IOTA_SUB, "ϊ" to Greek.DIAERESIS,
            )
            for ((label, mark) in marks) {
                Key(label, accent = true) { onChange(Greek.toggleMark(text, mark)) }
            }
        }
        Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) { rows[0].forEach { k -> Key(k) { type(k) } } }
        Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) { rows[1].forEach { k -> Key(k) { type(k) } } }
        Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) {
            rows[2].forEach { k -> Key(k) { type(k) } }
            Key("⌫", weight = 2f) { if (text.isNotEmpty()) onChange(text.dropLast(1)) }
        }
        Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) {
            Key("spațiu", weight = 5f, small = true) { onChange(Greek.finalSigma(text) + " ") }
            Key("șterge tot", weight = 2.5f, small = true) { onChange("") }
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
            fontFamily = Gentium,
            fontSize = if (small) gsp(15) else gsp(22),
            textAlign = TextAlign.Center,
            color = if (accent) MaterialTheme.colorScheme.onSecondaryContainer else Color.Unspecified,
            modifier = Modifier.fillMaxWidth().padding(top = if (small) 12.dp else 6.dp),
        )
    }
}
