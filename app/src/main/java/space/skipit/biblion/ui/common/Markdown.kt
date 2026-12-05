package space.skipit.biblion.ui.common

import androidx.compose.foundation.clickable
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.BoxWithConstraints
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
import androidx.compose.material3.LocalTextStyle
import androidx.compose.runtime.remember
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.text.TextMeasurer
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.rememberTextMeasurer
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.unit.TextUnit
import space.skipit.biblion.data.Language
import space.skipit.biblion.ui.theme.Gentium
import space.skipit.biblion.ui.theme.fontOf
import space.skipit.biblion.ui.theme.gsp

/**
 * Un Markdown minimal pentru cardurile de teorie:
 * paragrafe, **bold**, tabele (randuri care incep cu "|"), sfaturi ("> ") si liste ("- ").
 */
@Composable
fun MarkdownText(body: String, modifier: Modifier = Modifier) {
    val blocks = parseBlocks(body)
    // in ebraica: bucatile ebraice cu Ezra SIL si randuri mai inalte (1,5), ca vocalele sa nu se taie
    val he = hebrewNow()
    val hf = if (he) fontOf(Language.HE) else null
    Column(modifier, verticalArrangement = Arrangement.spacedBy(12.dp)) {
        for (b in blocks) when (b) {
            is Block.Para -> Text(inline(b.text, hf), fontFamily = Gentium, fontSize = gsp(18), lineHeight = gsp(if (he) 27 else 26))
            is Block.Tip -> Text(
                inline(b.text, hf),
                fontFamily = Gentium, fontSize = gsp(17), lineHeight = gsp(if (he) 26 else 24),
                color = MaterialTheme.colorScheme.onSecondaryContainer,
                modifier = Modifier.fillMaxWidth()
                    .background(MaterialTheme.colorScheme.secondaryContainer, RoundedCornerShape(12.dp))
                    .padding(12.dp),
            )
            is Block.Table -> TableView(b.rows, hf)
        }
    }
}

@Composable
private fun TableView(rows: List<List<String>>, hf: FontFamily?) {
    val cols = rows.maxOf { it.size }
    val line = MaterialTheme.colorScheme.outlineVariant
    val audio = space.skipit.biblion.audio.LocalAudio.current
    val small = cols > 4
    val fontSize = if (small) gsp(14) else gsp(17)
    val padH = if (small) 4.dp else 10.dp
    val base = LocalTextStyle.current.merge(
        TextStyle(fontFamily = Gentium, fontSize = fontSize, lineHeight = if (hf != null) fontSize * 1.5f else TextUnit.Unspecified),
    )
    val measurer = rememberTextMeasurer()
    val density = LocalDensity.current
    BoxWithConstraints(Modifier.fillMaxWidth()) {
        // coloanele se fac dupa continut, ca niciun cuvant sa nu se rupa la jumatate („înseamn-ă”)
        val weights = remember(rows, base, maxWidth, density) {
            with(density) { columnWeights(rows, cols, measurer, base, (padH * 2 + 1.dp).toPx(), maxWidth.toPx(), hf) }
        }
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
                            inline(row.getOrElse(c) { "" }, hf),
                            fontFamily = Gentium,
                            fontSize = fontSize,
                            lineHeight = base.lineHeight,
                            fontWeight = if (r == 0) FontWeight.Bold else FontWeight.Normal,
                            modifier = Modifier.weight(weights[c]).fillMaxHeight()
                                .then(if (speakable) Modifier.clickable { audio?.speak(plain) } else Modifier)
                                .border(0.5.dp, line)
                                .padding(horizontal = padH, vertical = 8.dp),
                        )
                    }
                }
            }
        }
    }
}

/**
 * Latimea coloanelor, ca la tabelele din browser: fiecare coloana primeste cel putin cat cel mai
 * lung cuvant al ei; restul spatiului se imparte dupa cat text mai are fiecare coloana.
 * `pad` = spatiul din celula in afara textului, `avail` = latimea tabelului (ambele in pixeli).
 */
private fun columnWeights(
    rows: List<List<String>>, cols: Int, measurer: TextMeasurer, base: TextStyle, pad: Float, avail: Float,
    hf: FontFamily? = null,
): List<Float> {
    val minW = FloatArray(cols)
    val maxW = FloatArray(cols)
    fun width(text: AnnotatedString, style: TextStyle) =
        measurer.measure(text, style, softWrap = false, maxLines = 1).size.width + pad
    rows.forEachIndexed { r, row ->
        val style = if (r == 0) base.copy(fontWeight = FontWeight.Bold) else base
        for (c in 0 until cols) {
            val text = row.getOrElse(c) { "" }
            if (text.isBlank()) continue
            maxW[c] = maxOf(maxW[c], width(inline(text, hf), style))
            // cuvintele dintr-un **...** sunt aldine: le masuram aldine, ca sa nu iasa mai inguste
            val wordStyle = if ("**" in text) style.copy(fontWeight = FontWeight.Bold) else style
            for (w in text.replace("**", "").split(' ')) {
                if (w.isNotEmpty()) minW[c] = maxOf(minW[c], width(inline(w, hf), wordStyle))
            }
        }
    }
    val sumMin = minW.sum()
    val sumMax = maxW.sum()
    val w = when {
        sumMax <= avail -> maxW // totul incape pe cate un rand
        sumMin >= avail -> minW // nici cuvintele nu incap: macar proportional cu ele
        else -> {
            val spread = FloatArray(cols) { maxW[it] - minW[it] }
            val total = spread.sum()
            FloatArray(cols) { minW[it] + (avail - sumMin) * (if (total > 0f) spread[it] / total else 1f / cols) }
        }
    }
    return w.map { maxOf(it, 1f) }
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

/** **bold** -> AnnotatedString; cu `hebrewFont`, bucatile ebraice primesc fontul ebraic. */
fun inline(text: String, hebrewFont: FontFamily? = null): AnnotatedString =
    if (hebrewFont == null) inlineBold(text) else inlineBold(text).withScript(hebrewFont)

private fun inlineBold(text: String): AnnotatedString = buildAnnotatedString {
    val parts = text.split("**")
    parts.forEachIndexed { i, p ->
        if (i % 2 == 1) {
            pushStyle(SpanStyle(fontWeight = FontWeight.Bold))
            append(p)
            pop()
        } else append(p)
    }
}
