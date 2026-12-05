package space.skipit.biblion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/** Pagina cantarii: butonul YouTube, titlurile sectiunilor si cuvintele legate prin maqaf. */
class SongTest {
    private fun song(link: String) = Song("ps117", "Lăudați pe Domnul", "", "Psalmii 117:1–2", link, "hs01", "", emptyList())

    @Test fun noLinkNoButton() = assertFalse(song("").hasLink)

    @Test fun officialLinkHasButton() = assertTrue(song("https://music.youtube.com/watch?v=k24o2WnJhtw").hasLink)

    /** Doar linkuri YouTube prin https: altceva din baza nu se deschide. */
    @Test fun otherLinksAreIgnored() {
        assertNull(song("http://example.com/x").safeLink)
        assertNull(song("javascript:alert(1)").safeLink)
    }

    @Test fun sectionLabelShowsRepeat() {
        assertEquals("Refren ×2", SongSection("Refren", 2, false, emptyList(), emptyList()).label)
        assertEquals("Strofa 1", SongSection("Strofa 1", 1, false, emptyList(), emptyList()).label)
    }

    @Test fun wordsKeepMaqaf() {
        val line = SongLine(
            "אַל־תִּירָאִי", "al tirai", null,
            listOf(SongWord("אַל", "zp 3:16", 4, true), SongWord("תִּירָאִי", "zp 3:16", 5, false)),
        )
        assertEquals(listOf("אַל־", "תִּירָאִי"), line.pieces)
    }

    @Test fun wordRefSplitsVerse() = assertEquals(Triple("zp", 3, 16), SongWord("אַל", "zp 3:16", 4, false).verseRef)
}
