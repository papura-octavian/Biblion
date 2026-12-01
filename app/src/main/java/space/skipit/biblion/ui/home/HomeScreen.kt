package space.skipit.biblion.ui.home

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Check
import androidx.compose.material.icons.filled.Lock
import androidx.compose.material.icons.filled.PlayArrow
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.map
import androidx.compose.runtime.remember
import space.skipit.biblion.data.AppSettings
import space.skipit.biblion.data.LessonMeta
import space.skipit.biblion.data.Repository
import space.skipit.biblion.data.currentStreak
import space.skipit.biblion.data.today

data class LessonRow(val meta: LessonMeta, val done: Boolean, val unlocked: Boolean, val current: Boolean, val roundsDone: Int = 0)

@Composable
fun HomeScreen(repo: Repository, settings: AppSettings, onLesson: (String) -> Unit, onLocked: () -> Unit) {
    val progressFlow: Flow<Map<String, space.skipit.biblion.data.LessonProgress>> = remember(repo) {
        repo.progress.map { l -> l.associateBy { it.lessonId } }
    }
    val progress by progressFlow.collectAsStateWithLifecycle(initialValue = emptyMap())
    val done = progress.values.filter { it.completed }.map { it.lessonId }.toSet()
    val rows = buildRows(repo.lessons, done).map { it.copy(roundsDone = progress[it.meta.id]?.roundsDone ?: 0) }
    val firstOpen = rows.indexOfFirst { it.current }
    val listState = rememberLazyListState()
    val byUnit = rows.groupBy { it.meta.unit }
    // pozitia in lista (antet + unitati + lectii) pentru lectia curenta
    LaunchedEffect(firstOpen) {
        if (firstOpen > 2) {
            var idx = 1
            for (u in repo.units) {
                val ls = byUnit[u.id] ?: continue
                val pos = ls.indexOfFirst { it.current }
                if (pos >= 0) { listState.scrollToItem(idx + pos); break }
                idx += 1 + ls.size
            }
        }
    }
    LazyColumn(state = listState, contentPadding = PaddingValues(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        item { StatsCard(settings, done.size, repo.lessons.size) }
        for (u in repo.units) {
            val ls = byUnit[u.id] ?: continue
            item(key = "u_" + u.id) {
                Column(Modifier.padding(top = 18.dp, bottom = 4.dp)) {
                    if (u.tag.isNotEmpty()) {
                        Text(u.tag, style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.primary)
                    }
                    Text(u.title, style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold)
                    if (u.subtitle.isNotEmpty()) Text(u.subtitle, style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    val d = ls.count { it.done }
                    if (ls.any { it.meta.id == u.id + "_test" && it.done }) {
                        Text("✓ Stăpânită", style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.secondary)
                    }
                    LinearProgressIndicator(progress = { d.toFloat() / ls.size }, modifier = Modifier.fillMaxWidth().padding(top = 8.dp), trackColor = MaterialTheme.colorScheme.surfaceVariant)
                }
            }
            items(ls, key = { it.meta.id }) { r -> LessonItem(r, onLesson, onLocked) }
        }
    }
}

fun buildRows(lessons: List<LessonMeta>, done: Set<String>): List<LessonRow> {
    val firstNotDone = lessons.indexOfFirst { it.id !in done }
    return lessons.mapIndexed { i, m ->
        val isDone = m.id in done
        LessonRow(m, isDone, unlocked = isDone || i == firstNotDone || firstNotDone == -1, current = i == firstNotDone)
    }
}

@Composable
fun StatsCard(s: AppSettings, done: Int, total: Int?) {
    Card(colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.primaryContainer)) {
        Row(Modifier.fillMaxWidth().padding(16.dp), horizontalArrangement = Arrangement.SpaceAround) {
            Stat("${s.currentStreak(today())}", "zile la rând")
            Stat("${s.xp}", "XP")
            Stat(if (total != null) "$done/$total" else "$done", "lecții")
        }
    }
}

@Composable
private fun Stat(value: String, label: String) {
    Column(horizontalAlignment = Alignment.CenterHorizontally) {
        Text(value, style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold, color = MaterialTheme.colorScheme.onPrimaryContainer)
        Text(label, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onPrimaryContainer)
    }
}

@Composable
private fun LessonItem(r: LessonRow, onLesson: (String) -> Unit, onLocked: () -> Unit) {
    val container = when {
        r.current -> MaterialTheme.colorScheme.primary
        r.done -> MaterialTheme.colorScheme.secondaryContainer
        else -> MaterialTheme.colorScheme.surfaceContainerHigh
    }
    val content = when {
        r.current -> MaterialTheme.colorScheme.onPrimary
        r.done -> MaterialTheme.colorScheme.onSecondaryContainer
        else -> MaterialTheme.colorScheme.onSurfaceVariant
    }
    Surface(
        onClick = { if (r.unlocked) onLesson(r.meta.id) else onLocked() },
        shape = RoundedCornerShape(16.dp),
        color = MaterialTheme.colorScheme.surface,
        border = BorderStroke(if (r.current) 2.dp else 1.dp, if (r.current) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.outlineVariant),
        modifier = Modifier.fillMaxWidth(),
    ) {
        Row(Modifier.padding(12.dp), verticalAlignment = Alignment.CenterVertically) {
            Surface(shape = CircleShape, color = container, modifier = Modifier.size(44.dp)) {
                Box(contentAlignment = Alignment.Center) {
                    Icon(
                        when {
                            r.done -> Icons.Default.Check
                            r.unlocked -> Icons.Default.PlayArrow
                            else -> Icons.Default.Lock
                        },
                        contentDescription = null,
                        tint = content,
                    )
                }
            }
            Spacer(Modifier.width(14.dp))
            Column(Modifier.weight(1f)) {
                Text("Lecția ${r.meta.ord}", style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
                Text(r.meta.title, style = MaterialTheme.typography.titleMedium)
                if (!r.done && r.roundsDone in 1 until r.meta.rounds) {
                    Text(
                        "Runda ${r.roundsDone + 1} din ${r.meta.rounds}",
                        style = MaterialTheme.typography.labelMedium,
                        color = MaterialTheme.colorScheme.primary,
                    )
                }
            }
            if (r.current) Text(if (r.roundsDone > 0) "Continuă" else "Începe", color = MaterialTheme.colorScheme.primary, fontWeight = FontWeight.Bold)
        }
    }
}
