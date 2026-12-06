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


# ---------------------------------------------------------------------------
# Pronuntia israeliana moderna, cu litere romanesti, calculata din vocalele WLC.

SHEVA, HSEGOL, HPATAH, HQAMATS = "ְ", "ֱ", "ֲ", "ֳ"
HIRIQ, TSERE, SEGOL, PATAH, QAMATS = "ִ", "ֵ", "ֶ", "ַ", "ָ"
HOLAM, HOLAM_V, QUBUTS, DAGESH, METEG = "ֹ", "ֺ", "ֻ", "ּ", "ֽ"
SHIN_DOT, SIN_DOT, QAMATS_QATAN = "ׁ", "ׂ", "ׇ"

# semnele „regula” intoarse de graphemes(), pe langa litere si vocale
QAMATS_O = QAMATS_QATAN      # qamaț citit „o”
FURTIVE = "patah-furtiv"     # patah citit inaintea lui ח/ע/הּ final
MAPPIQ = "הּ"                # ה final care se aude

_VOWEL = {PATAH: "a", QAMATS: "a", HPATAH: "a", SEGOL: "e", TSERE: "e", HSEGOL: "e", HIRIQ: "i",
          HOLAM: "o", HOLAM_V: "o", QUBUTS: "u", QAMATS_QATAN: "o", HQAMATS: "o"}
_CONS = {"א": "", "ב": "v", "ג": "g", "ד": "d", "ה": "h", "ו": "v", "ז": "z", "ח": "h", "ט": "t", "י": "i",
         "כ": "h", "ך": "h", "ל": "l", "מ": "m", "ם": "m", "נ": "n", "ן": "n", "ס": "s", "ע": "", "פ": "f",
         "ף": "f", "צ": "ț", "ץ": "ț", "ק": "k", "ר": "r", "ש": "ș", "ת": "t"}
_HARD = {"ב": "b", "כ": "k", "ך": "k", "פ": "p", "ף": "p"}
_BASE = {"ך": "כ", "ם": "מ", "ן": "נ", "ף": "פ", "ץ": "צ"}
_FINAL = {v: k for k, v in _BASE.items()}
_YHWH = "יהוה"


class _Unit:
    """O litera cu semnele ei (fara accente si meteg; meteg-ul e tinut separat)."""

    def __init__(self, ch):
        self.ch, self.marks, self.meteg = ch, [], False

    @property
    def src(self):
        return self.ch + "".join(self.marks)

    def has(self, m):
        return m in self.marks

    def vowel(self):
        """Vocala plina sau hataf (nu șva)."""
        return next((m for m in self.marks if m in _VOWEL), None)


def _units(word):
    out = []
    for ch in nfc(word):
        if is_letter(ch):
            out.append(_Unit(ch))
        elif out and ch == METEG:
            out[-1].meteg = True
        elif out and is_point(ch) and not ("֑" <= ch <= "֯") and ch not in "ׅׄ":
            out[-1].marks.append(ch)
    return out


# Cuvinte in care WLC are meteg sau accent pe qamats inaintea unui sva (הָֽיְתָה, לָ֑יְלָה):
# clean() scoate semnele, asa ca aici qamats-ul se citeste „a” ca si cum meteg-ul ar fi ramas.
_QAMATS_A = {nfc("הָיְתָה"), nfc("לָיְלָה")}


def _read(word):
    """Citirea cuvantului: (bucati [(text, sunet)], grafeme).

    Literele mute si vocalele scrise cu ו/י se lipesc de bucata dinainte."""
    w = nfc(word).strip()
    maqaf = w.endswith(MAQAF)
    us = _units(w)
    if w.rstrip(MAQAF) in _QAMATS_A:
        for u in us:
            if u.has(QAMATS):
                u.meteg = True
    n = len(us)
    base = "".join(u.ch for u in us)
    if base.endswith(_YHWH):
        toks = {_YHWH}
        if n == 4:
            return [("".join(u.src for u in us), "Adonai")], toks
        head, ht = _read("".join(u.src for u in us[:-4]))
        p = "".join(s for _, s in head)
        return head + [("".join(u.src for u in us[-4:]), "donai" if p.endswith("a") else "adonai")], ht | toks

    role = [""] * n

    def no_vowel(i):
        # consoana fara vocala (sau א/ע mut), care isi ia vocala din ו-ul urmator
        return us[i].vowel() is None and (role[i] == "cons" and not us[i].has(SHEVA) or role[i] == "mute")

    for i, u in enumerate(us):
        role[i] = "cons"
        only = [m for m in u.marks if m not in (SHIN_DOT, SIN_DOT)]
        if u.ch == "ו" and only == [DAGESH] and (i == 0 or no_vowel(i - 1)):
            role[i] = "shuruq"
        elif u.ch == "ו" and only == [HOLAM] and i > 0 and no_vowel(i - 1):
            role[i] = "holam"
        elif u.ch == "י" and not only and i > 0 and role[i - 1] == "cons":
            pv = us[i - 1].vowel()
            nxt = us[i + 1] if i + 1 < n else None
            if nxt and nxt.ch == "ו" and [m for m in nxt.marks if m not in (SHIN_DOT, SIN_DOT)] == [DAGESH]:
                pass  # iod consoana, urmat de șuruq: הָיוּ = haiu
            elif pv in (HIRIQ, SEGOL):
                role[i] = "mute"  # dupa țere se aude: „ei”
            elif pv == QAMATS and i == n - 2 and us[-1].ch == "ו" and not us[-1].marks:
                role[i] = "mute"
            elif pv is not None:
                role[i] = "glide"
        elif u.ch in "אע" and u.vowel() is None and i > 0:
            role[i] = "mute"
        elif u.ch == "ה" and i == n - 1 and i > 0 and not u.has(DAGESH):
            role[i] = "mute"

    def ends_vowel(i):
        return us[i].vowel() is not None or role[i] in ("shuruq", "holam", "glide")

    def forte(i):
        return i > 0 and us[i].has(DAGESH) and ends_vowel(i - 1)

    def silent_tail(i):
        # dupa litera i nu se mai aude nimic (doar litere mute, ex. א din שָׁוְא)
        return all(role[k] == "mute" for k in range(i + 1, n))

    def vocal_shva(i):
        if n == 1:
            return True  # silaba singura: בְּ = be
        if silent_tail(i) or (i == n - 2 and us[-1].has(SHEVA)):
            return False
        if i == 0 or forte(i) or us[i - 1].has(SHEVA):
            return True
        return _BASE.get(us[i + 1].ch, us[i + 1].ch) == _BASE.get(us[i].ch, us[i].ch)

    def qamats_o(i):
        u = us[i]
        if u.has(QAMATS_QATAN):
            return True
        if not u.has(QAMATS) or u.meteg:
            return False
        closed_end = i == n - 2 and not us[-1].marks
        if closed_end and (maqaf or base.endswith("כל") and u.ch == "כ"):
            return True
        if i + 1 < n and not silent_tail(i + 1) and us[i + 1].has(SHEVA) and role[i + 1] == "cons"                 and not vocal_shva(i + 1):
            return True
        return i + 1 < n and us[i + 1].has(HQAMATS)

    segs, toks = [], set()
    for i, u in enumerate(us):
        r = role[i]
        if r in ("shuruq", "holam"):
            toks.add("וּ" if r == "shuruq" else "וֹ")
        if r in ("shuruq", "holam", "glide", "mute") and segs:
            add = {"shuruq": "u", "holam": "o", "glide": "i", "mute": ""}[r]
            segs[-1] = (segs[-1][0] + u.src, segs[-1][1] + add)
            if r in ("glide", "mute"):
                toks.add(u.ch)
            continue
        if r == "shuruq":
            segs.append((u.src, "u"))
            continue
        if u.ch == "ש":
            c = "s" if u.has(SIN_DOT) else "ș"
            toks.add("שׂ" if u.has(SIN_DOT) else "שׁ")
        elif u.ch in _HARD and u.has(DAGESH):
            c = _HARD[u.ch]
            toks.add(u.ch + DAGESH)
        else:
            c = _CONS[u.ch]
            toks.add(u.ch)
        if u.has(DAGESH) and u.ch not in _HARD:
            toks.add(MAPPIQ if u.ch == "ה" and i == n - 1 else DAGESH)
        toks.update(m for m in u.marks if m in _VOWEL or m == SHEVA)
        if u.has(HIRIQ) and u.has(PATAH):
            v = "ai"
        elif qamats_o(i):
            v = "o"
            toks.discard(QAMATS)
            toks.add(QAMATS_O)
        elif u.vowel():
            v = _VOWEL[u.vowel()]
        elif u.has(SHEVA) and vocal_shva(i):
            v = "e"
        else:
            v = ""
        if i == n - 1 and i > 0 and u.has(PATAH) and (u.ch in "חע" or u.ch == "ה" and u.has(DAGESH)):
            s = "a" + c
            toks.add(FURTIVE)
        else:
            if c == "g" and v[:1] in ("e", "i"):
                c = "gh"
            s = c + v
        segs.append((u.src, s))
    return segs, toks


def _tidy(p):
    while "ii" in p:
        p = p.replace("ii", "i")
    return p


def pronounce_word(word: str) -> str:
    """Pronuntia unui cuvant (israeliana moderna, litere romanesti); יְהוָה se citeste „Adonai”."""
    return _tidy("".join(s for _, s in _read(word)[0]))


def pronounce(text: str) -> str:
    """Pronuntia unui text; cuvintele legate prin maqaf se citesc separat."""
    out = []
    for tok in nfc(text).replace(SOF_PASUQ, " ").replace(PASEQ, " ").split():
        parts = tok.split(MAQAF)
        for j, part in enumerate(parts):
            if any(is_letter(ch) for ch in part):
                out.append(pronounce_word(part + (MAQAF if j < len(parts) - 1 else "")))
    return " ".join(out)


def pron_breakdown(word: str, sep: str = ", ") -> str:
    """Bucatile citite ale cuvantului, ex. „בְּ = be, רֵא = re, שִׁי = și, ת = t”."""
    return sep.join(f"{t} = {_tidy(s) or 'nu se aude'}" for t, s in _read(word)[0])


def graphemes(word: str) -> set:
    """Ce trebuie sa stii ca sa citesti cuvantul: literele (בּ/ב, כּ/כ, פּ/פ, שׁ/שׂ separat, formele finale),
    vocalele si semnele, plus regulile QAMATS_O, FURTIVE, MAPPIQ, DAGESH (in alte litere) si יהוה."""
    return _read(word)[1]


# ---------------------------------------------------------------------------
# Literele si vocalele, pentru lectii

# (litera, forma finala, numele in romana, sunetul, nota)
LETTERS = [
    ("א", None, "alef", "—", "nu se aude, poartă doar vocala"),
    ("בּ", None, "bet", "b", "cu punct (dagheș)"),
    ("ב", None, "vet", "v", "fără punct"),
    ("ג", None, "ghimel", "g", ""),
    ("ד", None, "dalet", "d", ""),
    ("ה", None, "he", "h", "la sfârșitul cuvântului nu se aude"),
    ("ו", None, "vav", "v", "וֹ se citește o, וּ se citește u"),
    ("ז", None, "zain", "z", ""),
    ("ח", None, "het", "h", ""),
    ("ט", None, "tet", "t", ""),
    ("י", None, "iod", "i", ""),
    ("כּ", None, "kaf", "k", "cu punct (dagheș)"),
    ("כ", "ך", "haf", "h", "fără punct"),
    ("ל", None, "lamed", "l", ""),
    ("מ", "ם", "mem", "m", ""),
    ("נ", "ן", "nun", "n", ""),
    ("ס", None, "samek", "s", ""),
    ("ע", None, "ain", "—", "nu se aude, poartă doar vocala"),
    ("פּ", None, "pe", "p", "cu punct (dagheș)"),
    ("פ", "ף", "fe", "f", "fără punct"),
    ("צ", "ץ", "țadi", "ț", ""),
    ("ק", None, "kof", "k", ""),
    ("ר", None, "reș", "r", ""),
    ("שׁ", None, "șin", "ș", "punctul sus, în dreapta"),
    ("שׂ", None, "sin", "s", "punctul sus, în stânga"),
    ("ת", None, "tav", "t", ""),
]

# numele literei in ebraica, cu vocale: textul pe care il spune vocea
# (U+05AB marcheaza accentul pe prima silaba: Alef, Dalet, Ghimel...)
LETTER_SPOKEN = {
    "א": "אָ֫לֶף", "בּ": "בֵּית", "ב": "וֵית", "ג": "גִּ֫ימֶל", "ד": "דָּ֫לֶת", "ה": "הֵא", "ו": "וָו", "ז": "זַ֫יִן",
    "ח": "חֵית", "ט": "טֵית", "י": "יוֹד", "כּ": "כַּף", "כ": "כָף", "ל": "לָ֫מֶד", "מ": "מֵם", "נ": "נוּן",
    "ס": "סָ֫מֶךְ", "ע": "עַ֫יִן", "פּ": "פֵּא", "פ": "פֵא", "צ": "צָ֫דִי", "ק": "קוֹף", "ר": "רֵישׁ", "שׁ": "שִׁין",
    "שׂ": "שִׂין", "ת": "תָּו",
}


def _letter_audio():
    out = {}
    for letter, final, name, _, _ in LETTERS:
        f = "letter_" + name.replace("ș", "sh").replace("ț", "ts") + ".ogg"
        out[letter] = f
        if final:
            out[final] = f
    return out


LETTER_AUDIO = _letter_audio()

# (semnul, numele in romana, sunetul); semnele se arata pe o litera (ex. „בַ”)
VOWELS = [
    (PATAH, "patah", "a"), (QAMATS, "qamaț", "a"), (SEGOL, "segol", "e"), (TSERE, "țere", "e"),
    (HIRIQ, "hiriq", "i"), (HOLAM, "holam", "o"), (QUBUTS, "qubuț", "u"), ("וּ", "șuruq", "u"),
    (SHEVA, "șva", "e sau nimic"), (HPATAH, "hataf patah", "a"), (HSEGOL, "hataf segol", "e"),
    (HQAMATS, "hataf qamaț", "o"),
]


# ---------------------------------------------------------------------------
# Capcanele: variante care difera printr-o litera, o vocala, dagheș sau punctul lui ש

LOOKALIKE = ("בכפ", "דר", "החת", "וזן", "סם", "עצ", "טמ")
_VOWEL_CLASS = {PATAH: "a", QAMATS: "a", SEGOL: "e", TSERE: "e", HIRIQ: "i", HOLAM: "o", QUBUTS: "u"}
_CLASS_REP = {"a": PATAH, "e": SEGOL, "i": HIRIQ, "o": HOLAM, "u": QUBUTS}


def _letter_options(ch, last):
    group = set()
    for g in LOOKALIKE:
        if ch in g or _BASE.get(ch, ch) in g:
            group |= set(g)
    out = []
    for o in sorted(group):
        if last:
            o = _FINAL.get(o, o)
        elif o in _BASE:
            continue  # forma finala nu sta in mijlocul cuvantului
        if o != ch and o not in out:
            out.append(o)
    return out


def _variants(word):
    us = _units(nfc(word).replace(MAQAF, ""))
    n = len(us)

    def with_unit(i, ch, marks):
        return nfc("".join((ch + "".join(marks)) if j == i else u.src for j, u in enumerate(us)))

    out = []
    for i, u in enumerate(us):
        mater_vav = u.ch == "ו" and u.vowel() in (None, HOLAM) and (u.has(HOLAM) or u.has(DAGESH))
        if not mater_vav:
            for o in _letter_options(u.ch, i == n - 1):
                marks = [m for m in u.marks if not (m == DAGESH and o in "אהחער")]
                out.append(with_unit(i, o, marks))
            v = next((m for m in u.marks if m in _VOWEL_CLASS), None)
            if v:
                for cls, rep in _CLASS_REP.items():
                    if cls != _VOWEL_CLASS[v]:
                        out.append(with_unit(i, u.ch, [rep if m == v else m for m in u.marks]))
        if u.ch in _HARD:
            marks = [m for m in u.marks if m != DAGESH] if u.has(DAGESH) else u.marks + [DAGESH]
            out.append(with_unit(i, u.ch, marks))
        if u.ch == "ש":
            dot = SHIN_DOT if u.has(SIN_DOT) else SIN_DOT
            out.append(with_unit(i, u.ch, [m for m in u.marks if m not in (SHIN_DOT, SIN_DOT)] + [dot]))
    return out


def spelling_traps(word: str, rnd, audible: bool, n: int) -> list:
    """Pana la n variante gresite ale cuvantului, fiecare cu o singura schimbare.

    Cu audible=True raman doar cele care se aud altfel (si altfel intre ele)."""
    own = nfc("".join(u.src for u in _units(nfc(word).replace(MAQAF, ""))))
    sounds = {pronounce_word(word)}
    out = []
    for v in _variants(word):
        if v == own or v in out:
            continue
        if audible:
            p = pronounce_word(v)
            if p in sounds:
                continue
            sounds.add(p)
        out.append(v)
    rnd.shuffle(out)
    return out[:n]


_PRON_SWAP = {"b": "v", "v": "b", "k": "h", "h": "k", "p": "f", "f": "p", "ș": "s", "s": "ș", "d": "r", "r": "d"}


def pron_traps(word: str, rnd, n: int) -> list:
    """Pana la n pronuntii gresite: un singur sunet schimbat (b/v, k/h, p/f, ș/s, d/r sau o vocala)."""
    p = pronounce_word(word)
    out = []
    for i, ch in enumerate(p):
        lo = ch.lower()
        if lo == "h" and p[i - 1:i] == "g":
            continue
        opts = [_PRON_SWAP[lo]] if lo in _PRON_SWAP else [v for v in "aeiou" if v != lo] if lo in "aeiou" else []
        for o in opts:
            t = p[:i] + (o.upper() if ch.isupper() else o) + p[i + 1:]
            if t != p and t not in out:
                out.append(t)
    rnd.shuffle(out)
    return out[:n]


# ---------------------------------------------------------------------------
# Accentul, pentru voce. Textul WLC din Verset-Finder nu are accentele de cantare, dar lexiconul marcheaza
# cu ole (U+05AB) lemele accentuate pe penultima (אֶ֫רֶץ); celelalte au accentul pe ultima silaba,
# unde il pune si vocea singura.

HATAMA = "֫"


def stress_like(form: str, lemma: str = "") -> str:
    """Forma cu U+05AB pe silaba accentuata cand aceasta nu e ultima.

    Accentul vine de pe lema (ole) daca forma se termina cu literele lemei (הָאָרֶץ ca אֶ֫רֶץ);
    terminatiile -aim, -ait, -ain (שָׁמַיִם, בַּיִת) au mereu accentul pe penultima."""
    us = _units(form)
    n = len(us)
    idx = None
    if lemma and HATAMA in lemma:
        lb, li = "", None
        for ch in nfc(lemma.split(",")[0]):
            if is_letter(ch):
                lb += _BASE.get(ch, ch)
            elif ch == HATAMA and lb:
                li = len(lb) - 1
        fb = "".join(_BASE.get(u.ch, u.ch) for u in us)
        if li is not None and fb.endswith(lb):
            idx = len(fb) - (len(lb) - li)
    if idx is None and n >= 3 and us[-2].ch == "י" and us[-2].has(HIRIQ) and (us[-3].has(PATAH) or us[-3].has(QAMATS)):
        idx = n - 3
    return nfc("".join(u.src + (HATAMA if i == idx else "") for i, u in enumerate(us)))
