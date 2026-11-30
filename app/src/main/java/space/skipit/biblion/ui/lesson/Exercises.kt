package space.skipit.biblion.ui.lesson

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.FilledTonalIconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import space.skipit.biblion.R
import space.skipit.biblion.audio.AudioPlayer
import space.skipit.biblion.data.Exercise
import space.skipit.biblion.greek.Greek
import space.skipit.biblion.ui.common.GreekKeyboard
import space.skipit.biblion.ui.theme.Gentium
import space.skipit.biblion.ui.theme.LocalFeedback

/**
 * Starea unui raspuns in curs. `ready` = se poate apasa „Verifica”;
 * `evaluate()` intoarce daca raspunsul e corect.
 */
class AnswerState {
    var ready by mutableStateOf(false)
    var evaluate: () -> Boolean = { false }
    /** Textul raspunsului corect, afisat dupa o greseala. */
    var correctText: String = ""
}

@Composable
fun SpeakerButton(audio: AudioPlayer, file: String?, size: Int = 48) {
    if (!audio.has(file)) return
    FilledTonalIconButton(onClick = { audio.play(file) }, modifier = Modifier.size(size.dp)) {
        androidx.compose.material3.Icon(painterResource(R.drawable.ic_volume), contentDescription = "Ascultă")
    }
}

@Composable
fun ExerciseHeader(ex: Exercise, audio: AudioPlayer, autoPlay: Boolean) {
    LaunchedEffect(ex) { if (autoPlay && ex.audio != null) audio.play(ex.audio) }
    Column(Modifier.fillMaxWidth(), horizontalAlignment = Alignment.CenterHorizontally) {
        Text(ex.question, style = MaterialTheme.typography.titleLarge, textAlign = TextAlign.Center)
        if (ex.greek.isNotEmpty()) {
            Spacer(Modifier.padding(6.dp))
            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                Text(
                    ex.greek,
                    fontFamily = Gentium,
                    fontSize = if (ex.greek.length > 24) 26.sp else 38.sp,
                    lineHeight = if (ex.greek.length > 24) 34.sp else 46.sp,
                    textAlign = TextAlign.Center,
                    modifier = Modifier.weight(1f, fill = false),
                )
                SpeakerButton(audio, ex.audio)
            }
        } else if (ex.audio != null) {
            Spacer(Modifier.padding(6.dp))
            SpeakerButton(audio, ex.audio, size = 72)
        }
        if (ex.sub.isNotEmpty()) {
            Text(ex.sub, fontFamily = Gentium, fontSize = 18.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
        if (ex.meaning.isNotEmpty()) {
            Text(
                "„${ex.meaning}”",
                fontFamily = Gentium, fontSize = 18.sp, textAlign = TextAlign.Center,
                color = MaterialTheme.colorScheme.primary,
            )
        }
    }
}

// ---------------------------------------------------------------- alegere multipla

@Composable
fun MultipleChoice(ex: Exercise, answer: AnswerState, checked: Boolean, seed: Int, onSelectSubmit: () -> Unit = {}) {
    val order = remember(ex, seed) {
        if (ex.fixedOrder) ex.options.indices.toList() else ex.options.indices.shuffled(kotlin.random.Random(seed))
    }
    var selected by remember(ex, seed) { mutableIntStateOf(-1) }
    answer.correctText = ex.options.getOrElse(ex.answerIndex) { "" }
    answer.evaluate = { selected == ex.answerIndex }
    answer.ready = selected >= 0
    val fb = LocalFeedback.current
    Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
        for (i in order) {
            val isSel = i == selected
            val color = when {
                checked && i == ex.answerIndex -> fb.goodContainer
                checked && isSel -> fb.badContainer
                isSel -> MaterialTheme.colorScheme.primaryContainer
                else -> MaterialTheme.colorScheme.surface
            }
            OptionCard(ex.options[i], ex.greekOptions, color, isSel || (checked && i == ex.answerIndex)) {
                if (!checked) selected = i
            }
        }
    }
}

@Composable
fun OptionCard(text: String, greek: Boolean, color: Color, emphasized: Boolean, onClick: () -> Unit) {
    Surface(
        onClick = onClick,
        shape = RoundedCornerShape(14.dp),
        color = color,
        border = BorderStroke(if (emphasized) 2.dp else 1.dp, if (emphasized) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.outlineVariant),
        modifier = Modifier.fillMaxWidth().heightIn(min = 56.dp),
    ) {
        Box(contentAlignment = Alignment.Center, modifier = Modifier.padding(12.dp)) {
            Text(
                text,
                fontFamily = Gentium,
                fontSize = if (greek) 26.sp else 19.sp,
                textAlign = TextAlign.Center,
                modifier = Modifier.fillMaxWidth(),
            )
        }
    }
}

// ---------------------------------------------------------------- potrivire perechi

@Composable
fun MatchPairs(ex: Exercise, answer: AnswerState, audio: AudioPlayer, checked: Boolean, seed: Int) {
    val rightOrder = remember(ex, seed) { ex.pairs.indices.shuffled(kotlin.random.Random(seed + 7)) }
    val leftOrder = remember(ex, seed) { ex.pairs.indices.shuffled(kotlin.random.Random(seed + 3)) }
    var selLeft by remember(ex, seed) { mutableIntStateOf(-1) }
    var selRight by remember(ex, seed) { mutableIntStateOf(-1) }
    val matched = remember(ex, seed) { mutableStateListOf<Int>() }
    var mistakes by remember(ex, seed) { mutableIntStateOf(0) }
    var wrongFlash by remember(ex, seed) { mutableStateOf<Pair<Int, Int>?>(null) }
    answer.ready = matched.size == ex.pairs.size
    answer.evaluate = { mistakes == 0 }
    answer.correctText = ex.pairs.joinToString("; ") { "${it.left ?: ""} = ${it.right}".trimStart(' ', '=') }
    val fb = LocalFeedback.current

    fun tryMatch(l: Int, r: Int) {
        if (l == r) { matched += l; selLeft = -1; selRight = -1 }
        else { mistakes++; wrongFlash = l to r; selLeft = -1; selRight = -1 }
    }

    Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
        Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            for (i in leftOrder) {
                val p = ex.pairs[i]
                val done = i in matched
                val color = when {
                    done -> fb.goodContainer
                    wrongFlash?.first == i -> fb.badContainer
                    selLeft == i -> MaterialTheme.colorScheme.primaryContainer
                    else -> MaterialTheme.colorScheme.surface
                }
                OptionCard(p.left ?: "🔊", greek = p.left != null, color = color, emphasized = selLeft == i) {
                    if (done || checked) return@OptionCard
                    wrongFlash = null
                    p.leftAudio?.let { audio.play(it) }
                    selLeft = i
                    if (selRight >= 0) tryMatch(i, selRight)
                }
            }
        }
        Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            for (i in rightOrder) {
                val done = i in matched
                val color = when {
                    done -> fb.goodContainer
                    wrongFlash?.second == i -> fb.badContainer
                    selRight == i -> MaterialTheme.colorScheme.primaryContainer
                    else -> MaterialTheme.colorScheme.surface
                }
                OptionCard(ex.pairs[i].right, greek = ex.greekRight, color = color, emphasized = selRight == i) {
                    if (done || checked) return@OptionCard
                    wrongFlash = null
                    selRight = i
                    if (selLeft >= 0) tryMatch(selLeft, i)
                }
            }
        }
    }
    if (mistakes > 0) {
        Text("Greșeli: $mistakes", color = fb.bad, modifier = Modifier.padding(top = 8.dp))
    }
}

// ---------------------------------------------------------------- tastare

@Composable
fun TypeAnswer(ex: Exercise, answer: AnswerState, strict: Boolean, checked: Boolean, seed: Int) {
    var text by remember(ex, seed) { mutableStateOf("") }
    answer.ready = text.isNotBlank()
    answer.correctText = ex.answer
    answer.evaluate = {
        val t = Greek.finalSigma(text.trim())
        (listOf(ex.answer) + ex.alternatives).any { Greek.matches(t, it, strict) }
    }
    Column(horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Surface(
            shape = RoundedCornerShape(14.dp),
            border = BorderStroke(2.dp, MaterialTheme.colorScheme.primary),
            modifier = Modifier.fillMaxWidth().heightIn(min = 64.dp),
        ) {
            Text(
                text.ifEmpty { " " } + if (!checked) "▏" else "",
                fontFamily = Gentium,
                fontSize = 30.sp,
                textAlign = TextAlign.Center,
                modifier = Modifier.padding(12.dp),
            )
        }
        Text(
            if (strict) "Verificare strictă: accentele și respirațiile contează." else "Accentele și respirațiile nu sunt obligatorii.",
            style = MaterialTheme.typography.bodySmall,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
        )
        if (!checked) GreekKeyboard(text, onChange = { text = it })
    }
}

// ---------------------------------------------------------------- banca de cuvinte

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun WordBank(ex: Exercise, answer: AnswerState, checked: Boolean, seed: Int) {
    val bank = remember(ex, seed) { ex.tokens.indices.shuffled(kotlin.random.Random(seed)) }
    val chosen = remember(ex, seed) { mutableStateListOf<Int>() }
    answer.ready = chosen.isNotEmpty()
    answer.correctText = ex.answers.firstOrNull()?.joinToString(" ") ?: ""
    answer.evaluate = {
        val got = norm(chosen.joinToString(" ") { ex.tokens[it] }, ex.greekTokens)
        ex.answers.any { norm(it.joinToString(" "), ex.greekTokens) == got }
    }
    Column(verticalArrangement = Arrangement.spacedBy(16.dp)) {
        Surface(
            shape = RoundedCornerShape(14.dp),
            color = MaterialTheme.colorScheme.surfaceContainer,
            modifier = Modifier.fillMaxWidth().heightIn(min = 72.dp),
        ) {
            FlowRow(
                Modifier.padding(10.dp),
                horizontalArrangement = Arrangement.spacedBy(8.dp),
                verticalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                for (i in chosen.toList()) {
                    TokenChip(ex.tokens[i], ex.greekTokens) { if (!checked) chosen.remove(i) }
                }
            }
        }
        FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            for (i in bank) {
                if (i in chosen) {
                    OutlinedButton(onClick = {}, enabled = false) { Text(" ".repeat(ex.tokens[i].length.coerceAtMost(8))) }
                } else {
                    TokenChip(ex.tokens[i], ex.greekTokens) { if (!checked) chosen += i }
                }
            }
        }
    }
}

@Composable
private fun TokenChip(text: String, greek: Boolean, onClick: () -> Unit) {
    OutlinedButton(onClick = onClick, shape = RoundedCornerShape(12.dp)) {
        Text(text, fontFamily = Gentium, fontSize = if (greek) 22.sp else 18.sp, fontWeight = FontWeight.Normal)
    }
}

private fun norm(s: String, greek: Boolean): String =
    if (greek) Greek.bare(s) else s.lowercase().replace(Regex("[\\p{P}]"), "").replace(Regex("\\s+"), " ").trim()
