package space.skipit.biblion.audio

import android.content.Context
import android.media.AudioAttributes
import android.media.SoundPool
import androidx.media3.common.MediaItem
import androidx.media3.exoplayer.ExoPlayer

/**
 * Reda fisierele audio pre-generate din assets (Opus in Ogg): cuvintele si versetele
 * din assets/audio (ExoPlayer) si sunetele scurte de raspuns din assets/sfx (SoundPool).
 * Nu exista TTS si nici retea: doar fisiere incluse in APK.
 */
/** Playerul aplicatiei, ca orice cuvant grecesc de pe ecran sa se poata asculta la atingere. */
val LocalAudio = androidx.compose.runtime.staticCompositionLocalOf<AudioPlayer?> { null }

class AudioPlayer(
    private val context: Context,
    /** Folderul din assets cu sunetele limbii: „audio” (greaca) sau „audio_he” (ebraica). */
    private val dir: String = "audio",
    /** Forma greaca (cuvant sau lema) -> fisierul audio; vine din content.db. */
    private val wordIndex: () -> List<Pair<String, String>> = { emptyList() },
) {
    private val words: Map<String, String> by lazy {
        val out = HashMap<String, String>()
        for ((form, file) in wordIndex()) {
            if (file in available) out.putIfAbsent(wordKey(form), file)
        }
        out
    }
    private var player: ExoPlayer? = null
    private val available: Set<String> by lazy {
        context.assets.list(dir)?.toSet() ?: emptySet()
    }

    private val sfx: SoundPool by lazy {
        SoundPool.Builder()
            .setMaxStreams(2)
            .setAudioAttributes(
                AudioAttributes.Builder()
                    .setUsage(AudioAttributes.USAGE_GAME)
                    .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION)
                    .build(),
            ).build()
    }
    private val sfxIds = mutableMapOf<String, Int>()

    fun has(file: String?): Boolean = file != null && file in available

    fun play(file: String?) {
        if (!has(file)) return
        val p = player ?: ExoPlayer.Builder(context).build().also { player = it }
        p.stop()
        p.setMediaItem(MediaItem.fromUri("asset:///$dir/$file"))
        p.prepare()
        p.play()
    }

    /**
     * Fisierele audio pentru un text grecesc: tot cuvantul, sau cuvintele pe rand
     * („τὸν ἄρτον” -> τόν + ἄρτον). Cuvintele fara audio sunt sarite.
     */
    fun greekFiles(text: String): List<String> =
        text.split(Regex("\\s+")).mapNotNull { w -> wordKey(w).takeIf { it.isNotEmpty() }?.let { words[it] } }

    fun canSpeak(text: String?): Boolean = text != null && greekFiles(text).isNotEmpty()

    /** Pronunta un text grecesc (un cuvant sau cateva), daca exista audio pentru el. */
    fun speak(text: String?) {
        val files = text?.let(::greekFiles).orEmpty()
        if (files.isEmpty()) return
        val p = player ?: ExoPlayer.Builder(context).build().also { player = it }
        p.stop()
        p.setMediaItems(files.map { MediaItem.fromUri("asset:///$dir/$it") })
        p.prepare()
        p.play()
    }

    /** Incarca sunetele de raspuns din timp, ca sa porneasca imediat. */
    fun preloadEffects() {
        for (name in listOf("correct", "wrong")) {
            if (name !in sfxIds) {
                context.assets.openFd("sfx/$name.ogg").use { sfxIds[name] = sfx.load(it, 1) }
            }
        }
    }

    /** Sunetul „cha-ching” la raspuns corect sau cel scurt la raspuns gresit. */
    fun answerSound(correct: Boolean) {
        preloadEffects()
        sfxIds[if (correct) "correct" else "wrong"]?.let { sfx.play(it, 0.8f, 0.8f, 1, 0, 1f) }
    }

    /** Opreste ce se aude acum (ex. la schimbarea limbii). */
    fun stop() {
        player?.stop()
    }

    fun release() {
        player?.release()
        player = null
    }
}

/** Cheia unui cuvant: fara punctuatie, accent grav -> ascutit, litere mici. */
private fun wordKey(w: String): String {
    val d = java.text.Normalizer.normalize(w, java.text.Normalizer.Form.NFD).replace('̀', '́')
        .filter { it.isLetter() || Character.getType(it) == Character.NON_SPACING_MARK.toInt() }
    return java.text.Normalizer.normalize(d, java.text.Normalizer.Form.NFC).lowercase()
}
