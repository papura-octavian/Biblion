package space.skipit.biblion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class RoundPlanTest {
    private fun ex(kind: String) = Exercise(
        kind = kind, type = if (kind == "card") "card" else "mc", question = "", greek = "", sub = "", audio = null,
        why = "", options = emptyList(), answerIndex = 0, greekOptions = false, fixedOrder = false, pairs = emptyList(),
        greekRight = false, answer = "", alternatives = emptyList(), tokens = emptyList(), answers = emptyList(),
        greekTokens = false, lemma = null, meaning = "", feedback = null,
    )

    private fun lesson(kinds: List<String>, flow: Boolean, perRound: Int = 2, rounds: Int = 2) = Lesson(
        id = "l", unit = "u", title = "t", baseLevel = 0, theory = emptyList(), vocab = emptyList(),
        exercises = kinds.map(::ex), reader = null, rounds = rounds, perRound = perRound, flow = flow,
    )

    @Test
    fun flowKeepsCompilerOrderWithPanels() {
        val l = lesson(listOf("card", "gr_ro", "card", "ro_gr", "sentence"), flow = true, perRound = 5, rounds = 1)
        assertEquals(listOf(0, 1, 2, 3, 4), RoundPlan.indices(l, 0))
        assertEquals(listOf(0, 1, 2, 3, 4), RoundPlan.indices(l, 3)) // si la repetare
    }

    @Test
    fun panelsAreNotGraded() {
        val l = lesson(listOf("card", "gr_ro", "card", "ro_gr", "sentence"), flow = true, perRound = 5, rounds = 1)
        assertEquals(3, RoundPlan.graded(l, RoundPlan.indices(l, 0)))
        assertTrue(l.exercises[0].isCard)
    }

    @Test
    fun classicLessonTakesASliceEachRound() {
        val l = lesson(listOf("gr_ro", "gr_ro", "ro_gr", "ro_gr"), flow = false, perRound = 2)
        val first = RoundPlan.indices(l, 0)
        val second = RoundPlan.indices(l, 1)
        assertEquals(2, first.size)
        assertEquals((0..3).toSet(), (first + second).toSet())
    }
}
