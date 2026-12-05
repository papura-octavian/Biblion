package space.skipit.biblion.data

import android.content.Context
import androidx.datastore.preferences.core.Preferences
import androidx.datastore.preferences.core.booleanPreferencesKey
import androidx.datastore.preferences.core.edit
import androidx.datastore.preferences.core.intPreferencesKey
import androidx.datastore.preferences.preferencesDataStore
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.flow.map

private val Context.dataStore by preferencesDataStore(name = "settings")

/** Nivelul ales la prima pornire. NONE = onboarding-ul nu a fost facut. */
object Level {
    const val NONE = -1
    const val BEGINNER = 0
    const val ALPHABET = 1
    const val ACCENTS = 2
}

object ThemeMode {
    const val SYSTEM = 0
    const val LIGHT = 1
    const val DARK = 2
}

data class AppSettings(
    val level: Int = Level.NONE,
    val theme: Int = ThemeMode.SYSTEM,
    val strictTyping: Boolean = false,
    val showCornilescu: Boolean = true,
    val sounds: Boolean = true,
    /** Marimea textului grecesc si a textelor din lectii (1.0 = normal). */
    val textScale: Float = 1.0f,
    val bestQuickListen: Int = 0,
    /** La fiecare deschidere a aplicatiei intreaba GitHub daca exista o versiune noua. */
    val checkUpdates: Boolean = true,
    /** Limba invatata acum (greaca pentru instalarile de dinainte de ebraica). */
    val language: Language = Language.GRC,
    /** False doar la o instalare noua, inainte de „Ce vrei sa inveti?”. */
    val languageChosen: Boolean = false,
    /** Nivelul ales pentru ebraica (`level` ramane al grecii). */
    val levelHe: Int = Level.NONE,
    val bestQuickListenHe: Int = 0,
) {
    fun levelOf(l: Language): Int = if (l == Language.HE) levelHe else level
    fun bestQuickOf(l: Language): Int = if (l == Language.HE) bestQuickListenHe else bestQuickListen
}

class SettingsStore(private val context: Context) {
    private object K {
        val level = intPreferencesKey("level")
        val theme = intPreferencesKey("theme")
        val strict = booleanPreferencesKey("strict_typing")
        val cornilescu = booleanPreferencesKey("show_cornilescu")
        val sounds = booleanPreferencesKey("sounds")
        val textScale = androidx.datastore.preferences.core.floatPreferencesKey("text_scale")
        val bestQuick = intPreferencesKey("best_quick_listen")
        val checkUpdates = booleanPreferencesKey("check_updates")
        val language = androidx.datastore.preferences.core.stringPreferencesKey("language")
        val levelHe = intPreferencesKey("level_he")
        val bestQuickHe = intPreferencesKey("best_quick_listen_he")
    }

    private fun levelKey(l: Language) = if (l == Language.HE) K.levelHe else K.level
    private fun bestKey(l: Language) = if (l == Language.HE) K.bestQuickHe else K.bestQuick

    val settings: Flow<AppSettings> = context.dataStore.data.map { p: Preferences ->
        AppSettings(
            level = p[K.level] ?: Level.NONE,
            theme = p[K.theme] ?: ThemeMode.SYSTEM,
            strictTyping = p[K.strict] ?: false,
            showCornilescu = p[K.cornilescu] ?: true,
            sounds = p[K.sounds] ?: true,
            textScale = p[K.textScale] ?: 1.0f,
            bestQuickListen = p[K.bestQuick] ?: 0,
            checkUpdates = p[K.checkUpdates] ?: true,
            language = Language.fromCode(p[K.language]) ?: Language.GRC,
            // instalarile vechi (au nivel, n-au limba) sunt pe greaca
            languageChosen = p[K.language] != null || (p[K.level] ?: Level.NONE) != Level.NONE,
            levelHe = p[K.levelHe] ?: Level.NONE,
            bestQuickListenHe = p[K.bestQuickHe] ?: 0,
        )
    }

    suspend fun setLanguage(l: Language) = context.dataStore.edit { it[K.language] = l.code }

    /** Uita limba aleasa (instalare noua care renunta): apare din nou ecranul de alegere. */
    suspend fun clearLanguage() = context.dataStore.edit { it.remove(K.language) }
    suspend fun setLevel(l: Language, v: Int) = context.dataStore.edit { it[levelKey(l)] = v }
    suspend fun setTheme(v: Int) = context.dataStore.edit { it[K.theme] = v }
    suspend fun setStrict(v: Boolean) = context.dataStore.edit { it[K.strict] = v }
    suspend fun setCornilescu(v: Boolean) = context.dataStore.edit { it[K.cornilescu] = v }
    suspend fun setSounds(v: Boolean) = context.dataStore.edit { it[K.sounds] = v }
    suspend fun setTextScale(v: Float) = context.dataStore.edit { it[K.textScale] = v }
    suspend fun setCheckUpdates(v: Boolean) = context.dataStore.edit { it[K.checkUpdates] = v }
    suspend fun setBestQuick(l: Language, v: Int) = context.dataStore.edit { p -> if (v > (p[bestKey(l)] ?: 0)) p[bestKey(l)] = v }

    /** Toate valorile, pentru export (backup in fisier). */
    suspend fun exportMap(): Map<String, Any> {
        val p = context.dataStore.data.first()
        return p.asMap().mapKeys { it.key.name }
    }

    /** Restaureaza valorile dintr-un backup (doar cheile cunoscute). */
    suspend fun importMap(m: Map<String, Any?>) = context.dataStore.edit { p ->
        p.clear()
        (m["level"] as? Number)?.let { p[K.level] = it.toInt() }
        (m["theme"] as? Number)?.let { p[K.theme] = it.toInt() }
        (m["strict_typing"] as? Boolean)?.let { p[K.strict] = it }
        (m["show_cornilescu"] as? Boolean)?.let { p[K.cornilescu] = it }
        (m["sounds"] as? Boolean)?.let { p[K.sounds] = it }
        (m["text_scale"] as? Number)?.let { p[K.textScale] = it.toFloat() }
        (m["best_quick_listen"] as? Number)?.let { p[K.bestQuick] = it.toInt() }
        (m["check_updates"] as? Boolean)?.let { p[K.checkUpdates] = it }
        (m["language"] as? String)?.let { p[K.language] = it }
        (m["level_he"] as? Number)?.let { p[K.levelHe] = it.toInt() }
        (m["best_quick_listen_he"] as? Number)?.let { p[K.bestQuickHe] = it.toInt() }
    }


    /** Dupa stergerea progresului unei limbi: nivelul ei se alege din nou (limba ramane aleasa). */
    suspend fun resetProgress(l: Language) = context.dataStore.edit { p ->
        p[K.language] = l.code
        p[levelKey(l)] = Level.NONE
        p[bestKey(l)] = 0
    }
}

