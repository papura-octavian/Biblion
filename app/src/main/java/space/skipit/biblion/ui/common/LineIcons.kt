package space.skipit.biblion.ui.common

import androidx.compose.foundation.layout.size
import androidx.compose.material3.Icon
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.graphics.vector.PathParser
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp

/** Iconite simple, din linii subtiri (24x24), desenate cu culoarea textului. */
object LineIcons {
    private fun line(name: String, d: String): ImageVector =
        ImageVector.Builder(name, 24.dp, 24.dp, 24f, 24f).addPath(
            PathParser().parsePathString(d).toNodes(),
            fill = null,
            stroke = SolidColor(Color.Black),
            strokeLineWidth = 1.7f,
            strokeLineCap = StrokeCap.Round,
            strokeLineJoin = StrokeJoin.Round,
        ).build()

    val Home by lazy { line("home", "M4 11l8-7 8 7v8a1 1 0 0 1-1 1h-4v-6H9v6H5a1 1 0 0 1-1-1z") }
    val Learn by lazy { line("learn", "M4 6.5C6.5 5 9.5 5 12 6.5 14.5 5 17.5 5 20 6.5V19c-2.5-1.5-5.5-1.5-8 0-2.5-1.5-5.5-1.5-8 0z M12 6.5V19") }
    val Read by lazy { line("read", "M6 4h9l3 3v13H6z M9 10h6M9 13h6M9 16h4") }
    val Grammar by lazy {
        line("grammar", "M6 4h12a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z M4 10h16M10 10v10")
    }
    val Settings by lazy {
        line("settings", "M4 7h10M18 7h2M4 17h4M12 17h8 M18 7a2 2 0 1 1-4 0a2 2 0 1 1 4 0z M12 17a2 2 0 1 1-4 0a2 2 0 1 1 4 0z")
    }
    val Cards by lazy {
        line("cards", "M7 4h7a2 2 0 0 1 2 2v11a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z M8 20.5h9a2 2 0 0 0 2-2V7")
    }
    val Mistakes by lazy { line("mistakes", "M20 12a8 8 0 1 1-16 0a8 8 0 1 1 16 0z M12 8v5 M12 16h.01") }
    val Review by lazy { line("review", "M20 12a8 8 0 1 1-2.3-5.6 M20 4v4h-4") }
    val Listen by lazy { line("listen", "M5 10v4h3l4 4V6L8 10z M16 9a4 4 0 0 1 0 6") }
    val Chevron by lazy { line("chevron", "M9 6l6 6-6 6") }
    val ChevronDown by lazy { line("chevron_down", "M6 9l6 6 6-6") }
    val Back by lazy { line("back", "M15 6l-6 6 6 6") }
    val Arrow by lazy { line("arrow", "M5 12h14M13 6l6 6-6 6") }
    val External by lazy { line("external", "M14 5h5v5M19 5l-8 8M10 6H6a1 1 0 0 0-1 1v11a1 1 0 0 0 1 1h11a1 1 0 0 0 1-1v-4") }
    val Check by lazy { line("check", "M5 12.5l4.5 4.5L19 7.5") }
}

@Composable
fun LineIcon(icon: ImageVector, tint: Color, size: Dp = 22.dp, modifier: Modifier = Modifier, description: String? = null) {
    Icon(icon, contentDescription = description, tint = tint, modifier = modifier.size(size))
}
