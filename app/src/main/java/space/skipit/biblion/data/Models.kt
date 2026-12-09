package space.skipit.biblion.data

import org.json.JSONArray
import org.json.JSONObject

/** `tag`: partea cursului din care face parte unitatea (ex. „Citirea”), afisata deasupra titlului. */
data class UnitInfo(val id: String, val ord: Int, val title: String, val subtitle: String, val baseLevel: Int, val tag: String)

data class LessonMeta(
    val id: String, val unit: String, val ord: Int, val gord: Int, val title: String, val baseLevel: Int,
    val rounds: Int,
)

data class Book(val id: Int, val abbrev: String, val name: String, val chapters: Int)

/** Un cuvant din verset: lema, codul analizei si (la ebraica) prefixele lipite de el, ex. „cb”. */
data class WordRef(val lemma: String, val morph: String, val prefixes: String = "")

data class Verse(val number: Int, val gr: String, val ro: String, val words: List<WordRef>, val audio: String?)

/** Versetul zilei: versetul plus referinta (ex. „Ioan 3:16”). */
data class DailyVerse(val book: Book, val chapter: Int, val verse: Verse) {
    val reference: String get() = "${book.name} $chapter:${verse.number}"
}

data class LemmaInfo(
    val key: String, val lemma: String, val pron: String, val gloss: String, val expl: String,
    val freq: Int, val pos: String, val dict: String, val audio: String?,
)

data class MorphInfo(val code: String, val ro: String, val taught: Boolean)

data class FormInfo(val form: String, val pron: String, val audio: String?)

/** O poza cu cuvantul ei, in cardul „Cuvinte noi”. */
data class TheoryPic(val image: String, val greek: String, val meaning: String)

data class TheoryCard(val title: String, val body: String, val isVocab: Boolean, val pics: List<TheoryPic> = emptyList())

/** Un articol din ghidul de gramatica (ex. „Cazurile”): fise cu text si tabele. */
data class GuideArticle(val id: String, val title: String, val cards: List<TheoryCard>) {
    companion object {
        fun fromRow(id: String, title: String, json: String): GuideArticle {
            val a = org.json.JSONObject(json).getJSONArray("cards")
            return GuideArticle(id, title, List(a.length()) {
                val c = a.getJSONObject(it)
                TheoryCard(c.getString("title"), c.getString("body"), isVocab = false)
            })
        }
    }
}

/** O varianta intr-un exercitiu „alege poza”: poza si, optional, eticheta greaca. */
data class PicOption(val image: String, val label: String?)

data class MatchPair(val left: String?, val leftAudio: String?, val right: String)

/** Linia afisata dupa verificare: cuvantul, pronuntia, sensul si audio-ul lui. */
data class FeedbackLine(val greek: String, val pron: String, val meaning: String, val audio: String?, val image: String? = null)

/**
 * Un exercitiu compilat de pipeline. `type` alege interfata:
 * mc (alegere multipla), match (perechi), type (tastare), bank (banca de cuvinte).
 * `kind` e tipul didactic (letter, gr_ro, article, parse, verb...).
 */
data class Exercise(
    val kind: String,
    val type: String,
    val question: String,
    val greek: String,
    val sub: String,
    val audio: String?,
    val why: String,
    val options: List<String>,
    val answerIndex: Int,
    val greekOptions: Boolean,
    val fixedOrder: Boolean,
    val pairs: List<MatchPair>,
    val greekRight: Boolean,
    val answer: String,
    val alternatives: List<String>,
    val tokens: List<String>,
    val answers: List<List<String>>,
    val greekTokens: Boolean,
    val lemma: String?,
    /** Sensul cuvantului, afisat sub el cand nu dezvaluie raspunsul. */
    val meaning: String,
    val feedback: FeedbackLine?,
    /** Poza afisata deasupra intrebarii (ex. la „βλέπω ...; ναί / οὔ”). */
    val image: String? = null,
    /** Variantele unui exercitiu „alege poza” (tip `pics`). */
    val pics: List<PicOption> = emptyList(),
    /** Textul unui panou (markdown): teorie sau prezentarea unui cuvant nou. */
    val body: String = "",
) {
    /** Panou intre exercitii (tip `card`): se citeste, nu se noteaza. */
    val isCard: Boolean get() = type == "card"

    companion object {
        fun fromJson(o: JSONObject) = Exercise(
            kind = o.optString("k"),
            type = o.optString("t"),
            question = o.optString("q"),
            greek = o.optString("gr"),
            sub = o.optString("sub"),
            audio = o.optStringOrNull("audio"),
            why = o.optString("why"),
            options = o.optJSONArray("opts").strings(),
            answerIndex = o.optInt("ans", 0),
            greekOptions = o.optBoolean("greekOpts"),
            fixedOrder = o.optBoolean("fixedOrder"),
            pairs = o.optJSONArray("pairs")?.let { a ->
                (0 until a.length()).map { i ->
                    val p = a.getJSONObject(i)
                    MatchPair(p.optStringOrNull("l"), p.optStringOrNull("la"), p.getString("r"))
                }
            } ?: emptyList(),
            greekRight = o.optBoolean("greekRight"),
            answer = if (o.opt("ans") is String) o.getString("ans") else "",
            alternatives = o.optJSONArray("alts").strings(),
            tokens = o.optJSONArray("tokens").strings(),
            answers = o.optJSONArray("answers")?.let { a -> (0 until a.length()).map { a.getJSONArray(it).strings() } }
                ?: emptyList(),
            greekTokens = o.optBoolean("greekTokens"),
            lemma = o.optStringOrNull("lemma"),
            meaning = o.optString("mean"),
            feedback = o.optJSONObject("fb")?.let {
                FeedbackLine(it.optString("gr"), it.optString("pron"), it.optString("mean"), it.optStringOrNull("audio"),
                    it.optStringOrNull("img"))
            },
            image = o.optStringOrNull("img"),
            pics = o.optJSONArray("pics")?.let { a ->
                (0 until a.length()).map { i -> a.getJSONObject(i).let { p -> PicOption(p.getString("img"), p.optStringOrNull("label")) } }
            } ?: emptyList(),
            body = o.optString("body"),
        )
    }
}

data class Lesson(
    val id: String,
    val unit: String,
    val title: String,
    val baseLevel: Int,
    val theory: List<TheoryCard>,
    val vocab: List<String>,
    val exercises: List<Exercise>,
    val reader: String?,
    val rounds: Int,
    val perRound: Int,
    /** Test final de unitate: la final arata nota (Grade); `pass` nu mai blocheaza nimic. */
    val isTest: Boolean = false,
    val pass: Double = 0.0,
    /** Lectia e un parcurs: exercitiile si panourile se fac o data, in ordinea data de pipeline. */
    val flow: Boolean = false,
) {
    companion object {
        fun fromJson(s: String): Lesson {
            val o = JSONObject(s)
            val th = o.optJSONArray("theory")
            val ex = o.optJSONArray("exercises")
            return Lesson(
                id = o.getString("id"),
                unit = o.getString("unit"),
                title = o.getString("title"),
                baseLevel = o.optInt("base_level"),
                theory = th?.let { a ->
                    (0 until a.length()).map {
                        val c = a.getJSONObject(it)
                        TheoryCard(
                            c.optString("title"), c.optString("body"), c.optBoolean("vocab"),
                            c.optJSONArray("pics")?.let { a ->
                                (0 until a.length()).map { i ->
                                    a.getJSONObject(i).let { p -> TheoryPic(p.getString("img"), p.optString("gr"), p.optString("ro")) }
                                }
                            } ?: emptyList(),
                        )
                    }
                } ?: emptyList(),
                vocab = o.optJSONArray("vocab").strings(),
                exercises = ex?.let { a -> (0 until a.length()).map { Exercise.fromJson(a.getJSONObject(it)) } } ?: emptyList(),
                reader = o.optStringOrNull("reader"),
                rounds = o.optInt("rounds", 1),
                perRound = o.optInt("perRound", 12),
                isTest = o.optBoolean("test"),
                pass = o.optDouble("pass", 0.0),
                flow = o.optBoolean("flow"),
            )
        }
    }
}

private fun JSONArray?.strings(): List<String> =
    if (this == null) emptyList() else (0 until length()).map { optString(it) }

private fun JSONObject.optStringOrNull(key: String): String? =
    if (!has(key) || isNull(key)) null else optString(key).ifEmpty { null }
