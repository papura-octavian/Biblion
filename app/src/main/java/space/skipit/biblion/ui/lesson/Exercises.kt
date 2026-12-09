package space.skipit.biblion.ui.lesson

import androidx.compose.foundation.clickable
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.draw.clip
import androidx.compose.ui.layout.onSizeChanged
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.IntrinsicSize
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.height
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
import androidx.compose.ui.layout.Layout
import androidx.compose.ui.layout.Placeable
import androidx.compose.ui.layout.layoutId
import androidx.compose.ui.unit.Constraints
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import space.skipit.biblion.R
import space.skipit.biblion.audio.AudioPlayer
import space.skipit.biblion.data.Exercise
import space.skipit.biblion.greek.Greek
import space.skipit.biblion.ui.common.GreekKeyboard
import androidx.compose.material3.LocalTextStyle
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.ui.platform.LocalLayoutDirection
import androidx.compose.ui.text.AnnotatedString
import androidx.compose.ui.text.style.TextDirection
import androidx.compose.ui.unit.LayoutDirection
import androidx.compose.ui.unit.TextUnit
import space.skipit.biblion.hebrew.Hebrew
import space.skipit.biblion.ui.theme.Gentium
import space.skipit.biblion.ui.common.hebrewNow
import space.skipit.biblion.ui.common.mixed
import space.skipit.biblion.ui.common.scriptDirection
import space.skipit.biblion.ui.common.scriptFont
import space.skipit.biblion.ui.theme.gsp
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

/**
 * Exercitiu de ascultare („Ce auzi?”): acolo cuvintele grecesti din variante nu se pronunta
 * la atingere pana la verificare, altfel s-ar auzi raspunsul.
 */
private val Exercise.listening: Boolean
    get() = (greek.isEmpty() && audio != null) || pairs.any { it.left == null }

@Composable
fun SpeakerButton(audio: AudioPlayer, file: String?, size: Int = 48) {
    if (!audio.has(file)) return
    FilledTonalIconButton(onClick = { audio.play(file) }, modifier = Modifier.size(size.dp)) {
        androidx.compose.material3.Icon(painterResource(R.drawable.ic_volume), contentDescription = "Ascultă")
    }
}

@Composable
fun ExerciseHeader(ex: Exercise, audio: AudioPlayer, autoPlay: Boolean) {
    Column(Modifier.fillMaxWidth(), horizontalAlignment = Alignment.CenterHorizontally) {
        ExerciseHeaderContent(ex, audio, autoPlay)
    }
}

/** Ce e in antet, fara coloana din jur. Poza are `layoutId(IMAGE_ID)`, ca [FitImageColumn] s-o poata micsora. */
@Composable
fun ExerciseHeaderContent(ex: Exercise, audio: AudioPlayer, autoPlay: Boolean) {
    LaunchedEffect(ex) { if (autoPlay && ex.audio != null) audio.play(ex.audio) }
    Text(mixed(ex.question), style = MaterialTheme.typography.titleLarge, textAlign = TextAlign.Center)
    ex.image?.let { img ->
        Spacer(Modifier.padding(6.dp))
        space.skipit.biblion.ui.common.AssetImage(
            img, Modifier.layoutId(IMAGE_ID).fillMaxWidth().aspectRatio(4f / 3f).clip(RoundedCornerShape(16.dp)),
        )
    }
    if (ex.greek.isNotEmpty()) {
        Spacer(Modifier.padding(6.dp))
        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            // ebraica: randuri mai inalte (vocalele de sus si de jos) si de la dreapta la stanga
            val he = hebrewNow()
            Text(
                ex.greek,
                fontFamily = scriptFont(),
                fontSize = if (ex.greek.length > 24) gsp(26) else gsp(38),
                lineHeight = if (ex.greek.length > 24) gsp(if (he) 39 else 34) else gsp(if (he) 57 else 46),
                textAlign = TextAlign.Center,
                style = LocalTextStyle.current.copy(textDirection = scriptDirection()),
                modifier = Modifier.weight(1f, fill = false).then(
                    when {
                        audio.has(ex.audio) -> Modifier.clickable { audio.play(ex.audio) }
                        audio.canSpeak(ex.greek) -> Modifier.clickable { audio.speak(ex.greek) }
                        else -> Modifier
                    },
                ),
            )
            SpeakerButton(audio, ex.audio)
        }
    } else if (ex.audio != null) {
        Spacer(Modifier.padding(6.dp))
        SpeakerButton(audio, ex.audio, size = 72)
    }
    if (ex.sub.isNotEmpty()) {
        Text(mixed(ex.sub), fontFamily = Gentium, fontSize = gsp(18), color = MaterialTheme.colorScheme.onSurfaceVariant)
    }
    if (ex.meaning.isNotEmpty()) {
        Text(
            mixed("„${ex.meaning}”"),
            fontFamily = Gentium, fontSize = gsp(18), textAlign = TextAlign.Center,
            color = MaterialTheme.colorScheme.primary,
        )
    }
}

const val IMAGE_ID = "exercise-image"

/**
 * Pune elementele unul sub altul, centrate. Poza exercitiului (`layoutId(IMAGE_ID)`) se micsoreaza
 * cat sa incapa totul in `viewport` (intrebarea si toate variantele, fara derulare), dar nu sub
 * jumatate din marimea ei; daca nici asa nu incape, pagina se deruleaza ca inainte.
 */
@Composable
fun FitImageColumn(viewport: Dp, content: @Composable () -> Unit) {
    Layout(content) { measurables, constraints ->
        val w = constraints.maxWidth
        val loose = Constraints(maxWidth = w)
        val placeables = arrayOfNulls<Placeable>(measurables.size)
        var used = 0
        measurables.forEachIndexed { i, m ->
            if (m.layoutId != IMAGE_ID) placeables[i] = m.measure(loose).also { used += it.height }
        }
        measurables.forEachIndexed { i, m ->
            if (m.layoutId == IMAGE_ID) {
                val natural = w * 3 / 4
                val h = (viewport.roundToPx() - used).coerceIn(natural / 2, natural)
                placeables[i] = m.measure(Constraints.fixed(if (h == natural) w else h * 4 / 3, h)).also { used += it.height }
            }
        }
        layout(w, used) {
            var y = 0
            for (pl in placeables) {
                if (pl == null) continue
                pl.placeRelative((w - pl.width) / 2, y)
                y += pl.height
            }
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
    val audio = space.skipit.biblion.audio.LocalAudio.current
    // variantele-capcana (λόγως, ὀδός) nu au audio: daca s-ar auzi doar unele, s-ar ghici raspunsul,
    // asa ca atunci variantele se aud doar dupa verificare
    val allSpeak = remember(ex) { ex.greekOptions && ex.options.all { audio?.canSpeak(it) == true } }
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
                if (ex.greekOptions && (checked || (!ex.listening && allSpeak))) audio?.speak(ex.options[i])
                if (!checked) selected = i
            }
        }
    }
}

@Composable
fun OptionCard(
    text: String,
    greek: Boolean,
    color: Color,
    emphasized: Boolean,
    modifier: Modifier = Modifier,
    speaker: Boolean = false,
    onClick: () -> Unit,
) {
    val fb = LocalFeedback.current
    // dupa verificare: chenar verde (corect) sau rosu (gresit); altfel negru/alb pentru varianta aleasa
    val accent = when (color) {
        fb.goodContainer -> fb.good
        fb.badContainer -> fb.bad
        else -> MaterialTheme.colorScheme.primary
    }
    Surface(
        onClick = onClick,
        shape = RoundedCornerShape(12.dp),
        color = color,
        border = BorderStroke(if (emphasized) 2.dp else 1.dp, if (emphasized) accent else MaterialTheme.colorScheme.outlineVariant),
        modifier = modifier.fillMaxWidth().heightIn(min = 50.dp),
    ) {
        Box(contentAlignment = Alignment.Center, modifier = Modifier.padding(horizontal = 14.dp, vertical = 10.dp)) {
            if (speaker) {
                // iconita creste odata cu textul (Setari -> Marimea textului)
                val size = (30 * space.skipit.biblion.ui.theme.LocalTextScale.current).dp
                androidx.compose.material3.Icon(
                    painterResource(R.drawable.ic_volume), contentDescription = "Ascultă",
                    tint = MaterialTheme.colorScheme.primary, modifier = Modifier.size(size),
                )
            } else {
                Text(
                    if (greek) AnnotatedString(text) else mixed(text),
                    fontFamily = if (greek) scriptFont() else Gentium,
                    fontSize = if (greek) gsp(24) else gsp(18),
                    textAlign = TextAlign.Center,
                    style = LocalTextStyle.current.copy(textDirection = if (greek) scriptDirection() else TextDirection.Unspecified),
                    modifier = Modifier.fillMaxWidth(),
                )
            }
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

    // rand cu rand: cele doua carduri dintr-un rand au mereu aceeasi inaltime
    Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
        for (row in leftOrder.indices) {
            val li = leftOrder[row]
            val ri = rightOrder[row]
            Row(Modifier.height(IntrinsicSize.Min), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                val p = ex.pairs[li]
                val leftDone = li in matched
                val leftColor = when {
                    leftDone -> fb.goodContainer
                    wrongFlash?.first == li -> fb.badContainer
                    selLeft == li -> MaterialTheme.colorScheme.primaryContainer
                    else -> MaterialTheme.colorScheme.surface
                }
                OptionCard(
                    p.left ?: "", greek = p.left != null, color = leftColor, emphasized = selLeft == li,
                    modifier = Modifier.weight(1f).fillMaxHeight(), speaker = p.left == null,
                ) {
                    if (p.leftAudio != null) audio.play(p.leftAudio) else audio.speak(p.left)
                    if (leftDone || checked) return@OptionCard
                    wrongFlash = null
                    selLeft = li
                    if (selRight >= 0) tryMatch(li, selRight)
                }
                val rightDone = ri in matched
                val rightColor = when {
                    rightDone -> fb.goodContainer
                    wrongFlash?.second == ri -> fb.badContainer
                    selRight == ri -> MaterialTheme.colorScheme.primaryContainer
                    else -> MaterialTheme.colorScheme.surface
                }
                OptionCard(
                    ex.pairs[ri].right, greek = ex.greekRight, color = rightColor, emphasized = selRight == ri,
                    modifier = Modifier.weight(1f).fillMaxHeight(),
                ) {
                    // la „Ascultă și potrivește” cuvantul grecesc se aude doar dupa ce e potrivit
                    if (ex.greekRight && (rightDone || checked || !ex.listening)) audio.speak(ex.pairs[ri].right)
                    if (rightDone || checked) return@OptionCard
                    wrongFlash = null
                    selRight = ri
                    if (selLeft >= 0) tryMatch(selLeft, ri)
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
    val he = hebrewNow()
    answer.evaluate = {
        if (he) {
            val t = Hebrew.withFinals(text.trim())
            (listOf(ex.answer) + ex.alternatives).any { Hebrew.matches(t, it, strict) }
        } else {
            val t = Greek.finalSigma(text.trim())
            (listOf(ex.answer) + ex.alternatives).any { Greek.matches(t, it, strict) }
        }
    }
    Column(horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Surface(
            shape = RoundedCornerShape(14.dp),
            border = BorderStroke(2.dp, MaterialTheme.colorScheme.primary),
            modifier = Modifier.fillMaxWidth().heightIn(min = 64.dp),
        ) {
            Text(
                (if (he) Hebrew.withFinals(text) else text).ifEmpty { " " } + if (!checked) "▏" else "",
                fontFamily = scriptFont(),
                fontSize = gsp(30),
                lineHeight = if (he) gsp(45) else TextUnit.Unspecified,
                textAlign = TextAlign.Center,
                style = LocalTextStyle.current.copy(textDirection = scriptDirection()),
                modifier = Modifier.padding(12.dp),
            )
        }
        Text(
            when {
                he && strict -> "Verificare strictă: vocalele, dagheșul și punctul lui ש contează."
                he -> "Vocalele nu sunt obligatorii."
                strict -> "Verificare strictă: accentele și respirațiile contează."
                else -> "Accentele și respirațiile nu sunt obligatorii."
            },
            style = MaterialTheme.typography.bodySmall,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
        )
        if (!checked) {
            if (he) space.skipit.biblion.ui.common.HebrewKeyboard(text, onChange = { text = it })
            else GreekKeyboard(text, onChange = { text = it })
        }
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
    val he = hebrewNow()
    answer.evaluate = {
        // in ebraica jetoanele se compara cu tot cu vocale (variantele in plus pot diferi doar prin ele)
        val got = norm(chosen.joinToString(" ") { ex.tokens[it] }, ex.greekTokens, he)
        ex.answers.any { norm(it.joinToString(" "), ex.greekTokens, he) == got }
    }
    val audio = space.skipit.biblion.audio.LocalAudio.current
    fun say(i: Int) { if (ex.greekTokens && (checked || !ex.listening)) audio?.speak(ex.tokens[i]) }
    // caseta are de la inceput inaltimea bancii (toate cuvintele incap in ea), ca banca sa nu coboare
    // cand propozitia trece pe randul urmator
    val density = androidx.compose.ui.platform.LocalDensity.current
    var bankHeight by remember(ex, seed) { mutableStateOf(0.dp) }
    Column(verticalArrangement = Arrangement.spacedBy(16.dp)) {
        Surface(
            shape = RoundedCornerShape(14.dp),
            color = MaterialTheme.colorScheme.surfaceContainer,
            modifier = Modifier.fillMaxWidth().heightIn(min = maxOf(72.dp, bankHeight + 20.dp)),
        ) {
            // propozitia ebraica se aseaza de la dreapta la stanga
            CompositionLocalProvider(
                LocalLayoutDirection provides if (he && ex.greekTokens) LayoutDirection.Rtl else LocalLayoutDirection.current,
            ) {
                FlowRow(
                    Modifier.padding(10.dp),
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                    verticalArrangement = Arrangement.spacedBy(8.dp),
                ) {
                    for (i in chosen.toList()) {
                        TokenChip(ex.tokens[i], ex.greekTokens) { say(i); if (!checked) chosen.remove(i) }
                    }
                }
            }
        }
        FlowRow(
            Modifier.onSizeChanged { bankHeight = with(density) { it.height.toDp() } },
            horizontalArrangement = Arrangement.spacedBy(8.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            for (i in bank) {
                // cuvantul ales lasa in banca un loc gol de exact aceeasi marime: celelalte nu se misca
                val taken = i in chosen
                TokenChip(ex.tokens[i], ex.greekTokens, Modifier.alpha(if (taken) 0f else 1f), enabled = !taken) {
                    say(i); if (!checked) chosen += i
                }
            }
        }
    }
}

@Composable
private fun TokenChip(
    text: String, greek: Boolean, modifier: Modifier = Modifier, enabled: Boolean = true, onClick: () -> Unit,
) {
    OutlinedButton(onClick = onClick, modifier = modifier, enabled = enabled, shape = RoundedCornerShape(12.dp)) {
        Text(
            if (greek) AnnotatedString(text) else mixed(text),
            fontFamily = if (greek) scriptFont() else Gentium,
            fontSize = if (greek) gsp(22) else gsp(18), fontWeight = FontWeight.Normal,
        )
    }
}

private fun norm(s: String, greek: Boolean, he: Boolean = false): String =
    if (greek && he) java.text.Normalizer.normalize(s, java.text.Normalizer.Form.NFC).trim()
    else if (greek) Greek.bare(s) else s.lowercase().replace(Regex("[\\p{P}]"), "").replace(Regex("\\s+"), " ").trim()


// ---------------------------------------------------------------- alege poza

/** „Care este ἡ θύρα?”, „Ce auzi?”: patru poze (cu sau fara eticheta greaca). */
@Composable
fun PicturesChoice(ex: Exercise, answer: AnswerState, checked: Boolean, seed: Int) {
    val order = remember(ex, seed) { ex.pics.indices.shuffled(kotlin.random.Random(seed)) }
    var selected by remember(ex, seed) { mutableIntStateOf(-1) }
    answer.correctText = ex.pics.getOrNull(ex.answerIndex)?.label ?: ""
    answer.evaluate = { selected == ex.answerIndex }
    answer.ready = selected >= 0
    val fb = LocalFeedback.current
    val audio = space.skipit.biblion.audio.LocalAudio.current
    Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
        for (row in order.chunked(2)) {
            Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                for (i in row) {
                    val p = ex.pics[i]
                    val border = when {
                        checked && i == ex.answerIndex -> fb.good
                        checked && i == selected -> fb.bad
                        i == selected -> MaterialTheme.colorScheme.primary
                        else -> MaterialTheme.colorScheme.outlineVariant
                    }
                    Surface(
                        onClick = { audio?.speak(p.label); if (!checked) selected = i },
                        shape = RoundedCornerShape(16.dp),
                        border = BorderStroke(if (i == selected || (checked && i == ex.answerIndex)) 4.dp else 1.dp, border),
                        color = MaterialTheme.colorScheme.surface,
                        modifier = Modifier.weight(1f),
                    ) {
                        Column {
                            space.skipit.biblion.ui.common.AssetImage(p.image, Modifier.fillMaxWidth().aspectRatio(4f / 3f))
                            p.label?.let {
                                Text(
                                    it, fontFamily = scriptFont(), fontSize = gsp(22), textAlign = TextAlign.Center,
                                    modifier = Modifier.fillMaxWidth().padding(vertical = 8.dp),
                                )
                            }
                        }
                    }
                }
            }
        }
    }
}
