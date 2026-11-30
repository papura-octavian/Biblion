package space.skipit.biblion

import android.os.Bundle
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Home
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material.icons.filled.Settings
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.produceState
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.painterResource
import androidx.lifecycle.viewmodel.compose.viewModel
import androidx.navigation.NavType
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.rememberNavController
import androidx.navigation.navArgument
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import space.skipit.biblion.data.AppSettings
import space.skipit.biblion.data.Level
import space.skipit.biblion.data.Repository
import space.skipit.biblion.ui.grammar.GrammarScreen
import space.skipit.biblion.ui.grammar.TheoryScreen
import space.skipit.biblion.ui.home.HomeScreen
import space.skipit.biblion.ui.lesson.LessonScreen
import space.skipit.biblion.ui.lesson.LessonViewModel
import space.skipit.biblion.ui.onboarding.OnboardingScreen
import space.skipit.biblion.ui.reader.ReaderScreen
import space.skipit.biblion.ui.reader.ReaderViewModel
import space.skipit.biblion.ui.review.ReviewScreen
import space.skipit.biblion.ui.review.ReviewViewModel
import space.skipit.biblion.ui.settings.AboutScreen
import space.skipit.biblion.ui.settings.SettingsScreen
import space.skipit.biblion.ui.theme.BiblionTheme

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        val app = application as BiblionApp
        setContent {
            // continutul (7 MB) se copiaza din APK la prima pornire: pe un fir de fundal
            val repo by produceState<Repository?>(null) {
                value = withContext(Dispatchers.IO) {
                    app.audio.preloadEffects()
                    app.repository.also { it.units; it.lessons }
                }
            }
            val settings by (repo?.settings?.settings ?: kotlinx.coroutines.flow.flowOf(null)).collectAsState(initial = null)
            BiblionTheme(settings?.theme ?: 0) {
                val r = repo
                val s = settings
                if (r == null || s == null) {
                    Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) { CircularProgressIndicator() }
                } else {
                    BiblionNav(r, s, app)
                }
            }
        }
    }

    override fun onDestroy() {
        if (isFinishing) (application as BiblionApp).audio.release()
        super.onDestroy()
    }
}

private enum class Tab(val label: String) { LEARN("Învață"), REVIEW("Repetă"), READ("Citire"), GRAMMAR("Gramatică"), SETTINGS("Setări") }

@Composable
private fun BiblionNav(repo: Repository, s: AppSettings, app: BiblionApp) {
    val nav = rememberNavController()
    val scope = rememberCoroutineScope()
    val start = if (s.level == Level.NONE) "onboarding" else "main"
    var tab by rememberSaveable { mutableIntStateOf(0) }
    val readerVm: ReaderViewModel = viewModel { ReaderViewModel(repo) }
    NavHost(nav, startDestination = start) {
        composable("onboarding") {
            OnboardingScreen { level ->
                scope.launch {
                    repo.applyLevel(level)
                    nav.navigate("main") { popUpTo("onboarding") { inclusive = true } }
                }
            }
        }
        composable("main") {
            val ctx = LocalContext.current
            Scaffold(
                bottomBar = {
                    NavigationBar {
                        Tab.entries.forEachIndexed { i, t ->
                            NavigationBarItem(
                                selected = tab == i,
                                onClick = { tab = i },
                                icon = { TabIcon(t) },
                                label = { Text(t.label) },
                            )
                        }
                    }
                },
            ) { pad ->
                Box(Modifier.padding(pad)) {
                    when (Tab.entries[tab]) {
                        Tab.LEARN -> HomeScreen(
                            repo, s,
                            onLesson = { nav.navigate("lesson/$it") },
                            onLocked = { Toast.makeText(ctx, "Termină întâi lecțiile de dinainte.", Toast.LENGTH_SHORT).show() },
                        )
                        Tab.REVIEW -> ReviewScreen(viewModel { ReviewViewModel(repo) }, app.audio, s.sounds)
                        Tab.READ -> ReaderScreen(readerVm, app.audio, s.showCornilescu) { v -> scope.launch { repo.settings.setCornilescu(v) } }
                        Tab.GRAMMAR -> GrammarScreen(repo) { nav.navigate("theory/$it") }
                        Tab.SETTINGS -> SettingsScreen(
                            s,
                            onTheme = { v -> scope.launch { repo.settings.setTheme(v) } },
                            onStrict = { v -> scope.launch { repo.settings.setStrict(v) } },
                            onCornilescu = { v -> scope.launch { repo.settings.setCornilescu(v) } },
                            onSounds = { v -> scope.launch { repo.settings.setSounds(v) } },
                            onReset = {
                                scope.launch {
                                    repo.resetAll()
                                    tab = 0
                                    nav.navigate("onboarding") { popUpTo("main") { inclusive = true } }
                                }
                            },
                            onAbout = { nav.navigate("about") },
                        )
                    }
                }
            }
        }
        composable("lesson/{id}", arguments = listOf(navArgument("id") { type = NavType.StringType })) { e ->
            val id = e.arguments?.getString("id") ?: return@composable
            val vm: LessonViewModel = viewModel(key = "lesson_$id") { LessonViewModel(repo, id, startWithExercises = false) }
            LessonScreen(
                vm, app.audio,
                onClose = { nav.popBackStack() },
                onOpenReader = { ref ->
                    readerVm.openRef(ref)
                    tab = Tab.READ.ordinal
                    nav.popBackStack()
                },
            )
        }
        composable("theory/{id}", arguments = listOf(navArgument("id") { type = NavType.StringType })) { e ->
            TheoryScreen(repo, e.arguments?.getString("id") ?: "", onBack = { nav.popBackStack() })
        }
        composable("about") { AboutScreen(onBack = { nav.popBackStack() }) }
    }
}

@Composable
private fun TabIcon(t: Tab) {
    when (t) {
        Tab.LEARN -> Icon(Icons.Default.Home, null)
        Tab.REVIEW -> Icon(Icons.Default.Refresh, null)
        Tab.READ -> Icon(painterResource(R.drawable.ic_book), null)
        Tab.GRAMMAR -> Icon(painterResource(R.drawable.ic_table), null)
        Tab.SETTINGS -> Icon(Icons.Default.Settings, null)
    }
}
