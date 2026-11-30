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
class AudioPlayer(private val context: Context) {
    private var player: ExoPlayer? = null
    private val available: Set<String> by lazy {
        context.assets.list("audio")?.toSet() ?: emptySet()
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
        p.setMediaItem(MediaItem.fromUri("asset:///audio/$file"))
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

    fun release() {
        player?.release()
        player = null
    }
}
