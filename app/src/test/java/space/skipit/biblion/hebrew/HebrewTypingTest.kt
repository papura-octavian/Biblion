package space.skipit.biblion.hebrew

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

/** Verificarea raspunsurilor scrise in ebraica (tastatura din aplicatie nu are formele finale). */
class HebrewTypingTest {
    @Test fun typedWithoutFinalsMatches() = assertTrue(Hebrew.matches("שלומ", "שָׁלוֹם", false))

    @Test fun vowelsIgnoredInNormalMode() = assertTrue(Hebrew.matches("שָׁלוֹם", "שָׁלוֹם", false))

    @Test fun strictNeedsVowels() {
        assertFalse(Hebrew.matches("שלום", "שָׁלוֹם", true))
        assertTrue(Hebrew.matches("שָׁלוֹם", "שָׁלוֹם", true))
    }

    @Test fun wrongLetterFails() = assertFalse(Hebrew.matches("סלום", "שָׁלוֹם", false))

    @Test fun finalsOnDisplay() = assertEquals("מלך ארץ", Hebrew.withFinals("מלכ ארצ"))

    /** Semnele se pot apasa in orice ordine (ש, apoi qamaț, apoi punctul); meteg-ul si accentele nu conteaza. */
    @Test fun strictIgnoresMarkOrderAndMeteg() {
        assertTrue(Hebrew.matches("שָׁלוֹם", "שָׁלוֹם", true))
        assertTrue(Hebrew.matches("הָאָרֶץ", "הָֽאָ֫רֶץ", true))
    }

    @Test fun strictShinDotCounts() = assertFalse(Hebrew.matches("שָׂלוֹם", "שָׁלוֹם", true))

    @Test fun maqafIsASpace() = assertEquals("את יהוה", Hebrew.consonants("אֶת־יְהוָה"))

    /** Dupa „spațiu” si ⌫, o litera finala ajunsa in mijlocul cuvantului redevine obisnuita. */
    @Test fun finalInsideWordBecomesPlain() = assertEquals("מלכים", Hebrew.withFinals("מלךים"))
}
