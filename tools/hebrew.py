"""Unelte pentru textul ebraic (WLC, cu vocale): impartire in cuvinte, fara semne, prefixe.

Cuvintele sunt cele din OSHB: se despart la spatii si la maqaf (־), ca fiecare bucata sa
corespunda unei intrari din original-words.json (lema + morfologie + prefixe).
"""
import unicodedata

MAQAF = "־"
PASEQ = "׀"
SOF_PASUQ = "׃"

# prefixele din OSHB (in fata lemei, ex. „b/H7225”), cu sensul lor
PREFIX_RO = {
    "c": "și",
    "b": "în, cu",
    "l": "la, pentru",
    "k": "ca, precum",
    "m": "din, de la",
    "d": "articolul (cel, cea)",
    "i": "oare? (întrebare)",
    "s": "care",
}


def nfc(s: str) -> str:
    return unicodedata.normalize("NFC", s)


def is_letter(ch: str) -> bool:
    return "א" <= ch <= "ת"


def is_point(ch: str) -> bool:
    """Vocale, dagheș, meteg, punctele lui ש și accentele (te'amim)."""
    return "֑" <= ch <= "ׇ" and unicodedata.category(ch) == "Mn"


def strip_points(s: str) -> str:
    return "".join(ch for ch in nfc(s) if not is_point(ch))


def split_words(text: str) -> list:
    """Cuvintele OSHB: bucatile dintre spatii si maqaf care contin o litera."""
    t = nfc(text).replace(MAQAF, " ").replace(SOF_PASUQ, " ").replace(PASEQ, " ")
    return [w for w in t.split() if any(is_letter(ch) for ch in w)]


def split_prefixes(word: str, prefixes: str) -> list:
    """Desparte prefixele (cate o consoana cu semnele ei pentru fiecare cod); ultima parte e restul."""
    w = nfc(word)
    parts, i = [], 0
    for _ in prefixes:
        while i < len(w) and not is_letter(w[i]):
            i += 1
        j = i + 1
        while j < len(w) and is_point(w[j]):
            j += 1
        parts.append(w[:j] if not parts else w[i:j])
        i = j
    parts.append(w[i:] if parts else w)
    return parts


def clean_lemma(s: str) -> str:
    """Lema din lexicon: prima varianta, fara accentele de cantare (te'amim)."""
    first = nfc(s).split(",")[0].strip()
    return "".join(ch for ch in first if not ("֑" <= ch <= "֯"))


def ro_translit(t: str) -> str:
    """Transliterarea din lexicon („sha.ma.yim”) scrisa cu litere romanesti („șamaim”)."""
    s = t.split(",")[0].strip().lower()
    for a, b in ((".", ""), ("[", ""), ("]", ""), ("sh", "ș"), ("ts", "ț"), ("tz", "ț"), ("ch", "h"),
                 ("kh", "h"), ("y", "i")):
        s = s.replace(a, b)
    while "ii" in s:
        s = s.replace("ii", "i")
    return s


# prefixele care apar singure, cu sufix (בּוֹ „în el”, לוֹ „lui”): OSHB nu le da lema Strong;
# primesc o lema proprie, ca sa se poata atinge („m” are lema reala: מִן, H4480a)
PREFIX_LEMMA = {
    "b": ("Hp-b", "בְּ", "be", "în, cu"),
    "l": ("Hp-l", "לְ", "le", "la, pentru"),
    "k": ("Hp-k", "כְּ", "ke", "ca, precum"),
    "i": ("Hp-i", "הֲ", "ha", "oare? (întrebare)"),
    "m": ("H4480a", None, None, None),
}
