"""Unelte pentru textul grecesc: normalizare, comparare fara accente, pronuntie
si pregatirea textului pentru vocea TTS.

Biblion foloseste PRONUNTIA ERASMICA (cea predata la ITP Bucuresti), scrisa pentru
cititori romani. Regulile sunt toate aici, intr-un singur loc:

  α a, β b, γ g, δ d, ε e, ζ z, η ē, θ th (englezescul „think”), ι i, κ k, λ l,
  μ m, ν n, ξ x, ο o, π p, ρ r, σ/ς s, τ t, υ ü (germanul „ü”), φ f, χ h, ψ ps, ω ō
  diftongi: αι ai, ει ei, οι oi, υι üi, ου u, αυ au, ευ eu, ηυ ēu
  γγ ng, γκ nk, γχ nh, γξ nx;  spiritul aspru (῾) = h;  iota subscris nu se citeste;
  consoanele duble se citesc duble;  accentul se marcheaza cu ´ pe vocala.

Vocile TTS grecesti vorbesc greaca moderna. Ca sa pronunte erasmic, textul e
„rescris” cu litere pe care vocea moderna le citeste ca in pronuntia erasmica
(η -> ε, β -> μπ, δ -> ντ, αι -> αϊ, spiritul aspru -> χ ...): vezi tts_respell().
Pronuntia moderna (pronounce_modern) ramane doar pentru verificarea automata
a audio-ului (Whisper aude greaca moderna).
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

GREEK_PUNCT = ".,;·:’'ʼ!()[]—–-«»“”\"⸀⸁⸂⸃"


def nfc(s: str) -> str:
    return unicodedata.normalize("NFC", s)


def strip_punct(word: str) -> str:
    """Scoate punctuatia de la marginile unui cuvant din text."""
    return nfc(word.strip(GREEK_PUNCT + " ··;"))


def bare(s: str) -> str:
    """Forma fara accente/respiratii/iota subscris, cu litere mici si σ in loc de ς."""
    d = unicodedata.normalize("NFD", s)
    d = "".join(ch for ch in d if not unicodedata.combining(ch))
    d = d.lower().replace("ς", "σ")
    return nfc(d)


def is_greek_word(s: str) -> bool:
    return any("Ͱ" <= ch <= "Ͽ" or "ἀ" <= ch <= "῿" for ch in s)


def to_monotonic(text: str) -> str:
    """Politonic -> monotonic modern (fara respiratii si iota subscris)."""
    d = unicodedata.normalize("NFD", text)
    out = []
    for ch in d:
        if ch in (SMOOTH, ROUGH, IOTA_SUB, MACRON, BREVE):
            continue
        if ch in (COMBINING_GRAVE, COMBINING_CIRC):
            ch = COMBINING_ACUTE
        out.append(ch)
    s = nfc("".join(out))
    return s.replace("·", ",").replace("·", ",").replace("’", "'")


def _letters(word: str):
    """Literele de baza ale cuvantului, cu atribute: accent, diereza, spirit aspru."""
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
            elif ch == ROUGH:
                res[-1]["rough"] = True
            continue
        res.append({"ch": ch.lower(), "acc": False, "dia": False, "rough": False, "up": ch != ch.lower()})
    return [x for x in res if "α" <= x["ch"] <= "ω" or x["ch"] == "ς"]


# ================================================================ erasmic

_E_SINGLE = {
    "α": "a", "β": "b", "γ": "g", "δ": "d", "ε": "e", "ζ": "z", "η": "ē", "θ": "th",
    "ι": "i", "κ": "k", "λ": "l", "μ": "m", "ν": "n", "ξ": "x", "ο": "o", "π": "p",
    "ρ": "r", "σ": "s", "ς": "s", "τ": "t", "υ": "ü", "φ": "f", "χ": "h", "ψ": "ps", "ω": "ō",
}
_E_DIPH = {"αι": "ai", "ει": "ei", "οι": "oi", "υι": "üi", "ου": "u",
           "αυ": "au", "ευ": "eu", "ηυ": "ēu", "ωυ": "ōu"}
_E_GAMMA = {"γ": "ng", "κ": "nk", "χ": "nh", "ξ": "nx"}
_VOWELS = "aeiouēōü"
_STRESS = {"a": "á", "e": "é", "i": "í", "o": "ó", "u": "ú", "ē": "ḗ", "ō": "ṓ", "ü": "ǘ"}


def erasmian_units(word: str):
    """Imparte cuvantul in unitati de pronuntie: (litere grecesti, sunet, accentuat)."""
    L = _letters(strip_punct(word))
    out = []
    i, n = 0, len(L)
    rough = any(x["rough"] for x in L[:2])
    while i < n:
        c = L[i]["ch"]
        c2 = L[i + 1]["ch"] if i + 1 < n else ""
        two_ok = i + 1 < n and not L[i + 1]["dia"]
        if two_ok and c + c2 in _E_DIPH:
            snd, used = _E_DIPH[c + c2], 2
        elif c == "γ" and c2 in _E_GAMMA:
            snd, used = _E_GAMMA[c2], 2
        else:
            snd, used = _E_SINGLE.get(c, ""), 1
        acc = any(L[k]["acc"] for k in range(i, i + used))
        out.append(("".join(L[k]["ch"] for k in range(i, i + used)), snd, acc))
        i += used
    if rough and out and out[0][1][:1] in _VOWELS:
        out.insert(0, ("῾", "h", False))
    return out, (L[0]["up"] if L else False)


def _mark(snd, acc):
    if not acc:
        return snd
    for k, ch in enumerate(snd):
        if ch in _STRESS:
            return snd[:k] + _STRESS[ch] + snd[k + 1:]
    return snd


def pronounce_word(word: str) -> str:
    units, up = erasmian_units(word)
    s = "".join(_mark(snd, acc) for _, snd, acc in units)
    return s[:1].upper() + s[1:] if up and s else s


def pronounce(text: str) -> str:
    return " ".join(p for p in (pronounce_word(w) for w in text.split()) if p)


def pron_breakdown(word: str) -> str:
    """Explicatie litera cu litera: 'θ = th · ε = e · ό = ó · ς = s'."""
    units, _ = erasmian_units(word)
    parts = []
    for g, snd, acc in units:
        if g == "῾":
            parts.append("῾ (spirit aspru) = h")
        elif snd:
            parts.append(f"{g} = {_mark(snd, acc)}")
    return " · ".join(parts)


def pron_rules(word: str) -> list:
    """Regulile speciale folosite intr-un cuvant (pentru „De ce?”)."""
    units, _ = erasmian_units(word)
    rules = []
    for g, snd, _ in units:
        if g == "῾":
            rules.append("spiritul aspru (῾) de pe prima vocală se citește h")
        elif len(g) == 2 and g[0] == "γ":
            rules.append(f"{g} se citește {snd} (γ înainte de γ, κ, χ, ξ sună n)")
        elif len(g) == 2:
            rules.append(f"{g} e diftong și se citește {snd}")
        elif g == "η":
            rules.append("η se citește ē (e lung)")
        elif g == "ω":
            rules.append("ω se citește ō (o lung)")
        elif g == "υ":
            rules.append("υ se citește ü (ca în germană)")
    return list(dict.fromkeys(rules))


# respelling pentru vocea moderna: sunet erasmic -> litere citite asa in greaca moderna
_TTS = {
    "a": "α", "e": "ε", "ē": "ε", "i": "ι", "o": "ο", "ō": "ο", "u": "ου", "ü": "ιου",
    "ai": "αϊ", "ei": "εϊ", "oi": "οϊ", "üi": "ιουι", "au": "αου", "eu": "εου", "ēu": "εου", "ōu": "οου",
    "b": "μπ", "g": "γκ", "d": "ντ", "z": "ζ", "th": "θ", "k": "κ", "l": "λ", "m": "μ", "n": "ν",
    "x": "ξ", "p": "π", "r": "ρ", "s": "σ", "t": "τ", "f": "φ", "h": "χ", "ps": "ψ",
    "ng": "γγ", "nk": "νκ", "nh": "νχ", "nx": "γξ",
}
# unde se pune tonosul cand unitatea e accentuata
_TTS_STRESSED = {
    "a": "ά", "e": "έ", "ē": "έ", "i": "ί", "o": "ό", "ō": "ό", "u": "ού", "ü": "ιού",
    "ai": "άι", "ei": "έι", "oi": "όι", "üi": "ιούι", "au": "άου", "eu": "έου", "ēu": "έου", "ōu": "όου",
}


def tts_respell_word(word: str) -> str:
    units, _ = erasmian_units(word)
    out = []
    for k, (_, snd, acc) in enumerate(units):
        piece = (_TTS_STRESSED.get(snd) if acc else None) or _TTS.get(snd, "")
        if snd == "g":
            # γ modern inainte de a, o, u (si de consoane) e deja aproape de g; inainte de
            # e, i ar deveni „y”, de aceea acolo scriem γκ
            nxt = units[k + 1][1] if k + 1 < len(units) else ""
            piece = "γκ" if nxt[:1] in ("e", "ē", "i", "ü") else "γ"
        out.append(piece)
    return re.sub(r"σ$", "ς", "".join(out))


def tts_respell(text: str) -> str:
    """Textul politonic rescris pentru vocea moderna, ca sa sune erasmic.
    Pastreaza punctuatia (virgule, puncte), care da pauzele."""
    out = []
    for tok in text.split():
        m = re.match(r"^(\W*)(.*?)(\W*)$", tok)
        pre, core, post = m.groups() if m else ("", tok, "")
        post = post.replace("·", ",").replace("·", ",").replace("’", "")
        out.append(pre + tts_respell_word(core) + post)
    return " ".join(out)


# ================================================================ modern
# (doar pentru verificarea automata cu Whisper, care aude greaca moderna)

_M_SINGLE = {
    "α": "a", "β": "v", "δ": "d", "ε": "e", "ζ": "z", "η": "i", "θ": "th", "ι": "i",
    "κ": "k", "λ": "l", "μ": "m", "ν": "n", "ξ": "x", "ο": "o", "π": "p", "ρ": "r",
    "σ": "s", "ς": "s", "τ": "t", "υ": "i", "φ": "f", "χ": "h", "ψ": "ps", "ω": "o", "γ": "g",
}


def pronounce_modern(text: str) -> str:
    """Pronuntia moderna aproximativa, fara accente (pentru comparatii)."""
    out = []
    for w in text.split():
        L = _letters(strip_punct(w))
        s, i = "", 0
        while i < len(L):
            c = L[i]["ch"]
            c2 = L[i + 1]["ch"] if i + 1 < len(L) else ""
            pair = c + c2
            if pair in ("αι",):
                s += "e"; i += 2
            elif pair in ("ει", "οι", "υι"):
                s += "i"; i += 2
            elif pair == "ου":
                s += "u"; i += 2
            elif pair in ("μπ",) and i == 0:
                s += "b"; i += 2
            elif pair in ("ντ",) and i == 0:
                s += "d"; i += 2
            elif pair in ("γκ",) and i == 0:
                s += "g"; i += 2
            elif c == c2 and c in "λμνρπτκσ":
                s += _M_SINGLE[c]; i += 2
            else:
                s += _M_SINGLE.get(c, ""); i += 1
        out.append(s)
    return " ".join(x for x in out if x)


def split_words(text: str):
    """Aceeasi regula ca in Verset-Finder (lib/lexicon.js -> splitWords)."""
    return [t for t in re.split(r"\s+", text) if any(c.isalpha() for c in t)]


if __name__ == "__main__":
    for w in ["λόγος", "Ἐν", "ἀρχῇ", "ἦν", "ὁ", "Θεόν", "εὐαγγέλιον", "ἄγγελος", "αὐτός", "πνεῦμα",
              "κόσμος", "υἱός", "γῆ", "ἐγένετο", "οὐρανός", "Ἰησοῦς", "Χριστός", "ἐγώ", "ψυχή",
              "ἐκκλησία", "θάλασσα", "ἁμαρτία", "ἀγάπη", "καί", "κύριος", "εἰμί", "οὗτος", "ἡμέρα",
              "βασιλεία", "δόξα", "ῥῆμα", "ἀνάγκη", "λέγει"]:
        print(f"{w:12} {pronounce_word(w):14} {tts_respell_word(w):16} {pron_breakdown(w)}")
    print(tts_respell("Ἐν ἀρχῇ ἦν ὁ Λόγος, καὶ ὁ Λόγος ἦν πρὸς τὸν Θεόν·"))
