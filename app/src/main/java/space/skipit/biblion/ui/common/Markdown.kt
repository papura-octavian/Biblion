package space.skipit.biblion.ui.common

import androidx.compose.foundation.clickable
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.IntrinsicSize
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.text.AnnotatedString
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import space.skipit.biblion.ui.theme.Gentium
import space.skipit.biblion.ui.theme.gsp

/**
 * Un Markdown minimal pentru cardurile de teorie:
 * paragrafe, **bold**, tabele (randuri care incep cu "|"), sfaturi ("> ") si liste ("- ").
 */
@Composable
fun MarkdownText(body: String, modifier: Modifier = Modifier) {
    val blocks = parseBlocks(body)
    Column(modifier, verticalArrangement = Arrangement.spacedBy(12.dp)) {
        for (b in blocks) when (b) {
            is Block.Para -> Text(inline(b.text), fontFamily = Gentium, fontSize = gsp(18), lineHeight = gsp(26))
            is Block.Tip -> Text(
                inline(b.text),
                fontFamily = Gentium, fontSize = gsp(17), lineHeight = gsp(24),
                color = MaterialTheme.colorScheme.onSecondaryContainer,
                modifier = Modifier.fillMaxWidth()
                    .background(MaterialTheme.colorScheme.secondaryContainer, RoundedCornerShape(12.dp))
                    .padding(12.dp),
            )
            is Block.Table -> TableView(b.rows)
        }
    }
}

@Composable
private fun TableView(rows: List<List<String>>) {
    val cols = rows.maxOf { it.size }
    val line = MaterialTheme.colorScheme.outlineVariant
    val audio = space.skipit.biblion.audio.LocalAudio.current
    Column(Modifier.fillMaxWidth().border(1.dp, line, RoundedCornerShape(8.dp))) {
        rows.forEachIndexed { r, row ->
            Row(
                Modifier.fillMaxWidth().height(IntrinsicSize.Min)
                    .background(if (r == 0) MaterialTheme.colorScheme.surfaceVariant else MaterialTheme.colorScheme.surface),
            ) {
                for (c in 0 until cols) {
                    // o forma greaca din tabel se aude la atingere (daca are audio)
                    val plain = row.getOrElse(c) { "" }.replace("*", "")
                    val speakable = r > 0 && audio?.canSpeak(plain) == true
                    Text(
                        inline(row.getOrElse(c) { "" }),
                        fontFamily = Gentium,
                        fontSize = if (cols > 4) gsp(14) else gsp(17),
                        fontWeight = if (r == 0) FontWeight.Bold else FontWeight.Normal,
                        modifier = Modifier.weight(1f).fillMaxHeight()
                            .then(if (speakable) Modifier.clickable { audio?.speak(plain) } else Modifier)
                            .border(0.5.dp, line)
                            .padding(horizontal = if (cols > 4) 4.dp else 10.dp, vertical = 8.dp),
                    )
                }
            }
        }
    }
}

private sealed interface Block {
    data class Para(val text: String) : Block
    data class Tip(val text: String) : Block
    data class Table(val rows: List<List<String>>) : Block
}

private fun parseBlocks(body: String): List<Block> {
    val out = mutableListOf<Block>()
    val para = StringBuilder()
    val table = mutableListOf<List<String>>()
    fun flushPara() {
        if (para.isNotBlank()) out += Block.Para(para.toString().trim())
        para.clear()
    }
    fun flushTable() {
        if (table.isNotEmpty()) out += Block.Table(table.toList())
        table.clear()
    }
    for (raw in body.lines()) {
        val line = raw.trim()
        when {
            line.isEmpty() -> { flushPara(); flushTable() }
            line.startsWith("|") -> {
                flushPara()
                table += line.trim('|').split('|').map { it.trim() }
            }
            line.startsWith(">") -> {
                flushPara(); flushTable()
                out += Block.Tip(line.removePrefix(">").trim())
            }
            line.startsWith("- ") -> {
                flushTable()
                if (para.isNotEmpty()) para.append('\n')
                para.append("•  ").append(line.removePrefix("- "))
            }
            else -> {
                flushTable()
                if (para.isNotEmpty()) para.append(if (line.matches(Regex("^\\d+\\. .*"))) "\n" else " ")
                para.append(line)
            }
        }
    }
    flushPara(); flushTable()
    return out
}

/** **bold** -> AnnotatedString */
fun inline(text: String): AnnotatedString = buildAnnotatedString {
    val parts = text.split("**")
    parts.forEachIndexed { i, p ->
        if (i % 2 == 1) {
            pushStyle(SpanStyle(fontWeight = FontWeight.Bold))
            append(p)
            pop()
        } else append(p)
    }
}
