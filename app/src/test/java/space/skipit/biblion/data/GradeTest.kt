package space.skipit.biblion.data

import org.junit.Assert.assertEquals
import org.junit.Test

class GradeTest {
    @Test
    fun gradeIsPercentTimesTenRoundedToHalf() {
        assertEquals(8.0, Grade.of(16, 20), 0.0)
        assertEquals(8.5, Grade.of(17, 20), 0.0)
        assertEquals(6.5, Grade.of(13, 20), 0.0)
        assertEquals(10.0, Grade.of(12, 12), 0.0)
        assertEquals(7.5, Grade.of(9, 12), 0.0) // 7,5 exact
        assertEquals(6.0, Grade.of(7, 12), 0.0) // 5,83 -> 6
    }

    @Test
    fun lowestGradeIsOne() {
        assertEquals(1.0, Grade.of(0, 20), 0.0)
        assertEquals(1.0, Grade.of(1, 20), 0.0)
        assertEquals(1.0, Grade.of(0, 0), 0.0)
    }

    @Test
    fun bestCorrectKeepsMaxOnlyForSameTest() {
        assertEquals(15, Grade.bestCorrect(oldCorrect = 15, oldTotal = 20, correct = 12, total = 20))
        assertEquals(18, Grade.bestCorrect(oldCorrect = 15, oldTotal = 20, correct = 18, total = 20))
        // testul s-a schimbat la o actualizare: nota veche nu se amesteca cu noul total
        assertEquals(9, Grade.bestCorrect(oldCorrect = 20, oldTotal = 24, correct = 9, total = 16))
        assertEquals(7, Grade.bestCorrect(oldCorrect = null, oldTotal = null, correct = 7, total = 16))
    }

    @Test
    fun labelUsesRomanianComma() {
        assertEquals("8", Grade.label(8.0))
        assertEquals("8,5", Grade.label(8.5))
        assertEquals("10", Grade.label(10.0))
    }

    @Test
    fun partsGroupExerciseKinds() {
        val parts = Grade.parts(
            listOf("read" to true, "letter" to false, "gr_ro" to true, "ro_gr" to false, "hear" to true,
                "listen_build" to true, "type" to false, "sentence" to true, "parse" to false),
        )
        assertEquals(
            listOf(
                Grade.Part("Citirea", 1, 2),
                Grade.Part("Sensul cuvintelor", 1, 2),
                Grade.Part("Ascultarea", 2, 2),
                Grade.Part("Scrisul", 0, 1),
                Grade.Part("Gramatica și propozițiile", 1, 2),
            ),
            parts,
        )
    }

    @Test
    fun partsWithoutExercisesAreLeftOut() {
        assertEquals(listOf(Grade.Part("Ascultarea", 1, 1)), Grade.parts(listOf("hear" to true)))
    }
}
