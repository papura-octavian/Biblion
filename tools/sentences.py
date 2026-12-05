"""Propozitii scurte generate din cuvintele predate (ca in Scripturial), pe ambele directii.

Tipare (fiecare porneste doar dupa ce i s-au predat cuvintele):
  X καὶ Y                      ὁ ἄρτος καὶ ὁ οἶνος          Pâinea și vinul
  verb(1) + complement         βλέπω τὴν θάλασσαν.          Văd marea.
  subiect + verb(3) + compl.   ὁ ἄνθρωπος ἐσθίει τὸν ἄρτον. Omul mănâncă pâinea.
  verb(1) + X καὶ Y            ἔχω τὸ βιβλίον καὶ τὸν λύχνον.
  subiect + verb + ἐν + loc    ὁ ἄρτος ἐστιν ἐν τῷ οἴκῳ.    Pâinea este în casă.

Formele grecesti vin doar din Nestle1904 (forma cea mai frecventa cu codul cerut), iar accentele
se pun ca intr-o propozitie: ascutitul de pe ultima silaba devine grav inaintea altui cuvant, iar
enclitica ἐστιν urmeaza regulile obisnuite. Formele romanesti sunt in content/sentence-words.yaml.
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


def accent_sentence(words):
    """Accentele intr-o propozitie (lista de cuvinte, fara punctuatie)."""
    out = [to_acute(w) for w in words]
    for i in range(len(out)):
        nxt = out[i + 1] if i + 1 < len(out) else None
        if nxt is not None and to_acute(nxt) in ENCLITIC:
            kind, pos = accent(out[i])
            if (kind == "acute" and pos == 3) or (kind == "circ" and pos == 2):
                out[i] = add_acute_last(out[i])     # ἄνθρωπός ἐστιν, οἶκός ἐστιν
                out[i + 1] = "ἐστιν"
            elif kind == "acute" and pos == 2:
                out[i + 1] = "ἐστίν"                # ἄρτος ἐστίν
            else:
                out[i + 1] = "ἐστιν"                # θεός ἐστιν, Ἰησοῦς ἐστιν
            continue
        if out[i] in ENCLITIC:
            if out[i] == "ἐστίν" and nxt is not None:
                out[i] = "ἐστὶν"
            continue
        if nxt is not None:
            out[i] = to_grave(out[i])
    return out


# ---------------------------------------------------------------- generator

class SentenceMaker:
    def __init__(self, course):
        self.c = course
        self.d = course.d
        path = os.path.join(course_root(), "content", "sentence-words.yaml")
        spec = yaml.safe_load(open(path, encoding="utf-8"))
        self.nouns, self.verbs = {}, {}
        for lemma, n in (spec.get("nouns") or {}).items():
            k = self.d.resolve(nfc(lemma))
            if not k:
                course.err("sentence-words", f"lema necunoscută: {lemma}")
                continue
            name = bool(self.d.lex(k)["name"])
            g = self.d.gender(k) or "M"
            acc = self.d.find_form(k, f"N-AS{g}")
            dat = self.d.find_form(k, f"N-DS{g}")
            self.nouns[k] = {"lemma": course.lemma_text(k), "ro": n["ro"], "in": n.get("in"),
                             "tags": set(n.get("tags") or []), "g": g, "name": name,
                             "who": set(n.get("who") or ["human"]),
                             "acc": single_accent(acc) if acc else None, "dat": single_accent(dat) if dat else None}
        for lemma, v in (spec.get("verbs") or {}).items():
            k = self.d.resolve(nfc(lemma))
            if not k:
                course.err("sentence-words", f"lema necunoscută: {lemma}")
                continue
            # persoana 1 = chiar forma din dictionar (ἐσθίω), chiar daca in NT nu apare exact asa
            f1 = self.d.find_form(k, "V-PAI-1S") or course.lemma_text(k)
            f3 = self.d.find_form(k, "V-PAI-3S") or self.d.find_form(k, "V-PNI-3S")
            self.verbs[k] = {"lemma": course.lemma_text(k), "ro1": v.get("ro1"), "ro3": v.get("ro3"),
                             "obj": v.get("obj"), "place": bool(v.get("place")),
                             "f1": single_accent(f1) if f1 and v.get("ro1") else None,
                             "f3": single_accent(f3) if f3 and v.get("ro3") else None,
                             "subj": set(v.get("subj") or ["person"])}
        self.kai = self.d.resolve("καί")
        self.en = self.d.resolve("ἐν")
        self.used = set()

    # --- bucati de propozitie: (cuvinte grecesti, text romanesc, explicatie)
    def np(self, k, case):
        n = self.nouns[k]
        form = {"N": n["lemma"], "A": n["acc"], "D": n["dat"]}[case]
        if not form:
            return None
        words = [form] if n["name"] else [M.ARTICLE[(case, "S", n["g"])], form]
        role = {"N": "nominativ: cine", "A": "acuzativ: pe cine / ce", "D": "dativ, după ἐν"}[case]
        return {"gr": words, "ro": n["in"] if case == "D" else n["ro"], "role": role, "key": k}

    def candidates(self, known):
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
            objs = [k for k in keys if v["obj"] in N[k]["tags"] and not N[k]["name"] and N[k]["acc"]]
            verb1 = {"gr": [v["f1"]], "ro": v["ro1"], "verb": vk} if v["f1"] else None
            verb3 = {"gr": [v["f3"]], "ro": v["ro3"], "verb": vk} if v["f3"] else None
            for o in objs:
                po = self.np(o, "A")
                if verb1:
                    add("v1", [verb1, po], f"{v['ro1']} {po['ro']}", [vk, o])
                if verb3 and self.c.learned_3sg:  # „el vede” abia dupa lectia cu persoana a 3-a
                    for s in keys:
                        if N[s]["tags"] & v["subj"] and s != o:
                            ps = self.np(s, "N")
                            add("v3", [ps, verb3, po], f"{ps['ro']} {v['ro3']} {po['ro']}", [s, vk, o])
            if verb1 and has_kai:
                for a, b in itertools.permutations(objs, 2):
                    if N[a]["ro"] == N[b]["ro"] or ("person" in N[a]["tags"]) != ("person" in N[b]["tags"]):
                        continue
                    pa, pb = self.np(a, "A"), self.np(b, "A")
                    add("v1and", [verb1, pa, {"gr": ["καί"], "ro": "și", "word": True}, pb],
                        f"{v['ro1']} {pa['ro']} și {pb['ro']}", [vk, a, b, self.kai])
        if has_en:
            places = [k for k in keys if "place" in N[k]["tags"] and N[k]["dat"] and N[k]["in"]]
            for vk, v in V.items():
                if not v["place"] or not v["f3"]:
                    continue
                verb3 = {"gr": [v["f3"]], "ro": v["ro3"], "verb": vk}
                is_be = v["lemma"] == "εἰμί"
                if not is_be and not self.c.learned_3sg:  # ἐστίν se invata separat, celelalte cu persoana a 3-a
                    continue
                subjects = [k for k in keys if N[k]["tags"] & v["subj"]
                            or (is_be and N[k]["tags"] & {"object", "food", "drink", "fish", "boat", "heaven"})]
                for s in subjects:
                    for p in places:
                        # doar ce poate fi acolo: nu „pâinea este în mare”
                        if p == s or not (N[s]["tags"] & N[p]["who"]):
                            continue
                        ps, pp = self.np(s, "N"), self.np(p, "D")
                        prep = {"gr": ["ἐν"] + pp["gr"], "ro": pp["ro"], "role": "ἐν + dativ: unde",
                                "key": p, "prep": True}
                        add("loc", [ps, verb3, prep], f"{ps['ro']} {v['ro3']} {pp['ro']}", [s, vk, p, self.en])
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
        bits = []
        for part in cand["parts"]:
            gr = " ".join(part["gr"])
            if part.get("word"):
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
        groups, i = [], 0
        for part in cand["parts"]:
            n = 2 if part.get("prep") else 1
            groups.append(tiles[i:i + n])
            i += n
        return [[t for g in order for t in g] for order in itertools.permutations(groups)]

    def item(self, r, c, text, tiles, ro_text, audio, d, noun_pool):
        why = self.why(c)
        # plăcuțe în plus: alt substantiv cunoscut, in acelasi caz, si un cuvant romanesc in plus
        others = [k for k in noun_pool if k not in c["uses"] and not self.nouns[k]["name"]]
        r.shuffle(others)
        # dupa verificare, jos: propozitia, cum se citeste si traducerea (fara „De ce?”)
        fb = {"gr": text, "pron": pronounce(text), "mean": ro_text, "audio": audio}
        if d == "gr_ro":
            ro_tokens = c["ro"].split()
            extra = [self.nouns[k]["ro"] for k in others[:2] if " " not in self.nouns[k]["ro"]]
            return {"k": "sentence", "t": "bank", "dir": "gr_ro", "ref": "", "audio": audio,
                    "q": "Tradu în română", "gr": text, "tokens": ro_tokens + extra,
                    "answers": [ro_tokens], "why": why, "fb": fb}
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

    def make(self, where, known, new, n):
        cands = self.candidates(known)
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
        progress = True
        while len(picked) < n and progress:
            progress = False
            for kind in order:
                g = groups[kind]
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
                if len(picked) >= n:
                    break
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
