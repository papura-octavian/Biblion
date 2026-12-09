package space.skipit.biblion.ui.lesson

import androidx.compose.foundation.clickable
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.size
import androidx.compose.ui.draw.clip
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Close
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import space.skipit.biblion.audio.AudioPlayer
import space.skipit.biblion.ui.common.MarkdownText
import space.skipit.biblion.ui.theme.Gentium
import space.skipit.biblion.ui.common.hebrewNow
import space.skipit.biblion.ui.common.mixed
import space.skipit.biblion.ui.common.scriptFont
import space.skipit.biblion.ui.theme.gsp
import space.skipit.biblion.ui.theme.LocalFeedback

/** Butoanele: colturi usor rotunjite, nu „pastile”. */
val BtnShape = androidx.compose.foundation.shape.RoundedCornerShape(12.dp)

@Composable
fun LessonScreen(vm: LessonViewModel, audio: AudioPlayer, onClose: () -> Unit, onOpenReader: (String) -> Unit) {
    val s by vm.state.collectAsStateWithLifecycle()
    var confirmExit by remember { mutableStateOf(false) }
    // si butonul „Înapoi” al telefonului intreaba inainte sa iasa din lectie (parcursurile sunt lungi)
    androidx.activity.compose.BackHandler(enabled = s.phase == Phase.EXERCISES && !confirmExit) { confirmExit = true }
    Column(Modifier.fillMaxSize().statusBarsPadding().navigationBarsPadding()) {
        Row(Modifier.fillMaxWidth().padding(8.dp), verticalAlignment = Alignment.CenterVertically) {
            IconButton(onClick = { if (s.phase == Phase.EXERCISES) confirmExit = true else onClose() }) {
                Icon(Icons.Default.Close, contentDescription = "Închide")
            }
            when (s.phase) {
                Phase.EXERCISES -> space.skipit.biblion.ui.common.ProgressLine(s.progress, Modifier.weight(1f).padding(end = 16.dp))
                else -> Column(Modifier.weight(1f)) {
                    Text(s.lesson?.title ?: "", style = MaterialTheme.typography.titleMedium)
                    if (s.lesson?.isTest == true) {
                        Text("Fără ajutor: sensul cuvintelor apare doar după răspuns", style = MaterialTheme.typography.labelMedium,
                            color = MaterialTheme.colorScheme.primary)
                    } else if (s.rounds > 1 && s.phase != Phase.LOADING) {
                        Text(
                            if (s.replay) "Repetare" else "Runda ${s.round + 1} din ${s.rounds}",
                            style = MaterialTheme.typography.labelMedium,
                            color = MaterialTheme.colorScheme.primary,
                        )
                    }
                }
            }
        }
        when (s.phase) {
            Phase.LOADING -> Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) { CircularProgressIndicator() }
            Phase.THEORY -> TheoryPager(s, vm)
            Phase.EXERCISES -> ExercisePage(s, vm, audio)
            Phase.DONE -> Summary(s, onClose, onOpenReader)
            Phase.EMPTY -> Column(
                Modifier.fillMaxSize().padding(24.dp),
                horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.Center,
            ) {
                Text("Nicio greșeală de exersat", style = MaterialTheme.typography.headlineSmall, textAlign = TextAlign.Center)
                Text(
                    "Exercițiile greșite din lecții apar aici, ca să le repeți până le știi.",
                    textAlign = TextAlign.Center, color = MaterialTheme.colorScheme.onSurfaceVariant,
                    modifier = Modifier.padding(top = 8.dp),
                )
                Spacer(Modifier.height(24.dp))
                OutlinedButton(onClick = onClose) { Text("Înapoi") }
            }
        }
    }
    if (confirmExit) {
        space.skipit.biblion.ui.common.AppDialog(
            onDismissRequest = { confirmExit = false },
            title = { Text("Ieși din lecție?") },
            text = { Text("Progresul din această lecție nu se salvează.") },
            confirmButton = { TextButton(onClick = onClose) { Text("Ieși") } },
            dismissButton = { TextButton(onClick = { confirmExit = false }) { Text("Continuă lecția") } },
        )
    }
}

@Composable
private fun TheoryPager(s: LessonState, vm: LessonViewModel) {
    val lesson = s.lesson ?: return
    val card = lesson.theory[s.theoryIndex]
    Column(Modifier.fillMaxSize()) {
        Column(
            Modifier.weight(1f).verticalScroll(rememberScrollState(), reverseScrolling = false).padding(horizontal = 20.dp),
        ) {
            Text(
                if (card.isVocab) "Cuvinte noi" else "Teorie · ${s.theoryIndex + 1}/${lesson.theory.size}",
                style = MaterialTheme.typography.labelLarge,
                color = MaterialTheme.colorScheme.primary,
            )
            Text(mixed(card.title), style = MaterialTheme.typography.headlineSmall, fontFamily = Gentium, fontWeight = FontWeight.Bold)
            Spacer(Modifier.height(12.dp))
            MarkdownText(card.body)
            if (card.pics.isNotEmpty()) {
                Spacer(Modifier.height(16.dp))
                TheoryPictures(card.pics)
            }
            Spacer(Modifier.height(24.dp))
        }
        Row(Modifier.fillMaxWidth().padding(16.dp), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            if (s.theoryIndex > 0) OutlinedButton(onClick = vm::prevTheory, shape = BtnShape, modifier = Modifier.height(48.dp)) { Text("Înapoi") }
            else TextButton(onClick = vm::skipTheory, shape = BtnShape, modifier = Modifier.height(48.dp)) { Text("Sari la exerciții") }
            Spacer(Modifier.weight(1f))
            Button(onClick = vm::nextTheory, shape = BtnShape, modifier = Modifier.height(48.dp)) {
                Text(if (s.theoryIndex + 1 < lesson.theory.size) "Înainte" else "Începe exercițiile")
            }
        }
    }
}

/** Panou intre exercitii: un cuvant nou (cu poza, pronuntie, sens si audio) sau o bucata de teorie. */
@Composable
private fun CardPage(ex: space.skipit.biblion.data.Exercise, audio: AudioPlayer, attempt: Int, onNext: () -> Unit) {
    Column(Modifier.fillMaxSize()) {
        Column(
            Modifier.weight(1f).verticalScroll(remember(attempt) { androidx.compose.foundation.ScrollState(0) })
                .padding(horizontal = 20.dp, vertical = 8.dp),
            horizontalAlignment = if (ex.greek.isNotEmpty()) Alignment.CenterHorizontally else Alignment.Start,
        ) {
            if (ex.greek.isNotEmpty()) {
                ExerciseHeaderContent(ex, audio, autoPlay = true)
            } else {
                Text("Teorie", style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.primary)
                Text(mixed(ex.question), style = MaterialTheme.typography.headlineSmall, fontFamily = Gentium, fontWeight = FontWeight.Bold)
            }
            if (ex.body.isNotEmpty()) {
                Spacer(Modifier.height(16.dp))
                MarkdownText(ex.body)
            }
            Spacer(Modifier.height(24.dp))
        }
        Button(onClick = onNext, shape = BtnShape, modifier = Modifier.fillMaxWidth().padding(16.dp).height(48.dp)) {
            Text("Continuă", fontSize = 16.sp, fontWeight = FontWeight.SemiBold)
        }
    }
}

@Composable
private fun ExercisePage(s: LessonState, vm: LessonViewModel, audio: AudioPlayer) {
    val ex = s.current ?: return
    if (ex.isCard) {
        CardPage(ex, audio, s.attempt, vm::next)
        return
    }
    val answer = remember(s.attempt) { AnswerState() }
    var showWhy by remember(s.attempt) { mutableStateOf(false) }
    val fb = LocalFeedback.current
    Column(Modifier.fillMaxSize()) {
        BoxWithConstraints(Modifier.weight(1f)) {
            // spatiul de dinainte de „Verifică”: cand apare cardul cu raspunsul, poza nu se mai micsoreaza
            val tallest = remember(s.attempt) { floatArrayOf(0f) }
            tallest[0] = maxOf(tallest[0], (maxHeight - 16.dp).value)
            Column(
                Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(horizontal = 20.dp, vertical = 8.dp),
            ) {
                val autoPlay = ex.type == "type" && ex.greek.isEmpty() || ex.kind == "audio_letter" || ex.kind == "listen_build"
                FitImageColumn(tallest[0].dp) {
                    ExerciseHeaderContent(ex, audio, autoPlay)
                    Spacer(Modifier.height(20.dp))
                    when (ex.type) {
                        "mc" -> MultipleChoice(ex, answer, s.checked, s.attempt)
                        "match" -> MatchPairs(ex, answer, audio, s.checked, s.attempt)
                        "type" -> TypeAnswer(ex, answer, s.strict, s.checked, s.attempt)
                        "bank" -> WordBank(ex, answer, s.checked, s.attempt)
                        "pics" -> PicturesChoice(ex, answer, s.checked, s.attempt)
                        else -> Text("Tip de exercițiu necunoscut: ${ex.type}")
                    }
                }
            }
        }
        // bara de jos: Verifica / rezultat
        val bg = when {
            !s.checked -> MaterialTheme.colorScheme.surface
            s.lastCorrect -> fb.goodContainer
            else -> fb.badContainer
        }
        // dupa verificare: un card cu colturi rotunjite, cu putin spatiu in jur (nu o banda pe toata latimea)
        val card = androidx.compose.foundation.shape.RoundedCornerShape(24.dp)
        val panel = if (s.checked) {
            val edge = if (s.lastCorrect) fb.good else fb.bad
            Modifier.fillMaxWidth().padding(horizontal = 12.dp).padding(bottom = 12.dp)
                .clip(card).background(bg)
                .border(1.dp, edge.copy(alpha = 0.35f), card)
                .padding(horizontal = 18.dp, vertical = 16.dp)
        } else {
            Modifier.fillMaxWidth().background(bg).padding(16.dp)
        }
        Column(panel, verticalArrangement = Arrangement.spacedBy(8.dp)) {
            if (s.checked) {
                Text(
                    if (s.lastCorrect) "Corect" else "Nu chiar",
                    style = MaterialTheme.typography.titleMedium,
                    color = if (s.lastCorrect) fb.good else fb.bad,
                    fontWeight = FontWeight.SemiBold,
                )
                if (!s.lastCorrect && answer.correctText.isNotEmpty() && ex.type != "match") {
                    // daca randul de jos arata deja propozitia corecta, nu o mai scriem de doua ori
                    val same = ex.feedback?.greek?.trim() == answer.correctText.trim()
                    Text(
                        mixed(if (same) "Răspuns corect:" else "Răspuns corect: ${answer.correctText}"),
                        fontFamily = Gentium, fontSize = gsp(19),
                        lineHeight = if (hebrewNow()) gsp(29) else androidx.compose.ui.unit.TextUnit.Unspecified,
                    )
                }
                ex.feedback?.let { f -> FeedbackRow(f, audio) }
                Row(horizontalArrangement = Arrangement.spacedBy(12.dp), verticalAlignment = Alignment.CenterVertically) {
                    if (ex.why.isNotEmpty()) {
                        OutlinedButton(onClick = { showWhy = true }, shape = BtnShape, modifier = Modifier.height(48.dp)) { Text("De ce?") }
                    }
                    Button(
                        onClick = vm::next,
                        shape = BtnShape,
                        modifier = Modifier.weight(1f).height(48.dp),
                        colors = ButtonDefaults.buttonColors(
                            containerColor = if (s.lastCorrect) fb.good else fb.bad,
                            contentColor = MaterialTheme.colorScheme.background,
                        ),
                    ) { Text("Continuă", fontWeight = FontWeight.SemiBold) }
                }
            } else {
                Button(
                    onClick = {
                        val ok = answer.evaluate()
                        if (s.sounds) audio.answerSound(ok)
                        vm.submit(ok)
                    },
                    enabled = answer.ready,
                    shape = BtnShape,
                    modifier = Modifier.fillMaxWidth().height(48.dp),
                ) { Text("Verifică", fontSize = 16.sp, fontWeight = FontWeight.SemiBold) }
            }
        }
    }
    if (showWhy) {
        space.skipit.biblion.ui.common.AppDialog(
            onDismissRequest = { showWhy = false },
            title = { Text("De ce?") },
            text = {
                Column(Modifier.verticalScroll(rememberScrollState())) {
                    Text(mixed(ex.why), fontFamily = Gentium, fontSize = gsp(18), lineHeight = gsp(if (hebrewNow()) 27 else 26))
                }
            },
            confirmButton = { TextButton(onClick = { showWhy = false }) { Text("Am înțeles") } },
        )
    }
}

@Composable
private fun Summary(s: LessonState, onClose: () -> Unit, onOpenReader: (String) -> Unit) {
    // la test sunt mai multe randuri (partile testului): pe ecrane mici se poate derula, altfel ramane centrat
    BoxWithConstraints(Modifier.fillMaxSize()) {
    Column(
        Modifier.fillMaxWidth().verticalScroll(rememberScrollState())
            .heightIn(min = maxHeight).padding(24.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.Center,
    ) {
        val last = s.replay || s.round + 1 >= s.rounds
        val isTest = s.lesson?.isTest == true
        val grade = space.skipit.biblion.data.Grade.of(s.firstTryCorrect, s.roundSize)
        Text(
            when {
                s.practice -> "Gata cu greșelile!"
                isTest -> "Nota ${space.skipit.biblion.data.Grade.label(grade)}"
                s.rounds <= 1 || s.replay -> "Lecție terminată!"
                last -> "Ai terminat toate rundele!"
                else -> "Runda ${s.round + 1} din ${s.rounds} gata!"
            },
            style = MaterialTheme.typography.headlineMedium,
            fontWeight = FontWeight.Bold,
            textAlign = TextAlign.Center,
        )
        if (isTest) {
            Text(
                "Nota doar îți arată cât știi acum: testul e făcut oricum și poți merge mai departe. " +
                    "Ce ai greșit găsești în „Greșelile mele”.",
                textAlign = TextAlign.Center,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                modifier = Modifier.padding(top = 8.dp),
            )
            TestParts(s)
        } else if (s.practice) {
            Text(
                "Exercițiile la care ai răspuns corect au ieșit din listă; celelalte revin data viitoare.",
                textAlign = TextAlign.Center,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                modifier = Modifier.padding(top = 8.dp),
            )
        } else if (!last) {
            Text(
                "Mai fă lecția de încă ${s.rounds - s.round - 1} ori, cu alte exerciții, ca să rămână în minte.",
                textAlign = TextAlign.Center,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                modifier = Modifier.padding(top = 8.dp),
            )
        }
        Spacer(Modifier.height(16.dp))
        Text("Corecte din prima: ${s.firstTryCorrect} din ${s.roundSize}", style = MaterialTheme.typography.titleMedium)
        Spacer(Modifier.height(8.dp))
        if (!s.lesson?.vocab.isNullOrEmpty()) {
            Text(
                "Cuvintele noi au fost adăugate la Recapitulare.",
                textAlign = TextAlign.Center,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
        }
        Spacer(Modifier.height(32.dp))
        s.lesson?.reader?.let { ref ->
            Button(onClick = { onOpenReader(ref) }, modifier = Modifier.fillMaxWidth()) { Text("Citește textul în Citire") }
            Spacer(Modifier.height(8.dp))
        }
        OutlinedButton(onClick = onClose, modifier = Modifier.fillMaxWidth()) { Text("Continuă") }
    }
    }
}

/** „ἀγάπη (agápē) = dragoste 🔊”: dupa fiecare raspuns, corect sau gresit. */
@Composable
fun FeedbackRow(f: space.skipit.biblion.data.FeedbackLine, audio: AudioPlayer) {
    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
        f.image?.let {
            space.skipit.biblion.ui.common.AssetImage(
                it, Modifier.size(64.dp).clip(androidx.compose.foundation.shape.RoundedCornerShape(10.dp)),
            )
        }
        Column(Modifier.weight(1f)) {
            Text(
                mixed(buildString {
                    append(f.greek)
                    if (f.pron.isNotEmpty()) append("  (").append(f.pron).append(")")
                }),
                fontFamily = Gentium, fontSize = gsp(21), lineHeight = gsp(if (hebrewNow()) 32 else 30),
                modifier = when {
                    audio.has(f.audio) -> Modifier.clickable { audio.play(f.audio) }
                    audio.canSpeak(f.greek) -> Modifier.clickable { audio.speak(f.greek) }
                    else -> Modifier
                },
            )
            if (f.meaning.isNotEmpty()) {
                val plain = f.meaning.startsWith("se citește") || f.meaning.startsWith("ca în") ||
                    f.meaning.startsWith("Versetul întreg")
                Text(mixed(if (plain) f.meaning else "= ${f.meaning}"), fontFamily = Gentium, fontSize = gsp(18), lineHeight = gsp(if (hebrewNow()) 27 else 26))
            }
        }
        SpeakerButton(audio, f.audio, size = 44)
    }
}

/** Pozele cuvintelor noi, cate doua pe rand, cu cuvantul si sensul sub fiecare. */
@Composable
fun TheoryPictures(pics: List<space.skipit.biblion.data.TheoryPic>) {
    val audio = space.skipit.biblion.audio.LocalAudio.current
    Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
        for (row in pics.chunked(2)) {
            Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                for (p in row) {
                    // colturile rotunjite (pentru efectul de apasare) taiau prima litera a traducerii:
                    // textul sta acum putin mai inauntru, iar jos ramane loc pentru colt
                    Column(Modifier.weight(1f).clip(androidx.compose.foundation.shape.RoundedCornerShape(12.dp)).clickable { audio?.speak(p.greek) }) {
                        space.skipit.biblion.ui.common.AssetImage(
                            p.image, Modifier.fillMaxWidth().aspectRatio(4f / 3f)
                                .clip(androidx.compose.foundation.shape.RoundedCornerShape(12.dp)),
                        )
                        Column(Modifier.padding(start = 6.dp, end = 6.dp, top = 2.dp, bottom = 8.dp)) {
                            Text(p.greek, fontFamily = scriptFont(), fontSize = gsp(20), lineHeight = gsp(if (hebrewNow()) 30 else 28))
                            Text(p.meaning, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                        }
                    }
                }
                if (row.size == 1) Spacer(Modifier.weight(1f))
            }
        }
    }
}

/** Partile testului (citirea, sensul, ascultarea...): cate au iesit din prima la fiecare. */
@Composable
private fun TestParts(s: LessonState) {
    val lesson = s.lesson ?: return
    val parts = space.skipit.biblion.data.Grade.parts(
        s.firstResults.mapNotNull { (i, ok) -> lesson.exercises.getOrNull(i)?.let { it.kind to ok } },
    )
    if (parts.size < 2) return
    Column(Modifier.fillMaxWidth().padding(top = 16.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
        for (p in parts) {
            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                Text(p.name, Modifier.weight(1f), style = MaterialTheme.typography.bodyLarge)
                Text(
                    "${p.correct} din ${p.total}",
                    style = MaterialTheme.typography.bodyLarge,
                    fontWeight = FontWeight.Medium,
                    color = if (p.correct * 10 < p.total * 7) MaterialTheme.colorScheme.error else MaterialTheme.colorScheme.onSurface,
                )
            }
        }
    }
}
