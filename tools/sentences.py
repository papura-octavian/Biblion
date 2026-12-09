"""Propozitii scurte generate din cuvintele predate (ca in Scripturial), pe ambele directii.

Tipare (fiecare porneste doar dupa ce i s-au predat cuvintele sau gramatica):
  X καὶ Y                      ὁ ἄρτος καὶ ὁ οἶνος          Pâinea și vinul
  verb(1) + complement         βλέπω τὴν θάλασσαν.          Văd marea.
  subiect + verb(3) + compl.   ὁ ἄνθρωπος ἐσθίει τὸν ἄρτον. Omul mănâncă pâinea.
  verb(1) + X καὶ Y            ἔχω τὸ βιβλίον καὶ τὸν λύχνον.
  subiect + verb + ἐν + loc    ὁ ἄρτος ἐστιν ἐν τῷ οἴκῳ.    Pâinea este în casă.
  (unitatile 6-12, vezi `NEW_KINDS`)
  to     încotro: εἰς + acuz.  ὁ Πέτρος πορεύεται εἰς τὴν πόλιν.   Petru merge în cetate.
  from   de unde: ἐκ/ἀπό + gen ἐξέρχεται ἐκ τοῦ οἴκου.             Iese din casă.
  intr   fara complement       ἡ γυνὴ κλαίει.                      Femeia plânge.
  pl_s   subiect la plural     οἱ ἀδελφοὶ βλέπουσιν τὸν οἶκον.     Frații văd casa.
  pl_o   complement la plural  βλέπω τοὺς ἀδελφούς.                Îi văd pe frați.
  vp     celelalte persoane    βλέπομεν τὸν οἶκον.                 Vedem casa.
  vpl    persoane + ἐν + loc   ἐσμὲν ἐν τῷ οἴκῳ.                   Suntem în casă.
  dat    cui? (dativ)          ὁ Ἰησοῦς λέγει τῷ Πέτρῳ.            Isus îi spune lui Petru.
  gen    al cui? (genitiv)     βλέπω τὸν οἶκον τοῦ ἀδελφοῦ.        Văd casa fratelui.
  eis    a crede în            ὁ Πέτρος πιστεύει εἰς τὸν κύριον.   Petru crede în Domnul.
  adj    adjective             ὁ ἄνθρωπος ἀγαθός ἐστιν.            Omul este bun.
  num    numerale              ἔχω δύο ἄρτους.                     Am două pâini.
  time   când?                 νῦν βλέπω τὸν οὐρανόν.              Acum văd cerul.

Formele grecesti vin din Nestle1904 (forma cea mai frecventa cu codul cerut); la verbele regulate
lipsesc uneori persoane, care se formeaza dupa tipar (βλέπ-ω, -εις, -ει, -ομεν, -ετε, -ουσιν).
Accentele se pun ca intr-o propozitie: ascutitul de pe ultima silaba devine grav inaintea altui
cuvant, iar formele enclitice ale lui εἰμί (ἐστιν, εἰμι...) urmeaza regulile obisnuite.
Formele romanesti sunt in content/sentence-words.yaml.
"""
import hashlib
import itertools
import os
import unicodedata

import yaml

import morph as M
from greek import nfc, pronounce

ACUTE, GRAVE, CIRC = "́", "̀", "͂"
DIAER = "̈"
VOWELS = set("αεηιουω")
DIPH = {"αι", "ει", "οι", "υι", "ου", "αυ", "ευ", "ηυ"}
ENCLITIC = {"ἐστιν", "ἐστίν", "ἐστι", "ἐστί"}
# formele enclitice ale lui εἰμί (fara accent); εἶ („ești”) nu e enclitic
ENCLITIC_EIMI = {"ἐστιν", "ἐστι", "εἰμι", "ἐσμεν", "ἐστε", "εἰσιν", "εἰσι"}

PERSONS = [("1", "S"), ("2", "S"), ("3", "S"), ("1", "P"), ("2", "P"), ("3", "P")]
PIDX = {p: i for i, p in enumerate(PERSONS)}
PERSON_RO = {("1", "S"): "persoana 1 singular, eu", ("2", "S"): "persoana a 2-a singular, tu",
             ("3", "S"): "persoana a 3-a singular, el / ea", ("1", "P"): "persoana 1 plural, noi",
             ("2", "P"): "persoana a 2-a plural, voi", ("3", "P"): "persoana a 3-a plural, ei / ele"}
ROLE = {("N", "S"): "nominativ: cine", ("A", "S"): "acuzativ: pe cine / ce",
        ("N", "P"): "nominativ plural: cine", ("A", "P"): "acuzativ plural: pe cine / ce",
        ("G", "S"): "genitiv: al cui", ("D", "S"): "dativ: cui", ("G", "P"): "genitiv plural: al cui",
        ("D", "P"): "dativ plural: cui"}
# tiparele noi (unitatile 6-12); cele vechi (and, v1, v3, v1and, loc) raman neschimbate
NEW_KINDS = ("to", "from", "intr", "pl_s", "pl_o", "vp", "vpl", "dat", "gen", "eis", "adj", "num", "time")
# numeralele: forma romaneasca dupa genul romanesc (la plural, neutrul romanesc e ca femininul)
NUM_RO = {"εἷς": {"m": "un", "f": "o", "n": "un"}, "δύο": {"m": "doi", "f": "două", "n": "două"},
          "τρεῖς": {"m": "trei", "f": "trei", "n": "trei"}, "πέντε": {"m": "cinci", "f": "cinci", "n": "cinci"},
          "δώδεκα": {"m": "doisprezece", "f": "douăsprezece", "n": "douăsprezece"},
          "πολύς": {"m": "mulți", "f": "multe", "n": "multe"}, "ὀλίγος": {"m": "puțini", "f": "puține", "n": "puține"}}
TIME_RO = {"νῦν": "acum", "τότε": "atunci", "πάλιν": "iarăși"}


# ---------------------------------------------------------------- accente

def _letters(word):
    """Lista [litera de baza, semne] (NFD)."""
    out = []
    for ch in unicodedata.normalize("NFD", word):
        if unicodedata.combining(ch) and out:
            out[-1][1] += ch
        else:
            out.append([ch, ""])
    return out


def _join(letters):
    return nfc("".join(b + m for b, m in letters))


def _nuclei(letters):
    """Silabele (nucleele vocalice): liste de indici in `letters`."""
    nuc = []
    for i, (b, m) in enumerate(letters):
        if b.lower() not in VOWELS:
            continue
        if nuc and nuc[-1][-1] == i - 1 and len(nuc[-1]) == 1 and DIAER not in m:
            pb, pm = letters[i - 1]
            if (pb + b).lower() in DIPH and ACUTE not in pm and CIRC not in pm and GRAVE not in pm:
                nuc[-1].append(i)
                continue
        nuc.append([i])
    return nuc


def accent(word):
    """(fel, silaba de la sfarsit): ('acute', 1) = oxiton etc.; (None, 0) fara accent."""
    L = _letters(word)
    nuc = _nuclei(L)
    for pos, n in enumerate(reversed(nuc), 1):
        for i in n:
            m = L[i][1]
            if ACUTE in m:
                return "acute", pos
            if GRAVE in m:
                return "grave", pos
            if CIRC in m:
                return "circ", pos
    return None, 0


def to_grave(word):
    kind, pos = accent(word)
    if kind == "acute" and pos == 1:
        return nfc(unicodedata.normalize("NFD", word).replace(ACUTE, GRAVE))
    return word


def to_acute(word):
    return nfc(unicodedata.normalize("NFD", word).replace(GRAVE, ACUTE))


def no_accent(word):
    """Fara accent (spiritul, diereza si iota subscris raman): ποιέ → ποιε."""
    d = unicodedata.normalize("NFD", word)
    return nfc("".join(ch for ch in d if ch not in (ACUTE, GRAVE, CIRC)))


def single_accent(word):
    """Forma din dictionar: un singur accent (in NT apare si πρόβατόν μου, cu accentul enclticei)."""
    d = unicodedata.normalize("NFD", to_acute(word))
    marks = [i for i, ch in enumerate(d) if ch in (ACUTE, CIRC)]
    if len(marks) > 1:
        d = d[:marks[-1]] + d[marks[-1] + 1:]
    return nfc(d)


def add_acute_last(word):
    """Al doilea accent pe ultima silaba (ἄνθρωπός ἐστιν)."""
    L = _letters(word)
    nuc = _nuclei(L)
    if not nuc:
        return word
    i = nuc[-1][-1]
    if ACUTE not in L[i][1]:
        L[i][1] += ACUTE
    return _join(L)


def _eimi_enclitic(w):
    return no_accent(to_acute(w)) in ENCLITIC_EIMI and w != "εἶ"


def accent_sentence(words):
    """Accentele intr-o propozitie (lista de cuvinte, fara punctuatie)."""
    out = [to_acute(w) for w in words]
    for i in range(len(out)):
        nxt = out[i + 1] if i + 1 < len(out) else None
        if nxt is not None and (to_acute(nxt) in ENCLITIC or _eimi_enclitic(nxt)):
            plain = no_accent(to_acute(nxt))
            kind, pos = accent(out[i])
            if (kind == "acute" and pos == 3) or (kind == "circ" and pos == 2):
                out[i] = add_acute_last(out[i])     # ἄνθρωπός ἐστιν, οἶκός ἐστιν
                out[i + 1] = plain
            elif kind == "acute" and pos == 2:
                out[i + 1] = add_acute_last(plain)  # ἄρτος ἐστίν, τέκνον εἰμί
            else:
                out[i + 1] = plain                  # θεός ἐστιν, Ἰησοῦς ἐστιν
            continue
        if out[i] in ENCLITIC or _eimi_enclitic(out[i]):
            if i == 0:  # la inceput, enclitica isi are accentul ei (ἐσμέν, εἰσίν)
                out[i] = add_acute_last(no_accent(out[i]))
            if accent(out[i]) == ("acute", 1) and nxt is not None:
                out[i] = to_grave(out[i])           # ἐστὶν ἐν ...
            continue
        if nxt is not None:
            out[i] = to_grave(out[i])
    return out


def np_tile(words):
    """O bucata de propozitie (ex. articol + substantiv) cu accentele ca in mijlocul propozitiei."""
    return " ".join(accent_sentence(list(words) + ["x"])[:-1]) if len(words) > 1 else to_acute(words[0])


# ---------------------------------------------------------------- generator

class SentenceMaker:
    def __init__(self, course):
        self.c = course
        self.d = course.d
        path = os.path.join(course_root(), "content", "sentence-words.yaml")
        spec = yaml.safe_load(open(path, encoding="utf-8"))
        self.nouns, self.verbs, self.adjs = {}, {}, {}
        for lemma, n in (spec.get("nouns") or {}).items():
            k = self.d.resolve(nfc(lemma))
            if not k:
                course.err("sentence-words", f"lema necunoscută: {lemma}")
                continue
            name = bool(n.get("name", self.d.lex(k)["name"]))
            g = self.d.gender(k) or "M"
            acc = self.d.find_form(k, f"N-AS{g}")
            dat = self.d.find_form(k, f"N-DS{g}")
            forms = {}
            for case in "NGDA":
                for num in "SP":
                    f = self.d.find_form(k, f"N-{case}{num}{g}")
                    forms[(case, num)] = single_accent(f) if f else None
            forms[("N", "S")] = course.lemma_text(k)
            # ortografia din lectie, nu cea din text: Ἰωάννου (ca Ἰωάννης), nu Ἰωάνου
            for case, f in (n.get("forms") or {}).items():
                forms[(case, "S")] = nfc(f)
            acc, dat = forms[("A", "S")] or acc, forms[("D", "S")] or dat
            self.nouns[k] = {"lemma": course.lemma_text(k), "ro": n["ro"], "in": n.get("in"),
                             "tags": set(n.get("tags") or []), "g": g, "name": name,
                             "who": set(n.get("who") or ["human"]),
                             "acc": single_accent(acc) if acc else None, "dat": single_accent(dat) if dat else None,
                             # pentru tiparele noi
                             "pl": n.get("pl"), "gen": n.get("gen"), "rg": n.get("rg", "m"),
                             "one": n.get("one"), "many": n.get("many"), "pe": n.get("pe"),
                             "to": n.get("to", n.get("in")), "from": n.get("from"), "forms": forms,
                             "to_who": set(n.get("to_who") or []),
                             # al cui poate fi: „împărăția lui Dumnezeu”, nu „împărăția lui Petru”
                             "of": set(n.get("of") or [])}
        for lemma, v in (spec.get("verbs") or {}).items():
            k = self.d.resolve(nfc(lemma))
            if not k:
                course.err("sentence-words", f"lema necunoscută: {lemma}")
                continue
            ro = list(v.get("ro") or [v.get("ro1"), None, v.get("ro3"), None, None, None])
            if len(ro) != 6:
                course.err("sentence-words", f"{lemma}: `ro` trebuie să aibă 6 forme (eu, tu, el, noi, voi, ei)")
                continue
            forms = self.conj(k)
            dat_ro = v.get("dat")
            self.verbs[k] = {"lemma": course.lemma_text(k), "ro": ro, "ro1": ro[0], "ro3": ro[2],
                             "obj": set([v["obj"]] if isinstance(v.get("obj"), str) else v.get("obj") or []), "place": bool(v.get("place")),
                             "f1": forms[("1", "S")] if forms[("1", "S")] and ro[0] else None,
                             "f3": forms[("3", "S")] if forms[("3", "S")] and ro[2] else None,
                             "subj": set(v.get("subj") or ["person"]), "forms": forms,
                             "to": v.get("to"), "from": v.get("from"), "intr": bool(v.get("intr")),
                             "dat": list(dat_ro) if dat_ro else None, "dat_obj": v.get("dat_obj"),
                             "eis": v.get("eis")}
        for lemma, a in (spec.get("adjectives") or {}).items():
            k = self.d.resolve(nfc(lemma))
            if not k:
                course.err("sentence-words", f"lema necunoscută: {lemma}")
                continue
            forms = {}
            for case in "NA":
                for num in "SP":
                    for g in "MFN":
                        f = self.d.find_form(k, f"A-{case}{num}{g}")
                        forms[(case, num, g)] = single_accent(f) if f else None
            self.adjs[k] = {"lemma": course.lemma_text(k), "ro": a["ro"], "with": set(a.get("with") or []),
                            "forms": forms}
        self.kai = self.d.resolve("καί")
        self.en = self.d.resolve("ἐν")
        self.eis = self.d.resolve("εἰς")
        self.used = set()

    # --- formele verbului la prezent (din NT; cele care lipsesc, dupa tipar)
    def conj(self, k):
        lem = self.c.lemma_text(k)
        out = {}
        for p, n in PERSONS:
            f = None
            for voice in "ANDO":
                f = self.d.find_form(k, f"V-P{voice}I-{p}{n}")
                if f:
                    break
            out[(p, n)] = single_accent(f) if f else None
        if lem == "εἰμί":
            return out
        made = {}
        if lem.endswith(("έω", "άω")):
            stem = no_accent(lem[:-2])
            ends = (["ῶ", "εῖς", "εῖ", "οῦμεν", "εῖτε", "οῦσιν"] if lem.endswith("έω") else
                    ["ῶ", "ῇς", "ῇ", "ῶμεν", "ῆτε", "ῶσιν"] if lem == "ζάω" else
                    ["ῶ", "ᾷς", "ᾷ", "ῶμεν", "ᾶτε", "ῶσιν"])
            made = {p: nfc(stem + e) for p, e in zip(PERSONS, ends)}
        elif lem.endswith("ομαι"):
            stem = lem[:-4]
            made = {("1", "S"): lem, ("2", "S"): nfc(stem + "ῃ"), ("3", "S"): nfc(stem + "εται"),
                    ("1", "P"): nfc(no_accent(stem) + "όμεθα"), ("2", "P"): nfc(stem + "εσθε"),
                    ("3", "P"): nfc(stem + "ονται")}
            out[("1", "S")] = lem
        elif lem.endswith("ω"):
            stem = lem[:-1]
            made = {p: nfc(stem + e) for p, e in zip(PERSONS, ["ω", "εις", "ει", "ομεν", "ετε", "ουσιν"])}
            out[("1", "S")] = lem  # forma din dictionar (ἀποθνήσκω, nu ἀποθνῄσκω)
        for p in PERSONS:
            if not out[p]:
                out[p] = made.get(p)
            if out[p] and out[p].endswith("σι") and p == ("3", "P"):
                out[p] += "ν"  # γινώσκουσι → γινώσκουσιν (ν mobil, ca la celelalte)
        return out

    # --- bucati de propozitie: (cuvinte grecesti, text romanesc, explicatie)
    def np(self, k, case):
        n = self.nouns[k]
        form = {"N": n["lemma"], "A": n["acc"], "D": n["dat"]}[case]
        if not form:
            return None
        words = [form] if n["name"] else [M.ARTICLE[(case, "S", n["g"])], form]
        role = {"N": "nominativ: cine", "A": "acuzativ: pe cine / ce", "D": "dativ, după ἐν"}[case]
        return {"gr": words, "ro": n["in"] if case == "D" else n["ro"], "role": role, "key": k}

    def phrase(self, k, case, num="S", ro=None, role=None):
        """Substantivul (cu articol) in orice caz si numar; None daca forma nu apare in NT."""
        n = self.nouns.get(k)
        if not n or (num == "P" and n["name"]):
            return None
        form = n["forms"].get((case, num))
        if not form:
            return None
        if ro is None:
            ro = n["pl"] if num == "P" else n["ro"]
        if not ro:
            return None
        # numele: fara articol la „cine?” (Πέτρος), dar cu articol in rest (τῷ Πέτρῳ, ca in teorie)
        words = [form] if n["name"] and case == "N" else [M.ARTICLE[(case, num, n["g"])], form]
        role = role or ROLE.get((case, num), "")
        return {"gr": words, "ro": ro, "role": role, "key": k, "case": case, "num": num,
                "why": f"{' '.join(words)} = {ro} ({role}; de la {n['lemma']})"}

    def can_own(self, o, w):
        of = self.nouns[o]["of"]
        return not of or bool(of & self.nouns[w]["tags"])

    CLITIC = {("m", "S"): "îl", ("f", "S"): "o", ("m", "P"): "îi", ("f", "P"): "le"}

    def ro_clause(self, subj_ro, verb_ro, o, num, gen=None):
        """Propozitia romaneasca cu complement: „Isus vede casa”, dar la persoane „Isus îl vede pe
        frate” (complementul-persoana cere „pe” si pronumele îl / o / îi / le inaintea verbului)."""
        n = self.nouns[o]
        own = f" {gen}" if gen else ""
        if "person" not in n["tags"]:
            obj = (n["pl"] if num == "P" else n["ro"]) + own
            return f"{subj_ro} {verb_ro} {obj}" if subj_ro else f"{verb_ro} {obj}"
        if gen or n["name"]:
            obj = (n["pl"] if num == "P" else n["ro"]) + own   # pe fiul lui Petru, pe Petru
        else:
            obj = (n["many"] if num == "P" else (n["pe"] or n["one"])) or (n["pl"] if num == "P" else n["ro"])  # pe frate
        verb = f"{self.CLITIC[('f' if n['rg'] == 'f' else 'm', num)]} {verb_ro}"
        return (f"{subj_ro} {verb}" if subj_ro else verb) + f" pe {obj}"

    def ro_pair(self, verb_ro, a, b):
        """„văd casa și pâinea”, dar la persoane „îi văd pe frate și pe om” (ca la ro_clause)."""
        na, nb = self.nouns[a], self.nouns[b]
        if "person" not in na["tags"]:
            return f"{verb_ro} {na['ro']} și {nb['ro']}"

        def pe(n):
            return n["ro"] if n["name"] else (n["pe"] or n["one"] or n["ro"])
        clitic = "le" if na["rg"] == nb["rg"] == "f" else "îi"
        return f"{clitic} {verb_ro} pe {pe(na)} și pe {pe(nb)}"

    def verb_part(self, vk, p, ro=None):
        v = self.verbs[vk]
        f = v["forms"].get(p)
        ro = ro or v["ro"][PIDX[p]]
        if not f or not ro:
            return None
        return {"gr": [f], "ro": ro, "verb": vk, "person": p,
                "why": f"{f} = {ro} (de la {v['lemma']}, {PERSON_RO[p]})"}

    def candidates(self, known, new=frozenset(), where=""):
        N = {k: v for k, v in self.nouns.items() if k in known}
        V = {k: v for k, v in self.verbs.items() if k in known}
        has_kai = self.kai in known
        has_en = self.en in known
        out = []

        def add(kind, parts, ro, uses):
            out.append({"kind": kind, "parts": parts, "ro": ro, "uses": set(uses)})

        keys = sorted(N)
        if has_kai:
            for a, b in itertools.permutations(keys, 2):
                if N[a]["ro"] == N[b]["ro"] or N[a]["name"] != N[b]["name"]                         or ("person" in N[a]["tags"]) != ("person" in N[b]["tags"]):
                    continue
                pa, pb = self.np(a, "N"), self.np(b, "N")
                add("and", [pa, {"gr": ["καί"], "ro": "și", "word": True}, pb], f"{pa['ro']} și {pb['ro']}", [a, b, self.kai])
        for vk, v in V.items():
            if not v["obj"]:
                continue
            objs = [k for k in keys if v["obj"] & N[k]["tags"] and not N[k]["name"] and N[k]["acc"]]
            verb1 = {"gr": [v["f1"]], "ro": v["ro1"], "verb": vk} if v["f1"] else None
            verb3 = {"gr": [v["f3"]], "ro": v["ro3"], "verb": vk} if v["f3"] else None
            for o in objs:
                po = self.np(o, "A")
                if verb1:
                    add("v1", [verb1, po], self.ro_clause(None, v["ro1"], o, "S"), [vk, o])
                if verb3 and self.c.learned_3sg:  # „el vede” abia dupa lectia cu persoana a 3-a
                    for s in keys:
                        if N[s]["tags"] & v["subj"] and s != o:
                            ps = self.np(s, "N")
                            add("v3", [ps, verb3, po], self.ro_clause(ps["ro"], v["ro3"], o, "S"), [s, vk, o])
            if verb1 and has_kai:
                for a, b in itertools.permutations(objs, 2):
                    if N[a]["ro"] == N[b]["ro"] or ("person" in N[a]["tags"]) != ("person" in N[b]["tags"])                             or ("abstract" in N[a]["tags"]) != ("abstract" in N[b]["tags"]):
                        continue
                    pa, pb = self.np(a, "A"), self.np(b, "A")
                    add("v1and", [verb1, pa, {"gr": ["καί"], "ro": "și", "word": True}, pb],
                        self.ro_pair(v["ro1"], a, b), [vk, a, b, self.kai])
        if has_en:
            places = [k for k in keys if "place" in N[k]["tags"] and N[k]["dat"] and N[k]["in"]]
            for vk, v in V.items():
                if not v["place"] or not v["f3"]:
                    continue
                verb3 = {"gr": [v["f3"]], "ro": v["ro3"], "verb": vk}
                is_be = v["lemma"] == "εἰμί"
                if not is_be and not self.c.learned_3sg:  # ἐστίν se invata separat, celelalte cu persoana a 3-a
                    continue
                subjects = [k for k in keys if (N[k]["tags"] & v["subj"]
                            or (is_be and N[k]["tags"] & {"object", "food", "drink", "fish", "boat", "heaven"}))
                            and "abstract" not in N[k]["tags"]]  # nu „credința este în casă”
                for s in subjects:
                    for p in places:
                        # doar ce poate fi acolo: nu „pâinea este în mare”
                        if p == s or not (N[s]["tags"] & N[p]["who"]):
                            continue
                        ps, pp = self.np(s, "N"), self.np(p, "D")
                        prep = {"gr": ["ἐν"] + pp["gr"], "ro": pp["ro"], "role": "ἐν + dativ: unde",
                                "key": p, "prep": True}
                        add("loc", [ps, verb3, prep], f"{ps['ro']} {v['ro3']} {pp['ro']}", [s, vk, p, self.en])
        out += self.new_candidates(N, V, known, new, where)
        return out

    # ------------------------------------------------------------ tiparele noi (unitatile 6-12)
    def _subjects(self, N, v, num="S"):
        """Cine poate face actiunea (la plural: doar masculine/feminine, ca verbul sa fie la plural)."""
        out = []
        for k, n in N.items():
            if not (n["tags"] & v["subj"]):
                continue
            if num == "P" and (n["g"] == "N" or not self.phrase(k, "N", "P")):
                continue
            out.append(k)
        return out

    def _objects(self, N, tags, num="S"):
        want = {tags} if isinstance(tags, str) else set(tags)
        return [k for k, n in N.items() if want & n["tags"] and not n["name"] and self.phrase(k, "A", num)]

    def _clause_head(self, N, v, vk, p, subj=None):
        """[subiect] + verb la persoana p: lista de bucati si textul romanesc (None daca nu se poate)."""
        vp = self.verb_part(vk, p)
        if not vp:
            return None
        if p in (("3", "S"), ("3", "P")):
            if not subj or not (N[subj]["tags"] & v["subj"]):
                return None
            ps = self.phrase(subj, "N", p[1])
            if not ps:
                return None
            return [ps, vp], f"{ps['ro']} {vp['ro']}", [subj, vk]
        return [vp], vp["ro"], [vk]

    def new_candidates(self, N, V, known, new, where):
        L = self.c.learned
        r = self.c.rng(where, "sentences new")
        out = []
        persons = [("1", "S"), ("3", "S")] + ([("2", "S"), ("1", "P"), ("2", "P")] if "persons" in L else []) \
            + ([("3", "P")] if "plural" in L else [])
        nums = ["S", "P"] if "plural" in L else ["S"]

        made = set()

        def add(kind, parts, ro, uses, trap_gr=(), trap_ro=()):
            if any(p is None for p in parts) or (kind, ro) in made:
                return
            made.add((kind, ro))
            out.append({"kind": kind, "parts": parts, "ro": ro, "uses": set(uses) - {None},
                        "trap_gr": [t for t in trap_gr if t], "trap_ro": [t for t in trap_ro if t]})

        def draw(fn, slots, cap=40):
            """Combinatii la intamplare (determinist), intai cele cu cuvintele noi ale lectiei."""
            seen = set()
            before = len(out)

            def one(choice):
                key = tuple(map(str, choice))
                if key in seen:
                    return
                seen.add(key)
                fn(*choice)
            slots = [list(s) for s in slots]
            if not all(slots):
                return
            for i, s in enumerate(slots):
                for w in [x for x in s if x in new]:
                    for _ in range(8):
                        one([w if j == i else r.choice(t) for j, t in enumerate(slots)])
            for _ in range(cap * 4):
                if len(out) - before >= cap:
                    break
                one([r.choice(t) for t in slots])

        def other_person(vk, p):
            v = self.verbs[vk]
            alts = [q for q in PERSONS if q != p and v["forms"].get(q) and v["ro"][PIDX[q]]
                    and v["forms"][q] != v["forms"][p] and v["ro"][PIDX[q]] != v["ro"][PIDX[p]]]
            if not alts:
                return None, None
            q = r.choice(alts)
            return v["forms"][q], v["ro"][PIDX[q]]

        def other_num(k, case, num):
            ph = self.phrase(k, case, "S" if num == "P" else "P")
            return (np_tile(ph["gr"]), ph["ro"]) if ph else (None, None)

        places = [k for k, n in N.items() if "place" in n["tags"]]
        eis_known, ek_known, apo_known = self.eis in known, self.d.resolve("ἐκ") in known, self.d.resolve("ἀπό") in known

        # încotro? (εἰς + acuzativ) si de unde? (ἐκ / ἀπό + genitiv)
        for vk, v in V.items():
            if v["to"] and eis_known:
                def to(p, s, pl, vk=vk, v=v):
                    nn = N[pl]
                    if not nn["to"] or (v["to"] == "inside" and "inside" not in nn["tags"]):
                        return
                    who = nn["to_who"] or nn["who"]  # la mare poti merge, chiar daca nu stai „în mare”
                    if (p[0] == "3" and (s == pl or not (N[s]["tags"] & who))) or (p[0] != "3" and "human" not in who):
                        return
                    head = self._clause_head(N, v, vk, p, s)
                    acc = self.phrase(pl, "A", "S")
                    if not head or not acc:
                        return
                    parts, ro, uses = head
                    prep = {"gr": ["εἰς"] + acc["gr"], "ro": nn["to"], "role": "εἰς + acuzativ: încotro", "key": pl,
                            "prep": True, "why": f"εἰς {' '.join(acc['gr'])} = {nn['to']} (εἰς + acuzativ: încotro?)"}
                    dat = self.phrase(pl, "D", "S")
                    add("to", parts + [prep], f"{ro} {nn['to']}", uses + [pl, self.eis],
                        trap_gr=[np_tile(dat["gr"]) if dat else None], trap_ro=[(nn.get("from") or "").split(" ")[0] or None])
                subs = sorted({s for q in ("S", "P") for s in self._subjects(N, v, q)}) or [None]
                draw(to, [[q for q in persons if v["forms"].get(q)], subs, places])
            prep_from = v["from"]
            if prep_from and ((prep_from == "ἐκ" and ek_known) or (prep_from == "ἀπό" and apo_known)):
                def frm(p, s, pl, vk=vk, v=v, prep_from=prep_from):
                    nn = N[pl]
                    if not nn["from"] or (prep_from == "ἐκ" and "inside" not in nn["tags"]):
                        return
                    if (p[0] == "3" and (s == pl or not (N[s]["tags"] & nn["who"]))) or (p[0] != "3" and "human" not in nn["who"]):
                        return
                    head = self._clause_head(N, v, vk, p, s)
                    gen = self.phrase(pl, "G", "S")
                    if not head or not gen:
                        return
                    parts, ro, uses = head
                    prep = {"gr": [prep_from] + gen["gr"], "ro": nn["from"], "role": f"{prep_from} + genitiv: de unde",
                            "key": pl, "prep": True,
                            "why": f"{prep_from} {' '.join(gen['gr'])} = {nn['from']} ({prep_from} + genitiv: de unde?)"}
                    acc = self.phrase(pl, "A", "S")
                    add("from", parts + [prep], f"{ro} {nn['from']}", uses + [pl, self.d.resolve(prep_from)],
                        trap_gr=[np_tile(acc["gr"]) if acc else None], trap_ro=[(nn.get("to") or "").split(" ")[0] or None])
                subs = sorted({s for q in ("S", "P") for s in self._subjects(N, v, q)}) or [None]
                draw(frm, [[q for q in persons if v["forms"].get(q)], subs, places])

        # fara complement: ἡ γυνὴ κλαίει
        for vk, v in V.items():
            if not v["intr"]:
                continue

            def intr(p, s, vk=vk, v=v):
                if p[0] != "3":
                    return  # „Plâng.” singur e prea scurt
                head = self._clause_head(N, v, vk, p, s)
                if not head:
                    return
                parts, ro, uses = head
                t_gr, t_ro = other_person(vk, p)
                add("intr", parts, ro, uses, trap_gr=[t_gr], trap_ro=[t_ro])
            subs = sorted({s for q in nums for s in self._subjects(N, v, q)})
            draw(intr, [[q for q in persons if q[0] == "3" and v["forms"].get(q)], subs], cap=12)

        # verb + complement, cu plural si cu toate persoanele
        for vk, v in V.items():
            if not v["obj"]:
                continue

            def tr(p, s, o, onum, vk=vk, v=v):
                if s == o:
                    return
                head = self._clause_head(N, v, vk, p, s)
                po = self.phrase(o, "A", onum)
                if not head or not po:
                    return
                parts, ro, uses = head
                kind = "pl_s" if p == ("3", "P") else "pl_o" if onum == "P" else "vp" if p in (("2", "S"), ("1", "P"), ("2", "P")) else None
                if not kind:
                    return  # 1S / 3S cu complement la singular: tiparele vechi v1 / v3
                po = dict(po, why=f"{' '.join(po['gr'])} = {po['ro']} ({po['role']}; de la {N[o]['lemma']})")
                t_gr, t_ro = (other_person(vk, p) if kind == "vp" else other_num(o, "A", onum))
                if kind == "pl_s":
                    t_gr, t_ro = other_num(s, "N", "P")
                subj_ro = parts[0]["ro"] if len(parts) == 2 else None
                add(kind, parts + [po], self.ro_clause(subj_ro, parts[-1]["ro"], o, onum), uses + [o],
                    trap_gr=[t_gr], trap_ro=[t_ro])
            subs = sorted({s for q in nums for s in self._subjects(N, v, q)}) or [None]
            objs = self._objects(N, v["obj"])
            if objs and len(persons) > 2:
                draw(tr, [[q for q in persons if v["forms"].get(q)], subs, objs, nums])

        # persoane + ἐν + loc: ἐσμὲν ἐν τῷ οἴκῳ
        if "persons" in L and self.en in known:
            for vk, v in V.items():
                if not v["place"]:
                    continue

                def vpl(p, pl, vk=vk, v=v):
                    nn = N[pl]
                    if not nn["in"] or "human" not in nn["who"]:
                        return
                    vp = self.verb_part(vk, p)
                    dat = self.phrase(pl, "D", "S")
                    if not vp or not dat:
                        return
                    prep = {"gr": ["ἐν"] + dat["gr"], "ro": nn["in"], "role": "ἐν + dativ: unde", "key": pl, "prep": True,
                            "why": f"ἐν {' '.join(dat['gr'])} = {nn['in']} (ἐν + dativ: unde?)"}
                    t_gr, t_ro = other_person(vk, p)
                    add("vpl", [vp, prep], f"{vp['ro']} {nn['in']}", [vk, pl, self.en], trap_gr=[t_gr], trap_ro=[t_ro])
                draw(vpl, [[q for q in (("2", "S"), ("1", "P"), ("2", "P")) if v["forms"].get(q)], places], cap=12)

        # cui? λέγει τῷ Πέτρῳ / δίδωσιν τὸν ἄρτον τῷ ἀδελφῷ
        if "dative" in L:
            people = [k for k, n in N.items() if "person" in n["tags"] and n["gen"] and n["forms"].get(("D", "S"))]
            for vk, v in V.items():
                if not v["dat"]:
                    continue

                def dat(p, s, to_, o, vk=vk, v=v):
                    if s == to_ or p not in (("1", "S"), ("3", "S"), ("3", "P")):
                        return
                    head = self._clause_head(N, v, vk, p, s)
                    rec = self.phrase(to_, "D", "S", ro=N[to_]["gen"], role="dativ: cui")
                    if not head or not rec:
                        return
                    parts, ro, uses = head
                    vro = v["dat"][PIDX[p]]
                    parts = [dict(x, ro=vro, why=f"{x['gr'][0]} = {vro} (de la {v['lemma']}, {PERSON_RO[p]})")
                             if "verb" in x else x for x in parts]
                    ro = ro.replace(v["ro"][PIDX[p]], vro, 1) if p[0] == "3" else vro
                    acc = self.phrase(to_, "A", "S")
                    if v["dat_obj"]:
                        if not o:
                            return
                        po = self.phrase(o, "A", "S")
                        if not po:
                            return
                        add("dat", parts + [po, rec], f"{ro} {po['ro']} {rec['ro']}", uses + [o, to_],
                            trap_gr=[np_tile(acc["gr"]) if acc else None], trap_ro=[N[to_]["ro"]])
                    else:
                        add("dat", parts + [rec], f"{ro} {rec['ro']}", uses + [to_],
                            trap_gr=[np_tile(acc["gr"]) if acc else None], trap_ro=[N[to_]["ro"]])
                subs = sorted(self._subjects(N, v, "S")) or [None]
                objs = self._objects(N, v["dat_obj"]) if v["dat_obj"] else [None]
                draw(dat, [[q for q in (("1", "S"), ("3", "S")) if v["forms"].get(q)], subs, people, objs or [None]], cap=25)

        # al cui? βλέπω τὸν οἶκον τοῦ ἀδελφοῦ / ὁ οἶκος τοῦ ἀδελφοῦ ἐστιν ἐν τῇ πόλει
        if "genitive" in L:
            owners = [k for k, n in N.items() if "person" in n["tags"] and n["gen"] and n["forms"].get(("G", "S"))]
            for vk, v in V.items():
                if not v["obj"]:
                    continue

                def gen(p, s, o, w, vk=vk, v=v):
                    if o == w or s == w or s == o or "poss" not in N[o]["tags"] or not self.can_own(o, w)                             or "god" in N[s]["tags"] & N[w]["tags"]:  # nu „Dumnezeu vede puterea Domnului”
                        return
                    head = self._clause_head(N, v, vk, p, s)
                    po, pw = self.phrase(o, "A", "S"), self.phrase(w, "G", "S", ro=N[w]["gen"])
                    if not head or not po or not pw:
                        return
                    parts, ro, uses = head
                    part = {"gr": po["gr"] + pw["gr"], "split": [len(po["gr"]), len(pw["gr"])],
                            "ro": f"{po['ro']} {pw['ro']}", "key": o,
                            "why": f"{' '.join(po['gr'])} = {po['ro']} (acuzativ; de la {N[o]['lemma']}); "
                                   f"{' '.join(pw['gr'])} = {pw['ro']} (genitiv: al cui?; de la {N[w]['lemma']})"}
                    nom = self.phrase(w, "N", "S")
                    subj_ro = parts[0]["ro"] if len(parts) == 2 else None
                    add("gen", parts + [part], self.ro_clause(subj_ro, parts[-1]["ro"], o, "S", gen=pw["ro"]), uses + [o, w],
                        trap_gr=[np_tile(nom["gr"]) if nom else None], trap_ro=[N[w]["ro"]])
                subs = sorted(self._subjects(N, v, "S")) or [None]
                objs = [o for o in self._objects(N, v["obj"]) if "poss" in N[o]["tags"]]
                if objs:
                    draw(gen, [[q for q in persons if q[1] == "S" and v["forms"].get(q)], subs, objs, owners], cap=25)

        # a crede în: πιστεύει εἰς τὸν κύριον
        if eis_known:
            for vk, v in V.items():
                if not v["eis"]:
                    continue

                def eis(p, s, o, vk=vk, v=v):
                    if s == o:
                        return
                    head = self._clause_head(N, v, vk, p, s)
                    acc = self.phrase(o, "A", "S")
                    if not head or not acc:
                        return
                    parts, ro, uses = head
                    prep = {"gr": ["εἰς"] + acc["gr"], "ro": f"în {N[o]['ro']}", "key": o, "prep": True,
                            "why": f"εἰς {' '.join(acc['gr'])} = în {N[o]['ro']} (εἰς + acuzativ)"}
                    dat = self.phrase(o, "D", "S")
                    add("eis", parts + [prep], f"{ro} în {N[o]['ro']}", uses + [o, self.eis],
                        trap_gr=[np_tile(dat["gr"]) if dat else None], trap_ro=[])
                subs = sorted({s for q in nums for s in self._subjects(N, v, q)}) or [None]
                objs = [k for k, n in N.items() if v["eis"] in n["tags"]]
                draw(eis, [[q for q in persons if v["forms"].get(q)], subs, objs], cap=12)

        # adjective: ὁ ἄνθρωπος ἀγαθός ἐστιν / βλέπω τὸν ἀγαθὸν ἄνθρωπον
        A = {k: a for k, a in self.adjs.items() if k in known}
        be = self.d.resolve("εἰμί")
        if "adjectives" in L and A and be in V:
            def ro_adj(a, n, num):
                rg = "f" if (n["rg"] == "f" or (n["rg"] == "n" and num == "P")) else "m"
                return a["ro"][(0 if rg == "m" else 1) + (2 if num == "P" else 0)]

            def pred(ak, s, num):
                a, n = A[ak], N[s]
                if not (a["with"] & n["tags"]):
                    return
                ps = self.phrase(s, "N", num)
                af = a["forms"].get(("N", num, n["g"]))
                cop = self.verbs[be]["forms"].get(("3", num))
                if not ps or not af or not cop or (num == "P" and n["g"] == "N"):
                    return
                aro = ro_adj(a, n, num)
                cro = "este" if num == "S" else "sunt"
                other_g = next((a["forms"].get(("N", num, g)) for g in "MFN" if g != n["g"]
                                and a["forms"].get(("N", num, g)) and a["forms"][("N", num, g)] != af), None)
                add("adj", [ps, {"gr": [af], "ro": aro, "why": f"{af} = {aro} (de la {a['lemma']}; se acordă cu {n['lemma']})"},
                            {"gr": [cop], "ro": cro, "why": f"{cop} = {cro} (de la εἰμί)"}],
                    f"{ps['ro']} {cro} {aro}", [s, ak, be], trap_gr=[other_g], trap_ro=[])

            def attr(ak, vk, o, num):
                a, n, v = A[ak], N[o], self.verbs[vk]
                if not (v["obj"] & n["tags"]) or not (a["with"] & n["tags"]) or n["name"] or "person" in n["tags"]:
                    return
                po = self.phrase(o, "A", num)
                af = a["forms"].get(("A", num, n["g"]))
                vp = self.verb_part(vk, ("1", "S"))
                if not po or not af or not vp:
                    return
                aro = ro_adj(a, n, num)
                part = {"gr": [po["gr"][0], af, po["gr"][1]], "ro": f"{po['ro']} {aro}", "key": o,
                        "why": f"{po['gr'][0]} {af} {po['gr'][1]} = {po['ro']} {aro} (adjectivul {af} stă între articol "
                               f"și substantiv și se acordă cu el; de la {a['lemma']})"}
                add("adj", [vp, part], f"{vp['ro']} {part['ro']}", [vk, o, ak], trap_gr=[], trap_ro=[])
            draw(pred, [list(A), [k for k in N if not N[k]["name"]], nums], cap=20)
            draw(attr, [list(A), [k for k in V if V[k]["obj"]], [k for k in N if not N[k]["name"]], nums], cap=15)

        # numerale: ἔχω δύο ἄρτους
        numerals = [k for k in known if self.c.lemma_text(k) in NUM_RO]
        if numerals:
            def num(nk, vk, s, o, p):
                lem, v, n = self.c.lemma_text(nk), self.verbs[vk], N[o]
                if not (v["obj"] & n["tags"]) or not n["many"] or n["name"] or "body" in n["tags"]:  # nu „vede un picior”
                    return
                if lem == "εἷς":
                    form = self.d.find_form(nk, f"A-AS{n['g']}")
                    noun = n["forms"].get(("A", "S"))
                    ro_n = f"{NUM_RO[lem][n['rg']]} {n['one']}"
                else:
                    if lem in ("δύο", "πέντε", "δώδεκα"):
                        form = lem
                    else:
                        form = self.d.find_form(nk, f"A-AP{n['g']}")
                    noun = n["forms"].get(("A", "P"))
                    ro_n = f"{NUM_RO[lem]['m' if n['rg'] == 'm' else 'f']} {n['many']}"
                if not form or not noun:
                    return
                form = single_accent(form)
                head = self._clause_head(N, v, vk, p, s)
                if not head or s == o:
                    return
                parts, ro, uses = head
                one = n["forms"].get(("A", "S"))
                part = {"gr": [form, noun], "split": [1, 1], "ro": ro_n, "key": o,
                        "why": f"{form} {noun} = {ro_n} ({form} de la {lem}; {noun} = acuzativ "
                               f"{'singular' if lem == 'εἷς' else 'plural'} de la {n['lemma']})"}
                add("num", parts + [part], f"{ro} {ro_n}", uses + [o, nk],
                    trap_gr=[one if lem != "εἷς" else n["forms"].get(("A", "P"))], trap_ro=[])
            vks = [k for k in V if V[k]["obj"]]
            subs = sorted(k for k, n in N.items() if "person" in n["tags"])
            if vks:
                draw(num, [numerals, vks, subs or [None], list(N), [("1", "S"), ("3", "S")]], cap=25)

        # când? νῦν / τότε / πάλιν + o propozitie de mai sus
        advs = [k for k in known if self.c.lemma_text(k) in TIME_RO]
        if advs:
            base = [c for c in out if c["kind"] in ("to", "from", "intr", "vp", "pl_s", "dat")]
            r.shuffle(base)
            for c in base[:30]:
                ak = r.choice(advs)
                lem = self.c.lemma_text(ak)
                ro = TIME_RO[lem]
                part = {"gr": [lem], "ro": ro, "word": True, "why": f"{lem} = {ro}"}
                others = [TIME_RO[self.c.lemma_text(x)] for x in advs if x != ak]
                out.append({"kind": "time", "parts": [part] + c["parts"], "ro": f"{ro} {c['ro']}",
                            "uses": c["uses"] | {ak}, "trap_gr": [], "trap_ro": others[:1]})
        return out

    # --- o propozitie -> exercitiu
    def render(self, cand):
        words, chunks = [], []
        for part in cand["parts"]:
            start = len(words)
            words += part["gr"]
            if part.get("prep"):
                chunks.append([start])                       # ἐν
                chunks.append(list(range(start + 1, len(words))))  # τῷ οἴκῳ
            elif part.get("split"):
                i = start
                for n in part["split"]:
                    chunks.append(list(range(i, i + n)))
                    i += n
            else:
                chunks.append(list(range(start, len(words))))
        acc = accent_sentence(words)
        tiles = [" ".join(acc[i] for i in ch) for ch in chunks]
        clause = cand["kind"] != "and"
        text = " ".join(acc) + ("." if clause else "")
        ro = cand["ro"]
        ro_text = ro[:1].upper() + ro[1:] + ("." if clause else "")
        return text, tiles, ro_text

    def why(self, cand):
        if cand["kind"] == "both":
            a, b = (self.why(c)[len("Cuvânt cu cuvânt: "):].rstrip(".") for c in cand["sub"])
            return f"Cuvânt cu cuvânt: {a}; καί = și (leagă cele două propoziții); {b}."
        bits = []
        for part in cand["parts"]:
            gr = " ".join(part["gr"])
            if part.get("why") and cand["kind"] in NEW_KINDS:
                bits.append(part["why"])
            elif part.get("word"):
                bits.append(f"{gr} = și")
            elif "verb" in part:
                v = self.verbs[part["verb"]]
                bits.append(f"{gr} = {part['ro']} (de la {v['lemma']})")
            else:
                n = self.nouns[part["key"]]
                bits.append(f"{gr} = {part['ro']} ({part['role']}; de la {n['lemma']})")
        return "Cuvânt cu cuvânt: " + "; ".join(bits) + "."

    def perms(self, cand, tiles):
        """Ordinea cuvintelor e libera in greaca: orice ordine a partilor e corecta (nu si la „X καὶ Y”)."""
        if cand["kind"] in ("and", "v1and"):
            return [tiles]
        if cand["kind"] == "both":
            # fiecare propozitie in orice ordine a partilor ei; καί ramane intre ele
            c1, c2 = cand["sub"]
            n1 = sum(self._tiles_of(p) for p in c1["parts"])
            return [a + [tiles[n1]] + b for a in self.perms(c1, tiles[:n1])
                    for b in self.perms(c2, tiles[n1 + 1:])][:200]
        groups, i = [], 0
        for part in cand["parts"]:
            n = 2 if part.get("prep") else len(part["split"]) if part.get("split") else 1
            groups.append(tiles[i:i + n])
            i += n
        return [[t for g in order for t in g] for order in itertools.permutations(groups)]

    @staticmethod
    def _tiles_of(part):
        return 2 if part.get("prep") else len(part["split"]) if part.get("split") else 1

    @staticmethod
    def subject(c):
        """Subiectul scris al propozitiei (cheia substantivului la nominativ), daca are."""
        for p in c["parts"]:
            if "verb" not in p and p.get("key") and (p.get("case") == "N" or str(p.get("role", "")).startswith("nominativ")):
                return p["key"]
        return None

    def joiner(self, c1, c2):
        """„, iar” doar cand a doua propozitie are alt subiect, scris („Văd casa, iar omul bea apa”);
        altfel „și” („Văd casa și beau apa”)."""
        s2 = self.subject(c2)
        return ", iar " if s2 and s2 != self.subject(c1) else " și "

    def compound(self, where, known, new, n):
        """Propozitii din doua parti legate cu καί: „Văd pâinea, iar omul vede apa.”
        Prima parte foloseste de preferinta cuvintele noi, a doua cuvinte mai vechi."""
        if n <= 0 or self.kai not in known:
            return []
        cands = [c for c in self.candidates(known, new, where)
                 if c["kind"] not in ("and", "v1and") and any("verb" in p for p in c["parts"])]
        if len(cands) < 2:
            return []
        r = self.c.rng(where, "compound")
        r.shuffle(cands)
        firsts = sorted(cands, key=lambda c: (-len(c["uses"] & new), (c["kind"], c["ro"]) in self.used))
        seconds = sorted(cands, key=lambda c: len(c["uses"] & new))
        # a doua parte: de preferinta cu alt subiect, scris (atunci merge „iar”)
        seconds = [c for c in seconds if self.subject(c)] + [c for c in seconds if not self.subject(c)]
        kai = {"gr": ["καί"], "ro": "și", "word": True}
        dirs = ["ro_gr", "listen", "gr_ro"]
        noun_pool = [k for k in self.nouns if k in known]
        out, taken = [], set()
        for c1 in firsts:
            if len(out) >= n:
                break
            if c1["ro"] in taken:
                continue
            c2 = next((c for c in seconds if not (c["uses"] & c1["uses"]) and c["ro"] not in taken), None)
            if not c2:
                continue
            taken |= {c1["ro"], c2["ro"]}
            self.used |= {(c1["kind"], c1["ro"]), (c2["kind"], c2["ro"])}
            c = {"kind": "both", "parts": c1["parts"] + [kai] + c2["parts"], "sub": (c1, c2),
                 "ro": c1["ro"] + self.joiner(c1, c2) + c2["ro"], "uses": c1["uses"] | c2["uses"] | {self.kai}}
            text, tiles, ro_text = self.render(c)
            audio = self.c.add_audio(f"sent_{hashlib.sha1(text.encode()).hexdigest()[:10]}.ogg", text)
            it = self.item(r, c, text, tiles, ro_text, audio, dirs[len(out) % len(dirs)], noun_pool)
            it["compound"] = True
            out.append(it)
        return out

    def item(self, r, c, text, tiles, ro_text, audio, d, noun_pool):
        why = self.why(c)
        # plăcuțe în plus: alt substantiv cunoscut, in acelasi caz, si un cuvant romanesc in plus
        others = [k for k in noun_pool if k not in c["uses"] and not self.nouns[k]["name"]]
        r.shuffle(others)
        # dupa verificare, jos: propozitia, cum se citeste si traducerea (fara „De ce?”)
        fb = {"gr": text, "pron": pronounce(text), "mean": ro_text, "audio": audio}
        new_kind = c["kind"] in NEW_KINDS
        if d == "gr_ro":
            ro_tokens = c["ro"].replace(",", "").split()
            if new_kind:
                # capcana (ex. „vedeți” lângă „vedem”) + un substantiv cunoscut
                extra = [t for t in c.get("trap_ro", []) if t and " " not in t and t not in ro_tokens][:1]
                extra += [self.nouns[k]["ro"] for k in others[:3] if " " not in self.nouns[k]["ro"]
                          and self.nouns[k]["ro"] not in ro_tokens][:2 - len(extra)]
            else:
                extra = [self.nouns[k]["ro"] for k in others[:2] if " " not in self.nouns[k]["ro"]]
            return {"k": "sentence", "t": "bank", "dir": "gr_ro", "ref": "", "audio": audio,
                    "q": "Tradu în română", "gr": text, "tokens": ro_tokens + extra,
                    "answers": [ro_tokens], "why": why, "fb": fb}
        if new_kind:
            want = 2 if d == "ro_gr" else 1
            extra = [to_acute(t) if " " not in t else t for t in c.get("trap_gr", []) if t and t not in tiles][:1]
            for k in others:
                if len(extra) >= want:
                    break
                p = self.phrase(k, "A", "S")
                if p and np_tile(p["gr"]) not in tiles:
                    extra.append(np_tile(p["gr"]))
        else:
            case = "A" if c["kind"] in ("v1", "v3", "v1and") else "N"
            extra = []
            for k in others:
                p = self.np(k, case)
                if p:
                    extra.append(" ".join(accent_sentence(p["gr"] + ["x"])[:-1]) if len(p["gr"]) > 1 else p["gr"][0])
                if len(extra) >= (2 if d == "ro_gr" else 1):
                    break
        answers = self.perms(c, tiles) if d == "ro_gr" else [tiles]
        return {"k": "sentence" if d == "ro_gr" else "listen_build", "t": "bank", "dir": "ro_gr",
                "ref": "", "audio": audio if d == "listen" else None,
                "q": "Tradu în greacă" if d == "ro_gr" else "Ce auzi? Construiește propoziția",
                "gr": ro_text if d == "ro_gr" else "", "tokens": tiles + extra, "greekTokens": True,
                "answers": answers, "why": why + f" Propoziția: {text}", "fb": fb}

    def make(self, where, known, new, n, prefer=()):
        cands = self.candidates(known, new, where)
        if not cands:
            return []
        r = self.c.rng(where, "sentences")
        r.shuffle(cands)
        # intai propozitiile cu cuvintele noi ale lectiei; tiparele pe rand (varietate);
        # propozitiile deja folosite in alte lectii la urma
        cands.sort(key=lambda c: (-len(c["uses"] & new), (c["kind"], c["ro"]) in self.used))
        groups = {}
        for c in cands:
            groups.setdefault(c["kind"], []).append(c)
        order = sorted(groups, key=lambda k: (-len(groups[k][0]["uses"] & new), k))
        picked, seen, words_used = [], set(), {}

        def take(kinds, limit):
            progress = True
            while len(picked) < limit and progress:
                progress = False
                for kind in kinds:
                    g = groups.get(kind, [])
                    while g:
                        c = g.pop(0)
                        sig = (c["kind"], c["ro"])
                        if sig in seen or any(words_used.get(u, 0) >= 2 for u in c["uses"] - new):
                            continue
                        picked.append(c)
                        seen.add(sig)
                        for u in c["uses"]:
                            words_used[u] = words_used.get(u, 0) + 1
                        progress = True
                        break
                    if len(picked) >= limit:
                        break
        # lectia care preda o gramatica noua (pluralul, „încotro?”) are mai ales propozitii cu ea
        if prefer:
            take([k for k in order if k in prefer], -(-2 * n // 3))
        take(order, n)
        # „Ce auzi?” cat mai des: prima propozitie se aude, iar la final unele propozitii scrise
        # revin si ca ascultare (vezi mai jos), ca fiecare lectie sa aiba macar doua
        dirs = ["listen", "gr_ro", "ro_gr"]
        out = []
        noun_pool = [k for k in self.nouns if k in known]
        rendered = []
        for i, c in enumerate(picked):
            self.used.add((c["kind"], c["ro"]))
            text, tiles, ro_text = self.render(c)
            audio = self.c.add_audio(f"sent_{hashlib.sha1(text.encode()).hexdigest()[:10]}.ogg", text)
            rendered.append((c, text, tiles, ro_text, audio))
            out.append(self.item(r, c, text, tiles, ro_text, audio, dirs[i % len(dirs)], noun_pool))
        heard = sum(1 for it in out if it["k"] == "listen_build")
        want = len(picked) // 2 + 1 if picked else 0
        for i, (c, text, tiles, ro_text, audio) in enumerate(rendered):
            if heard >= want:
                break
            if dirs[i % len(dirs)] != "listen":
                out.append(self.item(r, c, text, tiles, ro_text, audio, "listen", noun_pool))
                heard += 1
        return out


def course_root():
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
