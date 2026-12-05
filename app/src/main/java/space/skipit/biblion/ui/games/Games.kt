package space.skipit.biblion.ui.games

import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.ui.draw.clip
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Close
import androidx.compose.material3.Button
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.key
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.lifecycle.ViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import space.skipit.biblion.audio.AudioPlayer
import space.skipit.biblion.data.LemmaInfo
import space.skipit.biblion.data.Repository
import space.skipit.biblion.ui.lesson.OptionCard
import space.skipit.biblion.ui.lesson.SpeakerButton
import space.skipit.biblion.ui.theme.Gentium
import space.skipit.biblion.ui.theme.fontOf
import space.skipit.biblion.ui.common.LocalLanguage
import space.skipit.biblion.data.Language
import space.skipit.biblion.ui.theme.LocalFeedback
import space.skipit.biblion.ui.theme.gsp

/** Cuvintele pe care utilizatorul le-a intalnit deja (din lectiile facute). */
private suspend fun learnedLemmas(repo: Repository): List<LemmaInfo> = withContext(Dispatchers.IO) {
    val keys = repo.allCards().map { it.key }
    repo.content.lemmas(keys).values.toList()
}

@Composable
private fun GameFrame(title: String, onClose: () -> Unit, content: @Composable () -> Unit) {
    Column(Modifier.fillMaxSize().statusBarsPadding().navigationBarsPadding()) {
        Row(Modifier.fillMaxWidth().padding(8.dp), verticalAlignment = Alignment.CenterVertically) {
            IconButton(onClick = onClose) { Icon(Icons.Default.Close, contentDescription = "Închide") }
            Text(title, style = MaterialTheme.typography.titleMedium)
        }
        content()
    }
}

@Composable
private fun NotEnoughWords(onClose: () -> Unit) {
    Column(Modifier.fillMaxSize().padding(24.dp), horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.Center) {
        Text("Încă nu ai destule cuvinte", style = MaterialTheme.typography.headlineSmall, textAlign = TextAlign.Center)
        Text(
            if (LocalLanguage.current == Language.HE) "Cuvintele apar aici după primele lecții."
            else "Cuvintele apar aici după lecțiile cu vocabular (de la „Primele cuvinte” încolo).",
            textAlign = TextAlign.Center, color = MaterialTheme.colorScheme.onSurfaceVariant, modifier = Modifier.padding(top = 8.dp))
        Spacer(Modifier.height(24.dp))
        OutlinedButton(onClick = onClose) { Text("Înapoi") }
    }
}

// ================================================================ cartonase

data class CardsState(
    val loading: Boolean = true,
    val deck: List<LemmaInfo> = emptyList(),
    val index: Int = 0,
    val flipped: Boolean = false,
    val known: Int = 0,
    val done: Boolean = false,
)

class FlashcardsViewModel(private val repo: Repository) : ViewModel() {
    private val _s = MutableStateFlow(CardsState())
    val state: StateFlow<CardsState> = _s.asStateFlow()

    init {
        viewModelScope.launch {
            val deck = learnedLemmas(repo).shuffled().take(DECK)
            _s.value = CardsState(loading = false, deck = deck)
        }
    }

    fun flip() = _s.update { it.copy(flipped = !it.flipped) }

    fun answer(knew: Boolean) = _s.update {
        val next = it.index + 1
        it.copy(index = next, flipped = false, known = it.known + if (knew) 1 else 0, done = next >= it.deck.size)
    }

    fun restart() = viewModelScope.launch { _s.value = CardsState(loading = false, deck = learnedLemmas(repo).shuffled().take(DECK)) }

    companion object { const val DECK = 20 }
}

@Composable
fun FlashcardsScreen(vm: FlashcardsViewModel, audio: AudioPlayer, onClose: () -> Unit) {
    val s by vm.state.collectAsStateWithLifecycle()
    GameFrame("Cartonașe", onClose) {
        when {
            s.loading -> Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) { CircularProgressIndicator() }
            s.deck.isEmpty() -> NotEnoughWords(onClose)
            s.done -> Column(Modifier.fillMaxSize().padding(24.dp), horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.Center) {
                Text("Gata!", style = MaterialTheme.typography.headlineMedium, fontWeight = FontWeight.Bold)
                Text("Ai știut ${s.known} din ${s.deck.size}.", style = MaterialTheme.typography.titleMedium)
                Spacer(Modifier.height(24.dp))
                Button(onClick = { vm.restart() }, modifier = Modifier.fillMaxWidth()) { Text("Încă un pachet") }
                Spacer(Modifier.height(8.dp))
                OutlinedButton(onClick = onClose, modifier = Modifier.fillMaxWidth()) { Text("Înapoi") }
            }
            else -> {
                val card = s.deck[s.index]
                // starea animatiei e legata de cartonas: cartonasul urmator apare direct pe fata,
                // fara intoarcere (altfel se vedea o clipa raspunsul lui pe spate)
                val rotation by key(s.index) { animateFloatAsState(if (s.flipped) 180f else 0f, tween(350), label = "flip") }
                LaunchedEffect(s.flipped, s.index) { if (s.flipped) audio.play(card.audio) }
                Column(Modifier.fillMaxSize().padding(20.dp), verticalArrangement = Arrangement.spacedBy(16.dp)) {
                    LinearProgressIndicator(progress = { s.index.toFloat() / s.deck.size }, modifier = Modifier.fillMaxWidth(),
                        trackColor = MaterialTheme.colorScheme.surfaceVariant)
                    Surface(
                        onClick = { vm.flip() },
                        shape = RoundedCornerShape(24.dp),
                        color = if (rotation <= 90f) MaterialTheme.colorScheme.primaryContainer else MaterialTheme.colorScheme.secondaryContainer,
                        tonalElevation = 2.dp,
                        modifier = Modifier.fillMaxWidth().heightIn(min = 320.dp).weight(1f)
                            .graphicsLayer { rotationY = rotation; cameraDistance = 12 * density },
                    ) {
                        Box(contentAlignment = Alignment.Center, modifier = Modifier.padding(24.dp)
                            .graphicsLayer { rotationY = if (rotation > 90f) 180f else 0f }) {
                            if (rotation <= 90f) {
                                Column(horizontalAlignment = Alignment.CenterHorizontally) {
                                    Text(card.lemma, fontFamily = fontOf(LocalLanguage.current), fontSize = gsp(48), textAlign = TextAlign.Center)
                                    Text("atinge ca să întorci", style = MaterialTheme.typography.bodySmall,
                                        color = MaterialTheme.colorScheme.onSurfaceVariant, modifier = Modifier.padding(top = 16.dp))
                                }
                            } else {
                                Column(horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.spacedBy(8.dp)) {
                                    val ctx = androidx.compose.ui.platform.LocalContext.current
                                    val img = "${card.key}.webp"
                                    if (space.skipit.biblion.ui.common.WordImages.has(ctx, img)) {
                                        space.skipit.biblion.ui.common.AssetImage(
                                            img, Modifier.fillMaxWidth().aspectRatio(4f / 3f)
                                                .clip(RoundedCornerShape(16.dp)),
                                        )
                                    }
                                    Text(card.lemma, fontFamily = fontOf(LocalLanguage.current), fontSize = gsp(30))
                                    Text(card.pron, style = MaterialTheme.typography.titleMedium, color = MaterialTheme.colorScheme.primary)
                                    Text(card.gloss, fontFamily = Gentium, fontSize = gsp(26), textAlign = TextAlign.Center)
                                    SpeakerButton(audio, card.audio)
                                }
                            }
                        }
                    }
                    if (s.flipped) {
                        Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                            OutlinedButton(onClick = { vm.answer(false) }, modifier = Modifier.weight(1f).height(52.dp)) { Text("Încă nu") }
                            Button(onClick = { vm.answer(true) }, modifier = Modifier.weight(1f).height(52.dp)) { Text("Știam") }
                        }
                    } else {
                        Button(onClick = { vm.flip() }, modifier = Modifier.fillMaxWidth().height(52.dp)) { Text("Întoarce") }
                    }
                }
            }
        }
    }
}

// ================================================================ asculta repede

data class QuickState(
    val loading: Boolean = true,
    val pool: List<LemmaInfo> = emptyList(),
    val running: Boolean = false,
    val finished: Boolean = false,
    val secondsLeft: Int = QuickListenViewModel.SECONDS,
    val target: LemmaInfo? = null,
    val options: List<LemmaInfo> = emptyList(),
    val picked: Int = -1,
    val score: Int = 0,
    val wrong: Int = 0,
    val best: Int = 0,
    val newRecord: Boolean = false,
)

class QuickListenViewModel(private val repo: Repository, private val audio: AudioPlayer) : ViewModel() {
    private val _s = MutableStateFlow(QuickState())
    val state: StateFlow<QuickState> = _s.asStateFlow()
    private var sounds = true

    init {
        viewModelScope.launch {
            val pool = learnedLemmas(repo).filter { audio.has(it.audio) }
            val st = repo.currentSettings()
            sounds = st.sounds
            _s.value = QuickState(loading = false, pool = pool, best = st.bestQuickOf(repo.language))
        }
    }

    fun start() {
        _s.update { it.copy(running = true, finished = false, score = 0, wrong = 0, secondsLeft = SECONDS, newRecord = false) }
        nextQuestion()
        viewModelScope.launch {
            while (_s.value.secondsLeft > 0 && _s.value.running) {
                delay(1000)
                _s.update { it.copy(secondsLeft = it.secondsLeft - 1) }
            }
            val score = _s.value.score
            val record = score > _s.value.best
            repo.settings.setBestQuick(repo.language, score)
            _s.update { it.copy(running = false, finished = true, best = maxOf(it.best, score), newRecord = record) }
        }
    }

    private fun nextQuestion() {
        val pool = _s.value.pool
        val target = pool.random()
        val opts = (pool.filter { it.key != target.key && it.gloss != target.gloss }.shuffled().take(3) + target).shuffled()
        _s.update { it.copy(target = target, options = opts, picked = -1) }
        audio.play(target.audio)
    }

    fun replay() = audio.play(_s.value.target?.audio)

    fun pick(i: Int) {
        val s = _s.value
        if (!s.running || s.picked >= 0) return
        val ok = s.options[i].key == s.target?.key
        if (sounds) audio.answerSound(ok)
        _s.update { it.copy(picked = i, score = it.score + if (ok) 1 else 0, wrong = it.wrong + if (ok) 0 else 1) }
        viewModelScope.launch {
            delay(if (ok) 450 else 1100)
            if (_s.value.running) nextQuestion()
        }
    }

    companion object { const val SECONDS = 60 }
}

@Composable
fun QuickListenScreen(vm: QuickListenViewModel, onClose: () -> Unit) {
    val s by vm.state.collectAsStateWithLifecycle()
    val fb = LocalFeedback.current
    GameFrame("Ascultă repede", onClose) {
        when {
            s.loading -> Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) { CircularProgressIndicator() }
            s.pool.size < 4 -> NotEnoughWords(onClose)
            !s.running -> Column(Modifier.fillMaxSize().padding(24.dp), horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.Center) {
                if (s.finished) {
                    Text(if (s.newRecord) "Record nou!" else "Timpul a expirat", style = MaterialTheme.typography.headlineMedium,
                        fontWeight = FontWeight.Bold)
                    Text("${s.score} corecte, ${s.wrong} greșite", style = MaterialTheme.typography.titleMedium)
                } else {
                    Text("60 de secunde", style = MaterialTheme.typography.headlineMedium, fontWeight = FontWeight.Bold)
                    Text("Auzi un cuvânt și alegi cum se scrie. Câte poți în 60 de secunde?",
                        textAlign = TextAlign.Center, modifier = Modifier.padding(top = 8.dp))
                }
                Text("Recordul tău: ${s.best}", color = MaterialTheme.colorScheme.primary, modifier = Modifier.padding(top = 12.dp))
                Spacer(Modifier.height(24.dp))
                Button(onClick = { vm.start() }, modifier = Modifier.fillMaxWidth().height(52.dp)) {
                    Text(if (s.finished) "Încă o dată" else "Start")
                }
            }
            else -> Column(Modifier.fillMaxSize().padding(20.dp), verticalArrangement = Arrangement.spacedBy(14.dp)) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text("${s.secondsLeft} s", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold,
                        color = if (s.secondsLeft <= 10) fb.bad else MaterialTheme.colorScheme.onSurface)
                    Spacer(Modifier.weight(1f))
                    Text("Corecte: ${s.score}", style = MaterialTheme.typography.titleMedium)
                }
                LinearProgressIndicator(progress = { s.secondsLeft / QuickListenViewModel.SECONDS.toFloat() },
                    modifier = Modifier.fillMaxWidth(), trackColor = MaterialTheme.colorScheme.surfaceVariant)
                Box(Modifier.fillMaxWidth(), contentAlignment = Alignment.Center) {
                    Surface(onClick = { vm.replay() }, shape = RoundedCornerShape(50), color = MaterialTheme.colorScheme.secondaryContainer) {
                        Text("🔊  Ascultă din nou", modifier = Modifier.padding(horizontal = 20.dp, vertical = 12.dp))
                    }
                }
                s.options.forEachIndexed { i, o ->
                    val color = when {
                        s.picked < 0 -> MaterialTheme.colorScheme.surface
                        o.key == s.target?.key -> fb.goodContainer
                        i == s.picked -> fb.badContainer
                        else -> MaterialTheme.colorScheme.surface
                    }
                    OptionCard(o.lemma, greek = true, color = color, emphasized = i == s.picked) { vm.pick(i) }
                }
                if (s.picked >= 0) {
                    s.target?.let { t ->
                        Text(space.skipit.biblion.ui.common.mixed("${t.lemma} (${t.pron}) = ${t.gloss}"), fontFamily = Gentium, fontSize = gsp(18),
                            textAlign = TextAlign.Center, modifier = Modifier.fillMaxWidth())
                    }
                }
            }
        }
    }
}
