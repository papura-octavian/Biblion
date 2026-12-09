"""Lectiile de ebraica: content/he/units/*.yaml -> lectii (acelasi JSON ca la greaca).

O lectie poate avea:
  letters: [בּ, ב, מ]       literele noi (cu forma finala, daca are): sunet, nume, ascultare, potrivire
  vowels: [patah, qamaț]   vocalele si semnele noi: nume din VOWELS sau RULES (ori semnul insusi)
  practice: N              N cuvinte din VT scrise doar cu ce s-a invatat (pe rand: citire, ascultare)
  vocab: [H0430, ...]      cuvinte de vocabular: sens, ascultare, scris, potrivire
  text: "gn 1:1"           versetul: fiecare cuvant citit si auzit, apoi construit din auz
  exercises: [{mc: {...}}, {read: cuvant}, {hear: cuvant}]

Un cuvant (din exercitii sau din teorie) cu o litera, o vocala sau o regula nepredata opreste build-ul.
"""
import hashlib
import random
import re
from collections import Counter

from hebrew import (DAGESH, FURTIVE, LETTER_AUDIO, LETTER_SPOKEN, LETTERS, MAPPIQ, PREFIX_RO, QAMATS_O, VOWELS,
                    graphemes, is_letter, is_point, nfc, pron_breakdown, pron_traps, pronounce, pronounce_word,
                    spelling_traps, split_prefixes, split_words, stress_like, strip_points)

# regulile care se predau ca „semne” (graphemes() le intoarce ca atare)
RULES = {"dagheș": DAGESH, "qamaț qatan": QAMATS_O, "patah furtiv": FURTIVE, "mappiq": MAPPIQ,
         "yhwh": "יהוה", "holam male": "וֹ", "kaf final cu dagheș": "ךּ"}
_VOWEL_BY_NAME = {name: sign for sign, name, _ in VOWELS}
_VOWEL_INFO = {sign: (name, sound) for sign, name, sound in VOWELS}
_LETTER = {e[0]: e for e in LETTERS}
# consoanele pe care se arata vocalele noi (cele simple intai); hataf sta pe gutturale
_SYLLABLE_CONS = ["בּ", "מ", "ל", "נ", "ד", "שׁ", "ר", "כּ", "פּ", "ת", "ק", "ס", "ז", "ג", "ט", "צ", "ב", "כ", "פ"]
_GUTTURALS = ["א", "ה", "ח", "ע"]
_HATAF = {"ֲ", "ֱ", "ֳ"}
_PREFIX_SHORT = {c: m.split(",")[0].split(" (")[0] for c, m in PREFIX_RO.items()}
_PREFIX_SHORT["d"] = "articolul"


class CompileError(Exception):
    pass


def clean(word: str) -> str:
    """Cuvantul de afisat: cu vocale, dagheș si punctele lui ש, fara accente si meteg."""
    return "".join(ch for ch in nfc(word) if not ("֑" <= ch <= "֯") and ch not in "ֽׅׄ/")


def form_audio(text: str) -> str:
    return "form_" + hashlib.sha1(nfc(text).encode("utf-8")).hexdigest()[:10] + ".ogg"


def spoken(text: str) -> str:
    """Textul pentru voce: numele lui Dumnezeu se spune „Adonai” (אֲדֹנָי)."""
    out = []
    for tok in nfc(text).split(" "):
        base = strip_points(tok)
        i = base.find("יהוה")
        if i < 0:
            out.append(tok)
            continue
        # prefixul (literele dinainte, cu semnele lor) ramane, numele devine אֲדֹנָי
        seen, cut = 0, len(tok)
        for j, ch in enumerate(tok):
            if is_letter(ch):
                if seen == i:
                    cut = j
                    break
                seen += 1
        head = tok[:cut]
        out.append(head + ("אדֹנָי" if head else "אֲדֹנָי"))
    return " ".join(out)


def _has_vowel(word):
    return any(is_point(ch) for ch in word)


# treptele din aplicatie (LessonViewModel.stage): 0 = recunosti, 1 = produci, 2 = propozitii
_STAGE2 = {"sentence", "listen_build", "pic_yesno", "pic_what", "pic_where", "pic_whither", "pic_whoami",
           "pic_whatdo", "q_who", "q_whose", "q_howmany", "q_when"}
_STAGE1 = {"ro_gr", "listen", "type", "pic_listen", "pic_article", "verb", "ending", "hear", "audio_letter"}


def rounds_to_show_all(exercises, per_round, minimum):
    """Cate runde trebuie ca fiecare exercitiu sa apara macar o data (ca roundExercises din aplicatie:
    fiecare treapta primeste o felie proportionala, alta la fiecare runda)."""
    n = len(exercises)
    if n == 0:
        return minimum
    per = max(1, min(per_round, n))
    sizes = Counter(2 if e["k"] in _STAGE2 else 1 if e["k"] in _STAGE1 else 0 for e in exercises)
    need = minimum
    for size in sizes.values():
        share = max(1, int(per * size / n + 0.5))
        need = max(need, -(-size // share))
    return need


def _name_like(word):
    """Cuvantul e numele lui Dumnezeu (יהוה) sau difera de el printr-o singura litera."""
    b = strip_points(word)
    return len(b) == 4 and sum(x != y for x, y in zip(b, "יהוה")) <= 1


def _unambiguous(f, morph):
    """Formele pe care pronuntia din vocale le citeste sigur corect.

    La verbe, qamaț inaintea unui șva mut e „a” (אָמְרוּ = amru), nu „o” ca la substantive (חָכְמָה = hohma);
    fara meteg nu le putem deosebi, deci verbele cu aceasta regula nu intra la exersare. Un dagheș in prima
    litera (alta decat בגדכפת) vine de la maqaf-ul dinainte (־נָּא) si nu are loc intr-un cuvant singur."""
    segs = [g for g in morph[1:].split("/") if g and not g.startswith("S")]
    if segs and segs[-1].startswith("V") and QAMATS_O in graphemes(f):
        return False
    head = f[:next((i for i in range(1, len(f)) if is_letter(f[i])), len(f))]
    return not (DAGESH in head and head[0] not in "בגדכפת")


class HebrewCourse:
    TEST_SIZE = 15
    TEST_PASS = 0.8

    def __init__(self, db, units, stress=None):
        """stress: cheie -> lema din lexicon cu semnul de accent (ole), pentru vocea lemelor."""
        self.db, self.units_in = db, units
        self.stress = stress or {}
        self.audio = {}          # fisier -> (text afisat, text pentru voce)
        self.vocab_order = []    # (cheie, lectia in care se preda)
        self.reviewed = {}       # de cate ori a revenit un cuvant vechi in parcursuri
        self.forms = set()       # textele care primesc pronuntie si audio in tabela form
        self.errors, self.warnings = [], []
        self.lex = {k: (clean(lem), gloss, freq) for k, lem, gloss, freq in
                    db.execute("SELECT key, lemma, gloss, freq FROM lemma")}
        self._cands = None
        self._form_key = {}
        self.used = set()

    # ------------------------------------------------------------ ajutoare
    @staticmethod
    def rng(*parts):
        return random.Random(":".join(str(p) for p in parts))

    def add_audio(self, file, text, tts=None):
        self.audio[file] = (text, tts or spoken(text))
        return file

    def word_audio(self, w):
        self.forms.add(w)
        self.candidates()
        key = self._form_key.get(w, ("", ""))[0]
        return self.add_audio(form_audio(w), w, spoken(stress_like(w, self.stress.get(key, ""))))

    def candidates(self):
        """Formele din VT, de la cea mai frecventa: (forma, cheie). Doar cele fara prefix, fara sufix,
        care nu sunt nume proprii si au sens in romana."""
        if self._cands is None:
            cnt, info = Counter(), {}
            for gr, words in self.db.execute("SELECT gr, words FROM verse ORDER BY book, chapter, verse"):
                for w, meta in zip(split_words(gr), (words or "").split(" ")):
                    key, morph, pre = (meta.split("|") + ["", ""])[:3]
                    f = clean(w)
                    self._form_key.setdefault(f, (key, pre))
                    if pre or "/S" in morph or "Np" in morph or morph.startswith("A"):
                        continue
                    cnt[f] += 1
                    info.setdefault(f, (key, morph))
            out = []
            for f, _ in cnt.most_common():
                key, morph = info[f]
                lem = self.lex.get(key)
                if lem and lem[1] and 2 <= len(strip_points(f)) <= 6 and _has_vowel(f) and _unambiguous(f, morph):
                    out.append((f, key))
            self._cands = out
        return self._cands

    def mean_of(self, f, key, pre=""):
        lem, gloss, _ = self.lex.get(key, ("", "", 0))
        parts = [_PREFIX_SHORT[c] for c in pre if c in _PREFIX_SHORT]
        word = split_prefixes(f, pre)[-1] if pre else f
        g = gloss if strip_points(word) == strip_points(lem) or not lem else f"{gloss} (formă de la {lem})"
        return " + ".join(parts + [g])

    def fb(self, f, key, pre=""):
        return {"gr": f, "pron": pronounce_word(f), "mean": self.mean_of(f, key, pre), "audio": self.word_audio(f)}

    @staticmethod
    def sound_text(sound):
        return "nu se aude" if sound == "—" else sound

    # ------------------------------------------------------------ compilare
    def compile(self):
        units, learned = [], set()
        for ui, u in enumerate(self.units_in):
            unit = {"id": u["id"], "ord": ui + 1, "title": u["title"], "subtitle": u.get("subtitle", ""),
                    "tag": u.get("tag", ""), "base_level": u.get("base_level", 0), "lessons": []}
            for li, l in enumerate(u["lessons"]):
                try:
                    unit["lessons"].append(self.compile_lesson(u, l, li, learned))
                except CompileError as e:
                    self.errors.append(str(e))
            if u.get("test", True) and unit["lessons"]:
                unit["lessons"].append(self.unit_test(u, unit["lessons"]))
            units.append(unit)
        return units, self.errors, self.warnings

    def compile_lesson(self, u, l, li, learned):
        lid = l["id"]
        letters = []
        for x in l.get("letters") or []:
            x = nfc(str(x))
            if x not in _LETTER:
                raise CompileError(f"{lid}: litera „{x}” nu e în tabelul literelor")
            letters.append(_LETTER[x])
        new = set()
        for x, fin, *_ in letters:
            new |= {x} | ({fin} if fin else set())
        vowels = []
        for v in l.get("vowels") or []:
            v = nfc(str(v))
            tok = _VOWEL_BY_NAME.get(v) or RULES.get(v) or v
            if tok not in _VOWEL_INFO and tok not in RULES.values():
                raise CompileError(f"{lid}: semnul „{v}” nu e cunoscut")
            new.add(tok)
            if tok in _VOWEL_INFO:
                vowels.append(tok)
        learned |= new
        theory = [{"title": t["title"], "body": str(t["body"]).strip()} for t in l.get("theory") or []]
        if letters:
            rows = [f"| {x}{' ' + fin if fin else ''} | {name} | {self.sound_text(s)} |" for x, fin, name, s, _ in letters]
            theory.append({"title": "Literele noi", "body": "| literă | nume | se citește |\n" + "\n".join(rows)})
        if vowels:
            rows = [f"| {v if is_letter(v[0]) else '◌' + v} | {_VOWEL_INFO[v][0]} | {_VOWEL_INFO[v][1]} |"
                    for v in vowels]
            theory.append({"title": "Semnele noi", "body": "| semn | nume | se citește |\n" + "\n".join(rows)})

        ex = []
        for e in letters:
            ex += self.letter_exercises(lid, e, learned)
        if len(letters) >= 2:
            ex.append(self.match_audio(letters))
        for v in vowels:
            ex += self.vowel_exercises(lid, v, learned)
        if l.get("practice"):
            ex += self.practice(lid, int(l["practice"]), learned, new)
        vocab = [str(k) for k in l.get("vocab") or []]
        # lectiile de cuvinte sunt un parcurs (issue 4): panou pentru fiecare cuvant nou, exercitii
        # de mai multe feluri cu el, teoria printre exercitii, cuvintele lectiilor trecute revin
        flow = (bool(vocab) and not l.get("text") and not l.get("song") and not letters
                and l.get("flow", u.get("flow", True)))
        per, match = {}, []
        if vocab and flow:
            per, match = self.vocab_exercises(lid, vocab, learned, bool(u.get("typing")), split=True)
        elif vocab:
            ex += self.vocab_exercises(lid, vocab, learned, bool(u.get("typing")))
        if l.get("text"):
            ex += self.text_exercises(lid, str(l["text"]), learned)
        if l.get("song"):
            th, sx, keys = self.song_exercises(lid, l["song"], learned, l.get("section"))
            theory += th
            ex += sx
            vocab += keys
        for item in l.get("exercises") or []:
            ex.append(self.explicit(lid, item, learned))
        if flow:
            ex = self.flow(lid, theory, vocab, per, match, ex, learned)
        if not ex:
            raise CompileError(f"{lid}: lecția nu are exerciții")
        les = {"id": lid, "unit": u["id"], "ord": li + 1, "title": l["title"], "base_level": u.get("base_level", 0),
               "theory": theory, "vocab": vocab, "exercises": ex,
               "rounds": int(l.get("rounds", u.get("rounds", 1))), "perRound": int(u.get("per_round", 12))}
        if flow:
            # parcursul se face o data, de la cap la coada, in ordinea lui
            les.update(rounds=1, perRound=len(ex), flow=True)
        if l.get("song"):
            # versurile se invata pe de-a-ntregul: destule runde ca sa apara fiecare rand
            les["rounds"] = rounds_to_show_all(ex, les["perRound"], les["rounds"])
        self.check_learned(les, learned)
        return les

    # ------------------------------------------------------------ literele
    def letter_exercises(self, lid, entry, learned):
        x, fin, name, sound, _ = entry
        aud = self.add_audio(LETTER_AUDIO[x], x, LETTER_SPOKEN[x])
        say = self.sound_text(sound)
        fb = {"gr": x + (" " + fin if fin else ""), "pron": name,
              "mean": "nu se aude" if sound == "—" else f"se citește „{sound}”", "audio": aud}
        why = (f"{x} se numește {name} și nu se aude: poartă doar vocala." if sound == "—"
               else f"{x} se numește {name} și se citește „{sound}”.")
        if fin:
            why += f" La sfârșitul cuvântului se scrie {fin}."
        r = self.rng(lid, "letter", x)
        known = [e for e in LETTERS if e[0] in learned and e[0] != x]
        rest = [e for e in LETTERS if e[0] not in learned]

        def pick(values, n=3):
            out = []
            for v in values:
                if v not in out:
                    out.append(v)
            r.shuffle(out)
            return out[:n]

        sounds = pick([self.sound_text(e[3]) for e in known + rest if self.sound_text(e[3]) != say])
        names = pick([e[2] for e in known + rest if e[2] != name])
        others = pick([e[0] for e in known if LETTER_AUDIO[e[0]] != LETTER_AUDIO[x]])
        out = [{"k": "letter", "t": "mc", "q": "Ce sunet are litera?", "gr": x, "audio": None,
                "opts": [say] + sounds, "ans": 0, "why": why, "fb": fb},
               {"k": "letter", "t": "mc", "q": "Cum se numește litera?", "gr": x, "audio": None,
                "opts": [name] + names, "ans": 0, "why": f"Litera {x} se numește {name}.", "fb": fb}]
        if others:
            out.append({"k": "audio_letter", "t": "mc", "q": "Ascultă și alege litera", "audio": aud,
                        "opts": [x] + others, "greekOpts": True, "ans": 0,
                        "why": f"Ai auzit numele literei {x}: „{name}”.", "fb": fb})
        if fin:
            out.append({"k": "letter", "t": "mc", "q": "Ce sunet are litera?", "gr": fin, "audio": None,
                        "opts": [say] + sounds, "ans": 0,
                        "why": f"{fin} e forma lui {x} ({name}) de la sfârșitul cuvântului. Se citește „{sound}”.",
                        "fb": fb})
        return out

    def match_audio(self, letters):
        pairs = [{"la": LETTER_AUDIO[x], "r": x} for x, *_ in letters[:4]]
        return {"k": "match_audio", "t": "match", "q": "Ascultă și potrivește", "pairs": pairs, "greekRight": True,
                "why": "; ".join(f"{x} se numește „{name}”" for x, _, name, *_ in letters[:4])}

    # ------------------------------------------------------------ vocalele
    def vowel_exercises(self, lid, v, learned):
        name, sound = _VOWEL_INFO[v]
        pool = _GUTTURALS if v in _HATAF else _SYLLABLE_CONS
        cons = [c for c in pool if c in learned]
        r = self.rng(lid, "vowel", v)
        out = []
        for c in cons[:2]:
            syl = nfc(c + v)
            p = pronounce_word(syl)
            cp = pronounce_word(c + "ַ")[:-1] or "nimic"
            aud = self.word_audio(syl)
            fb = {"gr": syl, "pron": p, "mean": f"{name}: „{sound}”", "audio": aud}
            wrong = []
            for vv in "aeiou":
                t = p[:-1] + vv if p and p[-1] in "aeiou" else p + vv
                if t != p and t not in wrong:
                    wrong.append(t)
            r.shuffle(wrong)
            out.append({"k": "letter", "t": "mc", "q": "Ce sunet are?", "gr": syl, "audio": None,
                        "opts": [p] + wrong[:3], "ans": 0,
                        "why": f"{syl} se citește „{p}”: {c} = {cp}, {name} = {sound}.", "fb": fb})
            # ascultare: aceeasi consoana cu alta vocala, sau alta consoana cu aceeasi vocala
            opts, sounds = [], {p}
            alts = [nfc(c + w) for w in _VOWEL_INFO if w != v and w in learned]
            alts += [nfc(c2 + v) for c2 in pool if c2 != c and c2 in learned]
            r.shuffle(alts)
            for a in alts:
                pa = pronounce_word(a)
                if pa not in sounds and graphemes(a) <= learned:
                    sounds.add(pa)
                    opts.append(a)
            if opts:
                out.append({"k": "hear", "t": "mc", "q": "Ascultă și alege", "audio": aud, "opts": [syl] + opts[:3],
                            "greekOpts": True, "ans": 0, "form": syl, "why": f"Ai auzit „{p}”, adică {syl}.",
                            "fb": fb})
        return out

    # ------------------------------------------------------------ cuvinte de exersare
    def practice(self, lid, n, learned, new):
        picked = []
        for need_new in (True, False):
            for f, key in self.candidates():
                if len(picked) == n:
                    break
                if f in self.used or any(f == p for p, _ in picked):
                    continue
                g = graphemes(f)
                if g <= learned and (not need_new or not new or g & new):
                    picked.append((f, key))
        if len(picked) < n:
            self.warnings.append(f"{lid}: doar {len(picked)} cuvinte de exersare (cerute {n})")
        self.used |= {f for f, _ in picked}
        out = []
        for i, (f, key) in enumerate(picked):
            e = (self.read_ex if i % 2 == 0 else self.hear_ex)(lid, f, key, "", learned)
            if e:
                out.append(e)
        return out

    def read_ex(self, lid, f, key, pre, learned):
        p = pronounce_word(f)
        traps = pron_traps(f, self.rng(lid, "read", f), 3)
        if not traps:
            return None
        return {"k": "read", "t": "mc", "q": "Cum se citește?", "gr": f, "audio": self.word_audio(f),
                "opts": [p] + traps, "ans": 0, "why": f"{f} se citește „{p}”: {pron_breakdown(f, ' · ')}.",
                "fb": self.fb(f, key, pre)}

    def traps(self, f, r, audible, learned, n):
        """Variante gresite scrise doar cu ce s-a invatat. Numele lui Dumnezeu nu se strica: acolo nu sunt."""
        if _name_like(f):
            return []
        return [t for t in spelling_traps(f, r, audible, 20) if graphemes(t) <= learned][:n]

    def hear_opts(self, lid, f, learned):
        r = self.rng(lid, "hear", f)
        opts = self.traps(f, r, True, learned, 3)
        sounds = {pronounce_word(f)} | {pronounce_word(t) for t in opts}
        if len(opts) < 3:
            # completeaza cu alte cuvinte reale, scrise doar cu ce s-a invatat
            more = [c for c, _ in self.candidates()[:3000] if graphemes(c) <= learned
                    and len(strip_points(c)) == len(strip_points(f))]
            r.shuffle(more)
            for c in more:
                pc = pronounce_word(c)
                if len(opts) < 3 and pc not in sounds and not (_name_like(f) and _name_like(c)):
                    sounds.add(pc)
                    opts.append(c)
                    self.word_audio(c)
        return opts

    def hear_ex(self, lid, f, key, pre, learned):
        opts = self.hear_opts(lid, f, learned)
        if not opts:
            return None
        p = pronounce_word(f)
        return {"k": "hear", "t": "mc", "q": "Ascultă și alege cuvântul", "audio": self.word_audio(f),
                "opts": [f] + opts, "greekOpts": True, "ans": 0, "form": f,
                "why": f"Ai auzit „{p}”, adică {f}: {pron_breakdown(f, ' · ')}.", "fb": self.fb(f, key, pre)}

    # ------------------------------------------------------------ vocabular
    def vocab_exercises(self, lid, keys, learned, typing, split=False, record=True):
        """Exercitiile cuvintelor noi; cu `split`, pe cuvinte ({cheie: [exercitii]}, [potriveste])."""
        out, pairs, per = [], [], {}
        r = self.rng(lid, "vocab")
        for k in keys:
            if k not in self.lex or not self.lex[k][1]:
                raise CompileError(f"{lid}: cuvântul {k} nu are sens în română (sau nu există)")
            if record:
                self.vocab_order.append((k, lid))
        known = [k for k, _ in self.vocab_order]
        frequent = [k for k, _ in sorted(self.lex.items(), key=lambda kv: -kv[1][2])[:300]]
        for k in keys:
            start = len(out)
            lem, gloss, freq = self.lex[k]
            p = pronounce_word(lem)
            aud = self.add_audio(f"lemma_{k}.ogg", lem, spoken(stress_like(lem, self.stress.get(k, ""))))
            fb = {"gr": lem, "pron": p, "mean": gloss, "audio": aud}
            glosses = []
            for k2 in known + frequent:
                g2 = self.lex.get(k2, ("", "", 0))[1]
                if g2 and g2 != gloss and g2 not in glosses and k2 != k:
                    glosses.append(g2)
            glosses = glosses[:8]
            r.shuffle(glosses)
            out.append({"k": "gr_ro", "t": "mc", "q": "Ce înseamnă?", "gr": lem, "audio": aud,
                        "opts": [gloss] + glosses[:3], "ans": 0, "lemma": k,
                        "why": f"{lem} (se citește „{p}”) înseamnă „{gloss}”. Apare de {freq} ori în Vechiul Testament.",
                        "fb": fb})
            traps = self.traps(lem, self.rng(lid, "ro_gr", k), False, learned, 2)
            others = [self.lex[k2][0] for k2 in known if k2 != k and self.lex[k2][0] != lem]
            r.shuffle(others)
            opts = [lem] + traps + others[:3 - len(traps)]
            if len(opts) >= 2:
                out.append({"k": "ro_gr", "t": "mc", "q": f"Cum se spune în ebraică „{gloss}”?",
                            "opts": opts, "greekOpts": True, "ans": 0, "lemma": k,
                            "why": f"„{gloss}” = {lem} (se citește „{p}”).", "fb": fb})
            opts = self.hear_opts(lid, lem, learned)
            if opts:
                out.append({"k": "hear", "t": "mc", "q": "Ascultă și alege cuvântul", "audio": aud,
                            "opts": [lem] + opts, "greekOpts": True, "ans": 0, "form": lem, "lemma": k,
                            "why": f"Ai auzit „{p}”, adică {lem}: {pron_breakdown(lem, ' · ')}.", "fb": fb})
            if typing:
                # numele divin: in text apare si fara holam (יְהוָה); vocea spune „Adonai”, ca אֲדֹנָי,
                # deci „Ascultă și scrie” ar avea doua raspunsuri corecte si se sare
                name = strip_points(lem) == "יהוה"
                alts = [x for x in ("יְהוָה", "יְהֹוָה") if x != lem] if name else []
                out.append({"k": "type", "t": "type", "q": f"Scrie în ebraică: „{gloss}”", "sub": "", "ans": lem,
                            "alts": alts, "why": f"Se scrie {lem} (se citește „{p}”). Înseamnă „{gloss}”.", "fb": fb})
            if typing and strip_points(lem) != "יהוה":
                out.append({"k": "listen", "t": "type", "q": "Ascultă și scrie în ebraică", "audio": aud, "ans": lem,
                            "alts": [], "why": f"Ai auzit „{p}”, care se scrie {lem}.", "fb": fb})
            pairs.append({"l": lem, "r": gloss})
            per[k] = out[start:]
        match = []
        if len(pairs) >= 2:
            match.append({"k": "match", "t": "match", "q": "Potrivește perechile", "pairs": pairs[:5],
                          "why": "; ".join(f"{p['l']} = {p['r']}" for p in pairs[:5])})
        if split:
            return per, match
        return out + match

    # ------------------------------------------------------------ lectia ca parcurs (issue 4)
    REVIEW_WORDS = 4

    def word_card(self, k):
        """Panoul care prezinta un cuvant nou: cuvantul, cum se citeste, ce inseamna, audio."""
        lem, gloss, freq = self.lex[k]
        aud = self.add_audio(f"lemma_{k}.ogg", lem, spoken(stress_like(lem, self.stress.get(k, ""))))
        return {"k": "card", "t": "card", "q": "Cuvânt nou", "gr": lem, "sub": pronounce_word(lem), "mean": gloss,
                "lemma": k, "audio": aud, "body": f"Apare de {freq} ori în Vechiul Testament."}

    def flow(self, lid, theory, vocab, per, match, other, learned):
        cards = [{"k": "card", "t": "card", "q": c["title"], "body": c["body"]} for c in theory]

        def kind(k, name):
            return [e for e in per[k] if e["k"] == name][:1]

        seq = cards[:1]
        # cuvintele noi, cate doua: panou, „ce inseamna?”, apoi auzit
        for i in range(0, len(vocab), 2):
            group = vocab[i:i + 2]
            for k in group:
                seq += [self.word_card(k)] + kind(k, "gr_ro")
            for k in group:
                seq += kind(k, "hear")
        # apoi produci: „cum se spune?”, perechile, scrisul (pe rand din memorie sau din auz)
        for k in vocab:
            seq += kind(k, "ro_gr")
        seq += match
        for j, k in enumerate(vocab):
            first, second = ("type", "listen") if j % 2 == 0 else ("listen", "type")
            seq += kind(k, first) or kind(k, second)
        seq += cards[1:] + other
        # cuvintele lectiilor trecute revin: cele repetate cel mai rar, apoi cele mai vechi
        old, seen = [], set()
        for k, l2 in self.vocab_order:
            if l2 != lid and k not in vocab and k not in seen:
                seen.add(k)
                old.append(k)
        old.sort(key=lambda k: self.reviewed.get(k, 0))
        old = old[:self.REVIEW_WORDS]
        if old:
            per_old, _ = self.vocab_exercises(lid + " r", old, learned, False, split=True, record=False)
            for j, k in enumerate(old):
                self.reviewed[k] = self.reviewed.get(k, 0) + 1
                want = ("gr_ro", "hear", "ro_gr")[j % 3]
                seq += [e for e in per_old[k] if e["k"] == want][:1] or per_old[k][:1]
        return seq

    # ------------------------------------------------------------ text
    def verse(self, ref):
        m = re.fullmatch(r"(\w+) (\d+):(\d+)", ref.strip())
        row = m and self.db.execute(
            "SELECT b.name, v.gr, v.ro, v.words FROM verse v JOIN book b ON b.id = v.book "
            "WHERE b.abbrev = ? AND v.chapter = ? AND v.verse = ?", (m.group(1), int(m.group(2)), int(m.group(3)))
        ).fetchone()
        if not row:
            raise CompileError(f"referința „{ref}” nu există")
        name, gr, ro, words = row
        metas = [(w.split("|") + ["", ""])[:3] for w in words.split(" ")]
        return m.group(1), int(m.group(2)), int(m.group(3)), f"{name} {m.group(2)}:{m.group(3)}", gr, ro, \
            [(clean(w), k, pre) for w, (k, _, pre) in zip(split_words(gr), metas)]

    def text_exercises(self, lid, ref, learned):
        ab, c, v, title, gr, ro, words = self.verse(ref)
        out = []
        for f, key, pre in words:
            for e in (self.read_ex(lid, f, key, pre, learned), self.hear_ex(lid, f, key, pre, learned)):
                if e:
                    out.append(e)
        text = clean(gr).replace("׃", "").strip()
        tts = " ".join(stress_like(f, self.stress.get(k, "")) for f, k, _ in words) + "."
        aud = self.add_audio(f"verse_{ab}_{c}_{v}.ogg", text, spoken(tts))
        tokens = [f for f, _, _ in words]
        extra = [self.lex[k][0] for k, _ in self.vocab_order if self.lex[k][0] not in tokens][:2]
        out.append({"k": "listen_build", "t": "bank", "dir": "ro_gr", "ref": title, "audio": aud,
                    "q": "Ce auzi? Construiește versetul", "gr": "", "tokens": tokens + extra, "greekTokens": True,
                    "answers": [tokens],
                    "why": "Cuvânt cu cuvânt: " + "; ".join(f"{f} = {self.mean_of(f, k, p)}" for f, k, p in words) + ".",
                    "fb": {"gr": text, "pron": pronounce(text), "mean": ro, "audio": aud}})
        return out

    # ------------------------------------------------------------ cantarile
    def song_exercises(self, lid, song, learned, section=None):
        """„Învață versurile” pentru o sectiune: cuvintele ei (cu sens), citirea si ascultarea celor
        care nu au aparut in sectiunile de dinainte ale cantarii, apoi fiecare rand al sectiunii."""
        secs = song["sections"] if section is None else [song["sections"][section]]
        before = {w["gr"] for sec in song["sections"][:section or 0] for ln in sec["lines"] for w in ln["words"]}
        words, seen = [], set()
        for sec in secs:
            for ln in sec["lines"]:
                for w in ln["words"]:
                    if not self.lex.get(w["k"], ("", "", 0))[1]:
                        raise CompileError(f"{lid}: cuvântul cântat „{w['gr']}” ({w['k'] or '?'}) nu are sens "
                                           "în română (se completează în content/he/glosses.yaml)")
                    if w["gr"] not in seen:
                        seen.add(w["gr"])
                        words.append(w)
        rows = [f"| {w['gr']} | {pronounce_word(w['gr'])} | {self.mean_of(w['gr'], w['k'], w['p'])} |" for w in words]
        theory = [{"title": "Cuvintele cântării",
                   "body": "Fiecare cuvânt din cântare, în ordinea în care se cântă.\n\n"
                           "| cuvânt | se citește | înseamnă |\n" + "\n".join(rows)}]
        known = {k for k, _ in self.vocab_order}
        keys = []
        for w in words:
            k = w["k"]
            if k and k not in known and k not in keys and k in self.lex and self.lex[k][1]:
                keys.append(k)
        ex = self.vocab_exercises(lid, keys, learned, False) if keys else []
        for w in words:
            if w["gr"] in before:
                continue
            for e in (self.read_ex(lid, w["gr"], w["k"], w["p"], learned),
                      self.hear_ex(lid, w["gr"], w["k"], w["p"], learned)):
                if e:
                    ex.append(e)
        lines, done = [ln for sec in secs for ln in sec["lines"]], set()
        pool = [w["gr"] for w in words]
        for ln in lines:
            if ln["text"] in done:
                continue
            done.add(ln["text"])
            tokens = [w["gr"] for w in ln["words"]]
            tts = " ".join(stress_like(w["gr"], self.stress.get(w["k"], "")) for w in ln["words"]) + "."
            aud = self.add_audio(ln["audio"], ln["text"], spoken(tts))
            extra = [g for g in pool if g not in tokens]
            self.rng(lid, "song", ln["text"]).shuffle(extra)
            ex.append({"k": "listen_build", "t": "bank", "dir": "ro_gr", "ref": song["ref"], "audio": aud,
                       "q": "Ce auzi? Construiește rândul", "gr": "", "tokens": tokens + extra[:2],
                       "greekTokens": True, "answers": [tokens],
                       "why": "Cuvânt cu cuvânt: " + "; ".join(
                           f"{w['gr']} = {self.mean_of(w['gr'], w['k'], w['p'])}" for w in ln["words"]) + ".",
                       "fb": {"gr": ln["text"], "pron": ln["pron"], "mean": "", "audio": aud}})
        return theory, ex, keys

    # ------------------------------------------------------------ exercitii scrise de mana
    def explicit(self, lid, item, learned):
        (kind, arg), = item.items()
        if kind in ("read", "hear"):
            f = clean(str(arg))
            self.candidates()
            key, pre = self._form_key.get(f, (None, ""))
            if key is None:
                raise CompileError(f"{lid}: „{f}” nu apare în Vechiul Testament")
            e = (self.read_ex if kind == "read" else self.hear_ex)(lid, f, key, pre, learned)
            if not e:
                raise CompileError(f"{lid}: nu am variante pentru „{f}”")
            return e
        if kind == "mc":
            opts = [str(o) for o in arg["opts"]]
            return {"k": "mc", "t": "mc", "q": arg["q"], "gr": clean(str(arg.get("gr", ""))), "sub": arg.get("sub", ""),
                    "opts": opts, "ans": int(arg.get("ans", 0)), "why": arg["why"],
                    "greekOpts": any(is_letter(ch) for o in opts for ch in o),
                    "fixedOrder": bool(arg.get("fixed", False))}
        raise CompileError(f"{lid}: exercițiul „{kind}” nu e cunoscut")

    # ------------------------------------------------------------ verificare: nimic nepredat
    def check_learned(self, les, learned):
        def words(t):
            return [w for w in split_words(str(t or ""))]

        for i, e in enumerate(les["exercises"]):
            texts = [e.get("gr"), e.get("form")]
            if e.get("greekOpts"):
                texts += e.get("opts", [])
            if e.get("greekTokens"):
                texts += e.get("tokens", [])
            texts += [p.get("l") for p in e.get("pairs", []) if isinstance(p.get("l"), str)]
            if e.get("greekRight"):
                texts += [p.get("r") for p in e.get("pairs", [])]
            for t in texts:
                for w in words(t):
                    miss = graphemes(w) - learned
                    if miss:
                        self.errors.append(f"{les['id']} ex {i + 1} ({e['k']}): „{w}” are semne nepredate încă: "
                                           + ", ".join(sorted(miss)))
        for card in les["theory"]:
            for w in words(card["body"]):
                if len(strip_points(w)) >= 2 and graphemes(w) - learned:
                    self.errors.append(f"{les['id']} teorie „{card['title']}”: „{w}” are semne nepredate încă: "
                                       + ", ".join(sorted(graphemes(w) - learned)))
            self.check_table_readings(les["id"], card)

    def check_table_readings(self, lid, card):
        """Tabelele „ebraică | se citește” spun aceeasi citire ca exercitiile (altfel lectia preda una si noteaza alta)."""
        lines = [ln.strip() for ln in card["body"].splitlines()]
        in_table = False
        for ln in lines:
            cells = [c.strip() for c in ln.strip("|").split("|")] if ln.startswith("|") else []
            if len(cells) >= 2 and cells[0] == "ebraică" and cells[1] == "se citește":
                in_table = True
                continue
            if not cells:
                in_table = False
                continue
            if in_table and any(is_letter(ch) for ch in cells[0]):
                want = pronounce(clean(cells[0]))
                if cells[1].lower() != want.lower():
                    self.errors.append(f"{lid} teorie „{card['title']}”: „{cells[0]}” se citește „{want}” "
                                       f"în exerciții, nu „{cells[1]}”")

    # ------------------------------------------------------------ test final
    def unit_test(self, u, lessons):
        """Testul final al unitatii: exercitii din toate lectiile ei; trecut cu 80%."""
        import copy
        r = self.rng(u["id"], "test")
        pools = [[e for e in l["exercises"] if e["k"] not in ("mc", "card")]
                 or [e for e in l["exercises"] if e["k"] != "card"] for l in lessons]
        pools = [p[:] for p in pools if p]
        for p in pools:
            r.shuffle(p)
        picked, typed, seen = [], set(), set()
        while len(picked) < self.TEST_SIZE and any(pools):
            for p in pools:
                if p and len(picked) < self.TEST_SIZE:
                    e = p.pop()
                    if e.get("t") == "type":
                        if strip_points(e["ans"]) in typed:
                            continue
                        typed.add(strip_points(e["ans"]))
                    sig = (e["k"], e.get("gr"), e.get("lemma"), e.get("audio"), e.get("q"))
                    if sig in seen:
                        continue
                    seen.add(sig)
                    picked.append(copy.deepcopy(e))
        for e in picked:
            e.pop("mean", None)
        return {"id": u["id"] + "_test", "unit": u["id"], "ord": len(lessons) + 1, "title": "Test final",
                "base_level": u.get("base_level", 0), "theory": [], "vocab": [], "exercises": picked,
                "rounds": 1, "perRound": len(picked), "test": True, "pass": self.TEST_PASS}
