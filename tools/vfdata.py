"""Citeste datele din Verset-Finder (doar citire, nu modifica nimic acolo).

Formate (verificate in Verset-Finder/biblia-cautare):
  original.json        [{abbrev, name, chapters: [[text verset, ...], ...]}]
  original-words.json  {table: ["G3056|N-NSM", ...], books: [{abbrev, chapters: [["0 1a 2b", ...]]}]}
                       fiecare verset = indici in baza 36 in `table`, cate unul pentru
                       fiecare cuvant din text (regula splitWords: bucatile dintre spatii
                       care contin o litera)
  lexicon.json         {"G3056": [lema, translit, sens RO, sens EN, definitie EN, e nume?, explicatie RO]}
  rccv.json            acelasi format ca original.json (Cornilescu corectat)
"""
import json
import os
from collections import Counter, defaultdict

from greek import split_words, strip_punct, nfc
import morph as M

DEFAULT_VF = r"C:\Users\kebul\source\repos\Verset-Finder"
NT_BOOKS = ["mt", "mk", "lk", "jo", "act", "rm", "1co", "2co", "gl", "eph", "ph", "cl", "1ts", "2ts",
            "1tm", "2tm", "tt", "phm", "hb", "jm", "1pe", "2pe", "1jo", "2jo", "3jo", "jd", "re"]
OT_BOOKS = ["gn", "ex", "lv", "nm", "dt", "js", "jud", "rt", "1sm", "2sm", "1kgs", "2kgs", "1ch", "2ch", "ezr",
            "ne", "et", "job", "ps", "prv", "ec", "so", "is", "jr", "lm", "ez", "dn", "ho", "jl", "am", "ob", "jn",
            "mi", "na", "hk", "zp", "hg", "zc", "ml"]


# Unele surse folosesc ş/ţ cu sedila; romana corecta foloseste ș/ț cu virgula.
_RO_FIX = str.maketrans({"ş": "ș", "ţ": "ț", "Ş": "Ș", "Ţ": "Ț"})


def ro_fix(s):
    return s.translate(_RO_FIX) if isinstance(s, str) else s


def vf_path():
    return os.environ.get("VERSET_FINDER", DEFAULT_VF)


def _load(name):
    p = os.path.join(vf_path(), "biblia-cautare", "src", "data", name)
    with open(p, encoding="utf-8") as f:
        return json.load(f)


# cheie Strong -> (lema afisata, transliterare)
LEMMA_FIX = [("G4198", "πορεύομαι", "poreuomai"), ("G0611", "ἀποκρίνομαι", "apokrinomai")]


class Data:
    def __init__(self):
        original = {b["abbrev"]: b for b in _load("original.json")}
        words = _load("original-words.json")
        wbooks = {b["abbrev"]: b for b in words["books"]}
        rccv = {b["abbrev"]: b for b in _load("rccv.json")}
        self.lexicon = {k: [ro_fix(x) for x in v] for k, v in _load("lexicon.json").items()}
        # verbele deponente apar in dictionar cu forma de mediu (in NT nu exista „πορεύω”)
        for k, lemma, translit in LEMMA_FIX:
            if k in self.lexicon:
                self.lexicon[k][0], self.lexicon[k][1] = lemma, translit
        table = [t.split("|") for t in words["table"]]
        self.books = []  # (abbrev, name, chapters[[(gr, ro, [(form, lemma, morph)])]])
        self.problems = []
        for ab in NT_BOOKS:
            ob, wb, rb = original[ab], wbooks[ab], rccv.get(ab)
            chapters = []
            for ci, ch in enumerate(ob["chapters"]):
                verses = []
                for vi, text in enumerate(ch):
                    text = nfc(text or "")
                    wline = wb["chapters"][ci][vi] if ci < len(wb["chapters"]) and vi < len(wb["chapters"][ci]) else ""
                    toks = [table[int(t, 36)] for t in wline.split()] if wline else []
                    forms = split_words(text)
                    if len(forms) != len(toks):
                        self.problems.append(f"{ab} {ci+1}:{vi+1}: {len(forms)} cuvinte, {len(toks)} adnotari")
                    ws = [(strip_punct(f), t[0], M.clean(t[1]) if len(t) > 1 else "")
                          for f, t in zip(forms, toks)]
                    ro = ""
                    if rb and ci < len(rb["chapters"]) and vi < len(rb["chapters"][ci]):
                        ro = ro_fix(rb["chapters"][ci][vi] or "")
                    verses.append((text, ro, ws))
                chapters.append(verses)
            self.books.append((ab, ob["name"], chapters))
        self._index()

    def _index(self):
        self.freq = Counter()
        self.forms = defaultdict(Counter)        # forma -> Counter((lema, morph))
        self.lemma_morphs = defaultdict(Counter)  # lema -> Counter(morph)
        self.lemma_forms = defaultdict(Counter)   # lema -> Counter((forma, morph))
        for ab, _, chapters in self.books:
            for ch in chapters:
                for _, _, ws in ch:
                    for form, lemma, mc in ws:
                        self.freq[lemma] += 1
                        self.forms[form][(lemma, mc)] += 1
                        self.lemma_morphs[lemma][mc] += 1
                        self.lemma_forms[lemma][(form, mc)] += 1
        self.lemma_by_text = defaultdict(list)
        for k, e in self.lexicon.items():
            if k.startswith("G"):
                self.lemma_by_text[nfc(e[0])].append(k)

    # ---- acces
    def verse(self, ab, c, v):
        for b, _, chapters in self.books:
            if b == ab:
                return chapters[c - 1][v - 1]
        raise KeyError(ab)

    def lex(self, key):
        e = self.lexicon.get(key)
        if not e:
            return None
        return {"key": key, "lemma": nfc(e[0]), "translit": e[1], "ro": e[2] or "", "en": e[3] or "",
                "name": bool(e[5]) if len(e) > 5 else False, "expl": (e[6] if len(e) > 6 else "") or ""}

    def resolve(self, word):
        """'G3056' sau 'λόγος' -> cheia Strong. Prefera lema cea mai frecventa in NT."""
        word = nfc(word.strip())
        if word[:1] == "G" and word[1:2].isdigit():
            return word if word in self.lexicon else None
        ks = self.lemma_by_text.get(word, [])
        if not ks:
            return None
        return max(ks, key=lambda k: self.freq.get(k, 0))

    def pos(self, key):
        mc = self.lemma_morphs.get(key)
        if not mc:
            return ""
        return M.parse(mc.most_common(1)[0][0])["pos"]

    def gender(self, key):
        g = Counter()
        for mc, n in self.lemma_morphs.get(key, {}).items():
            d = M.parse(mc)
            if d["pos"] == "N" and "gender" in d:
                g[d["gender"]] += n
        return g.most_common(1)[0][0] if g else ""

    def attested(self, form, lemma=None):
        """Lista (lema, morph) pentru o forma din NT (cu accentele exacte)."""
        form = nfc(form)
        c = Counter()
        for f in {form, form[:1].upper() + form[1:], form.lower()}:
            for (l, mc), n in self.forms.get(f, {}).items():
                if lemma is None or l == lemma:
                    c[(l, mc)] += n
        return [k for k, _ in c.most_common()]

    def find_form(self, lemma, code):
        """Cea mai frecventa forma a unei leme cu un cod morfologic dat."""
        best = [(n, f) for (f, mc), n in self.lemma_forms.get(lemma, {}).items() if mc == code]
        if not best:
            return None
        f = max(best)[1]
        return f[0].lower() + f[1:] if not self.lex(lemma)["name"] else f


def hebrew_books():
    """VT ebraic (WLC + OSHB) si Cornilescu, fara indexul grecesc.

    Intoarce (books, lexicon, problems): books = [(abbrev, name, chapters)], fiecare verset
    (text, ro, [(forma, prefixe, lema, morph)]); prefixele sunt codurile OSHB lipite („cb”)."""
    from hebrew import split_words, PREFIX_LEMMA
    original = {b["abbrev"]: b for b in _load("original.json")}
    words = _load("original-words.json")
    wbooks = {b["abbrev"]: b for b in words["books"]}
    rccv = {b["abbrev"]: b for b in _load("rccv.json")}
    lexicon = {k: [ro_fix(x) for x in v] for k, v in _load("lexicon.json").items() if k.startswith("H")}
    for key, lemma, translit, ro in PREFIX_LEMMA.values():
        if lemma:
            lexicon[key] = [lemma, translit, ro, "", "", 0, ""]
    table = [t.split("|") for t in words["table"]]
    books, problems = [], []
    for ab in OT_BOOKS:
        ob, wb, rb = original[ab], wbooks[ab], rccv.get(ab)
        chapters = []
        for ci, ch in enumerate(ob["chapters"]):
            verses = []
            for vi, text in enumerate(ch):
                text = nfc(text or "")
                wline = wb["chapters"][ci][vi] if ci < len(wb["chapters"]) and vi < len(wb["chapters"][ci]) else ""
                toks = [table[int(t, 36)] for t in wline.split()] if wline else []
                forms = split_words(text)
                if len(forms) != len(toks):
                    problems.append(f"{ab} {ci+1}:{vi+1}: {len(forms)} cuvinte, {len(toks)} adnotari")
                ws = []
                for f, t in zip(forms, toks):
                    key = t[0].split("/")
                    lemma = key[-1]
                    if not lemma.startswith("H"):  # prepozitie singura, cu sufix
                        lemma = PREFIX_LEMMA[lemma][0]
                    ws.append((f, "".join(key[:-1]), lemma, t[1] if len(t) > 1 else ""))
                ro = ""
                if rb and ci < len(rb["chapters"]) and vi < len(rb["chapters"][ci]):
                    ro = ro_fix(rb["chapters"][ci][vi] or "")
                verses.append((text, ro, ws))
            chapters.append(verses)
        books.append((ab, ob["name"], chapters))
    return books, lexicon, problems
