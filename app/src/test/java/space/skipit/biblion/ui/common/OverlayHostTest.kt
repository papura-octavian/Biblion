package space.skipit.biblion.ui.common

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class OverlayHostTest {
    @Test
    fun lastOpenedIsOnTop() {
        val host = OverlayHost()
        val sheet = OverlayEntry {}
        val dialog = OverlayEntry {}
        host.open(sheet)
        host.open(dialog)
        assertEquals(listOf(sheet, dialog), host.entries)
    }

    @Test
    fun closingRemovesOnlyThatPanel() {
        val host = OverlayHost()
        val sheet = OverlayEntry {}
        val dialog = OverlayEntry {}
        host.open(sheet)
        host.open(dialog)
        host.close(sheet)
        assertEquals(listOf(dialog), host.entries)
        host.close(dialog)
        assertNull(host.entries.lastOrNull())
    }

    @Test
    fun openingTwiceKeepsOneCopy() {
        val host = OverlayHost()
        val e = OverlayEntry {}
        host.open(e)
        host.open(e)
        assertEquals(listOf(e), host.entries)
    }
}
