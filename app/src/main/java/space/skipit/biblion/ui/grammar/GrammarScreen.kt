package space.skipit.biblion.ui.grammar

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.produceState
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import space.skipit.biblion.data.Lesson
import space.skipit.biblion.data.Repository
import space.skipit.biblion.ui.common.MarkdownText
import space.skipit.biblion.ui.theme.Gentium

/** Sectiunea „Gramatica”: toate cardurile de teorie, de recitit oricand. */
@Composable
fun GrammarScreen(repo: Repository, onOpen: (String) -> Unit) {
    val lessons by produceState<List<Lesson>>(emptyList(), repo) {
        value = withContext(Dispatchers.IO) { repo.content.allLessons() }
    }
    val units = repo.units.associateBy { it.id }
    LazyColumn(contentPadding = PaddingValues(start = 16.dp, end = 16.dp, top = 16.dp, bottom = 16.dp + space.skipit.biblion.ui.common.LocalBottomBarInset.current), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        item {
            Text("Gramatică", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold)
            Text(
                if (repo.language == space.skipit.biblion.data.Language.HE && repo.lessons.isEmpty()) space.skipit.biblion.ui.common.HEBREW_COMING
                else "Toate explicațiile și tabelele din lecții.",
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
        }
        var lastUnit = ""
        for (l in lessons) {
            val cards = l.theory.filter { !it.isVocab }
            if (cards.isEmpty()) continue
            if (l.unit != lastUnit) {
                lastUnit = l.unit
                val u = units[l.unit]
                item(key = "h" + l.unit) {
                    Text(
                        "${u?.ord ?: ""}. ${u?.title ?: ""}",
                        style = MaterialTheme.typography.titleMedium,
                        color = MaterialTheme.colorScheme.primary,
                        modifier = Modifier.padding(top = 14.dp),
                    )
                }
            }
            item(key = l.id) {
                Surface(
                    onClick = { onOpen(l.id) },
                    shape = RoundedCornerShape(12.dp),
                    color = MaterialTheme.colorScheme.surfaceContainer,
                    modifier = Modifier.fillMaxWidth(),
                ) {
                    Column(Modifier.padding(14.dp)) {
                        Text(l.title, style = MaterialTheme.typography.titleMedium, fontFamily = Gentium)
                        Text(cards.joinToString(" · ") { it.title }, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                }
            }
        }
    }
}

@Composable
fun TheoryScreen(repo: Repository, lessonId: String, onBack: () -> Unit) {
    val lesson by produceState<Lesson?>(null, lessonId) {
        value = withContext(Dispatchers.IO) { repo.content.lesson(lessonId) }
    }
    Column(Modifier.fillMaxSize().statusBarsPadding().navigationBarsPadding()) {
        IconButton(onClick = onBack, modifier = Modifier.padding(4.dp)) { Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = "Înapoi") }
        val l = lesson ?: return@Column
        Column(Modifier.verticalScroll(rememberScrollState()).padding(horizontal = 20.dp)) {
            Text(l.title, style = MaterialTheme.typography.headlineSmall, fontFamily = Gentium, fontWeight = FontWeight.Bold)
            for (c in l.theory) {
                Spacer(Modifier.height(20.dp))
                Text(c.title, style = MaterialTheme.typography.titleLarge, fontFamily = Gentium, color = MaterialTheme.colorScheme.primary)
                Spacer(Modifier.height(8.dp))
                MarkdownText(c.body)
            }
            Spacer(Modifier.height(32.dp))
        }
    }
}
