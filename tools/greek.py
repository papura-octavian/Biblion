"""Unelte pentru textul grecesc: normalizare, comparare fara accente,
pronuntie moderna (reuchliniana) scrisa pentru cititori romani si conversie
la ortografia monotonica (pentru TTS).

Pronuntia folosita in Biblion (aceeasi in lectii si in audio):
  β = v, γ = g (inainte de e/i = y), δ = dh (ca englezescul "this"),
  θ = th (ca englezescul "think"), χ = h, ξ = x, ψ = ps,
  η, ι, υ, ει, οι, υι = i;  αι = e;  ου = u;  αυ/ευ = av/ev (af/ef inainte de
  consoane surde);  γγ, γκ = ng (g la inceput de cuvant);  μπ = mb (b la
  inceput);  ντ = nd (d la inceput);  σ inainte de consoana sonora = z.
  Spiritul aspru (῾) NU se pronunta. Accentul se marcheaza cu ´ pe vocala.
"""
import re
import unicodedata

COMBINING_ACUTE = "́"
COMBINING_GRAVE = "̀"
COMBINING_CIRC = "͂"
SMOOTH = "̓"
ROUGH = "̔"
DIAERESIS = "̈"
IOTA_SUB = "ͅ"
MACRON = "̄"
BREVE = "̆"
ACCENTS = {COMBINING_ACUTE, COMBINING_GRAVE, COMBINING_CIRC}
ALL_MARKS = ACCENTS | {SMOOTH, ROUGH, DIAERESIS, IOTA_SUB, MACRON, BREVE, "́"}

GREEK_PUNCT = ".,;·:’'ʼ!()[]—–-«»“”\"⸀⸁⸂⸃"


def nfc(s: str) -> str:
    return unicodedata.normalize("NFC", s)


def strip_punct(word: str) -> str:
    """Scoate punctuatia de la marginile unui cuvant din text."""
    return nfc(word.strip(GREEK_PUNCT + " ··;"))


def bare(s: str) -> str:
    """Forma fara accente/respiratii/iota subscris, cu litere mici si σ in loc de ς.
    Folosita la verificarea toleranta si la comparatii."""
    d = unicodedata.normalize("NFD", s)
    d = "".join(ch for ch in d if not unicodedata.combining(ch))
    d = d.lower().replace("ς", "σ")
    return nfc(d)


def is_greek_word(s: str) -> bool:
    return any("Ͱ" <= ch <= "Ͽ" or "ἀ" <= ch <= "῿" for ch in s)


def to_monotonic(text: str) -> str:
    """Politonic -> monotonic modern (pentru vocile TTS grecesti moderne)."""
    d = unicodedata.normalize("NFD", text)
    out = []
    for ch in d:
        if ch in (SMOOTH, ROUGH, IOTA_SUB, MACRON, BREVE):
            continue
        if ch in (COMBINING_GRAVE, COMBINING_CIRC):
            ch = COMBINING_ACUTE
        out.append(ch)
    s = nfc("".join(out))
    s = s.replace("·", ",").replace("·", ",").replace("’", "'")
    return s


# ---------------------------------------------------------------- pronuntie

_VOICED_AFTER_S = set("βγδζλμνρ")
_VOICELESS = set("θκξπσςτφχψ")
_FRONT = ("ε", "η", "ι", "υ", "αι", "ει", "οι", "υι")
_SIMPLE = {
    "α": "a", "β": "v", "δ": "dh", "ε": "e", "ζ": "z", "η": "i", "θ": "th",
    "ι": "i", "κ": "k", "λ": "l", "μ": "m", "ν": "n", "ξ": "x", "ο": "o",
    "π": "p", "ρ": "r", "σ": "s", "ς": "s", "τ": "t", "υ": "i", "φ": "f",
    "χ": "h", "ψ": "ps", "ω": "o",
}
_STRESSED = {"a": "á", "e": "é", "i": "í", "o": "ó", "u": "ú"}


def _letters(word: str):
    """Imparte cuvantul in litere de baza cu atribute (accent, diereza)."""
    d = unicodedata.normalize("NFD", word)
    res = []
    for ch in d:
        if unicodedata.combining(ch):
            if not res:
                continue
            if ch in ACCENTS:
                res[-1]["acc"] = True
            elif ch == DIAERESIS:
                res[-1]["dia"] = True
            continue
        res.append({"ch": ch.lower(), "acc": False, "dia": False, "up": ch != ch.lower()})
    return res


def _stress(s: str) -> str:
    # pune accentul pe ultima vocala din bucata (pentru digrafe: a doua litera)
    for i in range(len(s) - 1, -1, -1):
        if s[i] in _STRESSED:
            return s[:i] + _STRESSED[s[i]] + s[i + 1:]
    return s


def pronounce_word(word: str) -> str:
    return "".join(p for _, p in pron_pieces(word, capitalize=True))


def pron_breakdown(word: str) -> str:
    """Explicatie litera cu litera: 'θ = th · ε = e · ό = ó · ς = s'."""
    return " · ".join(f"{g} = {p}" for g, p in pron_pieces(word) if p)


def pron_pieces(word: str, capitalize=False):
    L = [x for x in _letters(strip_punct(word)) if "α" <= x["ch"] <= "ω" or x["ch"] == "ς"]
    if not L:
        return []
    out = []
    i = 0
    n = len(L)

    def ch(k):
        return L[k]["ch"] if 0 <= k < n else ""

    while i < n:
        c, c2 = ch(i), ch(i + 1)
        acc = L[i]["acc"]
        two_ok = i + 1 < n and not L[i + 1]["dia"]
        piece = None
        used = 1
        # diftongi vocalici
        if two_ok and c + c2 in ("αι", "ει", "οι", "υι", "ου"):
            piece = {"αι": "e", "ει": "i", "οι": "i", "υι": "i", "ου": "u"}[c + c2]
            acc = acc or L[i + 1]["acc"]
            used = 2
        elif two_ok and c in "αεη" and c2 == "υ":
            base = {"α": "a", "ε": "e", "η": "i"}[c]
            nxt = ch(i + 2)
            cons = "f" if (nxt in _VOICELESS or nxt == "") else "v"
            stressed_vowel = acc or L[i + 1]["acc"]
            piece = (_STRESSED[base] if stressed_vowel else base) + cons
            acc = False
            used = 2
        # grupuri consonantice
        elif c == "γ" and c2 in ("γ", "κ", "χ", "ξ"):
            first = (i == 0)
            if c2 == "γ":
                piece = "ng"
            elif c2 == "κ":
                piece = "g" if first else "ng"
            elif c2 == "χ":
                piece = "nh"
            else:
                piece = "nx"
            used = 2
        elif c == "μ" and c2 == "π":
            piece = "b" if i == 0 else "mb"
            used = 2
        elif c == "ν" and c2 == "τ":
            piece = "d" if i == 0 else "nd"
            used = 2
        elif c == "τ" and c2 == "ζ":
            piece = "dz"
            used = 2
        elif c == "τ" and c2 == "σ":
            piece = "ț"
            used = 2
        elif c in ("σ", "ς") and c2 in _VOICED_AFTER_S:
            piece = "z"
        elif c == "γ":
            rest = "".join(ch(k) for k in range(i + 1, min(n, i + 3)))
            piece = "y" if rest.startswith(_FRONT) else "g"
        elif c == c2 and c in "λμνρπτκσ" and two_ok:
            # consoanele duble se pronunta simplu in pronuntia moderna
            piece = _SIMPLE[c]
            used = 2
        else:
            piece = _SIMPLE.get(c, "")
        if acc:
            piece = _stress(piece)
        g = "".join(L[k]["ch"] for k in range(i, min(n, i + used)))
        if acc:
            g = nfc(g[:-1] + g[-1] + COMBINING_ACUTE) if len(g) == 1 else g
        out.append((g, piece))
        i += used
    if capitalize and L[0]["up"] and out and out[0][1]:
        g, p = out[0]
        out[0] = (g, p[0].upper() + p[1:])
    return out


def pronounce(text: str) -> str:
    return " ".join(p for p in (pronounce_word(w) for w in text.split()) if p)


def split_words(text: str):
    """Aceeasi regula ca in Verset-Finder (lib/lexicon.js -> splitWords):
    bucatile dintre spatii care contin cel putin o litera sunt cuvinte."""
    return [t for t in re.split(r"\s+", text) if any(c.isalpha() for c in t)]


if __name__ == "__main__":
    for w in ["λόγος", "Ἐν", "ἀρχῇ", "ἦν", "Θεόν", "εὐαγγέλιον", "ἄγγελος", "αὐτός", "πνεῦμα",
              "κόσμος", "υἱός", "γῆ", "ἐγένετο", "οὐρανός", "Ἰησοῦς", "Χριστός", "ἐγώ", "ψυχή",
              "ἐκκλησία", "πέμπω", "ἀντί", "θάλασσα", "ἁμαρτία", "ἀγάπη", "καταλαμβάνω", "ηὐλόγησεν"]:
        print(w, pronounce_word(w), to_monotonic(w), bare(w))
