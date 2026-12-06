package space.skipit.biblion.ui.lesson

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import space.skipit.biblion.data.Exercise
import space.skipit.biblion.data.Lesson
import space.skipit.biblion.data.Repository
import kotlin.random.Random

enum class Phase { LOADING, THEORY, EXERCISES, DONE, EMPTY }

/** De unde vine un exercitiu: lectia si pozitia lui in lectie (pentru „Greselile mele”). */
data class Origin(val lessonId: String, val index: Int)

data class LessonState(
    val phase: Phase = Phase.LOADING,
    val lesson: Lesson? = null,
    val theoryIndex: Int = 0,
    /** Coada de exercitii: cele gresite se repeta o data, la final. */
    val queue: List<Int> = emptyList(),
    val position: Int = 0,
    val checked: Boolean = false,
    val lastCorrect: Boolean = false,
    val firstTryCorrect: Int = 0,
    val answeredOnce: Set<Int> = emptySet(),
    /** Raspunsul din prima la fiecare exercitiu (indicele lui): pentru partile testului. */
    val firstResults: Map<Int, Boolean> = emptyMap(),
    val passed: Boolean = true,
    val strict: Boolean = false,
    /** Cheie care se schimba la fiecare exercitiu nou (reseteaza starea UI). */
    val attempt: Int = 0,
    /** Runda curenta (0 = prima) si cate runde are lectia. */
    val round: Int = 0,
    val rounds: Int = 1,
    /** Lectia era deja terminata: runda e doar repetare. */
    val replay: Boolean = false,
    val roundSize: Int = 0,
    val sounds: Boolean = true,
    /** Sesiune „Greselile mele” (nu e o lectie din curs). */
    val practice: Boolean = false,
    val origins: List<Origin> = emptyList(),
) {
    val current: Exercise? get() = lesson?.exercises?.getOrNull(queue.getOrNull(position) ?: -1)
    val progress: Float get() = if (queue.isEmpty()) 0f else position.toFloat() / queue.size
}

/**
 * O lectie din curs (`lessonId`) sau, cu `mistakesPractice = true`, o sesiune facuta din
 * exercitiile gresite recent.
 */
class LessonViewModel(
    private val repo: Repository,
    private val lessonId: String,
    startWithExercises: Boolean,
    private val mistakesPractice: Boolean = false,
) : ViewModel() {
    private val _state = MutableStateFlow(LessonState())
    val state: StateFlow<LessonState> = _state.asStateFlow()

    init {
        viewModelScope.launch {
            val settings = repo.currentSettings()
            if (mistakesPractice) {
                val (lesson, origins) = withContext(Dispatchers.IO) { mistakesLesson() }
                if (lesson.exercises.isEmpty()) {
                    _state.value = LessonState(phase = Phase.EMPTY, practice = true)
                    return@launch
                }
                _state.value = LessonState(
                    phase = Phase.EXERCISES, lesson = lesson, queue = lesson.exercises.indices.toList(),
                    strict = settings.strictTyping, sounds = settings.sounds, roundSize = lesson.exercises.size,
                    practice = true, origins = origins,
                )
                return@launch
            }
            val lesson = withContext(Dispatchers.IO) { repo.content.lesson(lessonId) } ?: return@launch
            val progress = repo.progressOf(lessonId)
            val done = progress?.roundsDone ?: 0
            val replay = progress?.completed == true
            val round = done % maxOf(lesson.rounds, 1)
            // teoria se arata doar prima data; in rundele urmatoare se poate reciti din Gramatica
            val hasTheory = lesson.theory.isNotEmpty() && !startWithExercises && done == 0
            val queue = roundExercises(lesson, done)
            _state.value = LessonState(
                phase = if (hasTheory) Phase.THEORY else Phase.EXERCISES,
                lesson = lesson,
                queue = queue,
                strict = settings.strictTyping,
                sounds = settings.sounds,
                round = round,
                rounds = lesson.rounds,
                replay = replay,
                roundSize = queue.size,
                origins = lesson.exercises.indices.map { Origin(lesson.id, it) },
            )
            if (lesson.exercises.isEmpty() && !hasTheory) finish()
        }
    }

    /** Sesiunea „Greselile mele”: ultimele exercitii gresite, din lectiile lor. */
    private suspend fun mistakesLesson(): Pair<Lesson, List<Origin>> {
        val ms = repo.recentMistakes(MISTAKES_SESSION)
        val cache = mutableMapOf<String, Lesson?>()
        val ex = mutableListOf<Exercise>()
        val origins = mutableListOf<Origin>()
        for (m in ms) {
            val l = cache.getOrPut(m.lessonId) { repo.content.lesson(m.lessonId) } ?: continue
            val e = l.exercises.getOrNull(m.exIndex) ?: continue
            ex += e
            origins += Origin(m.lessonId, m.exIndex)
        }
        val order = ex.indices.shuffled()
        val lesson = Lesson(
            id = "mistakes", unit = "", title = "Greșelile mele", baseLevel = 0, theory = emptyList(),
            vocab = emptyList(), exercises = order.map { ex[it] }, reader = null, rounds = 1, perRound = ex.size,
        )
        return lesson to order.map { origins[it] }
    }

    /**
     * Exercitiile unei runde: o felie diferita din lectie la fiecare runda (in total,
     * dupa toate rundele, fiecare exercitiu apare cel putin o data), in ordine amestecata.
     */
    private fun roundExercises(lesson: Lesson, roundsDone: Int): List<Int> {
        val n = lesson.exercises.size
        if (n == 0) return emptyList()
        val per = lesson.perRound.coerceIn(1, n)
        // fiecare runda ia din fiecare treapta (recunoastere, producere, propozitii) cate o felie,
        // proportional; in runda, ordinea merge de la usor la greu (ca in Scripturial)
        val byStage = lesson.exercises.indices.groupBy { stage(lesson.exercises[it].kind) }.toSortedMap()
        val out = mutableListOf<Int>()
        for ((st, idx) in byStage) {
            val share = maxOf(1, Math.round(per * idx.size.toFloat() / n))
            val order = idx.shuffled(Random(lesson.id.hashCode() + st))
            val start = (roundsDone * share) % idx.size
            out += (0 until minOf(share, idx.size)).map { order[(start + it) % idx.size] }
                .shuffled(Random(lesson.id.hashCode() * 31 + roundsDone + st))
        }
        return out.distinct()
    }

    /** 0 = recunosti, 1 = produci, 2 = propozitii. */
    private fun stage(kind: String): Int = when (kind) {
        "sentence", "listen_build", "pic_yesno", "pic_what", "pic_where",
        "pic_whither", "pic_whoami", "pic_whatdo", "q_who", "q_whose", "q_howmany", "q_when" -> 2
        "ro_gr", "listen", "type", "pic_listen", "pic_article", "verb", "ending", "hear", "audio_letter" -> 1
        else -> 0
    }

    fun nextTheory() = _state.update {
        val l = it.lesson ?: return@update it
        if (it.theoryIndex + 1 < l.theory.size) it.copy(theoryIndex = it.theoryIndex + 1)
        else if (l.exercises.isEmpty()) { finish(); it } else it.copy(phase = Phase.EXERCISES)
    }

    fun prevTheory() = _state.update { if (it.theoryIndex > 0) it.copy(theoryIndex = it.theoryIndex - 1) else it }

    fun skipTheory() = _state.update { if (it.lesson?.exercises.isNullOrEmpty()) it else it.copy(phase = Phase.EXERCISES) }

    /** Apelat de interfata cand utilizatorul apasa „Verifica”. */
    fun submit(correct: Boolean) {
        val s = _state.value
        val idx = s.queue.getOrNull(s.position) ?: return
        val first = idx !in s.answeredOnce
        // greselile se tin minte (pentru „Greselile mele”); un raspuns corect le sterge
        s.origins.getOrNull(idx)?.let { o ->
            viewModelScope.launch {
                if (!correct) repo.recordMistake(o.lessonId, o.index)
                else if (first) repo.clearMistake(o.lessonId, o.index)
            }
        }
        var queue = s.queue
        // greseala: exercitiul revine la final, pana iese corect (de cel mult 3 ori, ca sa nu blocheze lectia)
        if (!correct && s.queue.count { it == idx } <= 3) queue = queue + idx
        _state.value = s.copy(
            checked = true,
            lastCorrect = correct,
            firstTryCorrect = s.firstTryCorrect + if (correct && first) 1 else 0,
            answeredOnce = s.answeredOnce + idx,
            firstResults = if (first) s.firstResults + (idx to correct) else s.firstResults,
            queue = queue,
        )
    }

    fun next() {
        val s = _state.value
        if (s.position + 1 >= s.queue.size) finish()
        else _state.value = s.copy(position = s.position + 1, checked = false, attempt = s.attempt + 1)
    }

    private fun finish() {
        val s = _state.value
        val lesson = s.lesson ?: return
        viewModelScope.launch {
            if (s.practice) {
                _state.update { it.copy(phase = Phase.DONE) }
            } else {
                val r = repo.completeRound(lesson, s.firstTryCorrect, s.roundSize)
                _state.update { it.copy(phase = Phase.DONE, passed = r.passed) }
            }
        }
    }

    companion object {
        const val MISTAKES_SESSION = 15
    }
}
