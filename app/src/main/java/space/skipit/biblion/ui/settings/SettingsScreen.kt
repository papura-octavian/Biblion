package space.skipit.biblion.ui.settings

import android.content.Intent
import android.net.Uri
import androidx.compose.foundation.clickable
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
import androidx.compose.ui.unit.sp
import space.skipit.biblion.data.AppSettings
import space.skipit.biblion.data.ThemeMode
import space.skipit.biblion.ui.common.ListRow
import space.skipit.biblion.ui.common.MarkdownText

@Composable
fun SettingsScreen(
    s: AppSettings,
    onTheme: (Int) -> Unit,
    onStrict: (Boolean) -> Unit,
    onCornilescu: (Boolean) -> Unit,
    onSounds: (Boolean) -> Unit,
    onCheckUpdates: (Boolean) -> Unit,
    onTextScale: (Float) -> Unit,
    onExport: (android.net.Uri) -> Unit,
    onImport: (android.net.Uri) -> Unit,
    onReset: () -> Unit,
    onAbout: () -> Unit,
) {
    var confirmReset by remember { mutableStateOf(false) }
    var pendingImport by remember { mutableStateOf<android.net.Uri?>(null) }
    val exportLauncher = androidx.activity.compose.rememberLauncherForActivityResult(
        androidx.activity.result.contract.ActivityResultContracts.CreateDocument("application/json"),
    ) { uri -> uri?.let(onExport) }
    val importLauncher = androidx.activity.compose.rememberLauncherForActivityResult(
        androidx.activity.result.contract.ActivityResultContracts.OpenDocument(),
    ) { uri -> pendingImport = uri }
    var scale by remember(s.textScale) { mutableStateOf(s.textScale) }
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(start = 20.dp, end = 20.dp, top = 20.dp, bottom = 20.dp + space.skipit.biblion.ui.common.LocalBottomBarInset.current), verticalArrangement = Arrangement.spacedBy(18.dp)) {
        Text("Setări", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold)
        Text("Temă", style = MaterialTheme.typography.titleMedium)
        val opts = listOf(ThemeMode.SYSTEM to "Sistem", ThemeMode.LIGHT to "Luminoasă", ThemeMode.DARK to "Întunecată")
        SingleChoiceSegmentedButtonRow(Modifier.fillMaxWidth()) {
            opts.forEachIndexed { i, (v, label) ->
                SegmentedButton(selected = s.theme == v, onClick = { onTheme(v) }, shape = SegmentedButtonDefaults.itemShape(i, opts.size)) { Text(label) }
            }
        }
        HorizontalDivider()
        val he = s.language == space.skipit.biblion.data.Language.HE
        SwitchRow("Verificare strictă",
            if (he) "La tastare, vocalele trebuie scrise corect." else "La tastare, accentele și respirațiile trebuie scrise corect.",
            s.strictTyping, onStrict)
        SwitchRow("Cornilescu în Citire", "Afișează traducerea sub fiecare verset.", s.showCornilescu, onCornilescu)
        SwitchRow("Sunete la răspuns", "Un sunet scurt la răspuns corect sau greșit.", s.sounds, onSounds)
        HorizontalDivider()
        Text("Mărimea textului", style = MaterialTheme.typography.titleMedium)
        Text(if (he) "Pentru textul ebraic și textele din lecții." else "Pentru textul grecesc și textele din lecții.", style = MaterialTheme.typography.bodySmall,
            color = MaterialTheme.colorScheme.onSurfaceVariant)
        androidx.compose.material3.Slider(
            value = scale, onValueChange = { scale = it }, onValueChangeFinished = { onTextScale(scale) },
            valueRange = 0.8f..1.6f, steps = 7,
        )
        if (he) {
            Text("בְּרֵאשִׁית בָּרָא אֱלֹהִים", fontFamily = space.skipit.biblion.ui.theme.EzraSil,
                fontSize = (23 * scale).sp, lineHeight = (23 * scale * 1.5f).sp, modifier = Modifier.fillMaxWidth(),
                style = androidx.compose.material3.LocalTextStyle.current.copy(textDirection = androidx.compose.ui.text.style.TextDirection.Rtl))
        } else {
            Text("Ἐν ἀρχῇ ἦν ὁ Λόγος", fontFamily = space.skipit.biblion.ui.theme.Gentium,
                fontSize = (22 * scale).sp, modifier = Modifier.fillMaxWidth())
        }
        HorizontalDivider()
        Column {
            Text("Progres", style = MaterialTheme.typography.titleMedium, modifier = Modifier.padding(bottom = 4.dp))
            ListRow("Salvează progresul", subtitle = "Într-un fișier, ca să-l muți pe alt telefon",
                onClick = { exportLauncher.launch("biblion-progres-${java.time.LocalDate.now()}.json") })
            ListRow("Încarcă progresul", subtitle = "Dintr-un fișier salvat înainte",
                onClick = { importLauncher.launch(arrayOf("application/json", "application/octet-stream", "text/plain")) })
            ListRow("Șterge progresul", onClick = { confirmReset = true })
        }
        Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
            SwitchRow("Actualizări automate", null, s.checkUpdates, onCheckUpdates)
            ListRow("Despre Biblion și surse", onClick = onAbout)
        }
    }
    pendingImport?.let { uri ->
        AlertDialog(
            onDismissRequest = { pendingImport = null },
            title = { Text("Încarci progresul din fișier?") },
            text = { space.skipit.biblion.ui.common.HideSystemBarsInDialog(); Text("Progresul de acum de pe telefon (lecții, XP, recapitulare, setări) va fi înlocuit cu cel din fișier.") },
            confirmButton = { TextButton(onClick = { pendingImport = null; onImport(uri) }) { Text("Încarcă") } },
            dismissButton = { TextButton(onClick = { pendingImport = null }) { Text("Renunță") } },
        )
    }
    if (confirmReset) {
        AlertDialog(
            onDismissRequest = { confirmReset = false },
            title = { Text("Ștergi progresul la ${s.language.label.lowercase()}?") },
            text = { space.skipit.biblion.ui.common.HideSystemBarsInDialog(); Text("Lecțiile terminate, XP-ul, seria de zile și cuvintele din recapitulare se șterg definitiv. Vei alege din nou nivelul.") },
            confirmButton = { TextButton(onClick = { confirmReset = false; onReset() }) { Text("Șterge") } },
            dismissButton = { TextButton(onClick = { confirmReset = false }) { Text("Renunță") } },
        )
    }
}

@Composable
private fun SwitchRow(title: String, desc: String?, value: Boolean, onChange: (Boolean) -> Unit) {
    Row(verticalAlignment = Alignment.CenterVertically) {
        Column(Modifier.weight(1f)) {
            Text(title, style = MaterialTheme.typography.titleMedium)
            if (desc != null) Text(desc, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
        Switch(checked = value, onCheckedChange = onChange)
    }
}

private const val ABOUT = """
Biblion este o aplicație gratuită și open-source (licență MIT) pentru învățarea limbii grecești a Noului Testament și a limbii ebraice a Vechiului Testament, în limba română. Funcționează complet offline: fără cont, fără reclame, fără urmărire. Internetul e folosit doar ca să verifice, la deschidere, dacă a apărut o versiune nouă pe GitHub (se poate opri din Setări).

**Surse și atribuiri**

**Textul grecesc al Noului Testament**: Eberhard Nestle, Novum Testamentum Graece (1904), domeniu public. Text de bază realizat de Diego Renato dos Santos, prin github.com/biblicalhumanities/Nestle1904.

**Lemele și morfologia**: adnotările Nestle1904 (Ulrik Sandborg-Petersen și colaboratori), CC0 1.0.

**Lexiconul**: STEPBible, „Translators Brief lexicon of Extended Strongs for Greek” (TBESG), Tyndale House Cambridge, licență CC BY 4.0 (github.com/STEPBible/STEPBible-Data). Sensurile scurte au fost traduse în română și unele definiții au fost scurtate.

**Traducerea românească**: Dumitru Cornilescu (1924), ediția corectată RCCV, domeniu public, prin eBible.org.

**Textul ebraic al Vechiului Testament**: Westminster Leningrad Codex (WLC 4.20), domeniu public, prin Open Scriptures Hebrew Bible (github.com/openscriptures/morphhb). Fără accentele de cantilație; versetele sunt numerotate ca în Cornilescu.

**Lemele și morfologia ebraică**: Open Scriptures Hebrew Bible (OSHB), licență CC BY 4.0. Analiza a fost tradusă în română.

**Lexiconul ebraic**: STEPBible, „Translators Brief lexicon of Extended Strongs for Hebrew” (TBESH), Tyndale House Cambridge, licență CC BY 4.0. Sensurile scurte au fost traduse în română.

**Fonturi**: Gentium Plus (greacă) și Ezra SIL (ebraică), SIL International, SIL Open Font License 1.1; în Ezra SIL, așezarea semnelor e de Ralph Hancock și John Hudson, licență MIT.

**Pronunția**: erasmică (cea predată la ITP București). **Audio**: generat local cu sinteza vocală Piper, vocea „joy” (vorbitoare Chara Kaltsou), licență CC BY-NC 4.0; textul e rescris ca vocea să pronunțe erasmic. În ebraică: pronunția israeliană modernă, cu vocea Phonikud (Piper, „model.onnx”), licență CC BY-NC 4.0, doar pentru uz educațional; Kolani et al. 2025, „Phonikud”, arXiv:2506.12311. Sunetele de răspuns sunt create de autorul Biblion. **Desenele** cuvintelor: generate local cu FLUX.2 [klein] 4B (licență Apache 2.0).

**Cântări din Scriptură**: în aplicație e doar textul biblic (WLC), pe rândurile cântării. Înregistrările aparțin artiștilor (Barry și Batya Segal) și se ascultă pe YouTube, în afara aplicației.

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
            val version = remember { runCatching { ctx.packageManager.getPackageInfo(ctx.packageName, 0).versionName }.getOrNull() ?: "" }
            Text("Versiunea $version", color = MaterialTheme.colorScheme.onSurfaceVariant)
            MarkdownText(ABOUT.trim())
            Column {
                ListRow("Codul sursă pe GitHub", onClick = { open("https://github.com/papura-octavian/Biblion") })
                ListRow("skipit.space", onClick = { open("https://skipit.space") })
            }
            Spacer(Modifier.height(24.dp))
        }
    }
}
