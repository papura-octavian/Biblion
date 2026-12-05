package space.skipit.biblion.hebrew

import org.junit.Assert.assertEquals
import org.junit.Test

/** Aceleasi cazuri ca tools/tests/test_hebrew.py (impartirea facuta la build trebuie sa fie aceeasi). */
class HebrewTest {
    @Test fun splitPrefixesOne() = assertEquals(listOf("בְּ", "רֵאשִׁית"), Hebrew.splitPrefixes("בְּרֵאשִׁית", "b"))
    @Test fun splitPrefixesArticle() = assertEquals(listOf("הַ", "שָּׁמַיִם"), Hebrew.splitPrefixes("הַשָּׁמַיִם", "d"))
    @Test fun splitPrefixesTwo() = assertEquals(listOf("וּ", "בַ", "יּוֹם"), Hebrew.splitPrefixes("וּבַיּוֹם", "cb"))
    @Test fun splitPrefixesNone() = assertEquals(listOf("אֱלֹהִים"), Hebrew.splitPrefixes("אֱלֹהִים", ""))

    @Test fun splitWordsGenesis() =
        assertEquals(7, Hebrew.splitWords("בְּרֵאשִׁית בָּרָא אֱלֹהִים אֵת הַשָּׁמַיִם וְאֵת הָאָרֶץ׃").size)

    @Test fun splitWordsPsalm117() {
        val w = Hebrew.splitWords("הַלְלוּ אֶת־יְהוָה כָּל־גּוֹיִם שַׁבְּחוּהוּ כָּל־הָאֻמִּים׃")
        assertEquals(8, w.size)
        assertEquals("אֶת", w[1])
        assertEquals("הָאֻמִּים", w[7])
    }

    @Test fun splitWordsPaseq() = assertEquals(4, Hebrew.splitWords("כִּי גָבַר עָלֵינוּ ׀ חַסְדּוֹ").size)

    /** Pe ecran: maqaf-ul si sof pasuq raman vizibile; fiecare bucata cu litere are indexul cuvantului ei. */
    @Test fun chunksKeepMaqafAndIndex() {
        val c = Hebrew.chunks("הַלְלוּ אֶת־יְהוָה כָּל־הָאֻמִּים׃")
        assertEquals(3, c.size)
        assertEquals(listOf("אֶת־", "יְהוָה"), c[1].map { it.text })
        assertEquals(listOf(1, 2), c[1].map { it.word })
        assertEquals("הָאֻמִּים", c[2][1].form)
        assertEquals(4, c[2][1].word)
        assertEquals(c.flatten().joinToString("") { it.text }, "הַלְלוּאֶת־יְהוָהכָּל־הָאֻמִּים׃")
    }

    @Test fun prefixMeaningsMatchPython() {
        assertEquals("în, cu", Hebrew.PREFIX_RO['b'])
        assertEquals("și", Hebrew.PREFIX_RO['c'])
        assertEquals(8, Hebrew.PREFIX_RO.size)
    }

    @Test fun prefixMeaningUsesMorph() {
        assertEquals("la, pentru + articolul", Hebrew.prefixMeaning('l', "Rd"))
        assertEquals("oare? (întrebare)", Hebrew.prefixMeaning('d', "Ti"))
        assertEquals("articolul (cel, cea)", Hebrew.prefixMeaning('d', "Td"))
        assertEquals("în, cu", Hebrew.prefixMeaning('b', "R"))
    }
}
