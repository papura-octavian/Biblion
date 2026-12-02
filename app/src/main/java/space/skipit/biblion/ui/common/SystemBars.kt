package space.skipit.biblion.ui.common

import android.view.ViewParent
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.ui.platform.LocalView
import androidx.compose.ui.window.DialogWindowProvider
import androidx.core.view.WindowCompat
import androidx.core.view.WindowInsetsCompat
import androidx.core.view.WindowInsetsControllerCompat

/**
 * Dialogurile si panourile de jos (ModalBottomSheet) au fereastra lor, care ar arata iar
 * bara de notificari si bara de navigatie. Pus in continutul lor, le ascunde ca in restul aplicatiei.
 */
@Composable
fun HideSystemBarsInDialog() {
    val view = LocalView.current
    LaunchedEffect(view) {
        var p: Any? = view
        while (p != null && p !is DialogWindowProvider) p = (p as? android.view.View)?.parent ?: (p as? ViewParent)?.parent
        val window = (p as? DialogWindowProvider)?.window ?: return@LaunchedEffect
        WindowCompat.getInsetsController(window, window.decorView).apply {
            systemBarsBehavior = WindowInsetsControllerCompat.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE
            hide(WindowInsetsCompat.Type.systemBars())
        }
    }
}
