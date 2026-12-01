package space.skipit.biblion.data

import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.first
import org.json.JSONArray
import org.json.JSONObject
import java.time.LocalDate

fun today(): Long = LocalDate.now().toEpochDay()

/** Rezultatul unei runde: XP-ul castigat si, la teste, daca a fost trecut. */
data class RoundResult(val xp: Int, val passed: Boolean = true)

/**
 * Logica de progres: lectii terminate, XP, serie de zile, repetitie spatiata,
 * exercitii gresite si backup in fisier. Totul ramane local pe telefon.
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
    val mistakes: Flow<List<Mistake>> = user.mistakes().all()

    suspend fun progressOf(id: String): LessonProgress? = user.progress().get(id)

    /**
     * Termina o runda dintr-o lectie: salveaza scorul, adauga XP, actualizeaza seria si
     * (dupa prima runda) pune cuvintele noi in repetitia spatiata. Lectia devine
     * „terminata” cand s-au facut toate rundele. Un test final se considera trecut doar
     * cu scorul minim (ex. 80%); altfel nu se marcheaza si poate fi reluat.
     */
    suspend fun completeRound(lesson: Lesson, correct: Int, total: Int): RoundResult {
        val old = user.progress().get(lesson.id)
        val passed = !lesson.isTest || (total > 0 && correct.toDouble() / total >= lesson.pass)
        val rounds = (old?.roundsDone ?: 0) + if (passed) 1 else 0
        val nowCompleted = passed && rounds >= lesson.rounds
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
        return RoundResult(xp, passed)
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

    // ------------------------------------------------------------ greseli
    suspend fun recordMistake(lessonId: String, exIndex: Int) =
        user.mistakes().upsert(Mistake(lessonId, exIndex, System.currentTimeMillis()))

    suspend fun clearMistake(lessonId: String, exIndex: Int) = user.mistakes().delete(lessonId, exIndex)

    suspend fun recentMistakes(limit: Int): List<Mistake> = user.mistakes().recent(limit)

    // ------------------------------------------------------------ repetitie spatiata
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
        user.mistakes().clear()
        settings.resetProgress()
    }

    suspend fun currentSettings() = settings.settings.first()

    // ------------------------------------------------------------ backup in fisier
    /** Tot progresul, ca JSON (lectii, recapitulare, greseli, setari si XP). */
    suspend fun exportBackup(): String {
        val o = JSONObject()
        o.put("app", "Biblion")
        o.put("format", 1)
        o.put("exportedAt", System.currentTimeMillis())
        o.put("progress", JSONArray().apply {
            user.progress().allNow().forEach {
                put(JSONObject().put("lessonId", it.lessonId).put("completed", it.completed)
                    .put("bestCorrect", it.bestCorrect).put("total", it.total)
                    .put("completedAt", it.completedAt).put("roundsDone", it.roundsDone))
            }
        })
        o.put("srs", JSONArray().apply {
            user.srs().allNow().forEach {
                put(JSONObject().put("key", it.key).put("box", it.box).put("dueDay", it.dueDay)
                    .put("reviews", it.reviews).put("correct", it.correct))
            }
        })
        o.put("mistakes", JSONArray().apply {
            user.mistakes().allNow().forEach {
                put(JSONObject().put("lessonId", it.lessonId).put("exIndex", it.exIndex).put("at", it.at))
            }
        })
        o.put("settings", JSONObject(settings.exportMap()))
        return o.toString(1)
    }

    /** Inlocuieste progresul de pe telefon cu cel din backup. Arunca exceptie daca fisierul nu e valid. */
    suspend fun importBackup(json: String) {
        val o = JSONObject(json)
        require(o.optString("app") == "Biblion") { "Fișierul nu este un backup Biblion." }
        val progress = o.getJSONArray("progress").let { a ->
            (0 until a.length()).map { i ->
                val p = a.getJSONObject(i)
                LessonProgress(p.getString("lessonId"), p.getBoolean("completed"), p.optInt("bestCorrect"),
                    p.optInt("total"), p.optLong("completedAt"), p.optInt("roundsDone"))
            }
        }
        val srs = o.getJSONArray("srs").let { a ->
            (0 until a.length()).map { i ->
                val c = a.getJSONObject(i)
                SrsCard(c.getString("key"), c.getInt("box"), c.getLong("dueDay"), c.optInt("reviews"), c.optInt("correct"))
            }
        }
        val mistakes = o.optJSONArray("mistakes")?.let { a ->
            (0 until a.length()).map { i ->
                val m = a.getJSONObject(i)
                Mistake(m.getString("lessonId"), m.getInt("exIndex"), m.optLong("at"))
            }
        } ?: emptyList()
        val s = o.getJSONObject("settings")
        val map = s.keys().asSequence().associateWith { s.get(it) }
        user.progress().clear()
        user.srs().clear()
        user.mistakes().clear()
        user.progress().upsertAll(progress)
        srs.forEach { user.srs().upsert(it) }
        mistakes.forEach { user.mistakes().upsert(it) }
        settings.importMap(map)
    }

    companion object {
        const val XP_PER_CORRECT = 2
        const val XP_LESSON_BONUS = 10
        const val XP_PER_REVIEW = 1
        const val MAX_BOX = 5
        /** Zile pana la urmatoarea repetare, pentru cutiile 1..5. */
        val INTERVALS = longArrayOf(1, 2, 4, 8, 16)
    }
}
