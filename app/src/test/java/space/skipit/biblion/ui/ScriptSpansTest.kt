package space.skipit.biblion.ui

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.style.TextDirection
import space.skipit.biblion.ui.common.scriptRuns
import space.skipit.biblion.ui.common.withScript

/** Bucatile ebraice dintr-un text romanesc (teorie, „de ce”, randul de jos) primesc fontul ebraic. */
class ScriptSpansTest {
    @Test fun letterWithDagesh() = assertEquals(listOf(0..1), scriptRuns("בּ se citește b"))

    @Test fun noHebrew() = assertTrue(scriptRuns("fără ebraică").isEmpty())

    @Test fun twoRuns() = assertEquals(2, scriptRuns("א și ב").size)

    /** Un cuvant cu maqaf ramane o singura bucata; spatiul dintre doua cuvinte ebraice le tine impreuna. */
    @Test fun twoWordsOneRun() = assertEquals(listOf(5..15), scriptRuns("Gen: אֵת הָאָרֶץ"))

    @Test fun phraseStaysTogether() = assertEquals(listOf(4..13), scriptRuns("ex. אֶת־יְהוָה."))

    /** Cercul pe care se arata un semn („◌ַ”) e in aceeasi bucata cu semnul, ca vocala sa stea sub el. */
    @Test fun dottedCircleJoinsMark() = assertEquals(listOf(0..1), scriptRuns("◌ַ = a"))

    /** Un ◌ singur nu e ebraica. */
    @Test fun lonelyCircleIsNotHebrew() = assertTrue(scriptRuns("◌ x").isEmpty())

    /** Textul romanesc care incepe cu ebraica ramane de la stanga la dreapta (ordinea cuvintelor romanesti). */
    @Test fun mixedTextIsLtr() {
        val a = withScript("בְּ se citește be", FontFamily.Serif)
        assertEquals(1, a.paragraphStyles.size)
        assertEquals(TextDirection.Ltr, a.paragraphStyles[0].item.textDirection)
    }
}
