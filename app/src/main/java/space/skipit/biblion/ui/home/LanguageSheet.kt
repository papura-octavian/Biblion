package space.skipit.biblion.ui.home

import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.Text
import androidx.compose.material3.rememberModalBottomSheetState
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.flow.first
import space.skipit.biblion.data.AppSettings
import space.skipit.biblion.data.Language
import space.skipit.biblion.data.Level
import space.skipit.biblion.data.Repository
import space.skipit.biblion.ui.common.Hairline
import space.skipit.biblion.ui.common.LineIcon
import space.skipit.biblion.ui.common.LineIcons
import space.skipit.biblion.ui.theme.fontOf
import space.skipit.biblion.ui.theme.gsp

/** Un rand din „Ce înveți”: limba si unde ai ramas in ea. */
data class LanguageRow(val language: Language, val where: String)

const val NOT_STARTED = "Încă neînceput"

/**
 * Unde ai ramas in fiecare limba (lectia de continuat · unitatea ei). O limba fara nivel ales
 * nu-si deschide continutul: e „Încă neînceput”. Se apeleaza pe un fir de fundal.
 */
suspend fun languageRows(s: AppSettings, repoOf: (Language) -> Repository): List<LanguageRow> =
    Language.entries.map { l ->
        LanguageRow(l, if (s.levelOf(l) == Level.NONE) NOT_STARTED else whereIn(repoOf(l)))
    }

private suspend fun whereIn(repo: Repository): String {
    val done = repo.progress.first().filter { it.completed }.map { it.lessonId }.toSet()
    if (repo.lessons.isEmpty()) return NOT_STARTED
    val next = repo.lessons.firstOrNull { it.id !in done } ?: return "Toate lecțiile sunt terminate"
    val unit = repo.units.firstOrNull { it.id == next.unit }?.title
    return listOfNotNull(next.title, unit).joinToString(" · ")
}

/** Foaia de jos „Ce înveți”: cele doua limbi; limba curenta e bifata. */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun LanguageSheet(current: Language, rows: List<LanguageRow>, onPick: (Language) -> Unit, onDismiss: () -> Unit) {
    val c = MaterialTheme.colorScheme
    ModalBottomSheet(onDismissRequest = onDismiss, sheetState = rememberModalBottomSheetState(skipPartiallyExpanded = true)) {
        space.skipit.biblion.ui.common.HideSystemBarsInDialog()
        Column(Modifier.fillMaxWidth().padding(horizontal = 24.dp).padding(bottom = 32.dp)) {
            Text("Ce înveți", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Medium,
                modifier = Modifier.padding(bottom = 10.dp))
            rows.forEachIndexed { i, row ->
                if (i > 0) Hairline()
                Row(
                    Modifier.fillMaxWidth().clickable { onPick(row.language) }.padding(vertical = 14.dp),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(12.dp),
                ) {
                    Column(Modifier.weight(1f)) {
                        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                            Text(row.language.label, style = MaterialTheme.typography.titleMedium)
                            if (row.language == current) LineIcon(LineIcons.Check, c.primary, 18.dp, description = "limba curentă")
                        }
                        Text(row.where, style = MaterialTheme.typography.bodySmall, color = c.onSurfaceVariant)
                    }
                    Text(row.language.title, fontFamily = fontOf(row.language), fontSize = gsp(19))
                }
            }
        }
    }
}
