package space.skipit.biblion.update

import android.content.Context
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.Stable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.LifecycleResumeEffect
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Job
import kotlinx.coroutines.launch
import space.skipit.biblion.ui.common.HideSystemBarsInDialog
import java.io.File

/** Ce arata dialogul de actualizare. */
sealed interface UpdateStep {
    data object Hidden : UpdateStep
    data class Available(val release: Release) : UpdateStep
    data class Downloading(val release: Release, val progress: Float) : UpdateStep
    data class NeedPermission(val apk: File) : UpdateStep
    data class Failed(val release: Release, val message: String) : UpdateStep
}

@Stable
class UpdateState(private val ctx: Context, private val scope: CoroutineScope) {
    var step: UpdateStep by mutableStateOf(UpdateStep.Hidden)
        private set
    private var job: Job? = null

    /** La fiecare deschidere a aplicatiei, daca utilizatorul n-a oprit „Actualizări automate”. Fara internet: nimic. */
    fun checkOnStart(enabled: Boolean) {
        if (!enabled || Updater.isDebugBuild(ctx)) return
        scope.launch {
            Updater.cleanup(ctx)
            runCatching { Updater.check(ctx) }.onSuccess { r ->
                if (r != null && step == UpdateStep.Hidden) step = UpdateStep.Available(r)
            }
        }
    }

    fun download(r: Release) {
        job?.cancel()
        step = UpdateStep.Downloading(r, 0f)
        job = scope.launch {
            runCatching { Updater.download(ctx, r) { p -> step = UpdateStep.Downloading(r, p) } }
                .onSuccess { apk -> installOrAsk(apk) }
                .onFailure { e -> if (step is UpdateStep.Downloading) step = UpdateStep.Failed(r, e.message ?: "eroare necunoscută") }
        }
    }

    fun installOrAsk(apk: File) {
        if (Updater.canInstall(ctx)) {
            step = UpdateStep.Hidden
            Updater.install(ctx, apk)
        } else {
            step = UpdateStep.NeedPermission(apk)
        }
    }

    fun dismiss() {
        job?.cancel()
        step = UpdateStep.Hidden
    }
}

@Composable
fun UpdatePrompt(state: UpdateState) {
    val ctx = LocalContext.current
    when (val s = state.step) {
        UpdateStep.Hidden -> Unit
        is UpdateStep.Available -> AlertDialog(
            onDismissRequest = state::dismiss,
            title = { Text("Versiune nouă: ${s.release.version}") },
            text = {
                HideSystemBarsInDialog()
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text("Ai versiunea ${Updater.installedVersion(ctx)}. Progresul se păstrează după actualizare.")
                    if (s.release.notes.isNotEmpty()) {
                        Text("Ce e nou:", style = MaterialTheme.typography.titleSmall)
                        Text(s.release.notes, style = MaterialTheme.typography.bodyMedium)
                    }
                }
            },
            confirmButton = { TextButton(onClick = { state.download(s.release) }) { Text("Actualizează") } },
            dismissButton = { TextButton(onClick = state::dismiss) { Text("Mai târziu") } },
        )
        is UpdateStep.Downloading -> AlertDialog(
            onDismissRequest = {},
            title = { Text("Se descarcă ${s.release.version}…") },
            text = {
                HideSystemBarsInDialog()
                if (s.progress < 0f) LinearProgressIndicator(Modifier.fillMaxWidth())
                else LinearProgressIndicator(progress = { s.progress }, modifier = Modifier.fillMaxWidth())
            },
            confirmButton = {},
            dismissButton = { TextButton(onClick = state::dismiss) { Text("Renunță") } },
        )
        is UpdateStep.NeedPermission -> {
            // dupa ce revii din ecranul de setari Android, instalarea porneste singura
            LifecycleResumeEffect(s) {
                if (Updater.canInstall(ctx)) state.installOrAsk(s.apk)
                onPauseOrDispose {}
            }
            AlertDialog(
                onDismissRequest = state::dismiss,
                title = { Text("Mai e un pas") },
                text = {
                    HideSystemBarsInDialog()
                    Text("Android cere o singură dată voie ca Biblion să-și instaleze actualizările. Activează „Permite din această sursă”, apoi revino aici.")
                },
                confirmButton = { TextButton(onClick = { Updater.openInstallPermission(ctx) }) { Text("Deschide setările") } },
                dismissButton = { TextButton(onClick = state::dismiss) { Text("Renunță") } },
            )
        }
        is UpdateStep.Failed -> AlertDialog(
            onDismissRequest = state::dismiss,
            title = { Text("Descărcarea nu a reușit") },
            text = { HideSystemBarsInDialog(); Text("${s.message}. Verifică internetul și încearcă din nou.") },
            confirmButton = { TextButton(onClick = { state.download(s.release) }) { Text("Încearcă din nou") } },
            dismissButton = { TextButton(onClick = state::dismiss) { Text("Închide") } },
        )
    }
}
