package space.skipit.biblion

import android.app.Application
import space.skipit.biblion.audio.AudioPlayer
import space.skipit.biblion.data.ContentDb
import space.skipit.biblion.data.Repository
import space.skipit.biblion.data.SettingsStore
import space.skipit.biblion.data.UserDb

class BiblionApp : Application() {
    val repository: Repository by lazy {
        Repository(ContentDb(this), UserDb.create(this), SettingsStore(this))
    }
    val audio: AudioPlayer by lazy { AudioPlayer(this) { repository.content.wordAudio() } }
}
