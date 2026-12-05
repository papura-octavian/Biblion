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
