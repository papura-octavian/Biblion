package space.skipit.biblion.ui.home

import android.content.Intent
import android.net.Uri
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.ui.Alignment
import androidx.compose.ui.draw.clip
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.unit.sp
import space.skipit.biblion.ui.common.Hairline
import space.skipit.biblion.ui.common.LineIcon
import space.skipit.biblion.ui.common.LineIcons
import space.skipit.biblion.ui.common.ListRow
import space.skipit.biblion.ui.common.ProgressLine
import space.skipit.biblion.ui.common.SectionLabel
import space.skipit.biblion.ui.theme.Gentium
import space.skipit.biblion.ui.theme.gsp
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.lifecycle.ViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.combine
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import space.skipit.biblion.audio.AudioPlayer
import space.skipit.biblion.data.AppSettings
import space.skipit.biblion.data.DailyVerse
import space.skipit.biblion.data.LessonMeta
import space.skipit.biblion.data.Repository
import space.skipit.biblion.data.today
import space.skipit.biblion.ui.reader.WordDetail
import space.skipit.biblion.ui.reader.WordSheet
import space.skipit.biblion.ui.reader.loadWordDetail

data class DashboardState(
    val verse: DailyVerse? = null,
    val next: LessonMeta? = null,
    val nextRound: Int = 0,
    val dueWords: Int = 0,
    val learnedWords: Int = 0,
    val mistakes: Int = 0,
    val doneLessons: Int = 0,
    val unitTitle: String = "",
    val unitFraction: Float = 0f,
    val detail: WordDetail? = null,
)

class DashboardViewModel(private val repo: Repository) : ViewModel() {
    private val verse = MutableStateFlow<DailyVerse?>(null)
    private val detail = MutableStateFlow<WordDetail?>(null)

    val state: StateFlow<DashboardState> = combine(
        repo.progress, repo.cards, repo.mistakes, verse, detail,
    ) { progress, cards, mistakes, v, d ->
        val done = progress.filter { it.completed }.map { it.lessonId }.toSet()
        val next = repo.lessons.firstOrNull { it.id !in done }
        DashboardState(
            verse = v,
            next = next,
            nextRound = progress.firstOrNull { it.lessonId == next?.id }?.roundsDone ?: 0,
            dueWords = cards.count { it.dueDay <= today() },
            learnedWords = cards.size,
            mistakes = mistakes.size,
            doneLessons = done.size,
            unitTitle = repo.units.firstOrNull { it.id == next?.unit }?.title ?: "",
            unitFraction = repo.lessons.filter { it.unit == next?.unit }.let { ls ->
                if (ls.isEmpty()) 0f else ls.count { it.id in done }.toFloat() / ls.size
            },
            detail = d,
        )
    }.stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), DashboardState())

    init {
        viewModelScope.launch { verse.value = withContext(Dispatchers.IO) { repo.content.dailyVerse(today()) } }
    }

    fun tapWord(index: Int, form: String) {
        val v = verse.value?.verse ?: return
        viewModelScope.launch { detail.value = withContext(Dispatchers.IO) { loadWordDetail(repo, v, index, form) } }
    }

    fun closeDetail() = detail.update { null }
}

const val VERSET_FINDER_URL = "https://versetfinder.study"

/** Ecranul de start: continua lectia, versetul zilei, exersare si link catre Verset-Finder. */
@Composable
fun Dashboard(
    vm: DashboardViewModel,
    settings: AppSettings,
    audio: AudioPlayer,
    language: space.skipit.biblion.data.Language,
    onTitle: () -> Unit,
    onLesson: (String) -> Unit,
    onGame: (String) -> Unit,
) {
    val s by vm.state.collectAsStateWithLifecycle()
    val ctx = LocalContext.current
    val c = MaterialTheme.colorScheme
    Column(Modifier.verticalScroll(rememberScrollState()).padding(horizontal = 20.dp)) {
        // titlul e cuvantul „carte” in limba invatata; apasat, schimba limba
        Row(
            Modifier.padding(top = 14.dp, bottom = 12.dp).clip(RoundedCornerShape(8.dp)).clickable(onClick = onTitle),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(4.dp),
        ) {
            Text(language.title, fontFamily = space.skipit.biblion.ui.theme.fontOf(language), fontSize = 28.sp)
            LineIcon(LineIcons.ChevronDown, c.onSurfaceVariant, 18.dp, description = "Schimbă limba")
        }

        s.next?.let { n ->
            Row(
                Modifier.fillMaxWidth().clip(RoundedCornerShape(16.dp))
                    .border(1.dp, c.outlineVariant, RoundedCornerShape(16.dp))
                    .clickable { onLesson(n.id) }.padding(start = 16.dp, end = 14.dp, top = 14.dp, bottom = 14.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(14.dp),
            ) {
                Column(Modifier.weight(1f)) {
                    Text("Continuă", style = MaterialTheme.typography.labelMedium, color = c.onSurfaceVariant)
                    Text(n.title, style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.SemiBold)
                    val round = if (n.rounds > 1) " · runda ${s.nextRound + 1} din ${n.rounds}" else ""
                    Text(s.unitTitle + round, style = MaterialTheme.typography.bodyMedium, color = c.onSurfaceVariant)
                    ProgressLine(s.unitFraction, Modifier.fillMaxWidth().padding(top = 10.dp))
                }
                Box(Modifier.size(44.dp).clip(CircleShape).background(c.primary), contentAlignment = Alignment.Center) {
                    LineIcon(LineIcons.Arrow, c.onPrimary, 20.dp)
                }
            }
        }

        s.verse?.let { v ->
            Spacer(Modifier.height(28.dp))
            SectionLabel("Versetul zilei", trailing = v.reference)
            if (language == space.skipit.biblion.data.Language.HE) {
                // ebraica: de la dreapta la stanga, fiecare bucata (si cele legate prin maqaf) se poate atinge
                androidx.compose.runtime.CompositionLocalProvider(
                    androidx.compose.ui.platform.LocalLayoutDirection provides androidx.compose.ui.unit.LayoutDirection.Rtl,
                ) {
                    space.skipit.biblion.ui.reader.HebrewWords(v.verse.gr, Modifier.fillMaxWidth(), size = 24) { i, f -> vm.tapWord(i, f) }
                }
            } else {
                PlainVerse(v.verse.gr) { i, f -> vm.tapWord(i, f) }
            }
            if (v.verse.ro.isNotEmpty()) {
                Text(v.verse.ro, style = MaterialTheme.typography.bodyMedium, color = c.onSurfaceVariant,
                    modifier = Modifier.padding(top = 8.dp))
            }
        }

        Spacer(Modifier.height(28.dp))
        SectionLabel("Exersează")
        Hairline()
        ListRow("Cartonașe", { onGame("flashcards") }, subtitle = "cuvânt și sens", meta = "${s.learnedWords}",
            leading = { LineIcon(LineIcons.Cards, c.onSurface) })
        ListRow("Recapitulare", { onGame("review") }, subtitle = "cuvintele care revin azi", meta = "${s.dueWords}",
            leading = { LineIcon(LineIcons.Review, c.onSurface) })
        ListRow("Greșelile mele", { onGame("mistakes") }, subtitle = "doar ce ai greșit recent", meta = "${s.mistakes}",
            leading = { LineIcon(LineIcons.Mistakes, c.onSurface) })
        ListRow("Ascultă repede", { onGame("quick") }, subtitle = "60 de secunde: auzi și alege",
            meta = "record ${settings.bestQuickOf(settings.language)}", leading = { LineIcon(LineIcons.Listen, c.onSurface) })

        Row(
            Modifier.fillMaxWidth().clickable { ctx.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(VERSET_FINDER_URL))) }
                .padding(vertical = 22.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            LineIcon(LineIcons.External, c.onSurfaceVariant, 18.dp)
            Text(
                buildAnnotatedString {
                    withStyle(SpanStyle(color = c.onSurface, fontWeight = FontWeight.Medium)) { append("versetfinder.study") }
                    append(" · căutare, trimiteri, lexicon")
                },
                style = MaterialTheme.typography.bodyMedium, color = c.onSurfaceVariant,
            )
        }
        Spacer(Modifier.height(space.skipit.biblion.ui.common.LocalBottomBarInset.current))
    }
    s.detail?.let { WordSheet(it, audio, onDismiss = vm::closeDetail) }
}

/** Versetul ca text simplu; fiecare cuvant se poate atinge (deschide fisa cuvantului). */
@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun PlainVerse(gr: String, onTap: (Int, String) -> Unit) {
    FlowRow(horizontalArrangement = Arrangement.spacedBy(5.dp)) {
        var wi = 0
        for (tok in gr.split(Regex("\\s+")).filter { it.isNotEmpty() }) {
            val isWord = tok.any { it.isLetter() }
            val index = if (isWord) wi++ else -1
            val clean = tok.trim { !it.isLetter() && it != '̓' && it != '̔' }
            Text(
                tok, fontFamily = Gentium, fontSize = gsp(21), lineHeight = gsp(31),
                modifier = if (isWord) Modifier.clickable { onTap(index, clean) } else Modifier,
            )
        }
    }
}
