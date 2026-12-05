package space.skipit.biblion

import android.app.Application
import space.skipit.biblion.audio.AudioPlayer
import space.skipit.biblion.data.ContentDb
import space.skipit.biblion.data.Language
import space.skipit.biblion.data.Repository
import space.skipit.biblion.data.SettingsStore
import space.skipit.biblion.data.UserDb

class BiblionApp : Application() {
    private val userDb: UserDb by lazy { UserDb.create(this) }
    val settings: SettingsStore by lazy { SettingsStore(this) }
    private val repos = HashMap<Language, Repository>()
    private val players = HashMap<Language, AudioPlayer>()

    /** Continutul si progresul unei limbi; se deschide la prima folosire. Progresul si setarile sunt comune. */
    fun repository(l: Language): Repository = synchronized(repos) {
        repos.getOrPut(l) { Repository(ContentDb(this, l.asset), userDb, settings, l) }
    }

    fun audio(l: Language): AudioPlayer = synchronized(players) {
        players.getOrPut(l) { AudioPlayer(this, l.audioDir) { repository(l).content.wordAudio() } }
    }

    fun releaseAudio() = synchronized(players) { players.values.forEach { it.release() } }
}
