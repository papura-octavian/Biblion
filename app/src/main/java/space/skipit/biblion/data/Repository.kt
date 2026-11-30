package space.skipit.biblion.data

import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.first
import java.time.LocalDate

fun today(): Long = LocalDate.now().toEpochDay()

/**
 * Logica de progres: lectii terminate, XP, serie de zile si repetitie spatiata.
 * Totul ramane local pe telefon.
 */
class Repository(
    val content: ContentDb,
    private val user: UserDb,
    val settings: SettingsStore,
) {
    val units: List<UnitInfo> by lazy { content.units() }
    val lessons: List<LessonMeta> by lazy { content.lessons() }
    val vocab: List<Pair<String, String>> by lazy { content.vocab() }

    val progress: Flow<List<LessonProgress>> = user.progress().all()
    val cards: Flow<List<SrsCard>> = user.srs().all()

    suspend fun progressOf(id: String): LessonProgress? = user.progress().get(id)

    /**
     * Termina o runda dintr-o lectie: salveaza scorul, adauga XP, actualizeaza seria si
     * (dupa prima runda) pune cuvintele noi in repetitia spatiata. Lectia devine
     * „terminata” cand s-au facut toate rundele. Intoarce XP-ul castigat.
     */
    suspend fun completeRound(lesson: Lesson, correct: Int, total: Int): Int {
        val old = user.progress().get(lesson.id)
        val rounds = (old?.roundsDone ?: 0) + 1
        val nowCompleted = rounds >= lesson.rounds
        val firstCompletion = nowCompleted && old?.completed != true
        user.progress().upsert(
            LessonProgress(
                lessonId = lesson.id,
                completed = nowCompleted || old?.completed == true,
                bestCorrect = maxOf(correct, old?.bestCorrect ?: 0),
                total = total,
                completedAt = System.currentTimeMillis(),
                roundsDone = rounds,
            ),
        )
        val xp = correct * XP_PER_CORRECT + if (firstCompletion) XP_LESSON_BONUS else 0
        settings.recordActivity(xp, today())
        val t = today()
        for (k in lesson.vocab) {
            if (user.srs().get(k) == null) user.srs().upsert(SrsCard(k, box = 1, dueDay = t + 1, reviews = 0, correct = 0))
        }
        return xp
    }

    /**
     * Onboarding: lectiile de baza pentru nivelul ales devin terminate (deblocate,
     * dar pot fi refacute). Nu se acorda XP pentru ele.
     */
    suspend fun applyLevel(level: Int) {
        settings.setLevel(level)
        if (level <= Level.BEGINNER) return
        val done = lessons.filter { it.baseLevel in 1..level }
        user.progress().upsertAll(done.map { LessonProgress(it.id, completed = true, bestCorrect = 0, total = 0, completedAt = 0, roundsDone = 99) })
    }

    suspend fun dueCards(): List<SrsCard> = user.srs().due(today())

    suspend fun allCards(): List<SrsCard> = user.srs().allNow()

    /** Leitner: raspuns corect -> cutia urmatoare; gresit -> inapoi in cutia 1. */
    suspend fun review(key: String, correct: Boolean) {
        val c = user.srs().get(key) ?: return
        val t = today()
        val box = if (correct) minOf(c.box + 1, MAX_BOX) else 1
        val due = if (correct) t + INTERVALS[box - 1] else t
        user.srs().upsert(c.copy(box = box, dueDay = due, reviews = c.reviews + 1, correct = c.correct + if (correct) 1 else 0))
    }

    suspend fun recordReview(correct: Int) {
        if (correct > 0) settings.recordActivity(correct * XP_PER_REVIEW, today())
    }

    suspend fun resetAll() {
        user.progress().clear()
        user.srs().clear()
        settings.resetProgress()
    }

    suspend fun currentSettings() = settings.settings.first()

    companion object {
        const val XP_PER_CORRECT = 2
        const val XP_LESSON_BONUS = 10
        const val XP_PER_REVIEW = 1
        const val MAX_BOX = 5
        /** Zile pana la urmatoarea repetare, pentru cutiile 1..5. */
        val INTERVALS = longArrayOf(1, 2, 4, 8, 16)
    }
}
