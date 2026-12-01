package space.skipit.biblion.ui.reader

import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.KeyboardArrowLeft
import androidx.compose.material.icons.automirrored.filled.KeyboardArrowRight
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilterChip
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.OutlinedButton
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
)

data class ReaderState(
    val books: List<Book> = emptyList(),
    val book: Book? = null,
    val chapter: Int = 1,
    val verses: List<Verse> = emptyList(),
    val highlight: IntRange? = null,
    val detail: WordDetail? = null,
)

class ReaderViewModel(private val repo: Repository) : ViewModel() {
    private val _state = MutableStateFlow(ReaderState())
    val state: StateFlow<ReaderState> = _state.asStateFlow()

    init {
        viewModelScope.launch {
            val books = withContext(Dispatchers.IO) { repo.content.books() }
            _state.value = ReaderState(books = books)
            open("jo", 1, 1..5)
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
    return WordDetail(form, c.form(form), c.lemma(ref.lemma), c.morph(ref.morph), note)
}

@Composable
fun ReaderScreen(vm: ReaderViewModel, audio: AudioPlayer, showRo: Boolean, onToggleRo: (Boolean) -> Unit) {
    val s by vm.state.collectAsStateWithLifecycle()
    Column {
        ReaderBar(s, vm, showRo, onToggleRo)
        HorizontalDivider()
        LazyColumn(contentPadding = PaddingValues(start = 16.dp, end = 16.dp, top = 16.dp, bottom = 16.dp + space.skipit.biblion.ui.common.LocalBottomBarInset.current), verticalArrangement = Arrangement.spacedBy(14.dp)) {
            items(s.verses, key = { it.number }) { v ->
                VerseView(v, highlighted = s.highlight?.contains(v.number) == true, showRo = showRo, audio = audio) { i, f -> vm.tapWord(v, i, f) }
            }
            item {
                Spacer(Modifier.height(8.dp))
                Text(
                    "Text: Nestle 1904 (domeniu public) · Morfologie: Nestle1904 (CC0) · Lexicon: STEPBible (CC BY 4.0) · Traducere: Cornilescu (RCCV)",
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
            }
        }
    }
    s.detail?.let { WordSheet(it, audio, onDismiss = vm::closeDetail) }
}

@Composable
private fun ReaderBar(s: ReaderState, vm: ReaderViewModel, showRo: Boolean, onToggleRo: (Boolean) -> Unit) {
    var bookMenu by remember { mutableStateOf(false) }
    var chapterMenu by remember { mutableStateOf(false) }
    val book = s.book
    Row(Modifier.fillMaxWidth().padding(horizontal = 8.dp, vertical = 6.dp), verticalAlignment = Alignment.CenterVertically) {
        IconButton(onClick = { if (book != null && s.chapter > 1) vm.select(book, s.chapter - 1) }) {
            Icon(Icons.AutoMirrored.Filled.KeyboardArrowLeft, contentDescription = "Capitolul anterior")
        }
        Column {
            OutlinedButton(onClick = { bookMenu = true }) { Text(book?.name ?: "…") }
            DropdownMenu(expanded = bookMenu, onDismissRequest = { bookMenu = false }) {
                s.books.forEach { b -> DropdownMenuItem(text = { Text(b.name) }, onClick = { bookMenu = false; vm.select(b, 1) }) }
            }
        }
        Spacer(Modifier.padding(4.dp))
        Column {
            OutlinedButton(onClick = { chapterMenu = true }) { Text("${s.chapter}") }
            DropdownMenu(expanded = chapterMenu, onDismissRequest = { chapterMenu = false }) {
                (1..(book?.chapters ?: 1)).forEach { c ->
                    DropdownMenuItem(text = { Text("Capitolul $c") }, onClick = { chapterMenu = false; book?.let { vm.select(it, c) } })
                }
            }
        }
        IconButton(onClick = { if (book != null && s.chapter < book.chapters) vm.select(book, s.chapter + 1) }) {
            Icon(Icons.AutoMirrored.Filled.KeyboardArrowRight, contentDescription = "Capitolul următor")
        }
        Spacer(Modifier.weight(1f))
        FilterChip(selected = showRo, onClick = { onToggleRo(!showRo) }, label = { Text("RO") })
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
internal fun VerseView(v: Verse, highlighted: Boolean, showRo: Boolean, audio: AudioPlayer, onTap: (Int, String) -> Unit) {
    Surface(
        shape = RoundedCornerShape(12.dp),
        color = if (highlighted) MaterialTheme.colorScheme.primaryContainer.copy(alpha = 0.35f) else MaterialTheme.colorScheme.surface,
    ) {
        Column(Modifier.padding(8.dp)) {
            Row(verticalAlignment = Alignment.Top) {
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
    val sheet = rememberModalBottomSheetState(skipPartiallyExpanded = true)
    val audioFile = d.formInfo?.audio ?: d.lemma?.audio?.takeIf { d.lemma.lemma == d.form }
    LaunchedEffect(d) { audio.play(audioFile) }
    ModalBottomSheet(onDismissRequest = onDismiss, sheetState = sheet) {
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
