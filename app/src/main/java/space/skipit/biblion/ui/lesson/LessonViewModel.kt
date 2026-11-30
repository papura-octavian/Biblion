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

enum class Phase { LOADING, THEORY, EXERCISES, DONE }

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
    val xpEarned: Int = 0,
    val strict: Boolean = false,
    /** Cheie care se schimba la fiecare exercitiu nou (reseteaza starea UI). */
    val attempt: Int = 0,
) {
    val current: Exercise? get() = lesson?.exercises?.getOrNull(queue.getOrNull(position) ?: -1)
    val progress: Float get() = if (queue.isEmpty()) 0f else position.toFloat() / queue.size
}

class LessonViewModel(private val repo: Repository, private val lessonId: String, startWithExercises: Boolean) : ViewModel() {
    private val _state = MutableStateFlow(LessonState())
    val state: StateFlow<LessonState> = _state.asStateFlow()

    init {
        viewModelScope.launch {
            val lesson = withContext(Dispatchers.IO) { repo.content.lesson(lessonId) }
            val strict = repo.currentSettings().strictTyping
            if (lesson == null) return@launch
            val hasTheory = lesson.theory.isNotEmpty() && !startWithExercises
            _state.value = LessonState(
                phase = if (hasTheory) Phase.THEORY else Phase.EXERCISES,
                lesson = lesson,
                queue = lesson.exercises.indices.toList(),
                strict = strict,
            )
            if (lesson.exercises.isEmpty() && !hasTheory) finish()
        }
    }

    fun nextTheory() = _state.update {
        val l = it.lesson ?: return@update it
        if (it.theoryIndex + 1 < l.theory.size) it.copy(theoryIndex = it.theoryIndex + 1)
        else if (l.exercises.isEmpty()) { finish(); it } else it.copy(phase = Phase.EXERCISES)
    }

    fun prevTheory() = _state.update { if (it.theoryIndex > 0) it.copy(theoryIndex = it.theoryIndex - 1) else it }

    fun skipTheory() = _state.update { if (it.lesson?.exercises.isNullOrEmpty()) it else it.copy(phase = Phase.EXERCISES) }

    /** Apelat de interfata cand utilizatorul apasa „Verifica”. */
    fun submit(correct: Boolean) = _state.update { s ->
        val idx = s.queue.getOrNull(s.position) ?: return@update s
        val first = idx !in s.answeredOnce
        var queue = s.queue
        if (!correct && first) queue = queue + idx  // se repeta la final
        s.copy(
            checked = true,
            lastCorrect = correct,
            firstTryCorrect = s.firstTryCorrect + if (correct && first) 1 else 0,
            answeredOnce = s.answeredOnce + idx,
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
            val xp = repo.completeLesson(lesson, s.firstTryCorrect, lesson.exercises.size)
            _state.update { it.copy(phase = Phase.DONE, xpEarned = xp) }
        }
    }
}
