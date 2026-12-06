package space.skipit.biblion

import android.os.Bundle
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.foundation.layout.Box
import androidx.compose.ui.draw.clip
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.clickable
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.Star
import androidx.compose.material3.IconButton
import androidx.compose.ui.unit.dp
import space.skipit.biblion.ui.games.FlashcardsScreen
import space.skipit.biblion.ui.games.FlashcardsViewModel
import space.skipit.biblion.ui.games.QuickListenScreen
import space.skipit.biblion.ui.games.QuickListenViewModel
import space.skipit.biblion.ui.home.Dashboard
import space.skipit.biblion.ui.home.DashboardViewModel
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Home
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
import space.skipit.biblion.data.Language
import space.skipit.biblion.data.Level
import space.skipit.biblion.data.Repository
import space.skipit.biblion.ui.grammar.GrammarScreen
import space.skipit.biblion.ui.grammar.TheoryScreen
import space.skipit.biblion.ui.home.HomeScreen
import space.skipit.biblion.ui.lesson.LessonScreen
import space.skipit.biblion.ui.lesson.LessonViewModel
import space.skipit.biblion.data.startRoute
import space.skipit.biblion.ui.home.LanguageRow
import space.skipit.biblion.ui.home.LanguageSheet
import space.skipit.biblion.ui.home.languageRows
import space.skipit.biblion.ui.onboarding.LanguageScreen
import space.skipit.biblion.ui.onboarding.OnboardingScreen
import space.skipit.biblion.ui.reader.ReaderScreen
import space.skipit.biblion.ui.reader.ReaderViewModel
import space.skipit.biblion.ui.reader.SongScreen
import space.skipit.biblion.ui.reader.SongViewModel
import space.skipit.biblion.ui.review.ReviewScreen
import space.skipit.biblion.ui.review.ReviewViewModel
import space.skipit.biblion.ui.settings.AboutScreen
import space.skipit.biblion.ui.settings.SettingsScreen
import space.skipit.biblion.ui.theme.BiblionTheme

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        hideSystemBars()
        val app = application as BiblionApp
        setContent {
            val settings by app.settings.settings.collectAsState(initial = null)
            // iconitele din bara de sus / de jos a telefonului urmeaza tema aplicatiei, nu pe a sistemului
            val systemDark = androidx.compose.foundation.isSystemInDarkTheme()
            val dark = when (settings?.theme) {
                space.skipit.biblion.data.ThemeMode.LIGHT -> false
                space.skipit.biblion.data.ThemeMode.DARK -> true
                else -> systemDark
            }
            androidx.compose.runtime.LaunchedEffect(dark) {
                val t = android.graphics.Color.TRANSPARENT
                val style = if (dark) androidx.activity.SystemBarStyle.dark(t) else androidx.activity.SystemBarStyle.light(t, t)
                enableEdgeToEdge(statusBarStyle = style, navigationBarStyle = style)
            }
            BiblionTheme(settings?.theme ?: 0, settings?.textScale ?: 1f) {
            // dialogurile si panourile de jos se deseneaza deasupra, in aceeasi fereastra (ecranul ramane complet)
            space.skipit.biblion.ui.common.OverlayRoot {
                val s = settings
                val scope = rememberCoroutineScope()
                when {
                    s == null -> Loading()
                    // instalare noua: intai limba (nu se incarca niciun continut inainte de alegere)
                    !s.languageChosen -> LanguageScreen { l -> scope.launch { app.settings.setLanguage(l) } }
                    else -> {
                        UpdateCheck(s)
                        // la schimbarea limbii se reface toata navigarea, cu continutul limbii noi
                        androidx.compose.runtime.key(s.language) {
                            val lang = s.language
                            // la schimbarea limbii nu se mai aude nimic din limba veche
                            androidx.compose.runtime.DisposableEffect(lang) { onDispose { app.audio(lang).stop() } }
                            // continutul (7 MB / 19 MB) se copiaza din APK la prima folosire: pe un fir de fundal
                            val repo by produceState<Result<Repository>?>(null) {
                                value = withContext(Dispatchers.IO) {
                                    runCatching {
                                        app.audio(lang).preloadEffects()
                                        app.repository(lang).also { it.units; it.lessons }
                                    }
                                }
                            }
                            val r = repo?.getOrNull()
                            if (repo?.isFailure == true) {
                                // ex. telefonul nu are loc pentru continut: nu ramai blocat in limba asta
                                ContentError { scope.launch { app.settings.leaveLanguage(s, lang) } }
                            } else if (r == null) {
                                Loading()
                            } else {
                                androidx.compose.runtime.CompositionLocalProvider(
                                    space.skipit.biblion.audio.LocalAudio provides app.audio(lang),
                                    space.skipit.biblion.ui.common.LocalLanguage provides lang,
                                ) {
                                    BiblionNav(r, s, app)
                                }
                            }
                        }
                    }
                }
            }
            }
        }
    }

    /** Ecran complet: bara de sus si butoanele Android apar doar daca tragi de la marginea ecranului. */
    private fun hideSystemBars() {
        androidx.core.view.WindowCompat.getInsetsController(window, window.decorView).apply {
            hide(androidx.core.view.WindowInsetsCompat.Type.systemBars())
            systemBarsBehavior = androidx.core.view.WindowInsetsControllerCompat.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE
        }
    }

    // dupa ce revii in aplicatie (sau dupa un dialog), barele se ascund din nou
    override fun onWindowFocusChanged(hasFocus: Boolean) {
        super.onWindowFocusChanged(hasFocus)
        if (hasFocus) hideSystemBars()
    }

    override fun onDestroy() {
        if (isFinishing) (application as BiblionApp).releaseAudio()
        super.onDestroy()
    }
}

private enum class Tab(val label: String) { HOME("Acasă"), LEARN("Învață"), READ("Citire"), GRAMMAR("Gramatică"), SETTINGS("Setări") }

/** Renunta la limba curenta: inapoi la cealalta limba inceputa, sau la „Ce vrei să înveți?”. */
private suspend fun space.skipit.biblion.data.SettingsStore.leaveLanguage(s: AppSettings, current: Language) {
    val back = space.skipit.biblion.data.fallbackLanguage(s, current)
    if (back != null) setLanguage(back) else clearLanguage()
}

@Composable
private fun ContentError(onLeave: () -> Unit) {
    Column(
        Modifier.fillMaxSize().padding(32.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = androidx.compose.foundation.layout.Arrangement.Center,
    ) {
        Text("Conținutul nu a putut fi pregătit.", style = androidx.compose.material3.MaterialTheme.typography.titleMedium)
        Text("Verifică dacă telefonul mai are spațiu liber, apoi deschide din nou aplicația.",
            style = androidx.compose.material3.MaterialTheme.typography.bodyMedium,
            textAlign = androidx.compose.ui.text.style.TextAlign.Center, modifier = Modifier.padding(top = 8.dp, bottom = 20.dp))
        androidx.compose.material3.OutlinedButton(onClick = onLeave) { Text("Alege altă limbă") }
    }
}

@Composable
private fun Loading() =
    Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) { CircularProgressIndicator() }

/**
 * Actualizari: la fiecare deschidere (dupa alegerea nivelului) intreaba GitHub daca e o versiune noua.
 * Sta in afara navigarii pe limba, ca schimbarea limbii sa nu mai intrebe o data; `checked`
 * supravietuieste rotirii ecranului.
 */
@Composable
private fun UpdateCheck(s: AppSettings) {
    val ctx = LocalContext.current
    val scope = rememberCoroutineScope()
    val updates = androidx.compose.runtime.remember { space.skipit.biblion.update.UpdateState(ctx.applicationContext, scope) }
    var updateChecked by rememberSaveable { androidx.compose.runtime.mutableStateOf(false) }
    val ready = s.levelOf(s.language) != Level.NONE
    androidx.compose.runtime.LaunchedEffect(ready) {
        if (ready && !updateChecked) {
            updateChecked = true
            updates.checkOnStart(s.checkUpdates)
        }
    }
    space.skipit.biblion.update.UpdatePrompt(updates)
}

@Composable
private fun BiblionNav(repo: Repository, s: AppSettings, app: BiblionApp) {
    val nav = rememberNavController()
    val scope = rememberCoroutineScope()
    val ctx = LocalContext.current
    val lang = repo.language
    val start = androidx.compose.runtime.remember { startRoute(s) }
    var tab by rememberSaveable { mutableIntStateOf(0) }
    // ViewModel-urile de la nivelul activitatii: cate unul pe limba
    val readerVm: ReaderViewModel = viewModel(key = "reader_${lang.code}") { ReaderViewModel(repo) }
    val dashVm: DashboardViewModel = viewModel(key = "dash_${lang.code}") { DashboardViewModel(repo) }
    fun toast(msg: String) = Toast.makeText(ctx, msg, Toast.LENGTH_LONG).show()
    // „Ce înveți”: alta limba -> se salveaza, iar navigarea se reface pentru ea (cu nivelul, daca lipseste)
    var showLanguages by rememberSaveable { androidx.compose.runtime.mutableStateOf(false) }
    if (showLanguages) {
        val rows by produceState<List<LanguageRow>?>(null) {
            value = withContext(Dispatchers.IO) { languageRows(s) { app.repository(it) } }
        }
        LanguageSheet(
            lang,
            rows ?: Language.entries.map { LanguageRow(it, "…") },
            onPick = { l ->
                showLanguages = false
                if (l != lang) scope.launch { app.settings.setLanguage(l) }
            },
            onDismiss = { showLanguages = false },
        )
    }
    NavHost(nav, startDestination = start) {
        composable("level") {
            // Inapoi: renunti la limba asta (fara sa alegi un nivel in ea)
            OnboardingScreen(lang, onBack = { scope.launch { app.settings.leaveLanguage(s, lang) } }) { level ->
                scope.launch {
                    repo.applyLevel(level)
                    nav.navigate("main") { popUpTo("level") { inclusive = true } }
                }
            }
        }
        composable("main") {
            // cele cinci tab-uri sunt pagini: treci intre ele cu swipe stanga / dreapta
            val pager = androidx.compose.foundation.pager.rememberPagerState(initialPage = tab) { Tab.entries.size }
            androidx.compose.runtime.LaunchedEffect(pager) {
                androidx.compose.runtime.snapshotFlow { pager.settledPage }.collect { tab = it }
            }
            // cat timp pager-ul aluneca spre tab-ul apasat in bara de jos, nu prinde atingerile:
            // altfel un swipe pornit imediat (ca sa derulezi lista) opreste alunecarea la jumatate
            // si pager-ul se intoarce la tab-ul de dinainte
            var jumps by androidx.compose.runtime.remember { mutableIntStateOf(0) }
            // schimbari venite din alta parte (ex. „Citește textul în Citire” dintr-o lectie)
            androidx.compose.runtime.LaunchedEffect(tab) {
                if (pager.settledPage != tab && !pager.isScrollInProgress) pager.scrollToPage(tab)
            }
            Scaffold(
                bottomBar = {
                    BottomBar(pager.targetPage) { i ->
                        scope.launch {
                            jumps++
                            try { pager.animateScrollToPage(i) } finally { jumps-- }
                        }
                    }
                },
            ) { pad ->
                // continutul trece pe sub bara de jos (care pluteste); listele isi lasa spatiu la final
                Box(Modifier.padding(top = pad.calculateTopPadding())) {
                androidx.compose.runtime.CompositionLocalProvider(
                    space.skipit.biblion.ui.common.LocalBottomBarInset provides pad.calculateBottomPadding(),
                ) {
                    androidx.compose.foundation.pager.HorizontalPager(
                        pager, beyondViewportPageCount = 1, key = { it }, userScrollEnabled = jumps == 0,
                    ) { page ->
                    when (Tab.entries[page]) {
                        Tab.HOME -> Dashboard(
                            dashVm, s, app.audio(repo.language), lang,
                            onTitle = { showLanguages = true },
                            onLesson = { nav.navigate("lesson/$it") },
                            onGame = { nav.navigate(it) },
                        )
                        Tab.LEARN -> HomeScreen(repo, onLesson = { nav.navigate("lesson/$it") })
                        Tab.READ -> ReaderScreen(
                            readerVm, app.audio(repo.language), s.showCornilescu,
                            onToggleRo = { v -> scope.launch { repo.settings.setCornilescu(v) } },
                            onSong = { nav.navigate("song/$it") },
                        )
                        Tab.GRAMMAR -> GrammarScreen(repo, onGuide = { nav.navigate("guide/$it") }) { nav.navigate("theory/$it") }
                        Tab.SETTINGS -> SettingsScreen(
                            s,
                            onTheme = { v -> scope.launch { repo.settings.setTheme(v) } },
                            onStrict = { v -> scope.launch { repo.settings.setStrict(v) } },
                            onCornilescu = { v -> scope.launch { repo.settings.setCornilescu(v) } },
                            onSounds = { v -> scope.launch { repo.settings.setSounds(v) } },
                            onCheckUpdates = { v -> scope.launch { repo.settings.setCheckUpdates(v) } },
                            onTextScale = { v -> scope.launch { repo.settings.setTextScale(v) } },
                            onExport = { uri ->
                                scope.launch {
                                    runCatching {
                                        val json = repo.exportBackup()
                                        withContext(Dispatchers.IO) {
                                            ctx.contentResolver.openOutputStream(uri)?.use { it.write(json.toByteArray()) }
                                        }
                                    }.onSuccess { toast("Progresul a fost salvat.") }
                                        .onFailure { toast("Nu am putut salva fișierul: ${it.message}") }
                                }
                            },
                            onImport = { uri ->
                                scope.launch {
                                    runCatching {
                                        val json = withContext(Dispatchers.IO) {
                                            ctx.contentResolver.openInputStream(uri)?.use { it.readBytes().decodeToString() }
                                        } ?: error("fișier gol")
                                        repo.importBackup(json)
                                    }.onSuccess { toast("Progresul a fost încărcat.") }
                                        .onFailure { toast("Fișierul nu e un backup Biblion valid.") }
                                }
                            },
                            onReset = {
                                scope.launch {
                                    repo.resetLanguage()
                                    tab = 0
                                    nav.navigate("level") { popUpTo("main") { inclusive = true } }
                                }
                            },
                            onAbout = { nav.navigate("about") },
                        )
                    }
                    }
                }
                }
            }
        }
        composable("lesson/{id}", arguments = listOf(navArgument("id") { type = NavType.StringType })) { e ->
            val id = e.arguments?.getString("id") ?: return@composable
            val vm: LessonViewModel = viewModel(key = "lesson_$id") { LessonViewModel(repo, id, startWithExercises = false) }
            LessonScreen(
                vm, app.audio(repo.language),
                onClose = { nav.popBackStack() },
                onOpenReader = { ref ->
                    readerVm.openRef(ref)
                    tab = Tab.READ.ordinal
                    nav.popBackStack()
                },
            )
        }
        composable("mistakes") {
            // un ViewModel nou la fiecare intrare (legat de intrarea din istoricul de navigare)
            val vm: LessonViewModel = viewModel {
                LessonViewModel(repo, "mistakes", startWithExercises = true, mistakesPractice = true)
            }
            LessonScreen(vm, app.audio(repo.language), onClose = { nav.popBackStack() }, onOpenReader = {})
        }
        composable("flashcards") {
            FlashcardsScreen(viewModel { FlashcardsViewModel(repo) }, app.audio(repo.language), onClose = { nav.popBackStack() })
        }
        composable("quick") {
            QuickListenScreen(viewModel { QuickListenViewModel(repo, app.audio(repo.language)) }, onClose = { nav.popBackStack() })
        }
        composable("review") {
            Column(Modifier.fillMaxSize().statusBarsPadding().navigationBarsPadding()) {
                IconButton(onClick = { nav.popBackStack() }, modifier = Modifier.padding(4.dp)) {
                    Icon(Icons.Default.Close, contentDescription = "Închide")
                }
                ReviewScreen(viewModel { ReviewViewModel(repo) }, app.audio(repo.language), s.sounds)
            }
        }
        composable("theory/{id}", arguments = listOf(navArgument("id") { type = NavType.StringType })) { e ->
            TheoryScreen(repo, e.arguments?.getString("id") ?: "", onBack = { nav.popBackStack() })
        }
        composable("song/{id}", arguments = listOf(navArgument("id") { type = NavType.StringType })) { e ->
            val id = e.arguments?.getString("id") ?: return@composable
            val vm: SongViewModel = viewModel(key = "song_${lang.code}_$id") { SongViewModel(repo, id) }
            SongScreen(vm, app.audio(repo.language), onBack = { nav.popBackStack() }, onLesson = { nav.navigate("lesson/$it") })
        }
        composable("guide/{id}", arguments = listOf(navArgument("id") { type = NavType.StringType })) { e ->
            space.skipit.biblion.ui.grammar.GuideScreen(repo, e.arguments?.getString("id") ?: "", onBack = { nav.popBackStack() })
        }
        composable("about") { AboutScreen(onBack = { nav.popBackStack() }) }
    }
}

/** Bara de jos: iconite subtiri si etichete mici, o linie fina deasupra; fara „pastila” Material. */
@Composable
private fun BottomBar(selected: Int, onSelect: (Int) -> Unit) {
    val c = androidx.compose.material3.MaterialTheme.colorScheme
    // bara „pluteste”: colturi rotunjite, cu spatiu fata de marginile ecranului
    val shape = androidx.compose.foundation.shape.RoundedCornerShape(24.dp)
    Column(Modifier.navigationBarsPadding().padding(horizontal = 12.dp).padding(top = 4.dp, bottom = 10.dp)) {
        androidx.compose.foundation.layout.Row(
            Modifier.fillMaxWidth().height(64.dp)
                .clip(shape).background(c.surfaceContainer)
                .border(1.dp, c.outlineVariant, shape),
        ) {
            Tab.entries.forEachIndexed { i, t ->
                val on = i == selected
                val color = if (on) c.onSurface else c.onSurfaceVariant
                Column(
                    // apasarea se vede ca o forma rotunjita in interiorul barei, nu ca un dreptunghi
                    Modifier.weight(1f).fillMaxSize().padding(5.dp).clip(androidx.compose.foundation.shape.RoundedCornerShape(19.dp)).clickable { onSelect(i) },
                    horizontalAlignment = Alignment.CenterHorizontally,
                    verticalArrangement = androidx.compose.foundation.layout.Arrangement.Center,
                ) {
                    space.skipit.biblion.ui.common.LineIcon(
                        when (t) {
                            Tab.HOME -> space.skipit.biblion.ui.common.LineIcons.Home
                            Tab.LEARN -> space.skipit.biblion.ui.common.LineIcons.Learn
                            Tab.READ -> space.skipit.biblion.ui.common.LineIcons.Read
                            Tab.GRAMMAR -> space.skipit.biblion.ui.common.LineIcons.Grammar
                            Tab.SETTINGS -> space.skipit.biblion.ui.common.LineIcons.Settings
                        },
                        color, 22.dp,
                    )
                    Text(
                        t.label, color = color,
                        style = androidx.compose.material3.MaterialTheme.typography.labelSmall,
                        fontWeight = if (on) androidx.compose.ui.text.font.FontWeight.SemiBold else androidx.compose.ui.text.font.FontWeight.Normal,
                        modifier = Modifier.padding(top = 3.dp),
                    )
                }
            }
        }
    }
}
