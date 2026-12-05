package space.skipit.biblion.ui.theme

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Typography
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.Immutable
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.sp
import space.skipit.biblion.R
import space.skipit.biblion.data.ThemeMode

/** Gentium Plus (SIL, OFL): acopera complet greaca politonica si diacriticele romanesti. */
val Gentium = FontFamily(
    Font(R.font.gentium_regular, FontWeight.Normal),
    Font(R.font.gentium_bold, FontWeight.Bold),
)

/** Ezra SIL (SIL, OFL + MIT): textul ebraic cu vocale, asezate corect sub si deasupra literelor. */
val EzraSil = FontFamily(Font(R.font.ezra_sil, FontWeight.Normal))

/** Fontul textului original al limbii. */
fun fontOf(l: space.skipit.biblion.data.Language): FontFamily =
    if (l == space.skipit.biblion.data.Language.HE) EzraSil else Gentium

// Alb-negru: textul si butoanele principale in negru (luminos) sau alb (intunecat), restul in gri.
// Singurele culori: verde / rosu dupa raspuns.
private val Light = lightColorScheme(
    primary = Color(0xFF111111),
    onPrimary = Color.White,
    primaryContainer = Color(0xFFF1F1F1),
    onPrimaryContainer = Color(0xFF111111),
    secondary = Color(0xFF111111),
    onSecondary = Color.White,
    secondaryContainer = Color(0xFFF1F1F1),
    onSecondaryContainer = Color(0xFF111111),
    tertiary = Color(0xFF111111),
    tertiaryContainer = Color(0xFFF1F1F1),
    background = Color.White,
    onBackground = Color(0xFF111111),
    surface = Color.White,
    onSurface = Color(0xFF111111),
    surfaceVariant = Color(0xFFF2F2F2),
    onSurfaceVariant = Color(0xFF6E6E6E),
    surfaceContainerLowest = Color.White,
    surfaceContainerLow = Color(0xFFF8F8F8),
    surfaceContainer = Color(0xFFF5F5F5),
    surfaceContainerHigh = Color(0xFFEFEFEF),
    surfaceContainerHighest = Color(0xFFE9E9E9),
    outline = Color(0xFF8A8A8A),
    outlineVariant = Color(0xFFE6E6E6),
    error = Color(0xFFB3261E),
    errorContainer = Color(0xFFFBEDEC),
    inverseSurface = Color(0xFF111111),
    inverseOnSurface = Color.White,
)

private val Dark = darkColorScheme(
    primary = Color(0xFFF1F1F1),
    onPrimary = Color(0xFF0C0C0C),
    primaryContainer = Color(0xFF1C1C1C),
    onPrimaryContainer = Color(0xFFF1F1F1),
    secondary = Color(0xFFF1F1F1),
    onSecondary = Color(0xFF0C0C0C),
    secondaryContainer = Color(0xFF1C1C1C),
    onSecondaryContainer = Color(0xFFF1F1F1),
    tertiary = Color(0xFFF1F1F1),
    tertiaryContainer = Color(0xFF1C1C1C),
    background = Color(0xFF0C0C0C),
    onBackground = Color(0xFFF1F1F1),
    surface = Color(0xFF0C0C0C),
    onSurface = Color(0xFFF1F1F1),
    surfaceVariant = Color(0xFF1E1E1E),
    onSurfaceVariant = Color(0xFF9A9A9A),
    surfaceContainerLowest = Color(0xFF080808),
    surfaceContainerLow = Color(0xFF121212),
    surfaceContainer = Color(0xFF151515),
    surfaceContainerHigh = Color(0xFF1C1C1C),
    surfaceContainerHighest = Color(0xFF232323),
    outline = Color(0xFF6A6A6A),
    outlineVariant = Color(0xFF262626),
    error = Color(0xFFF2A7A2),
    errorContainer = Color(0xFF2A1515),
    inverseSurface = Color(0xFFF1F1F1),
    inverseOnSurface = Color(0xFF0C0C0C),
)

/** Marimea textului grecesc si a textelor din lectii (Setari -> Marimea textului). */
val LocalTextScale = staticCompositionLocalOf { 1f }

/** Dimensiune de font scalata cu setarea utilizatorului (pentru textele cu Gentium). */
@Composable
fun gsp(size: Int): androidx.compose.ui.unit.TextUnit = (size * LocalTextScale.current).sp

@Immutable
data class Feedback(val good: Color, val goodContainer: Color, val bad: Color, val badContainer: Color)

val LocalFeedback = staticCompositionLocalOf {
    Feedback(Color(0xFF2E7D32), Color(0xFFD7F0D3), Color(0xFFB3261E), Color(0xFFF9DEDC))
}

@Composable
fun BiblionTheme(mode: Int, textScale: Float = 1f, content: @Composable () -> Unit) {
    val dark = when (mode) {
        ThemeMode.LIGHT -> false
        ThemeMode.DARK -> true
        else -> isSystemInDarkTheme()
    }
    val feedback = if (dark) {
        Feedback(Color(0xFF7FD19A), Color(0xFF13221A), Color(0xFFF2A7A2), Color(0xFF2A1515))
    } else {
        Feedback(Color(0xFF1E7B3C), Color(0xFFEEF7F0), Color(0xFFB3261E), Color(0xFFFBEDEC))
    }
    androidx.compose.runtime.CompositionLocalProvider(LocalFeedback provides feedback, LocalTextScale provides textScale) {
        val scheme = if (dark) Dark else Light
        MaterialTheme(colorScheme = scheme, typography = Typography()) {
            // Surface seteaza culoarea implicita a textului (altfel e negru pe fundal inchis)
            androidx.compose.material3.Surface(
                modifier = androidx.compose.ui.Modifier.fillMaxSize(),
                color = scheme.background,
            ) {
                // Inaltimea randului relativa la marimea fontului: cu 24sp fix, textele marite (gsp)
                // care trec pe doua randuri se suprapuneau.
                androidx.compose.material3.ProvideTextStyle(
                    MaterialTheme.typography.bodyLarge.copy(lineHeight = androidx.compose.ui.unit.TextUnit(1.35f, androidx.compose.ui.unit.TextUnitType.Em)),
                    content,
                )
            }
        }
    }
}
