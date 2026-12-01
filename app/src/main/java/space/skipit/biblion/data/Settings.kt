package space.skipit.biblion.data

import android.content.Context
import androidx.datastore.preferences.core.Preferences
import androidx.datastore.preferences.core.booleanPreferencesKey
import androidx.datastore.preferences.core.edit
import androidx.datastore.preferences.core.intPreferencesKey
import androidx.datastore.preferences.core.longPreferencesKey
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
    val xp: Int = 0,
    val streak: Int = 0,
    val lastActiveDay: Long = 0,
    val bestStreak: Int = 0,
    val sounds: Boolean = true,
    /** Marimea textului grecesc si a textelor din lectii (1.0 = normal). */
    val textScale: Float = 1.0f,
    val bestQuickListen: Int = 0,
)

class SettingsStore(private val context: Context) {
    private object K {
        val level = intPreferencesKey("level")
        val theme = intPreferencesKey("theme")
        val strict = booleanPreferencesKey("strict_typing")
        val cornilescu = booleanPreferencesKey("show_cornilescu")
        val xp = intPreferencesKey("xp")
        val streak = intPreferencesKey("streak")
        val lastDay = longPreferencesKey("last_active_day")
        val bestStreak = intPreferencesKey("best_streak")
        val sounds = booleanPreferencesKey("sounds")
        val textScale = androidx.datastore.preferences.core.floatPreferencesKey("text_scale")
        val bestQuick = intPreferencesKey("best_quick_listen")
    }

    val settings: Flow<AppSettings> = context.dataStore.data.map { p: Preferences ->
        AppSettings(
            level = p[K.level] ?: Level.NONE,
            theme = p[K.theme] ?: ThemeMode.SYSTEM,
            strictTyping = p[K.strict] ?: false,
            showCornilescu = p[K.cornilescu] ?: true,
            xp = p[K.xp] ?: 0,
            streak = p[K.streak] ?: 0,
            lastActiveDay = p[K.lastDay] ?: 0,
            bestStreak = p[K.bestStreak] ?: 0,
            sounds = p[K.sounds] ?: true,
            textScale = p[K.textScale] ?: 1.0f,
            bestQuickListen = p[K.bestQuick] ?: 0,
        )
    }

    suspend fun setLevel(v: Int) = context.dataStore.edit { it[K.level] = v }
    suspend fun setTheme(v: Int) = context.dataStore.edit { it[K.theme] = v }
    suspend fun setStrict(v: Boolean) = context.dataStore.edit { it[K.strict] = v }
    suspend fun setCornilescu(v: Boolean) = context.dataStore.edit { it[K.cornilescu] = v }
    suspend fun setSounds(v: Boolean) = context.dataStore.edit { it[K.sounds] = v }
    suspend fun setTextScale(v: Float) = context.dataStore.edit { it[K.textScale] = v }
    suspend fun setBestQuick(v: Int) = context.dataStore.edit { p -> if (v > (p[K.bestQuick] ?: 0)) p[K.bestQuick] = v }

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
        (m["xp"] as? Number)?.let { p[K.xp] = it.toInt() }
        (m["streak"] as? Number)?.let { p[K.streak] = it.toInt() }
        (m["last_active_day"] as? Number)?.let { p[K.lastDay] = it.toLong() }
        (m["best_streak"] as? Number)?.let { p[K.bestStreak] = it.toInt() }
        (m["sounds"] as? Boolean)?.let { p[K.sounds] = it }
        (m["text_scale"] as? Number)?.let { p[K.textScale] = it.toFloat() }
        (m["best_quick_listen"] as? Number)?.let { p[K.bestQuick] = it.toInt() }
    }

    /** Adauga XP si actualizeaza seria de zile (streak). */
    suspend fun recordActivity(xp: Int, today: Long) = context.dataStore.edit { p ->
        p[K.xp] = (p[K.xp] ?: 0) + xp
        val last = p[K.lastDay] ?: 0
        val streak = p[K.streak] ?: 0
        val newStreak = when (last) {
            today -> maxOf(streak, 1)
            today - 1 -> streak + 1
            else -> 1
        }
        p[K.streak] = newStreak
        p[K.lastDay] = today
        p[K.bestStreak] = maxOf(p[K.bestStreak] ?: 0, newStreak)
    }

    suspend fun resetProgress() = context.dataStore.edit { p ->
        p[K.xp] = 0
        p[K.streak] = 0
        p[K.lastDay] = 0
        p[K.bestStreak] = 0
        p[K.level] = Level.NONE
    }
}

/** Seria afisata: daca ultima activitate e mai veche de ieri, seria s-a rupt. */
fun AppSettings.currentStreak(today: Long): Int = if (lastActiveDay >= today - 1) streak else 0
