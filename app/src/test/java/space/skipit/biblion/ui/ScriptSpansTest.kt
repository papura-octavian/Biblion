package space.skipit.biblion.ui

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import space.skipit.biblion.ui.common.scriptRuns

/** Bucatile ebraice dintr-un text romanesc (teorie, „de ce”, randul de jos) primesc fontul ebraic. */
class ScriptSpansTest {
    @Test fun letterWithDagesh() = assertEquals(listOf(0..1), scriptRuns("בּ se citește b"))

    @Test fun noHebrew() = assertTrue(scriptRuns("fără ebraică").isEmpty())

    @Test fun twoRuns() = assertEquals(2, scriptRuns("א și ב").size)

    /** Un cuvant cu maqaf ramane o singura bucata; spatiul dintre doua cuvinte ebraice le tine impreuna. */
    @Test fun twoWordsOneRun() = assertEquals(listOf(5..15), scriptRuns("Gen: אֵת הָאָרֶץ"))

    @Test fun phraseStaysTogether() = assertEquals(listOf(4..13), scriptRuns("ex. אֶת־יְהוָה."))
}
