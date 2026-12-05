package space.skipit.biblion.ui.reader

import android.content.ActivityNotFoundException
import android.content.Intent
import android.net.Uri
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
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material3.Button
import androidx.compose.material3.FilledTonalButton
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalLayoutDirection
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.LayoutDirection
import androidx.compose.ui.unit.dp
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
import space.skipit.biblion.data.Repository
import space.skipit.biblion.data.Song
import space.skipit.biblion.data.SongLine
import space.skipit.biblion.data.SongWord
import space.skipit.biblion.hebrew.Hebrew
import space.skipit.biblion.ui.lesson.SpeakerButton
import space.skipit.biblion.ui.theme.EzraSil
import space.skipit.biblion.ui.theme.gsp

data class SongState(val song: Song? = null, val detail: WordDetail? = null)

class SongViewModel(private val repo: Repository, id: String) : ViewModel() {
    private val _state = MutableStateFlow(SongState())
    val state: StateFlow<SongState> = _state.asStateFlow()

    init {
        viewModelScope.launch {
            val song = withContext(Dispatchers.IO) { repo.content.song(id) }
            _state.update { it.copy(song = song) }
        }
    }

    /** Foaia cuvantului, ca in Citire: din versetul lui si de pe pozitia lui in verset. */
    fun tapWord(w: SongWord) {
        viewModelScope.launch {
            val d = withContext(Dispatchers.IO) {
                val (book, c, v) = w.verseRef
                val verse = repo.content.verse(book, c, v) ?: return@withContext null
                loadWordDetail(repo, verse, w.index, w.form.filter { Hebrew.isLetter(it) || Hebrew.isPoint(it) })
            } ?: return@launch
            _state.update { it.copy(detail = d) }
        }
    }

    fun closeDetail() = _state.update { it.copy(detail = null) }
}

/** Banda de sus din Citire (doar in ebraica): cate un card pentru fiecare cantare. */
@Composable
internal fun SongBand(songs: List<Song>, onSong: (String) -> Unit) {
    Column {
        Text("Cântări din Scriptură", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
        Spacer(Modifier.height(8.dp))
        LazyRow(horizontalArrangement = Arrangement.spacedBy(10.dp), contentPadding = PaddingValues(end = 8.dp)) {
            items(songs, key = { it.id }) { s ->
                Surface(
                    shape = RoundedCornerShape(16.dp),
                    color = MaterialTheme.colorScheme.secondaryContainer,
                    modifier = Modifier.width(230.dp).clickable { onSong(s.id) },
                ) {
                    Column(Modifier.padding(14.dp)) {
                        CompositionLocalProvider(LocalLayoutDirection provides LayoutDirection.Rtl) {
                            Text(
                                s.first, fontFamily = EzraSil, fontSize = gsp(22), maxLines = 1,
                                overflow = TextOverflow.Ellipsis, modifier = Modifier.fillMaxWidth(),
                            )
                        }
                        Spacer(Modifier.height(6.dp))
                        Text(s.title, style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.Bold, maxLines = 2)
                        Text(s.ref, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                }
            }
        }
        Spacer(Modifier.height(6.dp))
        HorizontalDivider()
    }
}

/** Pagina cantarii: linkul (in afara aplicatiei), sectiunile cu randurile apasabile, versetele, lectia. */
@Composable
fun SongScreen(vm: SongViewModel, audio: AudioPlayer, onBack: () -> Unit, onLesson: (String) -> Unit) {
    val s by vm.state.collectAsStateWithLifecycle()
    val context = LocalContext.current
    Column(Modifier.fillMaxSize().statusBarsPadding().navigationBarsPadding()) {
        IconButton(onClick = onBack, modifier = Modifier.padding(4.dp)) { Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = "Înapoi") }
        val song = s.song ?: return@Column
        Column(Modifier.verticalScroll(rememberScrollState()).padding(horizontal = 20.dp)) {
            Text(song.title, style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold)
            Text(song.ref, style = MaterialTheme.typography.titleMedium, color = MaterialTheme.colorScheme.primary)
            if (song.artist.isNotEmpty()) {
                Text(song.artist, style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
            song.safeLink?.let { link ->
                Spacer(Modifier.height(12.dp))
                FilledTonalButton(onClick = {
                    // se deschide in YouTube sau in browser, in afara aplicatiei
                    try {
                        context.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(link)))
                    } catch (_: ActivityNotFoundException) {
                    }
                }) { Text("▶ Ascultă cântarea") }
            }
            for (sec in song.sections) {
                Spacer(Modifier.height(20.dp))
                Text(sec.label, style = MaterialTheme.typography.titleMedium, color = MaterialTheme.colorScheme.primary, fontWeight = FontWeight.Bold)
                if (sec.short) continue
                for (line in sec.lines) {
                    Spacer(Modifier.height(8.dp))
                    SongLineView(line, audio, vm::tapWord)
                }
                if (sec.verses.isNotEmpty()) {
                    Spacer(Modifier.height(10.dp))
                    for ((ref, ro) in sec.verses) {
                        Text("$ref  $ro", style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant,
                            modifier = Modifier.padding(bottom = 4.dp))
                    }
                }
            }
            if (song.lesson.isNotEmpty()) {
                Spacer(Modifier.height(24.dp))
                Button(onClick = { onLesson(song.lesson) }, modifier = Modifier.fillMaxWidth()) { Text("Învață versurile") }
            }
            Spacer(Modifier.height(32.dp))
        }
    }
    s.detail?.let { WordSheet(it, audio, onDismiss = vm::closeDetail) }
}

/** Un rand: cuvintele de la dreapta la stanga (fiecare se poate apasa), difuzorul, apoi cum se citeste. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun SongLineView(line: SongLine, audio: AudioPlayer, onTap: (SongWord) -> Unit) {
    Column {
        CompositionLocalProvider(LocalLayoutDirection provides LayoutDirection.Rtl) {
            Row(verticalAlignment = Alignment.Top) {
                FlowRow(Modifier.weight(1f), horizontalArrangement = Arrangement.spacedBy(7.dp)) {
                    // cuvintele legate prin maqaf stau lipite, ca in Citire
                    var k = 0
                    while (k < line.words.size) {
                        Row {
                            do {
                                val w = line.words[k]
                                Text(
                                    line.pieces[k],
                                    fontFamily = EzraSil,
                                    fontSize = gsp(26),
                                    lineHeight = gsp(26) * 1.5f,
                                    modifier = Modifier.clickable { onTap(w) },
                                )
                                k++
                            } while (w.maqaf && k < line.words.size)
                        }
                    }
                }
                SpeakerButton(audio, line.audio, size = 40)
            }
        }
        if (line.pron.isNotEmpty()) {
            Text(line.pron, style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
    }
}
