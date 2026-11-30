package space.skipit.biblion.audio

import android.content.Context
import androidx.media3.common.MediaItem
import androidx.media3.exoplayer.ExoPlayer

/**
 * Reda fisierele audio pre-generate din assets/audio (Opus in Ogg).
 * Nu exista TTS si nici retea: doar fisiere incluse in APK.
 */
class AudioPlayer(private val context: Context) {
    private var player: ExoPlayer? = null
    private val available: Set<String> by lazy {
        context.assets.list("audio")?.toSet() ?: emptySet()
    }

    fun has(file: String?): Boolean = file != null && file in available

    fun play(file: String?) {
        if (!has(file)) return
        val p = player ?: ExoPlayer.Builder(context).build().also { player = it }
        p.stop()
        p.setMediaItem(MediaItem.fromUri("asset:///audio/$file"))
        p.prepare()
        p.play()
    }

    fun release() {
        player?.release()
        player = null
    }
}
