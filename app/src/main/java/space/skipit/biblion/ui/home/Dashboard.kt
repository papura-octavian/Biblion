package space.skipit.biblion.ui.home

import android.content.Intent
import android.net.Uri
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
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
import space.skipit.biblion.ui.reader.VerseView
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

/** Ecranul de start: continua lectia, versetul zilei, minijocuri si link catre Verset-Finder. */
@Composable
fun Dashboard(
    vm: DashboardViewModel,
    settings: AppSettings,
    audio: AudioPlayer,
    onLesson: (String) -> Unit,
    onGame: (String) -> Unit,
) {
    val s by vm.state.collectAsStateWithLifecycle()
    val ctx = LocalContext.current
    Column(
        Modifier.verticalScroll(rememberScrollState()).padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp),
    ) {
        StatsCard(settings, s.doneLessons, null)
        s.next?.let { n ->
            Surface(
                onClick = { onLesson(n.id) },
                shape = RoundedCornerShape(18.dp),
                color = MaterialTheme.colorScheme.primary,
                modifier = Modifier.fillMaxWidth(),
            ) {
                Column(Modifier.padding(18.dp)) {
                    Text("Continuă", style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.onPrimary)
                    Text(n.title, style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold,
                        color = MaterialTheme.colorScheme.onPrimary)
                    if (n.rounds > 1) {
                        Text("Runda ${s.nextRound + 1} din ${n.rounds}", color = MaterialTheme.colorScheme.onPrimary)
                    }
                }
            }
        }
        s.verse?.let { v ->
            Card(colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surfaceContainer)) {
                Column(Modifier.padding(12.dp)) {
                    Text("Versetul zilei · ${v.reference}", style = MaterialTheme.typography.labelLarge,
                        color = MaterialTheme.colorScheme.primary, modifier = Modifier.padding(start = 8.dp))
                    VerseView(v.verse.copy(audio = null), highlighted = false, showRo = true, audio = audio) { i, f -> vm.tapWord(i, f) }
                    Text("Atinge un cuvânt ca să vezi ce înseamnă.", style = MaterialTheme.typography.bodySmall,
                        color = MaterialTheme.colorScheme.onSurfaceVariant, modifier = Modifier.padding(start = 8.dp))
                }
            }
        }
        Text("Minijocuri", style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold)
        Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            GameCard("Cartonașe", "Întoarce cartonașul: cuvânt și sens", "${s.learnedWords} cuvinte", Modifier.weight(1f)) { onGame("flashcards") }
            GameCard("Greșelile mele", "Doar ce ai greșit recent", "${s.mistakes} de exersat", Modifier.weight(1f)) { onGame("mistakes") }
        }
        Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            GameCard("Recapitulare", "Cuvintele care revin azi", "${s.dueWords} pentru azi", Modifier.weight(1f)) { onGame("review") }
            GameCard("Ascultă repede", "60 de secunde: auzi și alege", "record: ${settings.bestQuickListen}", Modifier.weight(1f)) { onGame("quick") }
        }
        Surface(
            onClick = { ctx.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(VERSET_FINDER_URL))) },
            shape = RoundedCornerShape(18.dp),
            border = BorderStroke(1.dp, MaterialTheme.colorScheme.outline),
            modifier = Modifier.fillMaxWidth(),
        ) {
            Column(Modifier.padding(18.dp)) {
                Text("Studiază mai mult", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                Text(
                    "Pe versetfinder.study găsești căutare în Biblie, trimiteri, lexiconul complet, personaje și locuri. Se deschide în browser.",
                    style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
                Text("versetfinder.study ↗", color = MaterialTheme.colorScheme.primary, fontWeight = FontWeight.Bold,
                    modifier = Modifier.padding(top = 6.dp))
            }
        }
    }
    s.detail?.let { WordSheet(it, audio, onDismiss = vm::closeDetail) }
}

@Composable
private fun GameCard(title: String, desc: String, badge: String, modifier: Modifier, onClick: () -> Unit) {
    Surface(
        onClick = onClick,
        shape = RoundedCornerShape(18.dp),
        color = MaterialTheme.colorScheme.secondaryContainer,
        modifier = modifier.heightIn(min = 130.dp),
    ) {
        Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
            Text(title, style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold,
                color = MaterialTheme.colorScheme.onSecondaryContainer)
            Text(desc, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSecondaryContainer)
            Text(badge, style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.primary,
                modifier = Modifier.padding(top = 6.dp))
        }
    }
}
