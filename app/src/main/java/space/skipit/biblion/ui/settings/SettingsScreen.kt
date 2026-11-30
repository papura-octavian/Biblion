package space.skipit.biblion.ui.settings

import android.content.Intent
import android.net.Uri
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.SegmentedButton
import androidx.compose.material3.SegmentedButtonDefaults
import androidx.compose.material3.SingleChoiceSegmentedButtonRow
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import space.skipit.biblion.data.AppSettings
import space.skipit.biblion.data.ThemeMode
import space.skipit.biblion.ui.common.MarkdownText

@Composable
fun SettingsScreen(
    s: AppSettings,
    onTheme: (Int) -> Unit,
    onStrict: (Boolean) -> Unit,
    onCornilescu: (Boolean) -> Unit,
    onSounds: (Boolean) -> Unit,
    onReset: () -> Unit,
    onAbout: () -> Unit,
) {
    var confirmReset by remember { mutableStateOf(false) }
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(20.dp), verticalArrangement = Arrangement.spacedBy(18.dp)) {
        Text("Setări", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold)
        Text("Temă", style = MaterialTheme.typography.titleMedium)
        val opts = listOf(ThemeMode.SYSTEM to "Sistem", ThemeMode.LIGHT to "Luminoasă", ThemeMode.DARK to "Întunecată")
        SingleChoiceSegmentedButtonRow(Modifier.fillMaxWidth()) {
            opts.forEachIndexed { i, (v, label) ->
                SegmentedButton(selected = s.theme == v, onClick = { onTheme(v) }, shape = SegmentedButtonDefaults.itemShape(i, opts.size)) { Text(label) }
            }
        }
        HorizontalDivider()
        SwitchRow("Verificare strictă", "La tastare, accentele și respirațiile trebuie scrise corect.", s.strictTyping, onStrict)
        SwitchRow("Cornilescu în Citire", "Afișează traducerea sub fiecare verset grecesc.", s.showCornilescu, onCornilescu)
        SwitchRow("Sunete la răspuns", "Un sunet scurt la răspuns corect sau greșit.", s.sounds, onSounds)
        HorizontalDivider()
        OutlinedButton(onClick = onAbout, modifier = Modifier.fillMaxWidth()) { Text("Despre Biblion și surse") }
        OutlinedButton(onClick = { confirmReset = true }, modifier = Modifier.fillMaxWidth()) { Text("Șterge progresul") }
    }
    if (confirmReset) {
        AlertDialog(
            onDismissRequest = { confirmReset = false },
            title = { Text("Ștergi tot progresul?") },
            text = { Text("Lecțiile terminate, XP-ul, seria de zile și cuvintele din recapitulare se șterg definitiv. Vei alege din nou nivelul.") },
            confirmButton = { TextButton(onClick = { confirmReset = false; onReset() }) { Text("Șterge") } },
            dismissButton = { TextButton(onClick = { confirmReset = false }) { Text("Renunță") } },
        )
    }
}

@Composable
private fun SwitchRow(title: String, desc: String, value: Boolean, onChange: (Boolean) -> Unit) {
    Row(verticalAlignment = Alignment.CenterVertically) {
        Column(Modifier.weight(1f)) {
            Text(title, style = MaterialTheme.typography.titleMedium)
            Text(desc, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
        Switch(checked = value, onCheckedChange = onChange)
    }
}

private const val ABOUT = """
Biblion este o aplicație gratuită și open-source (licență MIT) pentru învățarea limbii grecești a Noului Testament, în limba română. Funcționează complet offline: fără cont, fără reclame, fără urmărire.

**Surse și atribuiri**

**Textul grecesc al Noului Testament**: Eberhard Nestle, Novum Testamentum Graece (1904), domeniu public. Text de bază realizat de Diego Renato dos Santos, prin github.com/biblicalhumanities/Nestle1904.

**Lemele și morfologia**: adnotările Nestle1904 (Ulrik Sandborg-Petersen și colaboratori), CC0 1.0.

**Lexiconul**: STEPBible, „Translators Brief lexicon of Extended Strongs for Greek” (TBESG), Tyndale House Cambridge, licență CC BY 4.0 (github.com/STEPBible/STEPBible-Data). Sensurile scurte au fost traduse în română și unele definiții au fost scurtate.

**Traducerea românească**: Dumitru Cornilescu (1924), ediția corectată RCCV, domeniu public, prin eBible.org.

**Font**: Gentium Plus, SIL International, SIL Open Font License 1.1.

**Pronunția**: erasmică (cea predată la ITP București). **Audio**: generat local cu sinteza vocală Piper, vocea „joy” (vorbitoare Chara Kaltsou), licență CC BY-NC 4.0; textul e rescris ca vocea să pronunțe erasmic. Sunetele de răspuns sunt create de autorul Biblion.

Datele au fost pregătite în proiectul Verset-Finder al aceluiași autor.

> Explicațiile gramaticale au fost scrise cu grijă și verificate automat cu morfologia Nestle1904, dar pot conține greșeli. Semnalează-le pe GitHub.
"""

@Composable
fun AboutScreen(onBack: () -> Unit) {
    val ctx = LocalContext.current
    fun open(url: String) = ctx.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(url)))
    Column(Modifier.fillMaxSize().statusBarsPadding().navigationBarsPadding()) {
        IconButton(onClick = onBack, modifier = Modifier.padding(4.dp)) { Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = "Înapoi") }
        Column(Modifier.verticalScroll(rememberScrollState()).padding(horizontal = 20.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Text("Despre Biblion", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold)
            Text("Versiunea 1.0", color = MaterialTheme.colorScheme.onSurfaceVariant)
            MarkdownText(ABOUT.trim())
            OutlinedButton(onClick = { open("https://github.com/papura-octavian/Biblion") }, modifier = Modifier.fillMaxWidth()) { Text("Codul sursă pe GitHub") }
            OutlinedButton(onClick = { open("https://skipit.space") }, modifier = Modifier.fillMaxWidth()) { Text("skipit.space") }
            Spacer(Modifier.height(24.dp))
        }
    }
}
