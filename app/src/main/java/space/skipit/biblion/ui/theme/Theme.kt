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

private val Light = lightColorScheme(
    primary = Color(0xFF7A4B1F),
    onPrimary = Color.White,
    primaryContainer = Color(0xFFF6DEC2),
    onPrimaryContainer = Color(0xFF2B1700),
    secondary = Color(0xFF3F6A5A),
    onSecondary = Color.White,
    secondaryContainer = Color(0xFFC6EADA),
    onSecondaryContainer = Color(0xFF00201A),
    tertiary = Color(0xFF5B5C8F),
    tertiaryContainer = Color(0xFFE1E0FF),
    background = Color(0xFFFBF7F1),
    onBackground = Color(0xFF1F1B16),
    surface = Color(0xFFFBF7F1),
    onSurface = Color(0xFF1F1B16),
    surfaceVariant = Color(0xFFEFE4D6),
    onSurfaceVariant = Color(0xFF50453A),
    surfaceContainer = Color(0xFFF3ECE3),
    surfaceContainerHigh = Color(0xFFEDE5DB),
    outline = Color(0xFF837468),
    outlineVariant = Color(0xFFD5C4B5),
    error = Color(0xFFB3261E),
    errorContainer = Color(0xFFF9DEDC),
)

private val Dark = darkColorScheme(
    primary = Color(0xFFF0BB86),
    onPrimary = Color(0xFF472A06),
    primaryContainer = Color(0xFF613C17),
    onPrimaryContainer = Color(0xFFFFDCBF),
    secondary = Color(0xFFA9CEBE),
    onSecondary = Color(0xFF12372D),
    secondaryContainer = Color(0xFF294E43),
    onSecondaryContainer = Color(0xFFC6EADA),
    tertiary = Color(0xFFC3C3FF),
    tertiaryContainer = Color(0xFF434476),
    background = Color(0xFF17130F),
    onBackground = Color(0xFFEBE1D9),
    surface = Color(0xFF17130F),
    onSurface = Color(0xFFEBE1D9),
    surfaceVariant = Color(0xFF50453A),
    onSurfaceVariant = Color(0xFFD5C4B5),
    surfaceContainer = Color(0xFF231E19),
    surfaceContainerHigh = Color(0xFF2E2823),
    outline = Color(0xFF9E8E81),
    outlineVariant = Color(0xFF50453A),
    error = Color(0xFFF2B8B5),
    errorContainer = Color(0xFF8C1D18),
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
        Feedback(Color(0xFF9CD69A), Color(0xFF1E3B1F), Color(0xFFF2B8B5), Color(0xFF4A1C1A))
    } else {
        Feedback(Color(0xFF2E7D32), Color(0xFFD7F0D3), Color(0xFFB3261E), Color(0xFFF9DEDC))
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
