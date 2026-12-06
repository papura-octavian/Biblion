package space.skipit.biblion.data

import android.content.Context
import android.database.sqlite.SQLiteDatabase
import java.io.File

/**
 * Continutul aplicatiei (text NT, lexicon, morfologie, lectii): o baza SQLite
 * construita de tools/build_content.py si livrata read-only in assets.
 *
 * De ce SQLite simplu si nu Room createFromAsset: continutul e doar citit, iar
 * Room ar lega schema pipeline-ului Python de entitatile Kotlin (orice coloana
 * noua ar cere migrari). Progresul utilizatorului sta separat, in Room (UserDb).
 */
class ContentDb(context: Context, asset: String) {
    private val db: SQLiteDatabase

    init {
        val info = context.packageManager.getPackageInfo(context.packageName, 0)
        val dir = File(context.noBackupFilesDir, "content").apply { mkdirs() }
        val target = File(dir, "$asset-${info.lastUpdateTime}")
        if (!target.exists()) {
            // doar copiile vechi ale aceluiasi asset (si numele vechi „content-….db”, de dinainte de ebraica)
            dir.listFiles()?.filter { it.name.startsWith("$asset-") || it.name.startsWith("content-") }
                ?.forEach { it.delete() }
            val tmp = File(dir, "$asset.tmp")
            try {
                context.assets.open(asset).use { input ->
                    tmp.outputStream().use { input.copyTo(it) }
                }
                check(tmp.renameTo(target)) { "nu am putut pregati $asset" }
            } catch (e: Exception) {
                tmp.delete() // ex. spatiu plin: nu ramane o copie pe jumatate
                throw e
            }
        }
        db = SQLiteDatabase.openDatabase(target.path, null, SQLiteDatabase.OPEN_READONLY)
    }

    private inline fun <T> query(sql: String, vararg args: String, row: (android.database.Cursor) -> T): List<T> =
        db.rawQuery(sql, args).use { c ->
            val out = ArrayList<T>(c.count)
            while (c.moveToNext()) out += row(c)
            out
        }

    fun units(): List<UnitInfo> = query("SELECT id, ord, title, subtitle, base_level, tag FROM unit ORDER BY ord") {
        UnitInfo(it.getString(0), it.getInt(1), it.getString(2), it.getString(3), it.getInt(4), it.getString(5))
    }

    fun lessons(): List<LessonMeta> =
        query("SELECT id, unit, ord, gord, title, base_level, rounds FROM lesson ORDER BY gord") {
            LessonMeta(it.getString(0), it.getString(1), it.getInt(2), it.getInt(3), it.getString(4), it.getInt(5), it.getInt(6))
        }

    fun lesson(id: String): Lesson? =
        query("SELECT json FROM lesson WHERE id = ?", id) { Lesson.fromJson(it.getString(0)) }.firstOrNull()

    fun allLessons(): List<Lesson> = query("SELECT json FROM lesson ORDER BY gord") { Lesson.fromJson(it.getString(0)) }

    fun books(): List<Book> = query("SELECT id, abbrev, name, chapters FROM book ORDER BY id") {
        Book(it.getInt(0), it.getString(1), it.getString(2), it.getInt(3))
    }

    fun chapter(book: Int, chapter: Int): List<Verse> = query(
        "SELECT verse, gr, ro, words, audio FROM verse WHERE book = ? AND chapter = ? ORDER BY verse",
        book.toString(), chapter.toString(),
    ) { c ->
        val words = c.getString(3).split(' ').filter { it.isNotEmpty() }.map {
            val p = it.split('|')
            WordRef(p[0], p.getOrElse(1) { "" }, p.getOrElse(2) { "" })
        }
        Verse(c.getInt(0), c.getString(1), c.getString(2), words, c.getString(4))
    }

    fun lemma(key: String): LemmaInfo? = query(
        "SELECT key, lemma, pron, gloss, expl, freq, pos, dict, audio FROM lemma WHERE key = ?", key,
    ) { LemmaInfo(it.getString(0), it.getString(1), it.getString(2), it.getString(3), it.getString(4), it.getInt(5), it.getString(6), it.getString(7), it.getString(8)) }
        .firstOrNull()

    fun lemmas(keys: Collection<String>): Map<String, LemmaInfo> {
        if (keys.isEmpty()) return emptyMap()
        val ph = keys.joinToString(",") { "?" }
        return query(
            "SELECT key, lemma, pron, gloss, expl, freq, pos, dict, audio FROM lemma WHERE key IN ($ph)",
            *keys.toTypedArray(),
        ) { LemmaInfo(it.getString(0), it.getString(1), it.getString(2), it.getString(3), it.getString(4), it.getInt(5), it.getString(6), it.getString(7), it.getString(8)) }
            .associateBy { it.key }
    }

    fun morph(code: String): MorphInfo? =
        query("SELECT ro, taught FROM morph WHERE code = ?", code) { MorphInfo(code, it.getString(0), it.getInt(1) == 1) }.firstOrNull()

    fun form(form: String): FormInfo? =
        query("SELECT pron, audio FROM form WHERE form = ?", form) { FormInfo(form, it.getString(0), it.getString(1)) }.firstOrNull()

    /** Toate formele si lemele care au audio: textul grecesc -> fisierul. */
    fun wordAudio(): List<Pair<String, String>> =
        query("SELECT lemma, audio FROM lemma WHERE audio IS NOT NULL") { it.getString(0) to it.getString(1) } +
            query("SELECT form, audio FROM form WHERE audio IS NOT NULL") { it.getString(0) to it.getString(1) }

    fun note(key: String): String? = query("SELECT text FROM note WHERE key = ?", key) { it.getString(0) }.firstOrNull()

    /** Versetul zilei: unul din lista din content/daily-verses.yaml, in functie de zi. */
    fun dailyVerse(day: Long): DailyVerse? {
        val n = query("SELECT COUNT(*) FROM daily") { it.getInt(0) }.firstOrNull() ?: 0
        if (n == 0) return null
        val idx = Math.floorMod(day, n.toLong()).toString()
        val (bookId, ch, v) = query("SELECT book, chapter, verse FROM daily WHERE ord = ?", idx) {
            Triple(it.getInt(0), it.getInt(1), it.getInt(2))
        }.firstOrNull() ?: return null
        val book = books().first { it.id == bookId }
        val verse = chapter(bookId, ch).firstOrNull { it.number == v } ?: return null
        return DailyVerse(book, ch, verse)
    }

    /** Ghidul de gramatica (cazurile, timpurile...), in ordine; lipseste in bazele vechi. */
    fun guide(): List<GuideArticle> {
        val has = query("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'guide'") { true }.isNotEmpty()
        if (!has) return emptyList()
        return query("SELECT id, title, json FROM guide ORDER BY ord") { GuideArticle.fromRow(it.getString(0), it.getString(1), it.getString(2)) }
    }

    /** Cantarile din Scriptura (doar baza ebraica are tabelul `song`; in greaca lista e goala). */
    fun songs(): List<Song> {
        val has = query("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'song'") { true }.isNotEmpty()
        if (!has) return emptyList()
        return query("SELECT id, title, artist, ref, youtube, lesson, first, json FROM song ORDER BY ord") {
            Song.fromRow(it.getString(0), it.getString(1), it.getString(2), it.getString(3), it.getString(4) ?: "",
                it.getString(5) ?: "", it.getString(6), it.getString(7))
        }
    }

    fun song(id: String): Song? = songs().firstOrNull { it.id == id }

    /** Un verset dupa prescurtarea cartii („zp”), capitol si numar. */
    fun verse(abbrev: String, chapter: Int, verse: Int): Verse? {
        val book = query("SELECT id FROM book WHERE abbrev = ?", abbrev) { it.getInt(0) }.firstOrNull() ?: return null
        return chapter(book, chapter).firstOrNull { it.number == verse }
    }

    /** Vocabularul cursului, in ordinea predarii: cheie -> id lectie. */
    fun vocab(): List<Pair<String, String>> =
        query("SELECT key, lesson FROM vocab ORDER BY ord") { it.getString(0) to it.getString(1) }
}
