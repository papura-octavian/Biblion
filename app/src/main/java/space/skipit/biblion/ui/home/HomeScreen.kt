package space.skipit.biblion.ui.home

import androidx.activity.compose.BackHandler
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.map
import space.skipit.biblion.data.LessonMeta
import space.skipit.biblion.data.LessonProgress
import space.skipit.biblion.data.Repository
import space.skipit.biblion.data.UnitInfo
import space.skipit.biblion.ui.common.Hairline
import space.skipit.biblion.ui.common.LineIcon
import space.skipit.biblion.ui.common.LineIcons
import space.skipit.biblion.ui.common.ListRow
import space.skipit.biblion.ui.common.LocalBottomBarInset
import space.skipit.biblion.ui.common.NumberDot
import space.skipit.biblion.ui.common.Pill
import space.skipit.biblion.ui.common.ProgressLine
import space.skipit.biblion.ui.common.ScreenTitle
import space.skipit.biblion.ui.common.SectionLabel

/** `current` = lectia sugerata (prima neterminata). Toate lectiile se pot deschide. */
data class LessonRow(
    val meta: LessonMeta, val done: Boolean, val current: Boolean, val roundsDone: Int = 0,
    /** La teste: cea mai buna nota (doar informativ). */
    val grade: Double? = null,
)

fun buildRows(lessons: List<LessonMeta>, done: Set<String>): List<LessonRow> {
    val firstNotDone = lessons.indexOfFirst { it.id !in done }
    return lessons.mapIndexed { i, m -> LessonRow(m, m.id in done, current = i == firstNotDone) }
}

/** Invata: lista unitatilor; atingi o unitate si vezi lectiile ei. */
@Composable
fun HomeScreen(repo: Repository, onLesson: (String) -> Unit) {
    val progressFlow: Flow<Map<String, LessonProgress>> = remember(repo) {
        repo.progress.map { l -> l.associateBy { it.lessonId } }
    }
    val progress by progressFlow.collectAsStateWithLifecycle(initialValue = emptyMap())
    val done = progress.values.filter { it.completed }.map { it.lessonId }.toSet()
    val rows = buildRows(repo.lessons, done).map { r ->
        val p = progress[r.meta.id]
        r.copy(
            roundsDone = p?.roundsDone ?: 0,
            grade = p?.takeIf { r.meta.id.endsWith("_test") && it.completed && it.total > 0 }
                ?.let { space.skipit.biblion.data.Grade.of(it.bestCorrect, it.total) },
        )
    }
    val byUnit = rows.groupBy { it.meta.unit }
    var openUnit by rememberSaveable { mutableStateOf<String?>(null) }

    val u = repo.units.firstOrNull { it.id == openUnit }
    if (u != null) {
        BackHandler { openUnit = null }
        UnitScreen(u, repo.units.indexOf(u) + 1, byUnit[u.id] ?: emptyList(), onBack = { openUnit = null }, onLesson = onLesson)
    } else {
        UnitsList(repo.units, byUnit) { openUnit = it }
    }
}

@Composable
private fun UnitsList(units: List<UnitInfo>, byUnit: Map<String, List<LessonRow>>, onOpen: (String) -> Unit) {
    val currentUnit = byUnit.entries.firstOrNull { (_, ls) -> ls.any { it.current } }?.key
    LazyColumn(contentPadding = PaddingValues(start = 20.dp, end = 20.dp, top = 4.dp, bottom = 4.dp + LocalBottomBarInset.current)) {
        item { ScreenTitle("Învață") }
        var lastTag: String? = null
        units.forEachIndexed { i, u ->
            val ls = byUnit[u.id] ?: return@forEachIndexed
            if (u.tag != lastTag) {
                lastTag = u.tag
                item(key = "tag_${u.id}") {
                    SectionLabel(u.tag, upper = true, modifier = Modifier.padding(top = if (i == 0) 4.dp else 20.dp))
                    Hairline()
                }
            }
            item(key = u.id) {
                val d = ls.count { it.done }
                val mastered = ls.any { it.meta.id == u.id + "_test" && it.done }
                ListRow(
                    u.title, { onOpen(u.id) },
                    meta = "$d / ${ls.size}",
                    bold = u.id == currentUnit,
                    leading = { NumberDot("${i + 1}", current = u.id == currentUnit, done = mastered) },
                    below = { ProgressLine(d.toFloat() / ls.size, Modifier.fillMaxWidth(0.7f).padding(top = 6.dp), thin = true) },
                )
            }
        }
    }
}

@Composable
private fun UnitScreen(u: UnitInfo, number: Int, lessons: List<LessonRow>, onBack: () -> Unit, onLesson: (String) -> Unit) {
    val c = MaterialTheme.colorScheme
    val d = lessons.count { it.done }
    LazyColumn(contentPadding = PaddingValues(start = 20.dp, end = 20.dp, top = 4.dp, bottom = 4.dp + LocalBottomBarInset.current)) {
        item {
            Row(Modifier.padding(vertical = 8.dp).size(40.dp).clickable(onClick = onBack), verticalAlignment = Alignment.CenterVertically) {
                LineIcon(LineIcons.Back, c.onSurface, 24.dp, description = "Înapoi")
            }
            Text(
                listOf(u.tag, "unitatea $number").filter { it.isNotEmpty() }.joinToString(" · "),
                style = MaterialTheme.typography.labelMedium, color = c.onSurfaceVariant,
            )
            Text(u.title, style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.SemiBold,
                modifier = Modifier.padding(top = 2.dp))
            if (u.subtitle.isNotEmpty()) {
                Text(u.subtitle, style = MaterialTheme.typography.bodyMedium, color = c.onSurfaceVariant,
                    modifier = Modifier.padding(top = 2.dp))
            }
            Row(Modifier.padding(top = 14.dp, bottom = 16.dp), verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                ProgressLine(if (lessons.isEmpty()) 0f else d.toFloat() / lessons.size, Modifier.weight(1f))
                Text("$d din ${lessons.size}", style = MaterialTheme.typography.labelMedium, color = c.onSurfaceVariant)
            }
            Hairline()
        }
        items(lessons, key = { it.meta.id }) { r ->
            val inProgress = !r.done && r.roundsDone in 1 until r.meta.rounds
            ListRow(
                r.meta.title, { onLesson(r.meta.id) },
                subtitle = when {
                    inProgress -> "runda ${r.roundsDone + 1} din ${r.meta.rounds}"
                    r.grade != null -> "Cea mai bună notă: ${space.skipit.biblion.data.Grade.label(r.grade)}"
                    else -> null
                },
                chevron = false,
                bold = r.current,
                leading = { NumberDot("${r.meta.ord}", current = r.current, done = r.done, size = 28) },
                trailing = if (r.current) ({ Pill(if (r.roundsDone > 0) "Continuă" else "Începe") }) else null,
            )
        }
    }
}
