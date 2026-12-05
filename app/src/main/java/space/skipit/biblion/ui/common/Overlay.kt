package space.skipit.biblion.ui.common

import androidx.activity.compose.BackHandler
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.core.MutableTransitionState
import androidx.compose.animation.fadeIn
import androidx.compose.animation.scaleIn
import androidx.compose.animation.slideInVertically
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.Orientation
import androidx.compose.foundation.gestures.draggable
import androidx.compose.foundation.gestures.rememberDraggableState
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.ProvideTextStyle
import androidx.compose.material3.Surface
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.SideEffect
import androidx.compose.runtime.currentCompositionLocalContext
import androidx.compose.runtime.getValue
import androidx.compose.runtime.key
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.unit.IntOffset
import androidx.compose.ui.unit.dp
import kotlin.math.roundToInt

/**
 * Dialogurile si panourile de jos se deseneaza in fereastra aplicatiei, deasupra a tot.
 * Un AlertDialog / ModalBottomSheet are fereastra lui: cand apare, Android arata pentru o clipa
 * bara de notificari si butoanele de navigatie. Aici fereastra ramane aceeasi, deci ecranul complet ramane.
 */
class OverlayHost {
    private val list = mutableStateListOf<OverlayEntry>()

    /** De jos in sus: ultimul deschis e deasupra. */
    val entries: List<OverlayEntry> get() = list

    fun open(e: OverlayEntry) {
        if (e !in list) list += e
    }

    fun close(e: OverlayEntry) {
        list -= e
    }
}

class OverlayEntry(content: @Composable () -> Unit) {
    var content by mutableStateOf(content)
}

val LocalOverlayHost = staticCompositionLocalOf<OverlayHost?> { null }

/** Radacina aplicatiei: continutul, iar deasupra lui panourile deschise. */
@Composable
fun OverlayRoot(content: @Composable () -> Unit) {
    val host = remember { OverlayHost() }
    CompositionLocalProvider(LocalOverlayHost provides host) {
        Box(Modifier.fillMaxSize()) {
            content()
            OverlayLayer(host)
        }
    }
}

/** Locul unde se deseneaza panourile: peste tot ecranul (pus o data, la radacina). */
@Composable
fun OverlayLayer(host: OverlayHost) {
    for (e in host.entries) key(e) { e.content() }
}

/** Continutul apare in stratul de deasupra, cu aceleasi valori locale (tema, limba, audio) ca aici. */
@Composable
fun InWindowOverlay(content: @Composable () -> Unit) {
    val host = LocalOverlayHost.current ?: return content()
    val locals = currentCompositionLocalContext
    val wrapped: @Composable () -> Unit = { CompositionLocalProvider(locals) { content() } }
    val entry = remember { OverlayEntry(wrapped) }
    SideEffect { entry.content = wrapped }
    DisposableEffect(host, entry) {
        host.open(entry)
        onDispose { host.close(entry) }
    }
}

private val noRipple: Modifier
    @Composable get() = Modifier.clickable(remember { MutableInteractionSource() }, indication = null) {}

/** Ca AlertDialog: titlu, text, butoanele in dreapta jos; inapoi sau atingerea alaturi il inchide. */
@Composable
fun AppDialog(
    onDismissRequest: () -> Unit,
    confirmButton: @Composable () -> Unit,
    dismissButton: (@Composable () -> Unit)? = null,
    title: (@Composable () -> Unit)? = null,
    text: (@Composable () -> Unit)? = null,
) {
    InWindowOverlay {
        BackHandler(onBack = onDismissRequest)
        val shown = remember { MutableTransitionState(false).apply { targetState = true } }
        BoxWithConstraints(
            Modifier.fillMaxSize().background(MaterialTheme.colorScheme.scrim.copy(alpha = 0.32f))
                .clickable(remember { MutableInteractionSource() }, indication = null, onClick = onDismissRequest),
            contentAlignment = Alignment.Center,
        ) {
            val maxH = maxHeight * 0.85f
            AnimatedVisibility(shown, enter = fadeIn() + scaleIn(initialScale = 0.92f)) {
                Surface(
                    shape = RoundedCornerShape(28.dp),
                    color = MaterialTheme.colorScheme.surfaceContainerHigh,
                    modifier = Modifier.padding(horizontal = 32.dp).widthIn(min = 280.dp, max = 560.dp).heightIn(max = maxH)
                        .then(noRipple),
                ) {
                    Column(Modifier.padding(24.dp)) {
                        title?.let {
                            ProvideTextStyle(MaterialTheme.typography.headlineSmall) { it() }
                            Spacer(Modifier.height(16.dp))
                        }
                        text?.let {
                            // textul lung (ex. „De ce?”) se micsoreaza si se deruleaza, butoanele raman vizibile
                            Box(Modifier.weight(1f, fill = false)) {
                                ProvideTextStyle(MaterialTheme.typography.bodyMedium.copy(color = MaterialTheme.colorScheme.onSurfaceVariant)) { it() }
                            }
                            Spacer(Modifier.height(24.dp))
                        }
                        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp, Alignment.End)) {
                            dismissButton?.invoke()
                            confirmButton()
                        }
                    }
                }
            }
        }
    }
}

/** Ca ModalBottomSheet: urca de jos; se inchide cu inapoi, atingand alaturi sau tragand in jos de bara de sus. */
@Composable
fun AppSheet(onDismissRequest: () -> Unit, content: @Composable ColumnScope.() -> Unit) {
    InWindowOverlay {
        BackHandler(onBack = onDismissRequest)
        val shown = remember { MutableTransitionState(false).apply { targetState = true } }
        var drag by remember { mutableFloatStateOf(0f) }
        val closeAt = with(LocalDensity.current) { 120.dp.toPx() }
        BoxWithConstraints(
            Modifier.fillMaxSize().background(MaterialTheme.colorScheme.scrim.copy(alpha = 0.32f))
                .clickable(remember { MutableInteractionSource() }, indication = null, onClick = onDismissRequest),
            contentAlignment = Alignment.BottomCenter,
        ) {
            val maxH = maxHeight * 0.9f
            AnimatedVisibility(shown, enter = slideInVertically { it }) {
                Surface(
                    shape = RoundedCornerShape(topStart = 28.dp, topEnd = 28.dp),
                    color = MaterialTheme.colorScheme.surfaceContainerLow,
                    modifier = Modifier.fillMaxWidth().widthIn(max = 640.dp).heightIn(max = maxH)
                        .offset { IntOffset(0, drag.roundToInt()) }.then(noRipple),
                ) {
                    Column {
                        // bara de tras: in jos destul -> se inchide; altfel revine
                        Box(
                            Modifier.fillMaxWidth().height(36.dp).draggable(
                                rememberDraggableState { d -> drag = (drag + d).coerceAtLeast(0f) },
                                Orientation.Vertical,
                                onDragStopped = { if (drag > closeAt) onDismissRequest() else drag = 0f },
                            ),
                            contentAlignment = Alignment.Center,
                        ) {
                            Box(
                                Modifier.size(width = 32.dp, height = 4.dp)
                                    .background(MaterialTheme.colorScheme.onSurfaceVariant.copy(alpha = 0.4f), RoundedCornerShape(2.dp)),
                            )
                        }
                        content()
                    }
                }
            }
        }
    }
}
