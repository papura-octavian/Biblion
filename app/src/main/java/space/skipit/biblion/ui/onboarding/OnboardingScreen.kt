package space.skipit.biblion.ui.onboarding

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawingPadding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import space.skipit.biblion.data.Language
import space.skipit.biblion.data.Level
import space.skipit.biblion.ui.theme.fontOf
import space.skipit.biblion.ui.theme.gsp

@Composable
fun OnboardingScreen(language: Language, onBack: (() -> Unit)? = null, onChoose: (Int) -> Unit) {
    val he = language == Language.HE
    if (onBack != null) androidx.activity.compose.BackHandler(onBack = onBack)
    Column(
        Modifier.fillMaxSize().safeDrawingPadding().verticalScroll(rememberScrollState()).padding(24.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.spacedBy(14.dp),
    ) {
        if (onBack != null) {
            androidx.compose.material3.IconButton(onClick = onBack, modifier = Modifier.align(Alignment.Start)) {
                space.skipit.biblion.ui.common.LineIcon(space.skipit.biblion.ui.common.LineIcons.Back,
                    MaterialTheme.colorScheme.onSurface, description = "Înapoi")
            }
        } else {
            Spacer(Modifier.height(24.dp))
        }
        Text(language.title, fontFamily = fontOf(language), fontSize = gsp(52), color = MaterialTheme.colorScheme.primary)
        Text("Biblion", style = MaterialTheme.typography.headlineSmall)
        Text(
            if (he) "Învață ebraica Vechiului Testament, de la alfabet până la citirea textului original."
            else "Învață greaca Noului Testament, de la alfabet până la citirea textului original.",
            textAlign = TextAlign.Center,
            style = MaterialTheme.typography.bodyLarge,
        )
        Spacer(Modifier.height(16.dp))
        Text("De unde începi?", style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold)
        Choice("Sunt începător", if (he) "Încep cu alfabetul ebraic." else "Încep cu alfabetul grecesc.") { onChoose(Level.BEGINNER) }
        Choice(
            "Știu deja alfabetul",
            if (he) "Lecțiile despre alfabet și vocale sunt marcate ca terminate (le poți reface oricând)."
            else "Lecțiile despre alfabet sunt marcate ca terminate (le poți reface oricând).",
        ) { onChoose(Level.ALPHABET) }
        if (!he) Choice("Știu alfabetul și accentele", "Încep direct cu primele cuvinte.") { onChoose(Level.ACCENTS) }
        Spacer(Modifier.height(8.dp))
        Text(
            "Aplicația funcționează complet offline. Nu ai nevoie de cont și nimic nu pleacă de pe telefon.",
            textAlign = TextAlign.Center,
            style = MaterialTheme.typography.bodySmall,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
        )
    }
}

@Composable
private fun Choice(title: String, desc: String, onClick: () -> Unit) {
    Surface(
        onClick = onClick,
        shape = RoundedCornerShape(16.dp),
        border = BorderStroke(1.dp, MaterialTheme.colorScheme.outline),
        modifier = Modifier.fillMaxWidth(),
    ) {
        Column(Modifier.padding(18.dp)) {
            Text(title, style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
            Text(desc, style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
    }
}
