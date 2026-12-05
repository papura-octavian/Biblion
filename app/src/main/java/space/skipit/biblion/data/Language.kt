package space.skipit.biblion.data

/**
 * Limbile pe care le invata aplicatia. Fiecare are continutul ei (baza din assets si
 * folderul audio); progresul sta in aceeasi UserDb, separat prin chei: lectiile limbii
 * (id-urile din continutul ei) si cartonasele (G… / H…).
 */
enum class Language(
    val code: String,
    val asset: String,
    val audioDir: String,
    /** Cuvantul „carte” in limba respectiva: titlul de pe Acasa. */
    val title: String,
    val keyPrefix: String,
    val label: String,
    val testament: String,
) {
    GRC("grc", "content.db", "audio", "Βιβλίον", "G", "Greaca", "Noul Testament"),
    HE("he", "content_he.db", "audio_he", "סֵפֶר", "H", "Ebraica", "Vechiul Testament");

    companion object {
        fun fromCode(c: String?): Language? = entries.firstOrNull { it.code == c }
    }
}

/** Ruta de start: „language” (nicio limba aleasa, instalare noua), „level” (lipseste nivelul limbii), „main”. */
fun startRoute(s: AppSettings): String = when {
    !s.languageChosen -> "language"
    s.levelOf(s.language) == Level.NONE -> "level"
    else -> "main"
}

/**
 * Doar elementele limbii: cu lista de lectii data, dupa id; altfel dupa prefixul cheii
 * (cartonasele: G3056 / H7225).
 */
fun <T> List<T>.ofLanguage(l: Language, key: (T) -> String, lessonIds: Set<String>?): List<T> =
    if (lessonIds != null) filter { key(it) in lessonIds } else filter { key(it).startsWith(l.keyPrefix) }

/**
 * Unde te intorci daca renunti la limba curenta (Inapoi de la intrebarea de nivel sau continutul
 * ei nu s-a putut deschide): cealalta limba, daca ai inceput-o; altfel null = alegerea se uita
 * si apare din nou „Ce vrei să înveți?”.
 */
fun fallbackLanguage(s: AppSettings, current: Language): Language? =
    Language.entries.firstOrNull { it != current && s.levelOf(it) != Level.NONE }
