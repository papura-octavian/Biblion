package space.skipit.biblion.ui.review

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Card
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.ViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.map
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import space.skipit.biblion.audio.AudioPlayer
import space.skipit.biblion.data.Exercise
import space.skipit.biblion.data.LemmaInfo
import space.skipit.biblion.data.Repository
import space.skipit.biblion.data.today
import space.skipit.biblion.ui.lesson.AnswerState
import space.skipit.biblion.ui.lesson.ExerciseHeader
import space.skipit.biblion.ui.lesson.MultipleChoice
import space.skipit.biblion.ui.theme.Gentium
import space.skipit.biblion.data.Language
import space.skipit.biblion.ui.theme.gsp
import space.skipit.biblion.ui.theme.LocalFeedback

data class ReviewItem(val key: String, val exercise: Exercise)

data class ReviewState(
    val items: List<ReviewItem> = emptyList(),
    val index: Int = 0,
    val checked: Boolean = false,
    val lastCorrect: Boolean = false,
    val correct: Int = 0,
    val running: Boolean = false,
    val finished: Boolean = false,
)

class ReviewViewModel(private val repo: Repository) : ViewModel() {
    private val _state = MutableStateFlow(ReviewState())
    val state: StateFlow<ReviewState> = _state.asStateFlow()

    /** Statistica cutiilor: cate cuvinte sunt in fiecare cutie Leitner + cate sunt scadente azi. */
    val boxes: StateFlow<Pair<IntArray, Int>> = repo.cards.map { cards ->
        val b = IntArray(Repository.MAX_BOX)
        cards.forEach { b[(it.box - 1).coerceIn(0, Repository.MAX_BOX - 1)]++ }
        b to cards.count { it.dueDay <= today() }
    }.stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), IntArray(Repository.MAX_BOX) to 0)

    fun start(practiceAll: Boolean) {
        viewModelScope.launch {
            val items = withContext(Dispatchers.IO) {
                val cards = if (practiceAll) repo.allCards().shuffled().take(SESSION) else repo.dueCards().take(SESSION)
                val keys = cards.map { it.key }
                val all = repo.content.lemmas(repo.vocab.map { it.first }.toSet())
                cards.mapIndexedNotNull { i, c -> all[c.key]?.let { ReviewItem(c.key, buildExercise(it, all.values.toList(), i)) } }
                    .also { keys.size }
            }
            _state.value = ReviewState(items = items, running = items.isNotEmpty(), finished = items.isEmpty())
        }
    }

    fun submit(correct: Boolean) {
        val s = _state.value
        val item = s.items.getOrNull(s.index) ?: return
        viewModelScope.launch { repo.review(item.key, correct) }
        _state.value = s.copy(checked = true, lastCorrect = correct, correct = s.correct + if (correct) 1 else 0)
    }

    fun next() {
        val s = _state.value
        if (s.index + 1 >= s.items.size) {
            _state.value = s.copy(running = false, finished = true)
        } else _state.value = s.copy(index = s.index + 1, checked = false)
    }

    fun close() { _state.value = ReviewState() }

    private fun words(g: String) = g.lowercase().split(Regex("[;,()\\s/]+")).filter { it.length >= 3 }.toSet()

    private fun buildExercise(l: LemmaInfo, pool: List<LemmaInfo>, i: Int): Exercise {
        val w = words(l.gloss)
        val others = pool.filter { it.key != l.key && (words(it.gloss) intersect w).isEmpty() }
        val same = others.filter { it.pos == l.pos }.ifEmpty { others }.shuffled().take(3)
        val grToRo = i % 2 == 0
        val opts = if (grToRo) listOf(l.gloss) + same.map { it.gloss } else listOf(l.lemma) + same.map { it.lemma }
        return Exercise(
            kind = if (grToRo) "gr_ro" else "ro_gr", type = "mc",
            question = if (grToRo) "Ce înseamnă?" else "Cum se spune în ${if (repo.language == Language.HE) "ebraică" else "greacă"} „${l.gloss}”?",
            greek = if (grToRo) l.lemma else "", sub = if (grToRo) l.pron else "",
            audio = l.audio, why = "${l.lemma} (${l.pron}) = „${l.gloss}”.",
            options = opts, answerIndex = 0, greekOptions = !grToRo, fixedOrder = false,
            pairs = emptyList(), greekRight = false, answer = "", alternatives = emptyList(),
            tokens = emptyList(), answers = emptyList(), greekTokens = false, lemma = l.key,
            meaning = "", feedback = null,
        )
    }

    companion object { const val SESSION = 15 }
}

@Composable
fun ReviewScreen(vm: ReviewViewModel, audio: AudioPlayer, sounds: Boolean) {
    val s by vm.state.collectAsStateWithLifecycle()
    val boxes by vm.boxes.collectAsStateWithLifecycle()
    when {
        s.running -> ReviewSession(s, vm, audio, sounds)
        else -> ReviewHome(boxes.first, boxes.second, s, vm)
    }
}

@Composable
private fun ReviewHome(boxes: IntArray, due: Int, s: ReviewState, vm: ReviewViewModel) {
    val total = boxes.sum()
    Column(
        Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(20.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp),
    ) {
        Text("Recapitulare", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold)
        if (s.finished && s.items.isNotEmpty()) {
            Card { Text("Gata! ${s.correct} din ${s.items.size} corecte.", Modifier.padding(16.dp), style = MaterialTheme.typography.titleMedium) }
        }
        Text(
            "Cuvintele din lecții revin la intervale tot mai mari: după 1, 2, 4, 8 și 16 zile. " +
                "Un răspuns greșit trimite cuvântul înapoi la început.",
            style = MaterialTheme.typography.bodyMedium,
        )
        Card {
            Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                Text("Cuvinte învățate: $total", style = MaterialTheme.typography.titleMedium)
                boxes.forEachIndexed { i, n ->
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Text("Cutia ${i + 1}", Modifier.padding(end = 12.dp))
                        LinearProgressIndicator(progress = { if (total == 0) 0f else n.toFloat() / total }, modifier = Modifier.weight(1f), trackColor = MaterialTheme.colorScheme.surfaceVariant)
                        Text("  $n")
                    }
                }
            }
        }
        if (due > 0) {
            Button(onClick = { vm.start(false) }, modifier = Modifier.fillMaxWidth().height(52.dp)) { Text("Recapitulează $due cuvinte") }
        } else {
            Text(
                if (total == 0) "Termină prima lecție cu vocabular ca să ai cuvinte de recapitulat."
                else "Nimic de recapitulat azi. Revino mâine!",
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
        }
        if (total > 0) OutlinedButton(onClick = { vm.start(true) }, modifier = Modifier.fillMaxWidth()) { Text("Exersează oricum") }
    }
}

@Composable
private fun ReviewSession(s: ReviewState, vm: ReviewViewModel, audio: AudioPlayer, sounds: Boolean) {
    val item = s.items[s.index]
    val answer = remember(s.index) { AnswerState() }
    val fb = LocalFeedback.current
    Column(Modifier.fillMaxSize()) {
        LinearProgressIndicator(progress = { s.index.toFloat() / s.items.size }, modifier = Modifier.fillMaxWidth().padding(16.dp), trackColor = MaterialTheme.colorScheme.surfaceVariant)
        Column(Modifier.weight(1f).verticalScroll(rememberScrollState()).padding(20.dp), verticalArrangement = Arrangement.spacedBy(20.dp)) {
            ExerciseHeader(item.exercise, audio, autoPlay = false)
            MultipleChoice(item.exercise, answer, s.checked, s.index * 31 + 5)
        }
        Column(
            Modifier.fillMaxWidth()
                .background(if (!s.checked) MaterialTheme.colorScheme.surface else if (s.lastCorrect) fb.goodContainer else fb.badContainer)
                .padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            if (s.checked) {
                Text(if (s.lastCorrect) "Corect!" else "Nu chiar.", style = MaterialTheme.typography.titleLarge, color = if (s.lastCorrect) fb.good else fb.bad)
                Text(space.skipit.biblion.ui.common.mixed(item.exercise.why), fontFamily = Gentium, fontSize = gsp(19))
                Button(
                    onClick = vm::next,
                    colors = ButtonDefaults.buttonColors(containerColor = if (s.lastCorrect) fb.good else fb.bad),
                    modifier = Modifier.fillMaxWidth(),
                ) { Text("Continuă") }
            } else {
                Button(onClick = {
                    val ok = answer.evaluate()
                    if (sounds) audio.answerSound(ok)
                    vm.submit(ok)
                }, enabled = answer.ready, modifier = Modifier.fillMaxWidth().height(52.dp)) {
                    Text("Verifică", fontSize = 18.sp, textAlign = TextAlign.Center)
                }
            }
        }
    }
}
