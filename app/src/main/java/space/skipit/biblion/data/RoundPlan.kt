package space.skipit.biblion.data

import kotlin.random.Random

/** Ce exercitii are o runda dintr-o lectie si cate dintre ele se noteaza. */
object RoundPlan {
    /**
     * Indicii exercitiilor rundei. Parcursul (`flow`) se face intreg, in ordinea lui, cu tot cu panouri.
     * Celelalte lectii iau la fiecare runda o felie diferita (dupa toate rundele, fiecare exercitiu
     * apare cel putin o data), de la usor la greu.
     */
    fun indices(lesson: Lesson, roundsDone: Int): List<Int> {
        val n = lesson.exercises.size
        if (n == 0) return emptyList()
        if (lesson.flow) return lesson.exercises.indices.toList()
        val per = lesson.perRound.coerceIn(1, n)
        // fiecare runda ia din fiecare treapta (recunoastere, producere, propozitii) cate o felie,
        // proportional; in runda, ordinea merge de la usor la greu (ca in Scripturial)
        val byStage = lesson.exercises.indices.filter { !lesson.exercises[it].isCard }
            .groupBy { stage(lesson.exercises[it].kind) }.toSortedMap()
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

    /** Cate exercitii din runda se noteaza (panourile nu). */
    fun graded(lesson: Lesson, queue: List<Int>): Int = queue.count { lesson.exercises.getOrNull(it)?.isCard == false }

    /** 0 = recunosti, 1 = produci, 2 = propozitii. */
    private fun stage(kind: String): Int = when (kind) {
        "sentence", "listen_build", "pic_yesno", "pic_what", "pic_where",
        "pic_whither", "pic_whoami", "pic_whatdo", "q_who", "q_whose", "q_howmany", "q_when" -> 2
        "ro_gr", "listen", "type", "pic_listen", "pic_article", "verb", "ending", "hear", "audio_letter" -> 1
        else -> 0
    }
}
