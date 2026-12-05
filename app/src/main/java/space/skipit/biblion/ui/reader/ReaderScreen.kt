package space.skipit.biblion.ui.reader

import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.automirrored.filled.KeyboardArrowLeft
import androidx.compose.material.icons.automirrored.filled.KeyboardArrowRight
import androidx.compose.material.icons.filled.KeyboardArrowDown
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilterChip
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.rememberModalBottomSheetState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.ViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import space.skipit.biblion.audio.AudioPlayer
import space.skipit.biblion.data.Book
import space.skipit.biblion.data.Language
import space.skipit.biblion.data.WordRef
import space.skipit.biblion.hebrew.Hebrew
import space.skipit.biblion.ui.theme.EzraSil
import space.skipit.biblion.data.FormInfo
import space.skipit.biblion.data.LemmaInfo
import space.skipit.biblion.data.MorphInfo
import space.skipit.biblion.data.Repository
import space.skipit.biblion.data.Verse
import space.skipit.biblion.ui.lesson.SpeakerButton
import space.skipit.biblion.ui.theme.Gentium
import space.skipit.biblion.ui.theme.gsp

data class WordDetail(
    val form: String,
    val formInfo: FormInfo?,
    val lemma: LemmaInfo?,
    val morph: MorphInfo?,
    val note: String?,
    /** Ebraica: bucatile cuvantului (prefixele, apoi restul) cu sensul fiecareia; gol la greaca. */
    val parts: List<Pair<String, String>> = emptyList(),
    val language: Language = Language.GRC,
)

data class ReaderState(
    val books: List<Book> = emptyList(),
    val book: Book? = null,
    val chapter: Int = 1,
    val verses: List<Verse> = emptyList(),
    val highlight: IntRange? = null,
    val detail: WordDetail? = null,
    /** Cantarile din Scriptura (doar in ebraica). */
    val songs: List<space.skipit.biblion.data.Song> = emptyList(),
)

class ReaderViewModel(private val repo: Repository) : ViewModel() {
    private val _state = MutableStateFlow(ReaderState())
    val state: StateFlow<ReaderState> = _state.asStateFlow()
    val language: Language get() = repo.language

    init {
        viewModelScope.launch {
            val books = withContext(Dispatchers.IO) { repo.content.books() }
            val songs = withContext(Dispatchers.IO) { repo.content.songs() }
            _state.value = ReaderState(books = books, songs = songs)
            if (repo.language == Language.HE) open("gn", 1, 1..5) else open("jo", 1, 1..5)
        }
    }

    /** ref de forma "jo 1:1-5" */
    fun openRef(ref: String) {
        val m = Regex("(\\w+) (\\d+):(\\d+)(?:-(\\d+))?").find(ref) ?: return
        val a = m.groupValues[3].toInt()
        val b = m.groupValues[4].ifEmpty { m.groupValues[3] }.toInt()
        open(m.groupValues[1], m.groupValues[2].toInt(), a..b)
    }

    fun open(abbrev: String, chapter: Int, highlight: IntRange? = null) {
        val book = _state.value.books.firstOrNull { it.abbrev == abbrev } ?: return
        select(book, chapter, highlight)
    }

    fun select(book: Book, chapter: Int, highlight: IntRange? = null) {
        viewModelScope.launch {
            val verses = withContext(Dispatchers.IO) { repo.content.chapter(book.id, chapter) }
            _state.update { it.copy(book = book, chapter = chapter, verses = verses, highlight = highlight) }
        }
    }

    fun tapWord(verse: Verse, wordIndex: Int, form: String) {
        viewModelScope.launch {
            val d = withContext(Dispatchers.IO) { loadWordDetail(repo, verse, wordIndex, form) } ?: return@launch
            _state.update { it.copy(detail = d) }
        }
    }

    fun closeDetail() = _state.update { it.copy(detail = null) }
}

/** Datele pentru panoul unui cuvant (folosit si de versetul zilei). */
fun loadWordDetail(repo: Repository, verse: Verse, wordIndex: Int, form: String): WordDetail? {
    val ref = verse.words.getOrNull(wordIndex) ?: return null
    val c = repo.content
    val note = c.note(form) ?: c.note("${ref.lemma}|${ref.morph}")
    val lemma = c.lemma(ref.lemma)
    val parts = if (repo.language == Language.HE && ref.prefixes.isNotEmpty()) hebrewParts(form, ref, lemma) else emptyList()
    return WordDetail(form, c.form(form), lemma, c.morph(ref.morph), note, parts, repo.language)
}

/** „בְּ — în, cu”, „רֵאשִׁית — început; cel dintâi”: prefixele cu sensul lor (dupa analiza OSHB), apoi restul. */
private fun hebrewParts(form: String, ref: WordRef, lemma: LemmaInfo?): List<Pair<String, String>> {
    val pieces = Hebrew.splitPrefixes(form, ref.prefixes)
    val segments = ref.morph.drop(1).split('/')
    return pieces.mapIndexed { i, piece ->
        piece to if (i < ref.prefixes.length) Hebrew.prefixMeaning(ref.prefixes[i], segments.getOrNull(i)) else lemma?.gloss.orEmpty()
    }
}

@Composable
fun ReaderScreen(vm: ReaderViewModel, audio: AudioPlayer, showRo: Boolean, onToggleRo: (Boolean) -> Unit, onSong: (String) -> Unit = {}) {
    val s by vm.state.collectAsStateWithLifecycle()
    // alegerea cartii / capitolului: ecran in aplicatie (nu meniu popup, care arata barele sistemului)
    var picker by remember { mutableStateOf<PickerStep?>(null) }
    picker?.let { step ->
        androidx.activity.compose.BackHandler { picker = if (step is PickerStep.Chapters && step.fromBooks) PickerStep.Books else null }
        BookPicker(
            s, step,
            onStep = { picker = it },
            onPick = { b, c -> picker = null; vm.select(b, c) },
            onClose = { picker = null },
        )
        return
    }
    Column {
        ReaderBar(s, vm, showRo, onToggleRo, onBooks = { picker = PickerStep.Books },
            onChapters = { s.book?.let { picker = PickerStep.Chapters(it, fromBooks = false) } })
        HorizontalDivider()
        LazyColumn(contentPadding = PaddingValues(start = 16.dp, end = 16.dp, top = 16.dp, bottom = 16.dp + space.skipit.biblion.ui.common.LocalBottomBarInset.current), verticalArrangement = Arrangement.spacedBy(14.dp)) {
            if (s.songs.isNotEmpty()) item(key = "songs") { SongBand(s.songs, onSong) }
            items(s.verses, key = { it.number }) { v ->
                VerseView(v, vm.language, highlighted = s.highlight?.contains(v.number) == true, showRo = showRo, audio = audio) { i, f -> vm.tapWord(v, i, f) }
            }
            item {
                Spacer(Modifier.height(8.dp))
                Text(
                    if (vm.language == Language.HE) "$HEBREW_SOURCES · Traducere: Cornilescu (RCCV)"
                    else "Text: Nestle 1904 (domeniu public) · Morfologie: Nestle1904 (CC0) · Lexicon: STEPBible (CC BY 4.0) · Traducere: Cornilescu (RCCV)",
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
            }
        }
    }
    s.detail?.let { WordSheet(it, audio, onDismiss = vm::closeDetail) }
}

@Composable
private fun ReaderBar(
    s: ReaderState, vm: ReaderViewModel, showRo: Boolean, onToggleRo: (Boolean) -> Unit,
    onBooks: () -> Unit, onChapters: () -> Unit,
) {
    val book = s.book
    Row(Modifier.fillMaxWidth().padding(horizontal = 8.dp, vertical = 6.dp), verticalAlignment = Alignment.CenterVertically) {
        IconButton(onClick = { if (book != null && s.chapter > 1) vm.select(book, s.chapter - 1) }) {
            Icon(Icons.AutoMirrored.Filled.KeyboardArrowLeft, contentDescription = "Capitolul anterior")
        }
        BarPill(book?.name ?: "…", onBooks, Modifier.widthIn(max = 190.dp))
        Spacer(Modifier.width(6.dp))
        BarPill("${s.chapter}", onChapters)
        IconButton(onClick = { if (book != null && s.chapter < book.chapters) vm.select(book, s.chapter + 1) }) {
            Icon(Icons.AutoMirrored.Filled.KeyboardArrowRight, contentDescription = "Capitolul următor")
        }
        Spacer(Modifier.weight(1f))
        FilterChip(selected = showRo, onClick = { onToggleRo(!showRo) }, label = { Text("RO") })
    }
}

/** Butonul rotunjit din bara Citirii: „Ioan ⌄”, „1 ⌄”. */
@Composable
private fun BarPill(text: String, onClick: () -> Unit, modifier: Modifier = Modifier) {
    Surface(
        onClick = onClick,
        shape = RoundedCornerShape(50),
        border = androidx.compose.foundation.BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant),
        modifier = modifier,
    ) {
        Row(Modifier.padding(start = 14.dp, end = 10.dp, top = 8.dp, bottom = 8.dp), verticalAlignment = Alignment.CenterVertically) {
            Text(text, style = MaterialTheme.typography.titleSmall, maxLines = 1, overflow = androidx.compose.ui.text.style.TextOverflow.Ellipsis,
                modifier = Modifier.weight(1f, fill = false))
            Spacer(Modifier.width(4.dp))
            Icon(Icons.Filled.KeyboardArrowDown, contentDescription = null, modifier = Modifier.size(18.dp),
                tint = MaterialTheme.colorScheme.onSurfaceVariant)
        }
    }
}

sealed interface PickerStep {
    data object Books : PickerStep
    data class Chapters(val book: Book, val fromBooks: Boolean) : PickerStep
}

/** Atribuirile textului ebraic (foaia cuvantului si finalul capitolului). */
const val HEBREW_SOURCES = "Text: WLC (domeniu public) · Morfologie: OSHB (CC BY 4.0) · Lexicon: STEPBible (CC BY 4.0)"

/** Grupele de carti din lista (dupa abrevieri): NT si VT; se arata doar cele care exista in continut. */
private val BOOK_GROUPS = listOf(
    "Pentateuhul" to setOf("gn", "ex", "lv", "nm", "dt"),
    "Cărțile istorice" to setOf("js", "jud", "rt", "1sm", "2sm", "1kgs", "2kgs", "1ch", "2ch", "ezr", "ne", "et"),
    "Cărțile poetice" to setOf("job", "ps", "prv", "ec", "so"),
    "Profeții mari" to setOf("is", "jr", "lm", "ez", "dn"),
    "Profeții mici" to setOf("ho", "jl", "am", "ob", "jn", "mi", "na", "hk", "zp", "hg", "zc", "ml"),
    "Evangheliile și Faptele" to setOf("mt", "mk", "lk", "jo", "act"),
    "Epistolele lui Pavel" to setOf("rm", "1co", "2co", "gl", "eph", "ph", "cl", "1ts", "2ts", "1tm", "2tm", "tt", "phm"),
    "Celelalte epistole și Apocalipsa" to setOf("hb", "jm", "1pe", "2pe", "1jo", "2jo", "3jo", "jd", "re"),
)

/** Ecranul de alegere: lista cartilor, apoi capitolele cartii alese, ca cercuri numerotate. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun BookPicker(
    s: ReaderState, step: PickerStep, onStep: (PickerStep) -> Unit,
    onPick: (Book, Int) -> Unit, onClose: () -> Unit,
) {
    val bottom = space.skipit.biblion.ui.common.LocalBottomBarInset.current
    Column(Modifier.fillMaxSize()) {
        Row(Modifier.fillMaxWidth().padding(horizontal = 4.dp, vertical = 6.dp), verticalAlignment = Alignment.CenterVertically) {
            IconButton(onClick = {
                if (step is PickerStep.Chapters && step.fromBooks) onStep(PickerStep.Books) else onClose()
            }) { Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = "Înapoi") }
            Text(
                when (step) {
                    PickerStep.Books -> "Alege cartea"
                    is PickerStep.Chapters -> step.book.name
                },
                style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.SemiBold,
            )
        }
        HorizontalDivider()
        when (step) {
            PickerStep.Books -> LazyColumn(contentPadding = PaddingValues(start = 20.dp, end = 20.dp, top = 12.dp, bottom = 20.dp + bottom)) {
                for ((title, abbrevs) in BOOK_GROUPS) {
                    val books = s.books.filter { it.abbrev in abbrevs }
                    if (books.isEmpty()) continue
                    item(key = title) {
                        space.skipit.biblion.ui.common.SectionLabel(title, upper = true, modifier = Modifier.padding(top = 12.dp))
                    }
                    items(books, key = { it.abbrev }) { b ->
                        space.skipit.biblion.ui.common.ListRow(
                            b.name, bold = b.id == s.book?.id,
                            meta = if (b.chapters == 1) "1 capitol" else "${b.chapters} capitole",
                            onClick = { if (b.chapters == 1) onPick(b, 1) else onStep(PickerStep.Chapters(b, fromBooks = true)) },
                        )
                    }
                }
            }
            is PickerStep.Chapters -> Column(
                Modifier.verticalScroll(rememberScrollState()).padding(start = 20.dp, end = 20.dp, top = 16.dp, bottom = 20.dp + bottom),
            ) {
                space.skipit.biblion.ui.common.SectionLabel("Capitolul", upper = true)
                FlowRow(horizontalArrangement = Arrangement.spacedBy(10.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    for (c in 1..step.book.chapters) {
                        val current = step.book.id == s.book?.id && c == s.chapter
                        val shape = androidx.compose.foundation.shape.CircleShape
                        Surface(
                            onClick = { onPick(step.book, c) },
                            shape = shape,
                            color = if (current) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.surface,
                            border = if (current) null else androidx.compose.foundation.BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant),
                            modifier = Modifier.size(52.dp),
                        ) {
                            androidx.compose.foundation.layout.Box(contentAlignment = Alignment.Center) {
                                Text(
                                    "$c", style = MaterialTheme.typography.titleMedium,
                                    color = if (current) MaterialTheme.colorScheme.onPrimary else MaterialTheme.colorScheme.onSurface,
                                    fontWeight = if (current) FontWeight.SemiBold else FontWeight.Normal,
                                )
                            }
                        }
                    }
                }
            }
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
internal fun VerseView(v: Verse, language: Language, highlighted: Boolean, showRo: Boolean, audio: AudioPlayer, onTap: (Int, String) -> Unit) {
    Surface(
        shape = RoundedCornerShape(12.dp),
        color = if (highlighted) MaterialTheme.colorScheme.primaryContainer.copy(alpha = 0.35f) else MaterialTheme.colorScheme.surface,
    ) {
        Column(Modifier.padding(8.dp)) {
            if (language == Language.HE) {
                // de la dreapta la stanga: numarul versetului in dreapta, cuvintele curg spre stanga
                androidx.compose.runtime.CompositionLocalProvider(
                    androidx.compose.ui.platform.LocalLayoutDirection provides androidx.compose.ui.unit.LayoutDirection.Rtl,
                ) {
                    Row(verticalAlignment = Alignment.Top) {
                        Text("${v.number}", style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.primary, modifier = Modifier.padding(top = 10.dp, end = 8.dp))
                        HebrewWords(v.gr, Modifier.weight(1f), onTap = onTap)
                        if (audio.has(v.audio)) SpeakerButton(audio, v.audio, size = 40)
                    }
                }
            } else Row(verticalAlignment = Alignment.Top) {
                Text("${v.number}", style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.primary, modifier = Modifier.padding(top = 6.dp, end = 8.dp))
                FlowRow(Modifier.weight(1f), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    var wi = 0
                    for (tok in v.gr.split(Regex("\\s+")).filter { it.isNotEmpty() }) {
                        val isWord = tok.any { it.isLetter() }
                        val index = if (isWord) wi++ else -1
                        val clean = tok.trim { !it.isLetter() && it != '̓' && it != '̔' }
                        Text(
                            tok,
                            fontFamily = Gentium,
                            fontSize = gsp(24),
                            lineHeight = gsp(36),
                            modifier = if (isWord) Modifier.clickable { onTap(index, clean) }.padding(vertical = 2.dp) else Modifier,
                        )
                    }
                }
                if (audio.has(v.audio)) SpeakerButton(audio, v.audio, size = 40)
            }
            if (showRo && v.ro.isNotEmpty()) {
                Text(v.ro, style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant, modifier = Modifier.padding(start = 24.dp, top = 4.dp))
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
internal fun WordSheet(d: WordDetail, audio: AudioPlayer, onDismiss: () -> Unit) {
    if (d.language == Language.HE) return HebrewWordSheet(d, onDismiss)
    val sheet = rememberModalBottomSheetState(skipPartiallyExpanded = true)
    val audioFile = d.formInfo?.audio ?: d.lemma?.audio?.takeIf { d.lemma.lemma == d.form }
    LaunchedEffect(d) { audio.play(audioFile) }
    ModalBottomSheet(onDismissRequest = onDismiss, sheetState = sheet) {
        space.skipit.biblion.ui.common.HideSystemBarsInDialog()
        Column(
            Modifier.fillMaxWidth().verticalScroll(rememberScrollState()).padding(horizontal = 24.dp).padding(bottom = 32.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) {
                    Text(d.form, fontFamily = Gentium, fontSize = gsp(36))
                    d.formInfo?.let { Text("se citește „${it.pron}”", style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant) }
                }
                SpeakerButton(audio, audioFile)
            }
            HorizontalDivider()
            d.lemma?.let { l ->
                Label("Forma de dicționar")
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text(l.dict, fontFamily = Gentium, fontSize = gsp(22), modifier = Modifier.weight(1f))
                    if (l.audio != audioFile) SpeakerButton(audio, l.audio, size = 40)
                }
                Text("se citește „${l.pron}” · apare de ${l.freq} ori în NT", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                Label("Sens")
                Text(l.gloss.ifEmpty { "(fără sens în română în datele sursă)" }, fontFamily = Gentium, fontSize = gsp(20))
            }
            d.morph?.let { m ->
                Label("Analiză gramaticală")
                Text(m.ro, fontFamily = Gentium, fontSize = gsp(19))
                Text("cod Nestle1904: ${m.code}", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                when {
                    d.note != null -> Note(d.note)
                    !m.taught -> Note("Această formă (${m.ro.split(", ").drop(1).take(3).joinToString(", ")}) nu face parte din lecțiile v1. O vei învăța mai târziu; până atunci, folosește sensul de mai sus.")
                }
            }
            d.lemma?.expl?.takeIf { it.isNotBlank() }?.let {
                Label("Știai că...")
                Text(it, fontFamily = Gentium, fontSize = gsp(17), lineHeight = gsp(24))
            }
            Text("Lexicon: STEPBible (CC BY 4.0) · Morfologie: Nestle1904 (CC0)", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
    }
}

@Composable
private fun Label(t: String) = Text(t, style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.primary, fontWeight = FontWeight.Bold)

@Composable
private fun Note(t: String) {
    Surface(color = MaterialTheme.colorScheme.secondaryContainer, shape = RoundedCornerShape(12.dp)) {
        Text(t, fontFamily = Gentium, fontSize = gsp(17), lineHeight = gsp(24), modifier = Modifier.padding(12.dp), color = MaterialTheme.colorScheme.onSecondaryContainer)
    }
}

/**
 * Cuvintele unui verset ebraic (in directia data de parinte, RTL): grupurile dintre spatii,
 * fiecare cu bucatile lui legate prin maqaf; fiecare bucata cu litere se poate apasa separat.
 */
@OptIn(ExperimentalLayoutApi::class)
@Composable
internal fun HebrewWords(text: String, modifier: Modifier = Modifier, size: Int = 26, onTap: (Int, String) -> Unit) {
    val chunks = remember(text) { Hebrew.chunks(text) }
    FlowRow(modifier, horizontalArrangement = Arrangement.spacedBy(7.dp)) {
        for (chunk in chunks) {
            Row {
                for (p in chunk) {
                    val word = p.word
                    Text(
                        p.text,
                        fontFamily = EzraSil,
                        fontSize = gsp(size),
                        lineHeight = gsp(size) * 1.5f,
                        modifier = if (word != null) Modifier.clickable { onTap(word, p.form) } else Modifier,
                    )
                }
            }
        }
    }
}

/** Foaia unui cuvant ebraic: partile lui, lema, sensul, analiza OSHB in romana. */
@OptIn(ExperimentalMaterial3Api::class, ExperimentalLayoutApi::class)
@Composable
private fun HebrewWordSheet(d: WordDetail, onDismiss: () -> Unit) {
    val sheet = rememberModalBottomSheetState(skipPartiallyExpanded = true)
    val muted = MaterialTheme.colorScheme.onSurfaceVariant
    ModalBottomSheet(onDismissRequest = onDismiss, sheetState = sheet) {
        space.skipit.biblion.ui.common.HideSystemBarsInDialog()
        Column(
            Modifier.fillMaxWidth().verticalScroll(rememberScrollState()).padding(horizontal = 24.dp).padding(bottom = 32.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            Text(d.form, fontFamily = EzraSil, fontSize = gsp(36), lineHeight = gsp(36) * 1.5f)
            if (d.parts.isNotEmpty()) {
                Label("Părțile cuvântului")
                for ((piece, meaning) in d.parts) {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Text(piece, fontFamily = EzraSil, fontSize = gsp(24), lineHeight = gsp(24) * 1.5f)
                        Text(" — ${meaning.ifEmpty { "…" }}", fontFamily = Gentium, fontSize = gsp(18))
                    }
                }
            }
            HorizontalDivider()
            d.lemma?.let { l ->
                Label("Forma de dicționar")
                Text(l.dict, fontFamily = EzraSil, fontSize = gsp(26), lineHeight = gsp(26) * 1.5f)
                Text("se citește „${l.pron}” · apare de ${l.freq} ori în VT", style = MaterialTheme.typography.bodySmall, color = muted)
                Label("Sens")
                Text(l.gloss.ifEmpty { "(fără sens în română în datele sursă)" }, fontFamily = Gentium, fontSize = gsp(20))
            }
            d.morph?.let { m ->
                Label("Analiză gramaticală")
                Text(m.ro, fontFamily = Gentium, fontSize = gsp(19))
            }
            d.lemma?.expl?.takeIf { it.isNotBlank() }?.let {
                Label("Știai că...")
                Text(it, fontFamily = Gentium, fontSize = gsp(17), lineHeight = gsp(24))
            }
            Text(HEBREW_SOURCES, style = MaterialTheme.typography.bodySmall, color = muted)
        }
    }
}
