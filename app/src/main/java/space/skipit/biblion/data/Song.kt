package space.skipit.biblion.data

import org.json.JSONArray
import org.json.JSONObject

/**
 * O cantare din Scriptura (doar la ebraica): versurile, rand cu rand, din cuvintele textului biblic.
 * `youtube`: linkul oficial al cantarii, deschis in afara aplicatiei; `lesson`: lectia „Învață versurile”.
 */
data class Song(
    val id: String,
    val title: String,
    val artist: String,
    val ref: String,
    val youtube: String,
    val lesson: String,
    val first: String,
    val sections: List<SongSection>,
) {
    /** Linkul se deschide doar daca e YouTube prin https (altfel cantarea apare fara buton). */
    val safeLink: String?
        get() = youtube.takeIf { Regex("^https://(www\\.|music\\.|m\\.)?youtube\\.com/watch\\?v=[\\w-]+$").matches(it) }

    val hasLink: Boolean get() = safeLink != null

    companion object {
        fun fromRow(id: String, title: String, artist: String, ref: String, youtube: String, lesson: String,
                    first: String, json: String): Song {
            val secs = JSONObject(json).getJSONArray("sections")
            return Song(id, title, artist, ref, youtube, lesson, first, List(secs.length()) { SongSection.fromJson(secs.getJSONObject(it)) })
        }
    }
}

/** „Refren”, „Strofa 1”…; `short` = sectiune deja scrisa mai sus (pe ecran doar titlul). */
data class SongSection(
    val title: String,
    val repeat: Int,
    val short: Boolean,
    val lines: List<SongLine>,
    /** Versetele sectiunii, cu traducerea Cornilescu: (referinta, text). */
    val verses: List<Pair<String, String>>,
) {
    val label: String get() = if (repeat > 1) "$title ×$repeat" else title

    companion object {
        fun fromJson(o: JSONObject): SongSection {
            val lines = o.getJSONArray("lines")
            val verses = o.getJSONArray("verses")
            return SongSection(
                o.getString("title"), o.optInt("repeat", 1), o.optBoolean("short", false),
                List(lines.length()) { SongLine.fromJson(lines.getJSONObject(it)) },
                List(verses.length()) { verses.getJSONObject(it).let { v -> v.getString("ref") to v.getString("ro") } },
            )
        }
    }
}

/** Un rand cantat: textul (cu vocale), cum se citeste, audio-ul randului si cuvintele lui. */
data class SongLine(val text: String, val pron: String, val audio: String?, val words: List<SongWord>) {
    /** Bucatile de pe ecran: fiecare cuvant, cu maqaf-ul la capat cand e legat de urmatorul. */
    val pieces: List<String> get() = words.map { if (it.maqaf) it.form + "־" else it.form }

    companion object {
        fun fromJson(o: JSONObject): SongLine {
            val w: JSONArray = o.getJSONArray("words")
            return SongLine(
                o.getString("text"), o.optString("pron"), o.optString("audio").takeIf { it.isNotEmpty() && it != "null" },
                List(w.length()) { SongWord.fromJson(w.getJSONObject(it)) },
            )
        }
    }
}

/** Un cuvant cantat: forma din text, versetul („zp 3:16”) si pozitia lui in verset (pentru foaia cuvantului). */
data class SongWord(val form: String, val verse: String, val index: Int, val maqaf: Boolean) {
    /** (cartea, capitolul, versetul) */
    val verseRef: Triple<String, Int, Int>
        get() {
            val (book, cv) = verse.split(' ')
            val (c, v) = cv.split(':')
            return Triple(book, c.toInt(), v.toInt())
        }

    companion object {
        fun fromJson(o: JSONObject) = SongWord(o.getString("gr"), o.getString("v"), o.getInt("i"), o.optBoolean("mq", false))
    }
}
