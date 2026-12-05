package space.skipit.biblion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class LanguageTest {
    /** Numele limbilor apar pe ecran: cu diacritice. */
    @Test fun labelsHaveDiacritics() = assertEquals(listOf("Greacă", "Ebraică"), Language.entries.map { it.label })

    @Test fun oldInstallGoesToGreekMain() =
        assertEquals("main", startRoute(AppSettings(level = Level.BEGINNER, language = Language.GRC, languageChosen = true)))

    @Test fun freshInstallAsksLanguage() =
        assertEquals("language", startRoute(AppSettings(level = Level.NONE, languageChosen = false)))

    @Test fun hebrewWithoutLevelAsksLevel() =
        assertEquals("level", startRoute(AppSettings(level = Level.BEGINNER, language = Language.HE, languageChosen = true, levelHe = Level.NONE)))

    @Test fun greekWithoutLevelAsksLevel() =
        assertEquals("level", startRoute(AppSettings(level = Level.NONE, language = Language.GRC, languageChosen = true)))

    @Test fun levelOfEachLanguage() {
        val s = AppSettings(level = Level.ACCENTS, levelHe = Level.BEGINNER)
        assertEquals(Level.ACCENTS, s.levelOf(Language.GRC))
        assertEquals(Level.BEGINNER, s.levelOf(Language.HE))
    }

    @Test fun cardsFilteredByLanguage() =
        assertEquals(listOf("H7225", "Hp-b"), listOf("G3056", "H7225", "Hp-b").ofLanguage(Language.HE, { it }, null))

    @Test fun lessonsFilteredByIds() =
        assertEquals(listOf("h01l01"), listOf("u01l01", "h01l01").ofLanguage(Language.HE, { it }, setOf("h01l01")))

    @Test fun fromCode() {
        assertEquals(Language.HE, Language.fromCode("he"))
        assertEquals(Language.GRC, Language.fromCode("grc"))
        assertNull(Language.fromCode("xx"))
        assertNull(Language.fromCode(null))
    }

    // inapoi de la intrebarea de nivel (sau dupa ce continutul nu s-a putut deschide)
    @Test fun backFromHebrewLevelReturnsToGreek() =
        assertEquals(Language.GRC, fallbackLanguage(AppSettings(level = Level.BEGINNER, language = Language.HE, languageChosen = true), Language.HE))

    @Test fun backOnFreshInstallForgetsTheChoice() =
        assertNull(fallbackLanguage(AppSettings(level = Level.NONE, language = Language.HE, languageChosen = true), Language.HE))

    @Test fun backAfterGreekResetGoesToHebrewIfStarted() =
        assertEquals(Language.HE, fallbackLanguage(AppSettings(level = Level.NONE, levelHe = Level.BEGINNER, languageChosen = true), Language.GRC))
}
