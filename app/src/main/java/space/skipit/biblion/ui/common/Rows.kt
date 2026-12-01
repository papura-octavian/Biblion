package space.skipit.biblion.ui.common

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.RowScope
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

/** Cat spatiu ocupa bara de jos (care pluteste peste continut): listele il adauga la final. */
val LocalBottomBarInset = androidx.compose.runtime.staticCompositionLocalOf { 0.dp }

/** Elementele comune ale interfetei: randuri subtiri cu linii de despartire, fara chenare mari. */

@Composable
fun ScreenTitle(text: String, modifier: Modifier = Modifier) {
    Text(
        text, style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.SemiBold,
        modifier = modifier.padding(top = 12.dp, bottom = 8.dp),
    )
}

/** Eticheta mica deasupra unei sectiuni („Versetul zilei”, „CITIREA”). */
@Composable
fun SectionLabel(text: String, modifier: Modifier = Modifier, upper: Boolean = false, trailing: String? = null) {
    Row(modifier.fillMaxWidth().padding(bottom = 8.dp), verticalAlignment = Alignment.CenterVertically) {
        Text(
            if (upper) text.uppercase() else text,
            style = MaterialTheme.typography.labelLarge,
            letterSpacing = if (upper) 0.6.sp else 0.sp,
            fontWeight = FontWeight.SemiBold,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
            modifier = Modifier.weight(1f),
        )
        trailing?.let { Text(it, style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.onSurfaceVariant) }
    }
}

@Composable
fun Hairline(modifier: Modifier = Modifier) = HorizontalDivider(modifier, thickness = 1.dp, color = MaterialTheme.colorScheme.outlineVariant)

/** Bara de progres subtire (4dp sau 3dp), fara animatii. */
@Composable
fun ProgressLine(fraction: Float, modifier: Modifier = Modifier, thin: Boolean = false) {
    Box(
        modifier.height(if (thin) 3.dp else 4.dp).clip(RoundedCornerShape(2.dp))
            .background(MaterialTheme.colorScheme.outlineVariant),
    ) {
        Box(
            Modifier.fillMaxWidth(fraction.coerceIn(0f, 1f)).height(if (thin) 3.dp else 4.dp)
                .background(MaterialTheme.colorScheme.onSurface),
        )
    }
}

/** Un rand dintr-o lista: ceva in stanga, titlu (+ subtitlu), o valoare mica si sageata. */
@Composable
fun ListRow(
    title: String,
    onClick: () -> Unit,
    subtitle: String? = null,
    meta: String? = null,
    chevron: Boolean = true,
    bold: Boolean = false,
    leading: (@Composable () -> Unit)? = null,
    below: (@Composable () -> Unit)? = null,
    trailing: (@Composable RowScope.() -> Unit)? = null,
) {
    Column {
        Row(
            Modifier.fillMaxWidth().heightIn(min = 56.dp).clickable(onClick = onClick).padding(vertical = 8.dp, horizontal = 2.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(14.dp),
        ) {
            leading?.invoke()
            Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                Text(
                    title, style = MaterialTheme.typography.bodyLarge,
                    fontWeight = if (bold) FontWeight.SemiBold else FontWeight.Medium,
                    maxLines = 2, overflow = TextOverflow.Ellipsis,
                )
                subtitle?.let {
                    Text(it, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                }
                below?.invoke()
            }
            meta?.let { Text(it, style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant) }
            trailing?.invoke(this)
            if (chevron) LineIcon(LineIcons.Chevron, MaterialTheme.colorScheme.onSurfaceVariant, 18.dp)
        }
        Hairline()
    }
}

/** Cercul numerotat din stanga unei unitati sau lectii: plin = curenta, bifa = terminata. */
@Composable
fun NumberDot(text: String, current: Boolean, done: Boolean, size: Int = 30) {
    val c = MaterialTheme.colorScheme
    val mod = Modifier.size(size.dp).clip(CircleShape)
    Box(
        when {
            current -> mod.background(c.primary)
            else -> mod.border(1.dp, if (done) c.onSurface else c.outlineVariant, CircleShape)
        },
        contentAlignment = Alignment.Center,
    ) {
        if (done && !current) {
            LineIcon(LineIcons.Check, c.onSurface, (size * 0.55f).dp)
        } else {
            Text(
                text, style = MaterialTheme.typography.labelMedium,
                color = if (current) c.onPrimary else c.onSurfaceVariant,
                fontWeight = if (current) FontWeight.SemiBold else FontWeight.Normal,
            )
        }
    }
}

/** Butonul mic „Începe” / „Continuă” din dreapta lectiei curente. */
@Composable
fun Pill(text: String) {
    Text(
        text, style = MaterialTheme.typography.labelLarge, fontWeight = FontWeight.SemiBold,
        color = MaterialTheme.colorScheme.onPrimary,
        modifier = Modifier.clip(RoundedCornerShape(50)).background(MaterialTheme.colorScheme.primary)
            .padding(horizontal = 12.dp, vertical = 6.dp),
    )
}
