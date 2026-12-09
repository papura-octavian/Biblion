"""Compileaza lectiile din content/units/*.yaml in exercitii concrete.

Fiecare exercitiu din YAML e un dictionar cu o singura cheie (tipul), de ex.
    - letter: β              # litera -> sunet
    - audio_letter: β        # asculti -> alegi litera
    - read: θεός             # cum se citeste cuvantul (alegere multipla)
    - gr_ro: λόγος           # cuvant grec -> sens romanesc
    - ro_gr: λόγος           # sens romanesc -> cuvant grec
    - match: [λόγος, θεός]   # potrivire perechi grec - roman
    - match_audio: [α, β]    # potrivire audio - litera/cuvant
    - article: λόγος         # articolul la nominativ (sau {form: λόγου})
    - parse: λόγου           # caz + numar (sau {form, ask: case|gender|number|cgn})
    - ending: {form: λόγου, stem: λόγ, options: [ος, ου, ῳ, ον]}
    - verb: λέγει            # persoana + numarul
    - type: λόγος            # tastare in greaca dupa sens
    - listen: λόγος          # asculta si scrie
    - sentence: {gr: ..., ref: jo 1:1, ro: [...], extra: [...]}   # banca de cuvinte
    - mc: {q: ..., options: [...], answer: ..., why: ...}          # intrebare libera
    - yesno: 4               # „βλέπω τὸν …;” cu o poza -> ναί / οὔ (intrebarea unitatii „Da sau nu?”)
    - what: 4                # „τί ἐστιν;” cu o poza -> „λίθος ἐστίν.” („Ce este asta?”)
    - where: 4               # „ποῦ ἐστιν ὁ ἄρτος;” cu poza unui loc -> „ἐν τῷ οἴκῳ” („Unde?”)
    - review: 8              # recapitulare: cuvintele unitatii de pana acum, amestecate
Orice exercitiu accepta `why:` (explicatie scrisa de mana pentru "De ce?").
Explicatiile automate se construiesc din codurile morfologice Nestle1904.
"""
import glob
import hashlib
import os
import random
import re
import zlib

import yaml

import morph as M
import traps as T
from greek import bare, nfc, pronounce, pronounce_word, pron_breakdown, pron_rules, is_greek_word, strip_punct, split_words
from sentences import accent_sentence, NUM_RO
PIDX_RO = {("1", "S"): 0, ("2", "S"): 1, ("3", "S"): 2, ("1", "P"): 3, ("2", "P"): 4, ("3", "P"): 5}

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTENT = os.path.join(ROOT, "content")

# --------------------------------------------------------------- alfabetul
# litera mica, majuscula, numele grecesc (politonic, pentru audio), sunetul erasmic, nota.
# Numele citit (ex. „álfa”) se calculeaza din numele grecesc cu pronuntia erasmica.
LETTERS = [
    ("α", "Α", "ἄλφα", "a", "Ca a din română."),
    ("β", "Β", "βῆτα", "b", "Ca b din română."),
    ("γ", "Γ", "γάμμα", "g", "Mereu g, ca în „gară”, și înainte de e, i: γῆ = gḗ. Înainte de γ, κ, χ, ξ se citește n: ἄγγελος = ángelos."),
    ("δ", "Δ", "δέλτα", "d", "Ca d din română."),
    ("ε", "Ε", "ἔψιλον", "e", "Un e scurt."),
    ("ζ", "Ζ", "ζῆτα", "z", "Ca z din română."),
    ("η", "Η", "ἦτα", "ē", "Arată ca un n, dar e vocala ē: un e lung."),
    ("θ", "Θ", "θῆτα", "th", "Ca „th” din englezescul „think”: vârful limbii între dinți, fără voce."),
    ("ι", "Ι", "ἰῶτα", "i", "Ca i din română."),
    ("κ", "Κ", "κάππα", "k", "Ca k (c din „cal”)."),
    ("λ", "Λ", "λάμβδα", "l", "Ca l din română."),
    ("μ", "Μ", "μῦ", "m", "Ca m din română."),
    ("ν", "Ν", "νῦ", "n", "Arată ca un v, dar se citește n."),
    ("ξ", "Ξ", "ξῖ", "x", "Ca x din „taxi” (cs)."),
    ("ο", "Ο", "ὄμικρον", "o", "Un o scurt (numele înseamnă „o mic”)."),
    ("π", "Π", "πῖ", "p", "Ca p din română."),
    ("ρ", "Ρ", "ῥῶ", "r", "Arată ca un p, dar se citește r."),
    ("σ", "Σ", "σίγμα", "s", "Mereu s. Are trei forme: σ în interiorul cuvântului, ς la sfârșit, Σ majusculă."),
    ("τ", "Τ", "ταῦ", "t", "Ca t din română."),
    ("υ", "Υ", "ὔψιλον", "ü", "Arată ca un u sau un y, dar se citește ü, ca în germană („über”): buzele rotunde ca la u, limba ca la i."),
    ("φ", "Φ", "φῖ", "f", "Ca f din română."),
    ("χ", "Χ", "χῖ", "h", "Un h aspru, ca în „hrană”. Arată ca un x, dar nu e x!"),
    ("ψ", "Ψ", "ψῖ", "ps", "Două sunete într-o literă: ps."),
    ("ω", "Ω", "ὠμέγα", "ō", "Arată ca un w, dar e vocala ō: un o lung (numele înseamnă „o mare”)."),
]
LETTERS = [(lo, up, name, pronounce_word(name), snd, note) for lo, up, name, snd, note in LETTERS]
LETTER = {l[0]: l for l in LETTERS}
LETTER["ς"] = ("ς", "Σ", "σίγμα", "sígma", "s", "Forma lui σ la sfârșit de cuvânt.")
UPPER = {l[1]: l for l in LETTERS}
LETTER_LATIN = {
    "α": "alpha", "β": "beta", "γ": "gamma", "δ": "delta", "ε": "epsilon", "ζ": "zeta", "η": "eta",
    "θ": "theta", "ι": "iota", "κ": "kappa", "λ": "lambda", "μ": "mu", "ν": "nu", "ξ": "xi",
    "ο": "omicron", "π": "pi", "ρ": "rho", "σ": "sigma", "ς": "sigma", "τ": "tau", "υ": "upsilon",
    "φ": "phi", "χ": "chi", "ψ": "psi", "ω": "omega",
}
# combinatii (diftongi, grupuri): text -> (sunet, nota, cuvant-exemplu pentru audio)
COMBOS = {
    "αι": ("ai", "αι e diftong: se citește ai, într-o singură silabă. καί = kái („și”).", "καί"),
    "ει": ("ei", "ει se citește ei: εἰμί = eimí („eu sunt”).", "εἰμί"),
    "οι": ("oi", "οι se citește oi: οἶκος = óikos („casă”).", "οἶκος"),
    "υι": ("üi", "υι se citește üi: υἱός = hüiós („fiu”).", "υἱός"),
    "ου": ("u", "ου se citește u: οὐρανός = uranós („cer”).", "οὐρανός"),
    "αυ": ("au", "αυ se citește au: αὐτός = autós („el”).", "αὐτός"),
    "ευ": ("eu", "ευ se citește eu: εὐαγγέλιον = euangélion („evanghelie”).", "εὐαγγέλιον"),
    "γγ": ("ng", "γγ se citește ng: ἄγγελος = ángelos („înger”).", "ἄγγελος"),
    "γκ": ("nk", "γκ se citește nk: ἀνάγκη = anánkē („nevoie”).", "ἀνάγκη"),
    "γχ": ("nh", "γχ se citește nh: ἐλέγχει = elénhei („mustră”).", "ἐλέγχει"),
    "γξ": ("nx", "γξ se citește nx: σάλπιγξ = sálpinx („trâmbiță”).", "σάλπιγξ"),
}
LETTER_AUDIO = {l[0]: f"letter_{LETTER_LATIN[l[0]]}.ogg" for l in LETTERS}


def combo_audio(c):
    return "combo_" + "".join(LETTER_LATIN[x][:2] for x in c) + ".ogg"


GEN_RO = {"M": "masculin", "F": "feminin", "N": "neutru"}
CASES = ["N", "G", "D", "A"]
PRON_RO = {("1", "S"): "eu", ("2", "S"): "tu", ("3", "S"): "el / ea", ("1", "P"): "noi",
           ("2", "P"): "voi", ("3", "P"): "ei / ele"}
PERS_RO = {"1": "persoana 1", "2": "persoana a 2-a", "3": "persoana a 3-a"}

# terminatiile declinarilor 1 si 2 (pentru indiciile din "De ce?")
DECL = {
    "2": {("N", "S"): "ος", ("G", "S"): "ου", ("D", "S"): "ῳ", ("A", "S"): "ον", ("V", "S"): "ε",
          ("N", "P"): "οι", ("G", "P"): "ων", ("D", "P"): "οις", ("A", "P"): "ους"},
    "2n": {("N", "S"): "ον", ("G", "S"): "ου", ("D", "S"): "ῳ", ("A", "S"): "ον",
           ("N", "P"): "α", ("G", "P"): "ων", ("D", "P"): "οις", ("A", "P"): "α"},
    "1h": {("N", "S"): "η", ("G", "S"): "ης", ("D", "S"): "ῃ", ("A", "S"): "ην",
           ("N", "P"): "αι", ("G", "P"): "ων", ("D", "P"): "αις", ("A", "P"): "ας"},
    "1a": {("N", "S"): "α", ("G", "S"): "ας", ("D", "S"): "ᾳ", ("A", "S"): "αν",
           ("N", "P"): "αι", ("G", "P"): "ων", ("D", "P"): "αις", ("A", "P"): "ας"},
    "1ai": {("N", "S"): "α", ("G", "S"): "ης", ("D", "S"): "ῃ", ("A", "S"): "αν",
            ("N", "P"): "αι", ("G", "P"): "ων", ("D", "P"): "αις", ("A", "P"): "ας"},
    "1m": {("N", "S"): "ης", ("G", "S"): "ου", ("D", "S"): "ῃ", ("A", "S"): "ην", ("V", "S"): "α",
           ("N", "P"): "αι", ("G", "P"): "ων", ("D", "P"): "αις", ("A", "P"): "ας"},
}
DECL_NAME = {"2": "declinarea a 2-a, ca λόγος", "2n": "declinarea a 2-a neutră, ca ἔργον",
             "1h": "declinarea 1, ca γραφή", "1a": "declinarea 1, ca ἡμέρα",
             "1ai": "declinarea 1, ca δόξα", "1m": "declinarea 1 masculină, ca προφήτης"}
THIRD_DECL = {"G1135"}  # γυνή arata ca decl. 1, dar e decl. a 3-a (γυναικός)
# terminatiile prezentului (fara accente): intai cele lungi (ποιοῦμεν nu e „-ομεν”)
VERB_END = [("ουσιν", "3", "P"), ("ωσιν", "3", "P"), ("ουσι", "3", "P"), ("ονται", "3", "P"),
            ("ουμεν", "1", "P"), ("ωμεν", "1", "P"), ("ομεθα", "1", "P"), ("ομεν", "1", "P"),
            ("ειτε", "2", "P"), ("εσθε", "2", "P"), ("ατε", "2", "P"), ("ετε", "2", "P"),
            ("εται", "3", "S"), ("ομαι", "1", "S"), ("εις", "2", "S"), ("ει", "3", "S"), ("ω", "1", "S")]
CASE_USE = {"N": "nominativul arată subiectul („cine?”)",
            "G": "genitivul arată posesia („al cui?”), ca „al cuvântului”",
            "D": "dativul arată cui i se dă ceva sau locul/mijlocul („cui?”, „în ce?”)",
            "A": "acuzativul arată complementul direct („pe cine?”) și direcția după unele prepoziții",
            "V": "vocativul e cazul chemării („Doamne!”)"}


def audio_word(form):
    return "form_" + hashlib.sha1(nfc(form).encode("utf-8")).hexdigest()[:10] + ".ogg"


def audio_lemma(key):
    return f"lemma_{key}.ogg"


def bare_f(s):
    """bare() dar cu sigma finala pastrata (pentru comparatii de terminatii)."""
    b = bare(s)
    return b[:-1] + "ς" if b.endswith("σ") else b


def grave_to_acute(s):
    import unicodedata
    return nfc(unicodedata.normalize("NFD", s).replace("̀", "́"))


def before_word(art):
    """Articolul inaintea unui cuvant: accentul ascutit devine grav (τό → τὸ ὕδωρ, τήν → τὴν)."""
    import unicodedata
    return nfc(unicodedata.normalize("NFD", art).replace("́", "̀"))



def tile_word(token):
    """Un cuvant din text pentru o placuta: fara punctuatie, dar cu apostroful elidarii (δι’)."""
    w = strip_punct(token)
    end = token.rstrip(".,;·:!?»”)]")
    return w + "’" if w and end.endswith(("’", "ʼ")) and not w.endswith("’") else w

class CompileError(Exception):
    pass


class Course:
    def __init__(self, data):
        self.d = data
        self.units = []
        self.errors = []
        self.warnings = []
        self.audio = {}          # fisier -> text grecesc (pentru pipeline-ul audio)
        self.vocab_order = []    # (cheie, lectie)
        self.reviewed = {}       # de cate ori a revenit un cuvant vechi in parcursuri
        self.overrides = {}
        self.notes = {}
        self.words_used = []     # (lectie, forma) pentru validare
        # ce stie utilizatorul pana la lectia curenta (pentru alegerea cuvintelor de exersare)
        self.learned_letters = set()
        self.learned_combos = set()
        self.learned_rough = False
        self.learned_iota = False
        self.learned_article = False  # ὁ, ἡ, τό predate toate trei
        self.learned_3sg = False      # persoana a 3-a (βλέπει, ἐσθίει): de aici propozitii „omul vede ...”
        # gramatica predata pana acum (cheia `teaches:` din lectii): plural, persons, dative, genitive, adjectives
        self.learned = set()
        self._asked = set()           # intrebarile cu poze deja puse in lectia curenta (fara dubluri)
        self.text_lessons = set()     # lectii cu un pasaj biblic: cuvintele lui sunt explicate in tabel
        self._bare_index = None
        self.practice_used = set()
        self._sentences = None
        self._form_freq = None
        # pozele alese (tools/images/generate.py --apply): app/src/main/assets/img/<cheie>.webp
        img_dir = os.path.join(ROOT, "app", "src", "main", "assets", "img")
        self.images = {f[:-5] for f in os.listdir(img_dir) if f.endswith(".webp")} if os.path.isdir(img_dir) else set()
        ov = os.path.join(CONTENT, "glosses.yaml")
        if os.path.exists(ov):
            self.overrides = {nfc(k): v for k, v in (yaml.safe_load(open(ov, encoding="utf-8")) or {}).items()}
        self._people, self._shows = self._load_overlap()

    # ------------------------------------------------------------ utilitare
    def err(self, where, msg):
        self.errors.append(f"{where}: {msg}")

    def gloss(self, key):
        e = self.d.lex(key)
        if key in self.overrides:
            return self.overrides[key]
        if e and e["lemma"] in self.overrides:
            return self.overrides[e["lemma"]]
        return (e["ro"] if e else "") or ""

    def lemma_text(self, key):
        return self.d.lex(key)["lemma"]

    def need_lemma(self, where, word):
        key = self.d.resolve(word)
        if not key:
            raise CompileError(f"{where}: lema „{word}” nu există în lexicon")
        if not self.gloss(key):
            self.err(where, f"lema {key} {word} nu are sens în română (adaugă în content/glosses.yaml)")
        return key

    def add_audio(self, fname, text):
        # vocea nu poate pronunta curat o vocala singura (ὁ, ἡ, ἤ, ὃ): fara audio
        if len(bare(text)) <= 1:
            return None
        self.audio.setdefault(fname, text)
        return fname

    def word_audio(self, form):
        return self.add_audio(audio_word(form), form)

    def lemma_audio(self, key):
        return self.add_audio(audio_lemma(key), self.lemma_text(key))

    def check_word(self, where, form, allow):
        """Fiecare cuvant grecesc din lectii trebuie sa existe in date."""
        if form.strip().startswith("-"):
            return  # terminatie
        w = strip_punct(form)
        if not w or not is_greek_word(w):
            return
        if w in allow or bare(w) in {bare(a) for a in allow}:
            return
        if self.d.attested(w) or self.d.lemma_by_text.get(w) or self.d.attested(w.lower()):
            return
        if not hasattr(self, "_acute"):
            self._acute = {grave_to_acute(f).lower() for f in self.d.forms}
        if grave_to_acute(w).lower() in self._acute:
            return
        if w in LETTER or w in UPPER or w in COMBOS or len(bare(w)) <= 2:
            return
        self.err(where, f"cuvântul „{w}” nu apare în NT (Nestle1904) și nici ca lemă în lexicon; "
                        f"dacă e o formă de paradigmă, adaug-o la `allow:`")

    def dict_entry(self, key):
        """ex. 'λόγος, -ου, ὁ' (genitivul din formele atestate)."""
        lem = self.lemma_text(key)
        g = self.d.gender(key)
        art = M.ARTICLE.get(("N", "S", g), "")
        gen = None
        for gg in ("M", "F", "N"):
            gen = gen or self.d.find_form(key, f"N-GS{gg}")
        if not gen:
            return f"{lem}, {art}".strip(", ")
        b = bare_f(gen)
        end = next((e for e in ["εως", "ους", "ου", "ης", "ας", "ος", "ως"] if b.endswith(e)), b[-2:])
        return f"{lem}, -{end}, {art}"

    def decl_type(self, key):
        if key in THIRD_DECL:
            return "3"
        b = bare_f(self.lemma_text(key))
        g = self.d.gender(key)
        if b.endswith("ος") and g in ("M", "F"):
            return "2"
        if b.endswith("ον") and g == "N":
            return "2n"
        if b.endswith("η") and g == "F":
            return "1h"
        if b.endswith("α") and g == "F":
            return "1a" if b[-2:-1] in ("ε", "ι", "ρ") else "1ai"
        if b.endswith("ης") and g == "M":
            return "1m"
        return "3"

    def ending_hint(self, key, d):
        dt = self.decl_type(key)
        c, n = d.get("case"), d.get("number")
        if dt == "3":
            return ("Este un substantiv de declinarea a 3-a (o vei învăța mai târziu): "
                    "aici te ajută articolul din fața lui.")
        end = DECL[dt].get((c, n))
        if not end:
            return ""
        txt = f"Terminația -{end} la {DECL_NAME[dt]} = {M.CASE[c]} {M.NUM[n]}."
        if dt == "2n" and c in ("N", "A"):
            txt += " La neutru, nominativul și acuzativul arată la fel; rolul din propoziție decide."
        if (c, n) in (("G", "S"), ("A", "P")) and dt in ("1h", "1a", "1ai"):
            txt += " Atenție: aceeași terminație poate fi genitiv singular sau acuzativ plural; articolul (τῆς / τάς) lămurește."
        return txt

    def rng(self, *seed):
        return random.Random(zlib.crc32("|".join(map(str, seed)).encode("utf-8")))

    @staticmethod
    def _gwords(g):
        # fara semne („cât? câți?” are aceleasi cuvinte ca „cât, câți”); „care” conteaza (ὅς / ὅστις)
        # cuvintele mici care conteaza: „că” (ὅτι / γάρ), „în” (ἐν / εἰς), „cu” (μετά / σύν), „nu”, „și”, „ce”
        return {w for w in re.findall(r"[\w-]+", g.lower())
                if (len(w) >= 3 or w in ("că", "ce", "cu", "în", "nu", "și")) and w not in ("din", "pentru")}

    def pick_gloss(self, r, pool, answer, k):
        aw = self._gwords(answer)
        pool = [p for p in pool if not (self._gwords(p) & aw)]
        return self.pick(r, pool, {answer}, k)

    # ------------------------------------------------------------ ce s-a invatat pana acum
    def learned_keys(self):
        """Lemele predate pana acum (inclusiv in lectia care se compileaza), in ordinea predarii."""
        return list(dict.fromkeys(k for k, _ in self.vocab_order))

    def option_keys(self):
        """De unde se iau variantele gresite: doar din cuvintele deja invatate, ca sa nu poti
        ghici prin eliminare. In blocul de citire (inca niciun cuvant invatat) vin din tot cursul:
        acolo cuvintele sunt doar de citit, nu de inteles."""
        return self.learned_keys() or self.all_vocab

    def knows(self, *words):
        """Toate cuvintele (leme grecesti) au fost deja predate?"""
        learned = set(self.learned_keys())
        return all(self.d.resolve(w) in learned for w in words)

    def pick(self, r, pool, exclude, k):
        pool = [p for p in dict.fromkeys(pool) if p not in exclude and p]
        r.shuffle(pool)
        return pool[:k]

    def with_traps(self, r, answer, traps, pool, k=3, n=2):
        """Raspunsul + pana la n capcane (variante care seamana, vezi traps.py) + restul la intamplare.
        Nicio varianta nu e acelasi cuvant cu alte semne deasupra (accent, spirit): din auz sau
        dintr-o privire asa ceva e mult prea greu. Capcanele sunt doar pe litere."""
        key = T.marks_off(answer)
        chosen = [t for t in dict.fromkeys(traps) if t and t != answer and T.marks_off(t) != key][:n]
        keys = {key, *(T.marks_off(t) for t in chosen)}
        pool = [p for p in dict.fromkeys(pool) if p and T.marks_off(p) not in keys]
        out = [answer] + chosen
        for p in self.pick(r, pool, set(out), len(pool)):
            if len(out) > k:
                break
            if T.marks_off(p) not in keys:  # nici doua variante gresite care difera doar prin semne
                keys.add(T.marks_off(p))
                out.append(p)
        return out

    def spelling_traps(self, r, word, audible=False, n=2):
        tr = T.spelling_traps(word, audible)[:4]
        return r.sample(tr, min(n, len(tr)))

    def look_alike_glosses(self, r, key, pool_keys):
        """Sensul unui cuvant care se scrie asemanator (λόγος / λαός), ca sa nu ghicesti dupa forma."""
        import difflib
        b = bare(self.lemma_text(key))
        aw = self._gwords(self.gloss(key))
        sim = []
        for k in dict.fromkeys(pool_keys):
            if k == key or not self.gloss(k) or self._gwords(self.gloss(k)) & aw:
                continue
            ratio = difflib.SequenceMatcher(None, b, bare(self.lemma_text(k))).ratio()
            if ratio >= 0.5:
                sim.append((ratio, k))
        sim.sort(reverse=True)
        return [self.gloss(k) for _, k in sim[:3]][:1] if sim else []

    def morph_of(self, where, form, lemma_hint=None, code=None, finite=False):
        """(lema, cod) pentru o forma; verifica ca forma exista in NT cu acel cod."""
        form = strip_punct(form)
        key = self.d.resolve(lemma_hint) if lemma_hint else None
        att = self.d.attested(form, key)
        if code:
            code = M.clean(code)
            att = [a for a in att if a[1] == code]
        if not att:
            raise CompileError(f"{where}: forma „{form}”" + (f" cu codul {code}" if code else "") +
                               " nu apare în Nestle1904")
        # vocativul doar daca e cerut explicit (nu are articol)
        non_voc = [a for a in att if M.parse(a[1]).get("case") != "V"]
        att = non_voc or att
        if finite:
            att = [a for a in att if "person" in M.parse(a[1])] or att
        return att[0]

    # ------------------------------------------------------------ incarcare
    def load(self):
        files = sorted(glob.glob(os.path.join(CONTENT, "units", "*.yaml")))
        raw = [yaml.safe_load(open(f, encoding="utf-8")) for f in files]
        # vocabularul intregului curs (pentru distractori)
        self.all_vocab = []
        for u in raw:
            for l in u["lessons"]:
                for w in l.get("vocab", []) or []:
                    k = self.d.resolve(str(w))
                    if k:
                        self.all_vocab.append(k)
        notes = os.path.join(CONTENT, "reader-notes.yaml")
        if os.path.exists(notes):
            self.notes = yaml.safe_load(open(notes, encoding="utf-8")) or {}
        for ui, u in enumerate(raw):
            unit = {"id": u["id"], "ord": ui + 1, "title": u["title"], "subtitle": u.get("subtitle", ""),
                    "tag": u.get("tag", ""), "base_level": u.get("base_level", 0), "lessons": [],
                    # unitatile refacute: un cuvant neinvatat opreste build-ul (la celelalte, doar avertisment)
                    "strict": bool(u.get("strict_words"))}
            for li, l in enumerate(u["lessons"]):
                where = l["id"]
                try:
                    unit["lessons"].append(self.compile_lesson(u, l, li))
                except CompileError as e:
                    self.errors.append(str(e))
            if u.get("test", True) and unit["lessons"]:
                unit["lessons"].append(self.unit_test(u, unit["lessons"]))
            self.units.append(unit)
        self.check_known_words()
        return self

    # ------------------------------------------------------------ niciun cuvant neinvatat
    def _lemmas_of(self, word):
        """Lemele posibile ale unei forme (dupa litere, fara semne). Gol = nu e un cuvant din NT
        (ex. o capcana scrisa gresit), deci nu are ce sa verifice."""
        if self._bare_index is None:
            from collections import defaultdict
            idx = defaultdict(set)
            for f, uses in self.d.forms.items():
                for (lem, _mc) in uses:
                    idx[bare(f)].add(lem)
            for txt, ks in self.d.lemma_by_text.items():
                idx[bare(txt)].update(ks)
            # formele facute dupa tipar de generatorul de propozitii (καλῶ nu apare in NT, iar fara
            # semne s-ar confunda cu καλῷ, de la καλός)
            sm = self.sentence_maker()
            for k, v in list(sm.verbs.items()) + list(sm.nouns.items()):
                for f in v["forms"].values():
                    if f:
                        idx[bare(f)].add(k)
            self._bare_index = idx
        return self._bare_index.get(bare(strip_punct(word)), set())

    @staticmethod
    def _letter_trap(option, answer):
        """Varianta e raspunsul cu o singura litera schimbata (capcana pe litere, ex. δή langa δέ)?
        Chiar daca din intamplare e si un cuvant adevarat, acolo e ca sa verifice literele."""
        a, b = bare(strip_punct(option)), bare(strip_punct(answer))
        return bool(b) and a != b and len(a) == len(b) and sum(x != y for x, y in zip(a, b)) == 1

    def check_known_words(self):
        """Exercitiile nu au voie sa foloseasca un cuvant grecesc pe care nu l-ai invatat inca
        (ca βλέπω inainte de lectia lui). Scutite: blocul de citire (acolo cuvintele sunt doar de
        citit), lectiile cu pasaje biblice (au tabelul cuvant cu cuvant) si capcanele (nu sunt cuvinte)."""
        always = {self.d.resolve("ὁ")}  # articolul sta langa fiecare substantiv, de la primul cuvant
        known = set()
        for unit in self.units:
            for les in unit["lessons"]:
                if les.get("test"):
                    continue
                known |= set(les.get("vocab") or [])
                if unit["tag"] == "Citirea" or les["id"] in self.text_lessons:
                    continue
                for i, e in enumerate(les["exercises"]):
                    texts = [e.get("gr") or "", e.get("q") or "", e.get("sub") or "", e.get("form") or ""]
                    if e.get("greekTokens"):
                        texts += e.get("tokens") or []
                    if e.get("greekOpts") and e["k"] != "ending":  # terminatiile (-ου, -ος) nu sunt cuvinte
                        opts = e.get("opts") or []
                        ans = opts[e["ans"]] if isinstance(e.get("ans"), int) and e["ans"] < len(opts) else ""
                        texts += [o for o in opts if not self._letter_trap(o, ans)]
                    texts += [p.get("label") or "" for p in e.get("pics") or []]
                    texts += [p.get("l") or "" for p in e.get("pairs") or [] if isinstance(p.get("l"), str)]
                    bad = []
                    for t in texts:
                        for w in split_words(str(t)):
                            w = strip_punct(w)
                            if not w or not is_greek_word(w) or len(bare(w)) < 2:
                                continue
                            keys = self._lemmas_of(w)
                            if keys and not (keys & known) and not (keys & always) and w not in bad:
                                bad.append(w)
                    if bad:
                        msg = f"{les['id']} ex {i + 1} ({e['k']}): cuvinte neînvățate încă: " + ", ".join(bad)
                        (self.errors if unit["strict"] else self.warnings).append(msg)

    # ------------------------------------------------------------ test final
    TEST_SIZE = 15
    TEST_PASS = 0.8

    def unit_test(self, u, lessons):
        """Testul final al unitatii: exercitii luate din toate lectiile ei, fara ajutor
        (sensul nu se arata inainte de raspuns). Trecut cu 80% => unitatea e „stapanita”."""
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
                    if e.get("t") == "type":  # nici in test nu scrii de doua ori acelasi cuvant
                        if bare(e["ans"]) in typed:
                            continue
                        typed.add(bare(e["ans"]))
                    # nici aceeasi intrebare de doua ori (ex. „τί ἐστιν;” cu aceeasi poza din doua lectii)
                    sig = (e["k"], e.get("gr"), e.get("img"), e.get("lemma"), e.get("audio") if e["k"] == "pic_listen" else None)
                    if sig in seen and (e.get("gr") or e.get("img") or e.get("lemma")):
                        continue
                    seen.add(sig)
                    picked.append(copy.deepcopy(e))
        for e in picked:
            e.pop("mean", None)
        return {"id": u["id"] + "_test", "unit": u["id"], "ord": len(lessons) + 1, "title": "Test final",
                "base_level": u.get("base_level", 0), "theory": [], "vocab": [], "exercises": picked,
                "rounds": 1, "perRound": len(picked), "test": True, "pass": self.TEST_PASS}

    # ------------------------------------------------------------ texte: generare automata
    def parse_ref(self, ref):
        m = re.match(r"(\w+) (\d+):(\d+)(?:-(\d+))?$", ref.strip())
        if not m:
            raise CompileError(f"referință invalidă: {ref}")
        a = int(m.group(3))
        b = int(m.group(4) or a)
        return m.group(1), int(m.group(2)), list(range(a, b + 1))

    def book_name(self, ab):
        return next(name for b, name, _ in self.d.books if b == ab)

    def text_lesson(self, where, ref, l):
        """Teoria si exercitiile pentru un pasaj: textul, pronuntia, Cornilescu, tabelul
        cuvant cu cuvant (cu analiza din Nestle1904) si exercitii pe cuvintele lui."""
        ab, ch, vs = self.parse_ref(ref)
        cards, words = [], []
        name = self.book_name(ab)
        title = f"{name} {ch}:{vs[0]}" + (f"-{vs[-1]}" if len(vs) > 1 else "")
        gr_lines, ro_lines, pr_lines = [], [], []
        for v in vs:
            gr, ro, ws = self.d.verse(ab, ch, v)
            gr_lines.append(f"**{v}** {gr}")
            pr_lines.append(f"**{v}** " + " ".join(pronounce_word(f) for f, _, _ in ws))
            ro_lines.append(f"**{v}** {ro}")
            words += ws
        cards.append({"title": title, "body": "\n\n".join(gr_lines) + "\n\n> " + " ".join(ro_lines) + " (Cornilescu)"})
        cards.append({"title": "Cum se citește", "body": "\n\n".join(pr_lines)})
        rows, seen = [], set()
        for f, k, c in words:
            key = (bare(f), c)
            if key in seen:
                continue
            seen.add(key)
            rows.append(f"| {f} | {self.gloss(k) or '–'} | {M.describe(c)} |")
        cards.append({"title": "Cuvânt cu cuvânt", "body": "| cuvânt | înseamnă | analiză |\n" + "\n".join(rows)})
        # exercitii: sensul formelor, cazul substantivelor, persoana verbelor la prezent
        ex, used = [], set()
        r = self.rng(where, "text")
        for f, k, c in words:
            f = grave_to_acute(f)
            if bare(f) in used or len(bare(f)) < 2 or not self.gloss(k):
                continue
            used.add(bare(f))
            d = M.parse(c)
            try:
                if d["pos"] == "N" and "case" in d and d.get("case") != "V":
                    ex.append(self.ex_parse(f"{where} {f}", {"form": f, "code": c}, set(), l, None))
                elif d["pos"] == "V" and M.taught(c) and "person" in d:
                    ex.append(self.ex_verb(f"{where} {f}", {"form": f, "code": c}, set(), l, None))
                elif d["pos"] not in ("T",):
                    ex.append(self.ex_form_meaning(f"{where} {f}", f, k))
            except CompileError:
                continue
        ex += self.text_listen(where, ab, ch, vs)
        return cards, ex

    def text_listen(self, where, ab, ch, vs, n=3):
        """„Ce auzi?” cu bucati din text: un verset scurt intreg sau o parte de propozitie (3-8 cuvinte)."""
        out = []
        for v in vs:
            gr, ro, _ = self.d.verse(ab, ch, v)
            parts = [gr] if len(split_words(gr)) <= 8 else re.findall(r"[^,·.;]+[,·.;]?", gr)
            for part in parts:
                words = [strip_punct(t) for t in split_words(part)]
                if not 3 <= len(words) <= 8:
                    continue
                text = part.strip()
                ref = f"{ab} {ch}:{v}"
                audio = self.add_audio(f"sent_{hashlib.sha1(text.encode()).hexdigest()[:10]}.ogg", text)
                whole = part.strip() == gr.strip()
                out.append({"k": "listen_build", "t": "bank", "dir": "ro_gr", "ref": ref, "audio": audio,
                            "q": "Ce auzi? Construiește propoziția", "gr": "",
                            "tokens": words + self._listen_extra(f"{where} {v} {len(out)}", words, ref),
                            "greekTokens": True, "answers": [words],
                            "why": f"Ai auzit: {text} ({self.book_name(ab)} {ch}:{v}).",
                            "fb": {"gr": text, "pron": pronounce(text),
                                   "mean": ro if whole else f"Versetul întreg: {ro}", "audio": audio}})
                break  # o bucata din fiecare verset
            if len(out) >= n:
                break
        return out

    def ex_form_meaning(self, where, form, key):
        g = self.gloss(key)
        r = self.rng(where)
        pool = [self.gloss(k) for k in self.option_keys() if k != key]
        trap = self.look_alike_glosses(r, key, self.option_keys())
        opts = [g] + trap + self.pick_gloss(r, [p for p in pool if p not in trap], g, 3 - len(trap))
        lem = self.lemma_text(key)
        return {"k": "gr_ro", "t": "mc", "q": "Ce înseamnă?", "gr": form, "audio": self.word_audio(form),
                "opts": opts, "ans": 0, "form": form, "lemma": key,
                "why": f"{form} vine de la {lem} „{g}”." + ("" if bare(lem) == bare(form) else f" Forma din text: {form}.")}

    # ------------------------------------------------------------ lectie
    def compile_lesson(self, u, l, li):
        where = l["id"]
        self._asked = set()
        allow = {nfc(a) for a in (l.get("allow") or []) + (u.get("allow") or [])}
        theory = []
        text_ex = []
        if l.get("text"):
            self.text_lessons.add(where)
            cards, text_ex = self.text_lesson(where, l["text"], l)
            theory += cards
        for card in l.get("theory", []) or []:
            body = card.get("body", "")
            scan = body.replace("**", "")
            for m in re.finditer(r"[Ͱ-Ͽἀ-῿̀-ͯ’ʼ]+", scan):
                before = scan[m.start() - 1:m.start()]
                after = scan[m.end():m.end() + 1]
                if before == "-" or after in ("-", "_"):
                    continue  # terminatie (-ους) sau tema (λογ-)
                self.check_word(where + " (teorie)", m.group(0), allow)
            theory.append({"title": card.get("title", ""), "body": body.strip()})
        vocab = []
        for w in l.get("vocab", []) or []:
            k = self.need_lemma(where, str(w))
            vocab.append(k)
            self.vocab_order.append((k, l["id"]))
            self.lemma_audio(k)
        if vocab:
            rows = "\n".join(f"| {self.lemma_text(k)} | {pronounce_word(self.lemma_text(k))} | {self.gloss(k)} |"
                             for k in vocab)
            card = {"title": "Cuvinte noi", "body": "| cuvânt | se citește | înseamnă |\n" + rows, "vocab": True}
            pics = [{"img": self.image(k), "gr": self.with_article(k), "ro": self.gloss(k)} for k in vocab if self.image(k)]
            if pics:
                card["pics"] = pics
            theory.append(card)
        ex = []
        # ce se invata in aceasta lectie (alfabet)
        new_letters = [nfc(str(x)) for x in l.get("letters", []) or []]
        new_combos = [nfc(str(x)) for x in l.get("combos", []) or []]
        self.learned_letters |= {x.lower() for x in new_letters if x.lower() in LETTER}
        if "σ" in self.learned_letters:
            self.learned_letters.add("ς")
        self.learned_combos |= set(new_combos)
        self.learned_rough = self.learned_rough or bool(l.get("teaches_rough"))
        self.learned_iota = self.learned_iota or bool(l.get("teaches_iota"))
        self.learned_article = self.learned_article or bool(l.get("teaches_article"))
        self.learned_3sg = self.learned_3sg or bool(l.get("teaches_3sg"))
        for t in l.get("teaches") or []:
            if t not in ("plural", "persons", "dative", "genitive", "adjectives"):
                raise CompileError(f"{where}: `teaches: {t}` necunoscut")
            self.learned.add(t)
        ex += self.alphabet_exercises(where, new_letters, new_combos, l, u)
        # lectiile cu cuvinte noi sunt un parcurs (issue 4): panou pentru fiecare cuvant, apoi
        # exercitii de mai multe feluri cu el, teoria intre exercitii, cuvinte vechi, propozitii compuse
        flow = bool(vocab) and not l.get("text") and not new_letters and not new_combos \
            and u.get("tag") != "Citirea" and l.get("flow", u.get("flow", True))
        pics = self.picture_exercises(where, vocab) if vocab else []
        if vocab and l.get("auto_vocab", True) and not flow:
            ex += self.vocab_exercises(where, vocab, u, l)
        if not flow:
            ex += pics
        explicit = []
        for i, spec in enumerate(l.get("exercises", []) or []):
            if not isinstance(spec, dict) or len([k for k in spec if k != "why"]) != 1:
                raise CompileError(f"{where} ex {i+1}: exercițiu invalid {spec}")
            kind = next(k for k in spec if k != "why")
            arg = spec[kind]
            fn = getattr(self, "ex_" + kind, None)
            if not fn:
                raise CompileError(f"{where} ex {i+1}: tip necunoscut „{kind}”")
            try:
                items = fn(f"{where} ex {i+1}", arg, allow, l, u)
            except CompileError as e:
                self.errors.append(str(e))
                continue
            except Exception as e:  # noqa: BLE001
                self.errors.append(f"{where} ex {i+1} ({kind}: {arg}): {type(e).__name__} {e}")
                continue
            if not isinstance(items, list):
                items = [items]
            for it in items:
                if spec.get("why"):
                    it["why"] = spec["why"].strip()
            explicit += items
        sents = []
        # propozitii din cuvintele predate pana acum, mai ales cu cele noi (vezi tools/sentences.py)
        if not l.get("text") and u.get("sentences", True):
            n_sent = int(l.get("sentences", 6 if vocab else 3))
            if n_sent:
                known = {k for k, _ in self.vocab_order}
                sents += self.sentence_maker().make(where, known, set(vocab), n_sent,
                                                    prefer=tuple(l.get("sentence_kinds") or ()))
                if flow:
                    sents += self.sentence_maker().compound(where, known, set(vocab), 2)
        if flow:
            ex += self.flow(where, l, u, theory, vocab, pics, explicit, sents)
        else:
            ex += explicit + sents
        if l.get("practice"):
            ex += self.practice_exercises(where, int(l["practice"]), new_letters, new_combos, l)
        ex += text_ex
        # acelasi cuvant nu se scrie de doua ori in aceeasi lectie
        typed, kept = set(), []
        for it in ex:
            if it.get("t") == "type":
                b = bare(it["ans"])
                if b in typed:
                    continue
                typed.add(b)
            kept.append(it)
        ex = kept
        if not ex and not l.get("reader"):
            self.err(where, "lecția nu are exerciții")
        for it in ex:
            if it["k"] == "card":
                continue
            self.enrich(it)
            if not vocab and u.get("tag") == "Citirea":
                it.pop("mean", None)
        per_round = min(int(l.get("per_round", u.get("per_round", 14))), len(ex))
        rounds = l.get("rounds", u.get("rounds"))
        if flow:
            # parcursul se face o data, de la cap la coada, in ordinea lui
            per_round, rounds = len(ex), 1
        if rounds is None:
            # unitatile pe teme: atatea runde cate trebuie ca sa apara fiecare exercitiu (2 sau 3)
            rounds = min(3, max(2, -(-len(ex) // max(per_round, 1)))) if u.get("strict_words") else 2
        rounds = int(rounds)
        out = {"id": l["id"], "unit": u["id"], "ord": li + 1, "title": l["title"],
               "base_level": u.get("base_level", 0), "theory": theory, "vocab": vocab, "exercises": ex,
               "rounds": rounds, "perRound": per_round}
        if l.get("reader"):
            out["reader"] = l["reader"]
        if flow:
            out["flow"] = True
        return out

    # ------------------------------------------------------------ lectia ca parcurs (issue 4)
    REVIEW_WORDS = 4

    def word_card(self, k):
        """Panoul care prezinta un cuvant nou: cuvantul, cum se citeste, ce inseamna, poza, audio."""
        w = self.lemma_text(k)
        shown = self.with_article(k) if self.learned_article else w
        body = []
        if self.learned_article and self.d.pos(k) == "N" and "-" in self.dict_entry(k):
            body.append(f"În dicționar: {self.dict_entry(k)}.")
        body.append(f"Apare de {self.d.freq[k]} ori în Noul Testament.")
        return {"k": "card", "t": "card", "q": "Cuvânt nou", "gr": shown, "sub": pronounce_word(shown),
                "mean": self.gloss(k), "lemma": k, "audio": self.lemma_audio(k), "img": self.image(k),
                "body": "\n\n".join(body)}

    @staticmethod
    def theory_card(card):
        return {"k": "card", "t": "card", "q": card["title"], "body": card["body"]}

    def word_hear(self, where, k):
        """„Ascultă și alege cuvântul”, cu audio-ul lemei."""
        audio = self.lemma_audio(k)
        w = self.lemma_text(k)
        if not audio or len(bare(w)) < 2:
            return None
        pool = [self.lemma_text(o) for o in self.option_keys() if o != k]
        return self.ex_hear(where, w, pool, audio=audio)

    def review_keys(self, vocab):
        """Cuvintele vechi care revin: cele repetate cel mai rar, apoi cele mai vechi."""
        seen, old = set(), []
        for k, lid in self.vocab_order:
            if k not in vocab and k not in seen and not self.d.lex(k)["name"]:
                seen.add(k)
                old.append(k)
        old.sort(key=lambda k: self.reviewed.get(k, 0))  # sort stabil: la egalitate, cele vechi intai
        picked = old[:self.REVIEW_WORDS]
        for k in picked:
            self.reviewed[k] = self.reviewed.get(k, 0) + 1
        return picked

    def flow(self, where, l, u, theory, vocab, pics, explicit, sents):
        cards = [self.theory_card(c) for c in theory if not c.get("vocab")]
        by_word = {k: [p for p in pics if p.get("lemma") == k and p["k"] in ("pic_choose", "pic_listen")] for k in vocab}
        pic_rest = [p for p in pics if not any(p is q for qs in by_word.values() for q in qs)]
        seq = cards[:1]
        drill = l.get("auto_vocab", True)
        later, typed = [], 0
        # cuvintele noi, cate doua: panou, „ce inseamna?”, apoi auzit sau poza
        for i in range(0, len(vocab), 2):
            group = vocab[i:i + 2]
            for k in group:
                seq.append(self.word_card(k))
                if drill:
                    seq.append(self.ex_gr_ro(f"{where} f", self.lemma_text(k), set(), l, u))
            if drill:
                for k in group:
                    second = by_word[k][:1] or [self.word_hear(f"{where} f {k}", k)]
                    seq += [e for e in second if e]
        if drill:
            # apoi produci: „cum se spune?”, poza auzita sau scrisul
            for k in vocab:
                later.append(self.ex_ro_gr(f"{where} f", self.lemma_text(k), set(), l, u))
            chunk = self.match_chunk(vocab)
            if len(chunk) >= 3:
                later.append(self.ex_match(f"{where} f", [self.lemma_text(k) for k in chunk[:5]], set(), l, u))
            # nu „Scrie în greacă: dacă” cand stii doua cuvinte cu sensul acesta (εἰ, ἐάν)
            learned = self.learned_keys()

            def clear(k):
                return not self.d.lex(k)["name"] and not any(o != k and self.same_meaning(k, o) for o in learned)

            def can_hear(k):
                return self.lemma_audio(k) and len(bare(self.lemma_text(k))) > 1

            for k in vocab:
                w = self.lemma_text(k)
                if by_word[k][1:]:
                    later += by_word[k][1:]
                elif can_hear(k) and (typed % 2 == 0 or not clear(k)):
                    later.append(self.ex_listen(f"{where} f", w, set(), l, u))
                    typed += 1
                elif clear(k):
                    later.append(self.ex_type(f"{where} f", w, set(), l, u))
                    typed += 1
            # macar un cuvant scris din memorie in fiecare lectie
            if not any(e["k"] == "type" for e in later):
                heard = {e["ans"] for e in later if e["k"] == "listen"}
                k = next((k for k in vocab if clear(k) and self.lemma_text(k) not in heard), None) \
                    or next((k for k in vocab if clear(k)), None)
                if k:
                    w = self.lemma_text(k)
                    # acelasi cuvant nu se scrie de doua ori: scrisul din memorie ia locul ascultarii
                    later = [e for e in later if not (e["k"] == "listen" and e["ans"] == w)]
                    later.append(self.ex_type(f"{where} f", w, set(), l, u))
        # restul teoriei vine inaintea scrisului (ex. „Tastatura grecească” inainte de primul cuvant scris)
        seq += cards[1:]
        seq += later
        seq += explicit + pic_rest
        # cuvintele vechi revin printre propozitii
        r = self.rng(where, "review")
        review = []
        for j, k in enumerate(self.review_keys(vocab)):
            w = self.lemma_text(k)
            kind = ("gr_ro", "hear", "ro_gr", "pic")[j % 4]
            pool = self.picture_pool(k) if self.image(k) else []
            if kind == "pic" and len(pool) >= 2:
                e = self.ex_pic_listen(f"{where} r {k}", k, pool)
            elif kind == "hear":
                e = self.word_hear(f"{where} r {k}", k) or self.ex_gr_ro(f"{where} r", w, set(), l, u)
            elif kind == "ro_gr":
                e = self.ex_ro_gr(f"{where} r", w, set(), l, u)
            else:
                e = self.ex_gr_ro(f"{where} r", w, set(), l, u)
            review.append(e)
        r.shuffle(review)
        mixed = []
        for j, e in enumerate(sents):
            mixed.append(e)
            if j % 2 == 1 and review:
                mixed.append(review.pop())
        return seq + mixed + review

    def sentence_maker(self):
        if self._sentences is None:
            from sentences import SentenceMaker
            self._sentences = SentenceMaker(self)
        return self._sentences

    def vocab_exercises(self, where, vocab, u, l=None):
        r = self.rng(where, "vocab")
        out = []
        for i, k in enumerate(vocab):
            w = self.lemma_text(k)
            out.append(self.ex_gr_ro(where, w, set(), None, u) if i % 2 == 0 else self.ex_ro_gr(where, w, set(), None, u))
        if len(vocab) >= 3:
            for chunk in [self.match_chunk(vocab[i:i + 5]) for i in range(0, len(vocab), 5)]:
                if len(chunk) >= 3:
                    out.append(self.ex_match(where, [self.lemma_text(k) for k in chunk], set(), None, u))
        # de scris: doua cuvinte diferite, altele decat cele pe care lectia le cere deja la scris;
        # intai cuvintele obisnuite, apoi numele (ca sa nu scrii de 3 ori „amin”)
        typed = set()
        for spec in (l or {}).get("exercises", []) or []:
            for t in ("type", "listen"):
                if isinstance(spec, dict) and t in spec:
                    v = spec[t]
                    typed.add(bare(nfc(v if isinstance(v, str) else v.get("word", ""))))
        common = [k for k in vocab if not self.d.lex(k)["name"]]
        names = [k for k in vocab if self.d.lex(k)["name"]]
        r.shuffle(common)
        r.shuffle(names)
        cands = [k for k in common + names if bare(self.lemma_text(k)) not in typed]
        if u.get("typing", True) and cands:
            heard = [k for k in cands if len(bare(self.lemma_text(k))) > 1][:1]  # ἤ nu are audio
            if heard:
                out.append(self.ex_listen(where, self.lemma_text(heard[0]), set(), None, u))
            # nu „Scrie în greacă: dacă” cand stii doua cuvinte cu sensul acesta (εἰ, ἐάν)
            learned = self.learned_keys()
            clear = [k for k in cands if k not in heard and not any(o != k and self.same_meaning(k, o) for o in learned)]
            if clear:
                out.append(self.ex_type(where, self.lemma_text(clear[0]), set(), None, u))
        return out

    # ------------------------------------------------------------ alfabet: generare automata
    def alphabet_exercises(self, where, letters, combos, l, u):
        out = []
        for x in letters:
            if x in UPPER and x not in LETTER:
                out.append(self.ex_upper(where + f" {x}", x, set(), l, u))
                continue
            out.append(self.ex_letter(where + f" {x}", x, set(), l, u))
            if x in LETTER_AUDIO:
                out.append(self.ex_audio_letter(where + f" {x}", x, set(), l, u))
                out.append(self.ex_letter(where + f" {x} b", x, set(), l, u))
        small = [x for x in letters if x in LETTER_AUDIO]
        for chunk in [small[i:i + 4] for i in range(0, len(small), 4)]:
            if len(chunk) >= 3:
                out.append(self.ex_match_audio(where + " m", chunk, set(), l, u))
        for c in combos:
            out.append(self.ex_letter(where + f" {c}", c, set(), l, u))
            out.append(self.ex_letter(where + f" {c} b", c, set(), l, u))
        return out

    def _form_list(self):
        if self._form_freq is None:
            from collections import Counter
            fr = Counter()
            for f, c in self.d.forms.items():
                fr[f] += sum(c.values())
            self._form_freq = [f for f, _ in fr.most_common()]
        return self._form_freq

    def _readable(self, form):
        """Cuvantul foloseste doar ce s-a invatat pana acum?"""
        import unicodedata
        from greek import erasmian_units
        if form != form.lower():
            return False
        d = unicodedata.normalize("NFD", form)
        if "\u0314" in d and not self.learned_rough:
            return False
        if "\u0345" in d and not self.learned_iota:
            return False
        if not set(bare(form)) <= self.learned_letters:
            return False
        units, _ = erasmian_units(form)
        for g, _, _ in units:
            if len(g) == 2 and g not in self.learned_combos:
                return False
        return True

    @staticmethod
    def _crasis(f):
        """O respiratie dupa primele doua litere (κἀγώ) inseamna crasis."""
        import unicodedata
        n, first = 0, ""
        for ch in unicodedata.normalize("NFD", f):
            if not unicodedata.combining(ch):
                n += 1
                first = first or ch
            elif ch in "̓̔" and (n > 2 or first not in "αεηιουω"):
                return True
        return False

    def practice_words(self, where, n, must_letters, must_combos):
        """Cuvinte frecvente din NT, scrise doar cu ce s-a invatat, cu sens cunoscut."""
        from greek import erasmian_units
        must = {x.lower() for x in must_letters if x.lower() in LETTER}
        import unicodedata
        cands, seen = [], set()
        for f0 in self._form_list():
            # cuvant izolat: accentul grav devine ascutit (ἀπὸ -> ἀπό)
            f = grave_to_acute(f0)
            if f in seen or len(bare(f)) < 3 or len(bare(f)) > 9 or not self._readable(f):
                continue
            key = self.d.attested(f0)[0][0]
            if not self.gloss(key) or self.d.lex(key)["name"]:
                continue
            lem = bare(self.lemma_text(key))
            if lem != bare(f) and lem.startswith(bare(f)) and len(lem) == len(bare(f)) + 1:
                continue  # forma eliziata (μετ’, δι’)
            if self._crasis(f):
                continue  # crasis (κἀγώ)
            seen.add(f)
            if must_combos:
                units, _ = erasmian_units(f)
                if not any(g in must_combos for g, _, _ in units):
                    continue
            elif must and not (set(bare(f)) & must):
                continue
            cands.append(f)
            if len(cands) >= 6 * n:
                break
        r = self.rng(where, "practice")
        old = [f for f in cands if f in self.practice_used]
        new = [f for f in cands if f not in self.practice_used]
        r.shuffle(old)
        n_new = min(len(new), max(2, n - len(old)))
        pick = new[:n_new] + old[:n - n_new]
        r.shuffle(pick)
        self.practice_used |= set(pick)
        if len(pick) < n:
            self.warnings.append(f"{where}: doar {len(pick)} cuvinte de exersare (cerute {n})")
        return pick, cands

    def practice_exercises(self, where, n, letters, combos, l):
        words, pool = self.practice_words(where, n, letters, combos)
        out = []
        fake_lesson = {"exercises": [{"read": x} for x in pool]}
        for i, w in enumerate(words):
            if i % 2 == 0:
                out.append(self.ex_read(f"{where} p{i}", w, set(), fake_lesson, None))
            else:
                out.append(self.ex_hear(f"{where} p{i}", w, pool))
        return out

    def ex_hear(self, where, word, pool, audio=None):
        word = nfc(word)
        r = self.rng(where)
        near = [x for x in pool if x != word and abs(len(x) - len(word)) <= 2]
        opts = self.with_traps(r, word, self.spelling_traps(r, word, audible=True), near if len(near) >= 3 else pool)
        return {"k": "hear", "t": "mc", "q": "Ascultă și alege cuvântul", "audio": audio or self.word_audio(word),
                "opts": opts, "greekOpts": True, "ans": 0, "form": word,
                "why": f"Ai auzit „{pronounce_word(word)}”, adică {word}: {pron_breakdown(word)}."}

    # ------------------------------------------------------------ sens + linie de feedback
    def meaning(self, form):
        att = self.d.attested(strip_punct(form))
        key = att[0][0] if att else self.d.resolve(form)
        if not key or not self.gloss(key):
            return "", key
        lem = self.lemma_text(key)
        g = self.gloss(key)
        return (g if bare(lem) == bare(form) else f"{g} (formă de la {lem})"), key

    # tipurile la care sensul nu dezvaluie raspunsul: se arata inainte de raspuns
    SHOW_MEANING = {"read", "parse", "verb", "article", "ending"}

    def enrich(self, it):
        k = it["k"]
        if k in ("match", "match_audio", "sentence", "listen_build", "mc"):
            return
        if k.startswith("pic_") and it.get("lemma"):
            key = it["lemma"]
            if "fb" not in it:  # „Ce este?” / „Unde?” isi scriu singure propozitia de jos
                it["fb"] = {"gr": self.with_article(key), "pron": pronounce_word(self.lemma_text(key)), "mean": self.gloss(key),
                            "audio": self.lemma_audio(key), "img": self.image(key)}
            return
        if k in ("letter", "audio_letter", "upper"):
            g = it.get("gr") or it["opts"][it["ans"]]
            info = LETTER.get(g.lower()) or UPPER.get(g)
            if g in COMBOS:
                snd, _, ex_word = COMBOS[g]
                it["fb"] = {"gr": g, "pron": snd, "mean": f"ca în {ex_word} = {pronounce_word(ex_word)}",
                            "audio": combo_audio(g)}
            elif info:
                it["fb"] = {"gr": f"{info[0]} {info[1]}", "pron": info[3], "mean": f"se citește „{info[4]}”",
                            "audio": LETTER_AUDIO.get(info[0])}
            if k == "letter":
                it["audio"] = None  # sunetul ar dezvalui raspunsul; il auzi dupa verificare
            return
        if k == "ro_gr":
            w = it["opts"][it["ans"]]
        elif k in ("type", "listen"):
            w = it["ans"]
        else:
            w = it.get("form") or it.get("gr", "")
        w = nfc(w.replace("___", "").strip())
        if not w or " " in w or not is_greek_word(w):
            return
        mean, key = self.meaning(w)
        audio = it.get("audio")
        if not audio and key and self.lemma_text(key) == w:
            audio = self.lemma_audio(key)
        audio = audio or self.word_audio(w)
        it["fb"] = {"gr": w, "pron": pronounce_word(w), "mean": mean, "audio": audio}
        if key and self.image(key):
            it["fb"]["img"] = self.image(key)
        if k in self.SHOW_MEANING and mean:
            it["mean"] = mean

    # ------------------------------------------------------------ poze
    def image(self, key):
        return f"{key}.webp" if key in self.images else None

    def with_article(self, key):
        """Cuvantul cu articolul la nominativ (ἡ θύρα), pentru substantive; altfel doar lema."""
        lem = self.lemma_text(key)
        if self.d.pos(key) == "N":
            g = self.d.gender(key)
            art = M.ARTICLE.get(("N", "S", g))
            if art:
                return f"{before_word(art)} {lem}"
        return lem

    def _load_overlap(self):
        """Ce se mai vede pe fiecare poza (content/images-overlap.yaml): (oamenii, perechile de chei)."""
        path = os.path.join(CONTENT, "images-overlap.yaml")
        spec = (yaml.safe_load(open(path, encoding="utf-8")) or {}) if os.path.exists(path) else {}

        def keys(words):
            out = set()
            for w in words or []:
                k = self.d.resolve(nfc(str(w)))
                if k:
                    out.add(k)
                else:
                    self.err("images-overlap", f"lema necunoscută: {w}")
            return out
        people, shows = keys(spec.get("oameni")), set()
        # „Cine ești?” (poze cu cate un om, usor de deosebit), „Ce faci?” (poze cu verbe) si verbele
        # care nu pot fi variante gresite (pe orice poza cineva vede; la masa poate si sta jos)
        self._whoami_set = keys(spec.get("cine_esti"))
        self._whatdo_set = keys(spec.get("ce_faci"))
        self._always_true = keys(spec.get("mereu_adevarat"))
        for a, bs in (spec.get("se_vede") or {}).items():
            for ka in keys([a]):
                for kb in keys(bs):
                    shows |= {(ka, kb), (kb, ka)}
        for a in people:
            for b in keys(spec.get("pe_oameni")):
                shows |= {(a, b), (b, a)}
        return people, shows

    def shows(self, a, b):
        """Pe poza lui a se vede si b (sau invers): marea si apa, casa si usa, omul si capul."""
        return (a, b) in self._shows

    def same_scene(self, a, b):
        """La „Văd …?” si „Ce este?” cele doua poze nu au voie sa se amestece: una o contine pe
        cealalta, sau sunt amandoua cu oameni (pe poza fiului se vede si un om)."""
        return self.shows(a, b) or (a in self._people and b in self._people)

    def same_meaning(self, a, b):
        return bool(self._gwords(self.gloss(a)) & self._gwords(self.gloss(b)))

    def picture_pool(self, key):
        """Alte cuvinte cu poza, pentru variantele gresite: doar cuvinte deja invatate (altfel
        ghicesti prin eliminare), nu cu acelasi sens si nu ceva ce se vede si pe poza buna."""
        learned = set(self.learned_keys())
        return [k for k in sorted(self.images) if k != key and k in learned
                and not self.same_meaning(k, key) and not self.shows(key, k)]

    def can_ask_yes_no(self):
        """„βλέπω τὸν …;” cu ναί / οὔ: doar dupa ce ai invatat toate trei cuvintele."""
        return self.knows("βλέπω", "ναί", "οὐ")

    def can_ask_what(self):
        """„τί ἐστιν;”: dupa ce ai invatat τί („ce?”) si ἐστίν („este”)."""
        return self.knows("τίς", "εἰμί")

    def can_ask_where(self):
        """„ποῦ ἐστιν …; ἐν τῷ οἴκῳ”: dupa ce ai invatat ποῦ („unde?”), ἐν („în”) si ἐστίν."""
        return self.knows("ποῦ", "ἐν", "εἰμί")

    def sentence_audio(self, text):
        return self.add_audio(f"sent_{hashlib.sha1(text.encode()).hexdigest()[:10]}.ogg", text)

    def ro_noun(self, key):
        """„piatra”, „cerul”: forma romaneasca cu articol (din sentence-words.yaml), altfel sensul."""
        n = self.sentence_maker().nouns.get(key)
        return n["ro"] if n else self.gloss(key).split(";")[0].split(",")[0].strip()

    def picture_exercises(self, where, vocab):
        out = []
        with_pic = [k for k in vocab if self.image(k)]
        for i, k in enumerate(with_pic):
            pool = self.picture_pool(k)
            w = f"{where} pic {k}"
            if len(pool) >= 2:  # cel putin 3 poze, toate cu cuvinte invatate
                out.append(self.ex_pic_choose(w, k, pool, greek_prompt=(i % 2 == 0)))
                out.append(self.ex_pic_listen(w, k, pool))
            if self.d.pos(k) != "N":
                if k in self._whatdo_set:  # „Ce faci?” cu poza verbului (din unitatea 8)
                    out += self.whatdo_items(w, 1, focus={k}, only_focus=True)
                continue
            if self.learned_article:  # ὁ / ἡ / τό: doar dupa ce s-au predat toate trei
                ex = self.ex_pic_article(w, k)
                if ex:
                    out.append(ex)
            # intrebarile unitatilor revin si cu cuvintele noi: pe rand „Da sau nu?” si „Ce este?”
            # (una pe cuvant, ca lectia sa nu se lungeasca), iar la locuri si „Unde?” / „Încotro?”
            qs = self.whoami_items(w, 1, focus={k}, only_focus=True) if k in self._whoami_set else []
            qs = qs or (self.what_items(w, 1, focus={k}, only_focus=True) if i % 2 == 1 else [])
            out += qs or self.yes_no_items(w, 1, focus={k}, start_yes=(i // 2) % 2 == 0, only_focus=True)
            if "place" in (self.sentence_maker().nouns.get(k) or {}).get("tags", ()):
                qs = self.whither_items(w, 1, focus={k}, only_focus=True) if i % 2 == 0 else []
                out += qs or self.where_items(w, 1, focus={k}, only_focus=True)
        return out

    def _pic_options(self, where, key, pool, n=4):
        r = self.rng(where, "pics")
        others = pool[:]
        r.shuffle(others)
        return [key] + others[:n - 1]

    def ex_pic_choose(self, where, key, pool, greek_prompt=True):
        """Care este ἡ θύρα? (poze fara eticheta) sau Care este „ușa”? (poze cu eticheta greaca)."""
        keys = self._pic_options(where, key, pool)
        if greek_prompt:
            q = f"Care este {self.with_article(key)}?"
            pics = [{"img": self.image(k)} for k in keys]
        else:
            q = f"Care este „{self.gloss(key)}”?"
            pics = [{"img": self.image(k), "label": self.with_article(k)} for k in keys]
        return {"k": "pic_choose", "t": "pics", "q": q, "audio": self.lemma_audio(key) if greek_prompt else None,
                "pics": pics, "ans": 0, "lemma": key,
                "why": f"{self.with_article(key)} ({pronounce_word(self.lemma_text(key))}) înseamnă „{self.gloss(key)}”."}

    def ex_pic_listen(self, where, key, pool):
        keys = self._pic_options(where + " l", key, pool)
        return {"k": "pic_listen", "t": "pics", "q": "Ce auzi?", "audio": self.lemma_audio(key),
                "pics": [{"img": self.image(k)} for k in keys], "ans": 0, "lemma": key,
                "why": f"Ai auzit {self.lemma_text(key)} ({pronounce_word(self.lemma_text(key))}) = „{self.gloss(key)}”."}

    def ex_pic_article(self, where, key):
        g = self.d.gender(key)
        art = M.ARTICLE.get(("N", "S", g))
        if not art:
            return None
        lem = self.lemma_text(key)
        return {"k": "pic_article", "t": "mc", "q": "Completează", "img": self.image(key), "gr": "___ " + lem,
                "opts": ["ὁ", "ἡ", "τό"], "ans": ["ὁ", "ἡ", "τό"].index(art), "greekOpts": True, "fixedOrder": True,
                "lemma": key,
                "why": f"{lem} („{self.gloss(key)}”) este {GEN_RO[g]}, deci articolul este {art}. "
                       f"În dicționar: {self.dict_entry(key)}."}

    # ------------------------------------------------------------ intrebarile unitatilor
    def _order(self, r, keys, focus):
        """Intai cuvintele lectiei (focus), apoi celelalte, fiecare grup amestecat."""
        first = [k for k in keys if k in focus]
        rest = [k for k in keys if k not in focus]
        r.shuffle(first)
        r.shuffle(rest)
        return first + rest

    def _learned_pic_nouns(self):
        return [k for k in self.learned_keys() if self.image(k) and self.d.pos(k) == "N"]

    def yes_no_items(self, where, n, focus=(), start_yes=True, only_focus=False):
        """„Da sau nu?”: βλέπω τὴν θάλασσαν; cu o poza -> ναί sau οὔ.
        La „nu”, poza arata cu siguranta altceva: intai un cuvant invatat (ca sa fie o provocare:
        soarele in loc de luna), altfel orice poza care nu se poate confunda (o casa in loc de un om)."""
        if not self.can_ask_yes_no() or n <= 0:
            return []
        r = self.rng(where, "yesno")
        asked = [k for k in self._learned_pic_nouns() if self._acc_np(k)]
        if only_focus:
            asked = [k for k in asked if k in focus]
        asked = self._order(r, asked, focus)
        if not asked:
            return []
        learned = set(self.learned_keys())
        all_nouns = [k for k in sorted(self.images) if self.d.pos(k) == "N"]
        out, used = [], {(a, b) for kind, a, b in self._asked if kind == "yesno"}

        def other(key):
            ok = [k for k in all_nouns if k != key and not self.same_scene(key, k)
                  and not self.same_meaning(key, k) and (key, k) not in used]
            known = [k for k in ok if k in learned]
            return r.choice(known or ok) if ok else None
        for t in range(n * 4):
            if len(out) >= n:
                break
            key = asked[t % len(asked)]
            want_yes = (len(out) % 2 == 0) == start_yes
            for yes in ((True, False) if want_yes else (False, True)):
                shown = key if yes else other(key)
                if shown is None or (key, shown) in used:
                    continue
                used.add((key, shown))
                self._asked.add(("yesno", key, shown))
                out.append(self.ex_pic_yesno(f"{where} {len(out)}", key, shown, shown in learned))
                break
        return out

    def _acc_np(self, key):
        """„τὴν θάλασσαν”: articolul si forma la acuzativ (din NT), sau None."""
        g = self.d.gender(key)
        acc = self.d.find_form(key, f"N-AS{g}")
        art = M.ARTICLE.get(("A", "S", g))
        if not acc or not art:
            return None
        return f"{before_word(art)} {grave_to_acute(acc)}"

    def ex_pic_yesno(self, where, key, shown, shown_known=True):
        """βλέπω τὴν θάλασσαν; cu o poza: ναί (da) sau οὔ (nu)."""
        np_ = self._acc_np(key)
        yes = shown == key
        q_gr = f"βλέπω {np_};"
        right = "ναί" if yes else "οὔ"
        sens = self.ro_noun(key)
        why = f"βλέπω {np_}; = „Văd {sens}?” (βλέπω = văd; {np_.split()[-1]} e forma „pe cine? / ce?” a lui {self.lemma_text(key)}). "
        if yes:
            why += f"Da: în poză este {self.with_article(key)}."
        elif shown_known:
            why += f"Nu: în poză este {self.with_article(shown)} („{self.gloss(shown)}”)."
        else:
            why += f"Nu: în poză este altceva („{self.gloss(shown)}”)."
        return {"k": "pic_yesno", "t": "mc", "q": "Răspunde", "img": self.image(shown), "gr": q_gr,
                "opts": ["ναί", "οὔ"], "ans": 0 if yes else 1, "greekOpts": True, "fixedOrder": True,
                "audio": self.sentence_audio(q_gr), "lemma": key, "why": why + f" Răspunsul: {right}. (ναί = da, οὔ = nu)"}

    def _is_it(self, key):
        """„λίθος ἐστίν.” (cu accentele puse ca in propozitie: ἥλιός ἐστιν)."""
        return " ".join(accent_sentence([self.lemma_text(key), "ἐστιν"])) + "."

    def what_items(self, where, n, focus=(), only_focus=False):
        """„Ce este asta?”: τί ἐστιν; cu o poza -> alegi „λίθος ἐστίν.”
        Variantele gresite: alte cuvinte invatate, cu poze care nu se vad pe poza buna."""
        if not self.can_ask_what() or n <= 0:
            return []
        r = self.rng(where, "what")
        nouns = self._learned_pic_nouns()
        asked = self._order(r, [k for k in nouns if k in focus] if only_focus else nouns, focus)
        out = []
        for key in asked:
            if len(out) >= n:
                break
            others = [k for k in nouns if k != key and not self.same_scene(key, k) and not self.same_meaning(key, k)]
            if not others or ("what", key, None) in self._asked:
                continue
            self._asked.add(("what", key, None))
            r.shuffle(others)
            wrong = []  # doua variante gresite care nu inseamna acelasi lucru (nu οἶκος si οἰκία)
            for k in others:
                if len(wrong) < 2 and not any(self.same_meaning(k, y) or self.same_scene(k, y) for y in wrong):
                    wrong.append(k)
            opts = [self._is_it(k) for k in [key] + wrong]
            ro = self.ro_noun(key)
            # despre oameni intrebi „cine?” (τίς), despre lucruri „ce?” (τί)
            q, q_ro = ("τίς ἐστιν;", "Cine este?") if key in self._people else ("τί ἐστιν;", "Ce este?")
            answer = f"{q} {opts[0]}"
            out.append({"k": "pic_what", "t": "mc", "q": "Răspunde", "gr": q, "img": self.image(key),
                        "opts": opts, "ans": 0, "greekOpts": True, "audio": self.sentence_audio(q), "lemma": key,
                        "why": f"{q} = „{q_ro}”. În poză este {self.with_article(key)} („{self.gloss(key)}”), "
                               f"deci răspunzi: {opts[0]} = „Este {ro}.”",
                        "fb": {"gr": answer, "pron": pronounce(answer), "mean": f"{q_ro} Este {ro}.",
                               "audio": self.sentence_audio(answer), "img": self.image(key)}})
        return out

    def where_items(self, where, n, focus=(), only_focus=False):
        """„Unde?”: ποῦ ἐστιν ὁ ἄρτος; cu poza unui loc -> alegi „ἐν τῷ οἴκῳ”.
        Doar perechi care au sens (in mare e pestele, nu painea: `who` din sentence-words.yaml)."""
        if not self.can_ask_where() or n <= 0:
            return []
        sm = self.sentence_maker()
        learned = set(self.learned_keys())
        N = {k: v for k, v in sm.nouns.items() if k in learned}
        places = [p for p, v in N.items() if "place" in v["tags"] and v["dat"] and v["in"]]
        pairs = [(s, p) for p in places if self.image(p) for s in N if s != p and N[s]["tags"] & N[p]["who"]]
        if only_focus:
            pairs = [(s, p) for s, p in pairs if s in focus or p in focus]
        r = self.rng(where, "where")
        r.shuffle(pairs)
        pairs.sort(key=lambda sp: not (sp[0] in focus or sp[1] in focus))

        def in_gr(x):
            return " ".join(accent_sentence(["ἐν"] + sm.np(x, "D")["gr"]))
        out, used = [], {(a, b) for kind, a, b in self._asked if kind == "where"}
        # intai cu subiecte si locuri diferite, apoi (daca mai trebuie) si cu repetari
        for varied in (True, False):
            for s, p in pairs:
                if len(out) >= n:
                    break
                if (s, p) in used or (varied and any(s == a or p == b for a, b in used)):
                    continue
                # variantele gresite: locuri care nu se confunda cu cel din poza, unde subiectul nu se vede
                # oricum (nu „apa? în mare”) si care nu inseamna acelasi lucru intre ele (οἶκος / οἰκία)
                others = [x for x in places if x != p and not self.same_meaning(x, p) and not self.same_scene(x, p)
                          and not self.shows(s, x)]
                r.shuffle(others)
                wrong = []
                for x in others:
                    if len(wrong) < 2 and not any(self.same_meaning(x, y) or self.same_scene(x, y) for y in wrong):
                        wrong.append(x)
                if not wrong:
                    continue
                opts = [in_gr(x) for x in [p] + wrong]
                q = " ".join(accent_sentence(["ποῦ", "ἐστιν"] + sm.np(s, "N")["gr"])) + ";"
                subj_ro, in_ro = N[s]["ro"], N[p]["in"]
                answer = f"{q} {opts[0]}."
                used.add((s, p))
                self._asked.add(("where", s, p))
                out.append({"k": "pic_where", "t": "mc", "q": "Răspunde", "gr": q, "img": self.image(p),
                            "opts": opts, "ans": 0, "greekOpts": True, "audio": self.sentence_audio(q), "lemma": p,
                            "why": f"ποῦ ἐστιν = „unde este”. Poza arată {self.with_article(p)} („{self.gloss(p)}”), "
                                   f"deci: {opts[0]} = „{in_ro}”. După ἐν, cuvântul stă la dativ: "
                                   f"{self.lemma_text(p)} → {opts[0].split(' ', 1)[1]}.",
                            "fb": {"gr": answer, "pron": pronounce(answer),
                                   "mean": f"Unde este {subj_ro}? {in_ro[:1].upper() + in_ro[1:]}.",
                                   "audio": self.sentence_audio(answer), "img": self.image(p)}})
        return out

    # ------------------------------------------------------------ intrebarile unitatilor 6-12
    def _known_sm(self):
        """Generatorul de propozitii si cuvintele lui deja predate: (sm, substantive, verbe)."""
        sm = self.sentence_maker()
        learned = set(self.learned_keys())
        return (sm, {k: v for k, v in sm.nouns.items() if k in learned},
                {k: v for k, v in sm.verbs.items() if k in learned})

    @staticmethod
    def _cap(s):
        return s[:1].upper() + s[1:]

    @staticmethod
    def _gr(words):
        return " ".join(accent_sentence(list(words)))

    def _question(self, kind, gr, opts, why, fb_gr, fb_ro, img=None, lemma=None):
        """Un exercitiu-intrebare cu variante grecesti; varianta buna e prima (aplicatia le amesteca)."""
        out = {"k": kind, "t": "mc", "q": "Răspunde", "gr": gr, "opts": opts, "ans": 0, "greekOpts": True,
               "audio": self.sentence_audio(gr.replace("\n", " ")), "why": why,
               "fb": {"gr": fb_gr, "pron": pronounce(fb_gr), "mean": fb_ro, "audio": self.sentence_audio(fb_gr)}}
        if img:
            out["img"] = out["fb"]["img"] = img
        if lemma:
            out["lemma"] = lemma
        return out

    @staticmethod
    def _focus_first(r, items, focus, only_focus):
        """Combinatiile cu un cuvant al lectiei intai (sau doar ele), fiecare grup amestecat."""
        focus = set(focus)
        if only_focus:
            items = [c for c in items if set(c) & focus]
        items = list(items)
        r.shuffle(items)
        items.sort(key=lambda c: not (set(c) & focus))
        return items

    def _distinct(self, r, keys, avoid, k=2):
        """Pana la k chei care nu se confunda nici cu `avoid`, nici intre ele (sens, poza)."""
        pool = [x for x in keys if x not in avoid and not any(self.same_meaning(x, a) or self.same_scene(x, a) for a in avoid)]
        r.shuffle(pool)
        out = []
        for x in pool:
            if len(out) < k and not any(self.same_meaning(x, y) or self.same_scene(x, y) for y in out):
                out.append(x)
        return out

    # --- „Încotro?” (unitatea 6): ποῦ πορεύεται ὁ Πέτρος; cu poza unui loc -> εἰς τὴν πόλιν
    def can_ask_whither(self):
        _, _, V = self._known_sm()
        return self.knows("ποῦ", "εἰς") and any(v["to"] for v in V.values())

    def whither_items(self, where, n, focus=(), only_focus=False):
        if n <= 0 or not self.can_ask_whither():
            return []
        sm, N, V = self._known_sm()
        r = self.rng(where, "whither")
        verbs = [k for k, v in V.items() if v["to"] and v["forms"].get(("3", "S")) and v["ro"][2]]
        places = [p for p, v in N.items() if v["to"] and self.image(p) and sm.phrase(p, "A", "S")]
        subjects = [s for s, v in N.items() if {"person", "human"} <= v["tags"] and sm.phrase(s, "N", "S")]

        def can_go(s, vk, p):
            if V[vk]["to"] == "inside" and "inside" not in N[p]["tags"]:
                return False
            return s != p and bool(N[s]["tags"] & (N[p]["to_who"] or N[p]["who"]))
        combos = self._focus_first(r, [(s, vk, p) for p in places for vk in verbs for s in subjects if can_go(s, vk, p)],
                                   focus, only_focus)
        out, used = [], {(a, b) for kind, a, b in self._asked if kind == "whither"}
        en = self.knows("ἐν")
        for varied in (True, False):
            for s, vk, p in combos:
                if len(out) >= n:
                    break
                if (s, p) in used or (varied and any(s == a or p == b for a, b in used)):
                    continue
                acc, dat = sm.phrase(p, "A", "S"), sm.phrase(p, "D", "S")
                ans = self._gr(["εἰς"] + acc["gr"])
                # capcana: acelasi loc cu ἐν + dativ („unde este”, nu „încotro merge”)
                trap = self._gr(["ἐν"] + dat["gr"]) if en and dat and N[p]["in"] else None
                wrong = self._distinct(r, [x for x in places if not self.shows(s, x)], [p], 1 if trap else 2)
                if not wrong:
                    continue
                opts = [ans] + ([trap] if trap else []) + [self._gr(["εἰς"] + sm.phrase(x, "A", "S")["gr"]) for x in wrong]
                f3, ro3 = V[vk]["forms"][("3", "S")], V[vk]["ro"][2]
                subj = sm.phrase(s, "N", "S")
                q = self._gr(["ποῦ", f3] + subj["gr"]) + ";"
                used.add((s, p))
                self._asked.add(("whither", s, p))
                why = (f"ποῦ {f3} {' '.join(subj['gr'])}; = „Încotro {ro3} {subj['ro']}?” (ποῦ înseamnă „unde?” și „încotro?”). "
                       f"Poza arată {self.with_article(p)} („{self.gloss(p)}”), deci: {ans} = „{N[p]['to']}”. "
                       f"După εἰς, cuvântul stă la acuzativ: {self.lemma_text(p)} → {acc['gr'][-1]}.")
                if trap:
                    why += f" {trap} = „{N[p]['in']}”: arată unde este cineva, nu încotro merge."
                out.append(self._question("pic_whither", q, opts, why, f"{q} {ans}.",
                                          f"Încotro {ro3} {subj['ro']}? {self._cap(N[p]['to'])}.", img=self.image(p), lemma=p))
        return out

    # --- „Cine vorbește?” (unitatea 7): τῷ Πέτρῳ λέγει ὁ Ἰησοῦς. τίς λέγει; -> ὁ Ἰησοῦς (nominativul)
    def can_ask_who(self):
        return self.knows("τίς", "λέγω")

    def who_items(self, where, n, focus=(), only_focus=False):
        if n <= 0 or not self.can_ask_who():
            return []
        sm, N, V = self._known_sm()
        r = self.rng(where, "who")
        people = [k for k, v in N.items() if "person" in v["tags"] and sm.phrase(k, "N", "S")]
        combos = []
        for vk, v in V.items():
            if not v["forms"].get(("3", "S")) or not v["ro"][2]:
                continue
            subs = [s for s in people if N[s]["tags"] & v["subj"]]
            # cui? λέγει τῷ Πέτρῳ (nu „îi dă lui Petru” fara ce anume: δίδωμι cere si un complement)
            if v["dat"] and not v["dat_obj"] and "dative" in self.learned:
                combos += [(s, vk, t, "D") for s in subs for t in people if t != s and N[t]["gen"] and sm.phrase(t, "D", "S")]
            if v["obj"]:  # pe cine? καλεῖ τὸν Πέτρον
                # nu neutrele (τὸ τέκνον): acuzativul arata ca nominativul si n-ai sti cine face actiunea
                combos += [(s, vk, o, "A") for s in subs for o in people
                           if o != s and v["obj"] & N[o]["tags"] and sm.phrase(o, "A", "S")
                           and sm.phrase(o, "A", "S")["gr"] != sm.phrase(o, "N", "S")["gr"]]
        combos = self._focus_first(r, combos, focus, only_focus)
        out, used = [], {(a, b) for kind, a, b in self._asked if kind == "who"}
        for s, vk, o, case in combos:
            if len(out) >= n:
                break
            if (s, vk) in used or any(s == a for a, _ in used):
                continue
            v = V[vk]
            f3 = v["forms"][("3", "S")]
            subj, obj = sm.phrase(s, "N", "S"), sm.phrase(o, case, "S")
            third = self._distinct(r, [x for x in people if x not in (s, o)], [], 1)
            opts = [self._gr(sm.phrase(x, "N", "S")["gr"]) for x in [s, o] + third]
            order = len(out) % 3  # intai cu complementul la inceput: asa nu ghicesti dupa locul cuvintelor
            parts = [obj["gr"], [f3], subj["gr"]] if order == 0 else [[f3], obj["gr"], subj["gr"]] if order == 1 else [subj["gr"], [f3], obj["gr"]]
            sent = self._gr([w for p_ in parts for w in p_]) + "."
            q = f"τίς {f3};"
            if case == "D":
                vro = v["dat"][2]
                ro_sent = f"{subj['ro']} {vro} {N[o]['gen']}"
                role = f"{' '.join(obj['gr'])} e la dativ (cui?)"
            else:
                vro = v["ro"][2]
                ro_sent = sm.ro_clause(subj["ro"], vro, o, "S")
                role = f"{' '.join(obj['gr'])} e la acuzativ (pe cine?)"
            used.add((s, vk))
            self._asked.add(("who", s, vk))
            why = (f"τίς {f3}; = „Cine {v['ro'][2]}?”. Cine face acțiunea stă la nominativ: {opts[0]}; "
                   f"{role}. Ordinea cuvintelor nu contează, terminațiile arată cine ce face. "
                   f"Propoziția: „{self._cap(ro_sent)}.”")
            out.append(self._question("q_who", f"{sent}\n{q}", opts, why, f"{sent} {q} {opts[0]}.",
                                      f"{self._cap(ro_sent)}. Cine {v['ro'][2]}? {self._cap(subj['ro'])}."))
        return out

    # --- „Cine ești?” (unitatea 8): σὺ τίς εἶ; cu poza unui om -> γυνή εἰμι
    def can_ask_whoami(self):
        return "persons" in self.learned and self.knows("τίς", "εἰμί", "σύ")

    def whoami_items(self, where, n, focus=(), only_focus=False):
        if n <= 0 or not self.can_ask_whoami():
            return []
        sm, N, _ = self._known_sm()
        r = self.rng(where, "whoami")
        who = [k for k in N if k in self._whoami_set and self.image(k) and N[k]["one"]]
        asked = self._focus_first(r, [(k,) for k in who], focus, only_focus)
        out = []
        for (k,) in asked:
            if len(out) >= n:
                break
            if ("whoami", k, None) in self._asked:
                continue
            pool = [x for x in who if x != k and not self.shows(k, x) and not self.same_meaning(k, x)]
            r.shuffle(pool)
            wrong = []
            for x in pool:
                if len(wrong) < 2 and not any(self.same_meaning(x, y) for y in wrong):
                    wrong.append(x)
            if not wrong:
                continue
            self._asked.add(("whoami", k, None))
            opts = [self._gr([self.lemma_text(x), "εἰμι"]) + "." for x in [k] + wrong]
            q = "σὺ τίς εἶ;"
            one = N[k]["one"]
            why = (f"σὺ τίς εἶ; = „Tu cine ești?” (Ioan 1:19). În poză este {self.with_article(k)} („{self.gloss(k)}”), "
                   f"deci răspunzi: {opts[0]} = „Sunt {one}.” εἰμί = (eu) sunt: terminația arată persoana, "
                   f"așa că ἐγώ nu e nevoie.")
            out.append(self._question("pic_whoami", q, opts, why, f"{q} {opts[0]}", f"Tu cine ești? Sunt {one}.",
                                      img=self.image(k), lemma=k))
        return out

    # --- „Ce faci?” (unitatea 8): τί ποιεῖς; cu poza unei actiuni -> γράφω.
    def can_ask_whatdo(self):
        return "persons" in self.learned and self.knows("τίς", "ποιέω")

    def whatdo_items(self, where, n, focus=(), only_focus=False):
        if n <= 0 or not self.can_ask_whatdo():
            return []
        sm, _, V = self._known_sm()
        r = self.rng(where, "whatdo")
        verbs = [k for k in V if k in self._whatdo_set and self.image(k)]
        asked = self._focus_first(r, [(k,) for k in verbs], focus, only_focus)
        out = []
        for (k,) in asked:
            if len(out) >= n:
                break
            if ("whatdo", k, None) in self._asked:
                continue
            you = (len([a for a in self._asked if a[0] == "whatdo"]) % 2 == 0)  # pe rand: „ce faci?” / „ce face?”
            p, q, q_ro = ((("1", "S"), "τί ποιεῖς;", "Ce faci?") if you else (("3", "S"), "τί ποιεῖ;", "Ce face?"))
            pool = [x for x in verbs if x != k and x not in self._always_true and not self.same_meaning(x, k)
                    and V[x]["forms"].get(p) and V[x]["ro"][PIDX_RO[p]]]
            r.shuffle(pool)
            wrong = pool[:2]
            if not wrong or not V[k]["forms"].get(p) or not V[k]["ro"][PIDX_RO[p]]:
                continue
            self._asked.add(("whatdo", k, None))
            opts = [V[x]["forms"][p] + "." for x in [k] + wrong]
            ro = V[k]["ro"][PIDX_RO[p]]
            why = (f"{q} = „{q_ro}” (de la ποιέω = a face). Poza arată pe cineva care {V[k]['ro'][2]}: "
                   f"{opts[0]} = „{self._cap(ro)}.”" + (" La „eu”, terminația e -ω." if you and opts[0].endswith("ω.") else ""))
            out.append(self._question("pic_whatdo", q, opts, why, f"{q} {opts[0]}", f"{q_ro} {self._cap(ro)}.",
                                      img=self.image(k), lemma=k))
        return out

    # --- „Al cui?” (unitatea 9): ὁ Ἰωάννης βλέπει τὸν οἶκον τοῦ Πέτρου. τίνος ἐστὶν ὁ οἶκος; -> τοῦ Πέτρου
    def can_ask_whose(self):
        return "genitive" in self.learned and self.knows("τίς", "εἰμί")

    def whose_items(self, where, n, focus=(), only_focus=False):
        if n <= 0 or not self.can_ask_whose():
            return []
        sm, N, V = self._known_sm()
        r = self.rng(where, "whose")
        owners = [k for k, v in N.items() if "person" in v["tags"] and v["gen"] and sm.phrase(k, "G", "S")]
        combos = []
        for vk, v in V.items():
            if not v["obj"] or not v["forms"].get(("3", "S")):
                continue
            objs = [o for o in N if "poss" in N[o]["tags"] and v["obj"] & N[o]["tags"] and sm.phrase(o, "A", "S")]
            subs = [s for s in owners if N[s]["tags"] & v["subj"]]
            combos += [(s, vk, o, w) for s in subs for o in objs for w in owners
                       if len({s, o, w}) == 3 and sm.can_own(o, w)
                       and "god" not in N[s]["tags"] & N[w]["tags"]]  # nu „Dumnezeu vede puterea Domnului”
        combos = self._focus_first(r, combos, focus, only_focus)
        out, used = [], {(a, b) for kind, a, b in self._asked if kind == "whose"}
        for s, vk, o, w in combos:
            if len(out) >= n:
                break
            if (o, w) in used or any(o == a for a, _ in used):
                continue
            v = V[vk]
            subj, obj, own = sm.phrase(s, "N", "S"), sm.phrase(o, "A", "S"), sm.phrase(w, "G", "S")
            nom = sm.phrase(o, "N", "S")
            sent = self._gr(subj["gr"] + [v["forms"][("3", "S")]] + obj["gr"] + own["gr"]) + "."
            q = self._gr(["τίνος", "ἐστιν"] + nom["gr"]) + ";"
            holder = sm.phrase(s, "G", "S")
            opts = [self._gr(own["gr"]), self._gr(sm.phrase(w, "N", "S")["gr"])]
            if holder:
                opts.append(self._gr(holder["gr"]))
            al = "A" if N[o]["rg"] == "f" else "Al"
            ro_sent = sm.ro_clause(subj["ro"], v["ro"][2], o, "S", gen=N[w]["gen"])
            used.add((o, w))
            self._asked.add(("whose", o, w))
            why = (f"τίνος ἐστὶν {' '.join(nom['gr'])}; = „{al} cui este {N[o]['ro']}?” (τίνος = al cui?, genitivul lui τίς). "
                   f"În propoziție, {opts[0]} stă la genitiv lângă {' '.join(obj['gr'])}: „{N[o]['ro']} {N[w]['gen']}”. "
                   f"{' '.join(subj['gr'])} doar {v['ro'][2]}; nu e al lui. Propoziția: „{self._cap(ro_sent)}.”")
            out.append(self._question("q_whose", f"{sent}\n{q}", opts, why, f"{sent} {q} {opts[0]}.",
                                      f"{self._cap(ro_sent)}. {al} cui este {N[o]['ro']}? {al} {N[w]['gen']}."))
        return out

    # --- „Câți?” (unitatea 11): ἔχω δύο ἰχθύας καὶ πέντε ἄρτους. πόσους ἰχθύας ἔχω; -> δύο
    HOWMANY = ("δύο", "τρεῖς", "πέντε", "δώδεκα")

    def can_ask_howmany(self):
        nums = [w for w in self.HOWMANY if self.knows(w)]
        return len(nums) >= 3 and self.knows("πόσος", "ἔχω", "καί")

    def _numeral(self, word, g):
        """Numeralul la acuzativ plural (τρεῖς / τρία; celelalte nu se declina)."""
        if word == "τρεῖς":
            f = self.d.find_form(self.d.resolve(word), f"A-AP{g}") or self.d.find_form(self.d.resolve(word), f"A-NP{g}")
            return grave_to_acute(f) if f else None
        return word

    def _poso(self, g):
        """πόσους / πόσας / πόσα (acuzativ plural); in text πόσος e marcat Q-, nu A-."""
        k = self.d.resolve("πόσος")
        return self.d.find_form(k, f"Q-AP{g}") or self.d.find_form(k, f"A-AP{g}")

    def howmany_items(self, where, n, focus=(), only_focus=False):
        if n <= 0 or not self.can_ask_howmany():
            return []
        sm, N, V = self._known_sm()
        r = self.rng(where, "howmany")
        have = self.d.resolve("ἔχω")
        nums = [w for w in self.HOWMANY if self.knows(w)]
        pos_ = self.d.resolve("πόσος")
        things = [k for k, v in N.items() if "object" in v["tags"] and v["many"] and not v["name"]
                  and v["forms"].get(("A", "P")) and self._poso(v["g"])]
        owners = [None] + [k for k, v in N.items() if {"person", "human"} <= v["tags"] and sm.phrase(k, "N", "S")]
        combos = [(a, b, w) for a in things for b in things for w in owners if a != b and N[a]["ro"] != N[b]["ro"]]
        combos = self._focus_first(r, combos, focus, only_focus)
        out, used = [], {a for kind, a, _ in self._asked if kind == "howmany"}
        for a, b, w in combos:
            if len(out) >= n:
                break
            if a in used:
                continue
            na, nb = r.sample(nums, 2)
            fa, fb_ = self._numeral(na, N[a]["g"]), self._numeral(nb, N[b]["g"])
            third = [x for x in nums if x not in (na, nb)]
            ft = self._numeral(third[0], N[a]["g"]) if third else None
            if not fa or not fb_:
                continue
            verb = sm.verbs[have]["forms"][("1", "S") if w is None else ("3", "S")]
            head = [verb] if w is None else sm.phrase(w, "N", "S")["gr"] + [verb]
            sent = self._gr(head + [fa, N[a]["forms"][("A", "P")], "καί", fb_, N[b]["forms"][("A", "P")]]) + "."
            pq = grave_to_acute(self._poso(N[a]["g"]))
            q = self._gr([pq, N[a]["forms"][("A", "P")], verb] + ([] if w is None else sm.phrase(w, "N", "S")["gr"])) + ";"
            opts = [fa, fb_] + ([ft] if ft else [])
            rg = "m" if N[a]["rg"] == "m" else "f"
            cat = "Câți" if rg == "m" else "Câte"
            def n_ro(x, k):
                return NUM_RO[x]["m" if N[k]["rg"] == "m" else "f"]
            who_ro = "am" if w is None else f"are {N[w]['ro']}"
            ro_sent = (f"{'Am' if w is None else self._cap(N[w]['ro']) + ' are'} {n_ro(na, a)} {N[a]['many']} "
                       f"și {n_ro(nb, b)} {N[b]['many']}")
            used.add(a)
            self._asked.add(("howmany", a, None))
            why = (f"{q} = „{cat} {N[a]['many']} {who_ro}?” ({pq} = câți?, de la πόσος). "
                   f"În propoziție, {fa} stă lângă {N[a]['forms'][('A', 'P')]} ({N[a]['many']}), iar {fb_} lângă "
                   f"{N[b]['forms'][('A', 'P')]} ({N[b]['many']}). Propoziția: „{ro_sent}.”")
            out.append(self._question("q_howmany", f"{sent}\n{q}", opts, why, f"{sent} {q} {fa}.",
                                      f"{ro_sent}. {cat} {N[a]['many']} {who_ro}? {self._cap(n_ro(na, a))}."))
        return out

    # --- „Când?” (unitatea 12): τότε ὁ Ἰησοῦς ἔρχεται εἰς τὴν πόλιν. πότε ἔρχεται; -> τότε
    def _time_phrases(self):
        out = [(["νῦν"], "acum"), (["τότε"], "atunci")]
        out = [(w, ro) for w, ro in out if self.knows(w[0])]
        if self.knows("ἐκεῖνος", "ἡμέρα", "ἐν"):
            out.append((["ἐν", "ἐκείνῃ", "τῇ", "ἡμέρᾳ"], "în ziua aceea"))
        if self.knows("ἐκεῖνος", "ὥρα", "ἐν"):
            out.append((["ἐν", "ἐκείνῃ", "τῇ", "ὥρᾳ"], "în ceasul acela"))
        return out

    def can_ask_when(self):
        return self.knows("πότε") and len(self._time_phrases()) >= 2 and self.can_ask_whither()

    def when_items(self, where, n, focus=(), only_focus=False):
        if n <= 0 or not self.can_ask_when():
            return []
        sm, N, V = self._known_sm()
        r = self.rng(where, "when")
        times = self._time_phrases()
        verbs = [k for k, v in V.items() if v["to"] and v["forms"].get(("3", "S")) and v["ro"][2]]
        places = [p for p, v in N.items() if v["to"] and sm.phrase(p, "A", "S")]
        subjects = [s for s, v in N.items() if {"person", "human"} <= v["tags"] and sm.phrase(s, "N", "S")]
        combos = [(s, vk, p) for s in subjects for vk in verbs for p in places
                  if s != p and N[s]["tags"] & (N[p]["to_who"] or N[p]["who"])
                  and (V[vk]["to"] != "inside" or "inside" in N[p]["tags"])]
        combos = self._focus_first(r, combos, focus, only_focus)
        out, used = [], {a for kind, a, _ in self._asked if kind == "when"}
        for s, vk, p in combos:
            if len(out) >= n:
                break
            if s in used:
                continue
            t_gr, t_ro = times[len(out) % len(times)]
            other = [x for x in times if x[0] != t_gr]
            v = V[vk]
            f3 = v["forms"][("3", "S")]
            subj, acc = sm.phrase(s, "N", "S"), sm.phrase(p, "A", "S")
            place = ["εἰς"] + acc["gr"]
            sent = self._gr(t_gr + subj["gr"] + [f3] + place) + "."
            q = self._gr(["πότε", f3] + subj["gr"]) + ";"
            ans = self._gr(t_gr)
            o_time = r.choice(other)
            o_gr = self._gr(o_time[0])
            opts = [ans, self._gr(place), o_gr]
            ro_sent = f"{t_ro} {subj['ro']} {v['ro'][2]} {N[p]['to']}"
            used.add(s)
            self._asked.add(("when", s, None))
            why = (f"πότε {f3} {' '.join(subj['gr'])}; = „Când {v['ro'][2]} {subj['ro']}?”. Răspunsul spune timpul: "
                   f"{ans} = „{t_ro}”. {opts[1]} răspunde la ποῦ; („încotro?”), iar {o_gr} = „{o_time[1]}” "
                   f"nu e în propoziție. Propoziția: „{self._cap(ro_sent)}.”")
            out.append(self._question("q_when", f"{sent}\n{q}", opts, why, f"{sent} {q} {ans}.",
                                      f"{self._cap(ro_sent)}. Când {v['ro'][2]} {subj['ro']}? {self._cap(t_ro)}."))
        return out

    def _wrap(self, fn, where, arg, l, msg):
        out = fn(where, int(arg), focus=self._focus(l))
        if not out:
            raise CompileError(f"{where}: {msg}")
        return out

    def ex_whither(self, where, arg, allow, l, u):
        return self._wrap(self.whither_items, where, arg, l, "„Încotro?” are nevoie de ποῦ, εἰς, un verb de mers și locuri cu poze")

    def ex_who(self, where, arg, allow, l, u):
        return self._wrap(self.who_items, where, arg, l, "„Cine vorbește?” are nevoie de τίς, λέγω și de persoane învățate")

    def ex_whoami(self, where, arg, allow, l, u):
        return self._wrap(self.whoami_items, where, arg, l, "„Cine ești?” are nevoie de σύ, τίς, εἰμί (toate persoanele) și de poze cu oameni")

    def ex_whatdo(self, where, arg, allow, l, u):
        return self._wrap(self.whatdo_items, where, arg, l, "„Ce faci?” are nevoie de ποιέω, toate persoanele și verbe cu poze")

    def ex_whose(self, where, arg, allow, l, u):
        return self._wrap(self.whose_items, where, arg, l, "„Al cui?” are nevoie de genitiv (`teaches: [genitive]`), τίς, εἰμί")

    def ex_howmany(self, where, arg, allow, l, u):
        return self._wrap(self.howmany_items, where, arg, l, "„Câți?” are nevoie de πόσος, ἔχω, καί și de cel puțin trei numerale")

    def ex_when(self, where, arg, allow, l, u):
        return self._wrap(self.when_items, where, arg, l, "„Când?” are nevoie de πότε și de cel puțin două răspunsuri de timp")

    def _focus(self, l):
        return {self.d.resolve(nfc(str(w))) for w in (l or {}).get("vocab", []) or []} - {None}

    def ex_yesno(self, where, arg, allow, l, u):
        out = self.yes_no_items(where, int(arg), focus=self._focus(l))
        if not out:
            raise CompileError(f"{where}: „Da sau nu?” are nevoie de βλέπω, ναί, οὐ și de cuvinte cu poze")
        return out

    def ex_what(self, where, arg, allow, l, u):
        out = self.what_items(where, int(arg), focus=self._focus(l))
        if not out:
            raise CompileError(f"{where}: „Ce este?” are nevoie de τίς, εἰμί și de cel puțin două cuvinte cu poze")
        return out

    def ex_where(self, where, arg, allow, l, u):
        out = self.where_items(where, int(arg), focus=self._focus(l))
        if not out:
            raise CompileError(f"{where}: „Unde?” are nevoie de ποῦ, ἐν, εἰμί și de locuri învățate (cu poze)")
        return out

    def ex_review(self, where, arg, allow, l, u):
        """Recapitulare: cuvintele unitatii de pana acum, amestecate (sens, scris, poze, perechi)."""
        ids = {x["id"] for x in u["lessons"]}
        words = list(dict.fromkeys(k for k, lid in self.vocab_order if lid in ids))
        if not words:
            raise CompileError(f"{where}: recapitularea nu are cuvinte (nicio lecție cu vocabular înainte)")
        r = self.rng(where, "review")
        r.shuffle(words)
        out = []
        for i, k in enumerate(words[:int(arg)]):
            w, wh = self.lemma_text(k), f"{where} r{i}"
            if i % 3 == 2 and self.image(k):
                pool = self.picture_pool(k)
                if len(pool) >= 2:
                    out.append(self.ex_pic_choose(wh, k, pool, greek_prompt=True))
                    continue
            out.append(self.ex_ro_gr(wh, w, set(), None, u) if i % 3 == 1 else self.ex_gr_ro(wh, w, set(), None, u))
        rest = self.match_chunk(words[int(arg):] or words)
        if len(rest) >= 3:
            out.append(self.ex_match(where + " rm", [self.lemma_text(k) for k in rest[:5]], set(), None, u))
        return out

    # ------------------------------------------------------------ tipuri
    def ex_letter(self, where, letter, allow, l, u):
        letter = nfc(str(letter))
        if letter in COMBOS:
            sound, note, example = COMBOS[letter]
            pool = [c[0] for c in COMBOS.values()] + ["a", "o", "e", "i", "u"]
            r = self.rng(where)
            tr = T.COMBO_TRAPS.get(letter, [])
            opts = self.with_traps(r, sound, r.sample(tr, len(tr)), pool)
            return {"k": "letter", "t": "mc", "q": "Cum se citește combinația?", "gr": letter,
                    "audio": self.add_audio(combo_audio(letter), example), "opts": opts, "ans": 0,
                    "why": f"{letter} se citește „{sound}”. {note}".strip()}
        info = LETTER.get(letter.lower()) or UPPER.get(letter)
        if not info:
            raise CompileError(f"{where}: „{letter}” nu e o literă grecească")
        sound = info[4]
        r = self.rng(where)
        pool = sorted({x[4] for x in LETTERS})
        tr = (T.UPPER_SOUND_TRAPS if letter != letter.lower() else T.LETTER_SOUND_TRAPS).get(letter, [])
        opts = self.with_traps(r, sound, tr[:1] + r.sample(tr[1:], len(tr) - 1), pool)
        return {"k": "letter", "t": "mc", "q": "Ce sunet are litera?", "gr": letter,
                "audio": LETTER_AUDIO.get(info[0]) if info[0] in LETTER_AUDIO else None,
                "opts": opts, "ans": 0,
                "why": f"{info[0]} / {info[1]} se numește {info[3]} și se citește „{sound}”. {info[5]}".strip()}

    def ex_audio_letter(self, where, letter, allow, l, u):
        letter = nfc(str(letter))
        info = LETTER[letter]
        r = self.rng(where)
        pool = [x[0] for x in LETTERS]
        alike = T.name_alike(letter)
        opts = self.with_traps(r, letter, r.sample(alike, len(alike)), pool)
        self.add_audio(LETTER_AUDIO[letter], info[2])
        return {"k": "audio_letter", "t": "mc", "q": "Ascultă și alege litera", "audio": LETTER_AUDIO[letter],
                "opts": opts, "greekOpts": True, "ans": 0,
                "why": f"Ai auzit numele literei {letter}: „{info[3]}”. Se citește „{info[4]}”."}

    def ex_upper(self, where, letter, allow, l, u):
        letter = nfc(str(letter))
        info = UPPER.get(letter)
        if not info:
            raise CompileError(f"{where}: „{letter}” nu e majusculă grecească")
        r = self.rng(where)
        opts = self.with_traps(r, info[0], T.UPPER_SHAPE_TRAPS.get(letter, []), [x[0] for x in LETTERS])
        return {"k": "upper", "t": "mc", "q": "Care e litera mică pentru această majusculă?", "gr": letter,
                "opts": opts, "greekOpts": True, "ans": 0,
                "why": f"{info[1]} este majuscula lui {info[0]} ({info[3]}). {info[5]}".strip()}

    def _pool_words(self, l, u):
        words = []
        for spec in (l or {}).get("exercises", []) or []:
            for k in ("read", "type", "listen"):
                if k in spec and isinstance(spec[k], str):
                    words.append(nfc(spec[k]))
        words += [self.lemma_text(k) for k in self.option_keys()]
        return words

    def ex_read(self, where, word, allow, l, u):
        word = nfc(str(word))
        self.check_word(where, word, allow)
        p = pronounce_word(word)
        r = self.rng(where)
        pool = [pronounce_word(w) for w in self._pool_words(l, u)]
        near = [x for x in pool if abs(len(x) - len(p)) <= 2]
        traps = T.pick_pron_traps(word, r)
        opts = self.with_traps(r, p, [t for t, _ in traps], near if len(set(near)) > 4 else pool)
        notes = list(dict.fromkeys(nt for t, nt in traps if nt and t in opts))
        return {"k": "read", "t": "mc", "q": "Cum se citește?", "gr": word, "audio": self.word_audio(word),
                "opts": opts, "ans": 0,
                "why": f"{word} se citește „{p}”: {pron_breakdown(word)}." +
                       ("" if not pron_rules(word) else " Reguli: " + "; ".join(pron_rules(word)) + ".") +
                       ("" if not notes else " Atenție: " + "; ".join(notes) + ".")}

    def ex_gr_ro(self, where, word, allow, l, u):
        key = self.need_lemma(where, str(word))
        w = self.lemma_text(key)
        g = self.gloss(key)
        r = self.rng(where, w, "gr_ro")
        pos = self.d.pos(key)
        keys = self.option_keys()
        same = [self.gloss(k) for k in keys if self.d.pos(k) == pos and k != key]
        other = [self.gloss(k) for k in keys if k != key]
        trap = self.look_alike_glosses(r, key, keys)
        opts = [g] + trap + self.pick_gloss(r, [p for p in (same if len(set(same)) >= 6 else other) if p not in trap],
                                            g, 3 - len(trap))
        if len(opts) < 3:  # la inceput sunt prea putine cuvinte invatate: macar 3 variante
            rest = [self.gloss(k) for k in self.all_vocab if k != key and self.gloss(k) not in opts]
            opts += self.pick_gloss(r, rest, g, 3 - len(opts))
        e = self.d.lex(key)
        why = f"{w} (se citește „{pronounce_word(w)}”) înseamnă „{g}”. Apare de {self.d.freq[key]} ori în Noul Testament."
        return {"k": "gr_ro", "t": "mc", "q": "Ce înseamnă?", "gr": w, "audio": self.lemma_audio(key),
                "opts": opts, "ans": 0, "why": why, "lemma": key}

    def ex_ro_gr(self, where, word, allow, l, u):
        key = self.need_lemma(where, str(word))
        w = self.lemma_text(key)
        r = self.rng(where, w, "ro_gr")
        pos = self.d.pos(key)
        aw = self._gwords(self.gloss(key))
        # variantele grecesti: doar cuvinte invatate (plus capcanele pe litere, care nu sunt cuvinte)
        ok = [k for k in self.option_keys() if k != key and not (self._gwords(self.gloss(k)) & aw)]
        same = [self.lemma_text(k) for k in ok if self.d.pos(k) == pos]
        other = [self.lemma_text(k) for k in ok]
        opts = self.with_traps(r, w, self.spelling_traps(r, w), same if len(set(same)) >= 6 else other)
        return {"k": "ro_gr", "t": "mc", "q": f"Cum se spune în greacă „{self.gloss(key)}”?", "opts": opts,
                "greekOpts": True, "ans": 0, "lemma": key,
                "why": f"„{self.gloss(key)}” = {w} (se citește „{pronounce_word(w)}”)."}

    def match_chunk(self, keys):
        """Cuvintele pentru „potrivește perechile”, fara doua sensuri cu un cuvant comun
        („trup” si „carne, trup”): altfel perechile s-ar putea potrivi in doua feluri."""
        out, seen = [], set()
        for k in keys:
            ws = self._gwords(self.gloss(k))
            if ws & seen:
                continue
            out.append(k)
            seen |= ws
        return out

    def ex_match(self, where, words, allow, l, u):
        pairs = []
        for w in words:
            key = self.need_lemma(where, str(w))
            pairs.append({"l": self.lemma_text(key), "r": self.gloss(key)})
        return {"k": "match", "t": "match", "q": "Potrivește perechile", "pairs": pairs,
                "why": "; ".join(f"{p['l']} = {p['r']}" for p in pairs)}

    def ex_match_audio(self, where, items, allow, l, u):
        pairs = []
        for it in items:
            it = nfc(str(it))
            if it in LETTER_AUDIO:
                pairs.append({"la": LETTER_AUDIO[it], "r": it})
                self.add_audio(LETTER_AUDIO[it], LETTER[it][2])
            else:
                self.check_word(where, it, allow)
                pairs.append({"la": self.word_audio(it), "r": it})
        return {"k": "match_audio", "t": "match", "q": "Ascultă și potrivește", "pairs": pairs, "greekRight": True,
                "why": "; ".join(f"{p['r']} se citește „{LETTER[p['r']][3] if p['r'] in LETTER else pronounce_word(p['r'])}”" for p in pairs)}

    def ex_article(self, where, arg, allow, l, u):
        if isinstance(arg, dict):
            form = nfc(arg["form"])
            key, code = self.morph_of(where, form, arg.get("lemma"), arg.get("code"))
            d = M.parse(code)
            if d["pos"] != "N":
                raise CompileError(f"{where}: {form} nu e substantiv ({code})")
            art = M.ARTICLE[(d["case"], d["number"], d["gender"])]
            same_g = sorted({v for (c, n, g), v in M.ARTICLE.items() if g == d["gender"]})
            r = self.rng(where)
            opts = [art] + self.pick(r, same_g, {art}, 3)
            why = (f"{form} este {M.CASE[d['case']]} {M.NUM[d['number']]}, iar {self.lemma_text(key)} e "
                   f"{GEN_RO[d['gender']]}, deci articolul e {art}. {self.ending_hint(key, d)}")
            return {"k": "article", "t": "mc", "q": "Alege articolul potrivit", "gr": "___ " + form,
                    "opts": opts, "greekOpts": True, "ans": 0, "why": why, "code": code, "form": form, "lemma": key}
        key = self.need_lemma(where, str(arg))
        lem = self.lemma_text(key)
        g = self.d.gender(key)
        if not g:
            raise CompileError(f"{where}: {lem} nu apare ca substantiv în NT")
        art = M.ARTICLE[("N", "S", g)]
        b = bare_f(lem)
        entry = self.dict_entry(key)
        why = f"{lem} are articolul {art} pentru că este {GEN_RO[g]}. În dicționar apare „{entry}”: articolul din dicționar îți spune genul. "
        if b.endswith("ος") and g == "M":
            why += "Se potrivește și tiparul obișnuit: -ος → masculin (ὁ)."
        elif b.endswith("ος") and g == "F":
            why += "Atenție, excepție: se termină în -ος, dar e feminin. Decide articolul din dicționar (ἡ), nu terminația."
        elif b.endswith(("η", "α")) and g == "F":
            why += "Se potrivește tiparul obișnuit: -η / -α → feminin (ἡ)."
        elif b.endswith("ον") and g == "N":
            why += "Se potrivește tiparul obișnuit: -ον → neutru (τό)."
        elif b.endswith("ης") and g == "M":
            why += "Atenție: deși are -η-, cuvintele în -ης de felul acesta sunt masculine (ca ὁ προφήτης)."
        else:
            why += "Terminația nu te ajută aici: memorează articolul împreună cu cuvântul."
        return {"k": "article", "t": "mc", "q": "Ce articol are substantivul?", "gr": "___ " + lem,
                "sub": self.gloss(key), "opts": ["ὁ", "ἡ", "τό"], "greekOpts": True, "ans": ["ὁ", "ἡ", "τό"].index(art),
                "fixedOrder": True, "why": why, "lemma": key}

    def ex_parse(self, where, arg, allow, l, u):
        if isinstance(arg, str):
            arg = {"form": arg}
        form = nfc(arg["form"])
        ask = arg.get("ask", "cn")
        key, code = self.morph_of(where, form, arg.get("lemma"), arg.get("code"))
        d = M.parse(code)
        if "case" not in d:
            raise CompileError(f"{where}: {form} ({code}) nu are caz")
        r = self.rng(where)
        if ask == "case":
            ans = M.CASE[d["case"]]
            opts = [ans] + self.pick(r, [M.CASE[c] for c in CASES], {ans}, 3)
            q = "În ce caz este?"
        elif ask == "gender":
            ans = M.GEN[d["gender"]]
            opts = ["masculin", "feminin", "neutru"]
            q = "Ce gen are?"
        elif ask == "number":
            ans = M.NUM[d["number"]]
            opts = ["singular", "plural"]
            q = "Ce număr are?"
        elif ask == "cgn":
            ans = f"{M.CASE[d['case']]} {M.NUM[d['number']]} {M.GEN[d.get('gender', 'M')]}"
            pool = [f"{M.CASE[c]} {M.NUM[n]} {M.GEN[g]}" for c in CASES for n in "SP" for g in "MFN"]
            near = [p for p in pool if p.split()[2] == ans.split()[2] or p.split()[0] == ans.split()[0]]
            opts = [ans] + self.pick(r, near, {ans}, 3)
            q = "Caz, număr și gen?"
        else:
            ans = f"{M.CASE[d['case']]} {M.NUM[d['number']]}"
            pool = [f"{M.CASE[c]} {M.NUM[n]}" for c in CASES for n in "SP"]
            opts = [ans] + self.pick(r, pool, {ans}, 3)
            q = "Ce caz și ce număr?"
        if ans not in opts:
            opts = [ans] + opts
        hint = self.ending_hint(key, d) if d["pos"] == "N" else ""
        why = (f"{form} = {M.describe(code)} (cod Nestle1904: {code}), de la {self.lemma_text(key)} „{self.gloss(key)}”. "
               f"{hint} Amintește-ți: {CASE_USE[d['case']]}.")
        ctx = arg.get("context")
        return {"k": "parse", "t": "mc", "q": q, "gr": form, "sub": ctx or "", "audio": self.word_audio(form),
                "opts": opts, "ans": opts.index(ans), "why": why.strip(), "code": code, "form": form, "lemma": key,
                "fixedOrder": ask in ("gender", "number")}

    def ex_ending(self, where, arg, allow, l, u):
        form = nfc(arg["form"])
        stem = nfc(arg["stem"])
        if not form.startswith(stem):
            raise CompileError(f"{where}: {form} nu începe cu {stem}")
        end = form[len(stem):]
        if form in allow:
            key = self.need_lemma(where, arg["lemma"])
            code = M.clean(arg["code"])
        else:
            key, code = self.morph_of(where, form, arg.get("lemma"), arg.get("code"), finite=True)
        d = M.parse(code)
        opts = [end] + [nfc(o) for o in arg.get("options", []) if nfc(o) != end]
        if len(opts) < 3:
            raise CompileError(f"{where}: dă cel puțin 2 opțiuni greșite")
        if d["pos"] == "V":
            label = f"{PERS_RO[d['person']]} {M.NUM[d['number']]}: {PRON_RO[(d['person'], d['number'])]}"
            shown = f"{stem}___"
            hint = f"Terminația -{end} = {PERS_RO[d['person']]} {M.NUM[d['number']]}."
        else:
            label = f"{M.CASE[d['case']]} {M.NUM[d['number']]}"
            art = M.ARTICLE.get((d["case"], d["number"], d.get("gender")), "") if d["pos"] in ("N", "A") else ""
            shown = (before_word(art) + " " if art and arg.get("article", True) else "") + stem + "___"
            hint = self.ending_hint(key, d) if d["pos"] == "N" else f"Adjectivul se acordă: {M.describe(code)}."
        return {"k": "ending", "t": "mc", "q": f"Completează terminația ({label})", "gr": shown,
                "opts": opts, "greekOpts": True, "ans": 0, "code": code, "form": form, "lemma": key,
                "why": f"Forma corectă e {form} ({M.describe(code)}). {hint}".strip()}

    def ex_verb(self, where, arg, allow, l, u):
        if isinstance(arg, str):
            arg = {"form": arg}
        form = nfc(arg["form"])
        if form in allow:
            key = self.need_lemma(where, arg["lemma"])
            code = M.clean(arg["code"])
        else:
            key, code = self.morph_of(where, form, arg.get("lemma"), arg.get("code"), finite=True)
        d = M.parse(code)
        if "person" not in d:
            raise CompileError(f"{where}: {form} ({code}) nu are persoană")
        ans = f"{PERS_RO[d['person']]} {M.NUM[d['number']]}"
        opts = [f"{PERS_RO[p]} {M.NUM[n]}" for n in "SP" for p in "123"]
        b = bare_f(form)
        hint = ""
        lem = self.lemma_text(key)
        if lem == "εἰμί":
            hint = "Formele lui εἰμί la prezent: εἰμί, εἶ, ἐστί(ν), ἐσμέν, ἐστέ, εἰσί(ν)."
        else:
            for e, p, n in VERB_END:
                if b.endswith(e):
                    if (p, n) != (d["person"], d["number"]):
                        self.err(where, f"terminația -{e} din {form} nu se potrivește cu codul {code}")
                    hint = f"Terminația -{e} arată {PERS_RO[p]} {M.NUM[n]}."
                    break
        why = (f"{form} = {M.describe(code)} (cod Nestle1904: {code}), de la {lem} „{self.gloss(key)}”. {hint} "
               f"Subiectul se vede din terminație: „{PRON_RO[(d['person'], d['number'])]}”.")
        return {"k": "verb", "t": "mc", "q": "Ce persoană și ce număr?", "gr": form, "sub": arg.get("context", ""),
                "audio": self.word_audio(form), "opts": opts, "ans": opts.index(ans), "fixedOrder": True,
                "why": why, "code": code, "form": form, "lemma": key}

    def ex_type(self, where, arg, allow, l, u):
        if isinstance(arg, str):
            arg = {"word": arg}
        word = nfc(arg["word"])
        self.check_word(where, word, allow)
        key = self.d.resolve(word)
        prompt = arg.get("prompt")
        if not prompt:
            if key and self.gloss(key) and self.lemma_text(key) == word:
                prompt = f"Scrie în greacă: „{self.gloss(key)}”"
            else:
                prompt = f"Scrie cuvântul care se citește „{pronounce_word(word)}”"
        return {"k": "type", "t": "type", "q": prompt, "sub": arg.get("hint", ""), "ans": word,
                "alts": [nfc(a) for a in arg.get("alts", [])],
                "why": f"Se scrie {word} (se citește „{pronounce_word(word)}”)." +
                       (f" Înseamnă „{self.gloss(key)}”." if key and self.lemma_text(key) == word and self.gloss(key) else "")}

    def ex_listen(self, where, arg, allow, l, u):
        word = nfc(arg if isinstance(arg, str) else arg["word"])
        self.check_word(where, word, allow)
        key = self.d.resolve(word)
        audio = self.lemma_audio(key) if key and self.lemma_text(key) == word else self.word_audio(word)
        if not audio:
            raise CompileError(f"{where}: „{word}” nu are audio, deci nu poate fi exercițiu de ascultare")
        return {"k": "listen", "t": "type", "q": "Ascultă și scrie în greacă", "audio": audio, "ans": word,
                "alts": [], "why": f"Ai auzit „{pronounce_word(word)}”, care se scrie {word}: {pron_breakdown(word)}."}

    def ex_sentence(self, where, arg, allow, l, u):
        gr = nfc(arg["gr"])
        ref = arg.get("ref")
        gloss_lines = []
        if ref:
            m = re.match(r"(\w+) (\d+):(\d+)", ref)
            text, ro, ws = self.d.verse(m.group(1), int(m.group(2)), int(m.group(3)))
            toks = split_words(gr)
            forms = [w[0] for w in ws]
            start = None
            sw = [bare(strip_punct(t)) for t in toks]
            bf = [bare(f) for f in forms]
            for i in range(len(forms) - len(sw) + 1):
                if bf[i:i + len(sw)] == sw:
                    start = i
                    break
            if start is None:
                raise CompileError(f"{where}: „{gr}” nu se găsește în {ref}: „{text}”")
            for f, k, c in ws[start:start + len(sw)]:
                gloss_lines.append(f"{f} = {self.gloss(k)} ({M.describe(c)})")
        else:
            for t in split_words(gr):
                self.check_word(where, t, allow)
        direction = arg.get("dir", "gr_ro")
        answers = arg["ro"] if direction == "gr_ro" else [gr]
        answers = [a if isinstance(a, str) else " ".join(a) for a in answers]
        main = answers[0].split()
        extra = arg.get("extra", [])
        why = arg.get("why", "") or ("Cuvânt cu cuvânt: " + "; ".join(gloss_lines) + "." if gloss_lines else "")
        item = {"k": "sentence", "t": "bank", "dir": direction, "ref": ref or "", "audio": None,
                "q": "Tradu în română" if direction == "gr_ro" else "Tradu în greacă",
                "gr": gr if direction == "gr_ro" else arg["ro"][0],
                "tokens": main + [nfc(x) for x in extra],
                "answers": [a.split() for a in answers], "why": why.strip()}
        if direction == "ro_gr":
            item["greekTokens"] = True
            item["tokens"] = [tile_word(t) for t in split_words(gr)] + [nfc(x) for x in extra]
            item["answers"] = [[tile_word(t) for t in split_words(gr)]]
        audio = self.add_audio(f"sent_{hashlib.sha1(gr.encode()).hexdigest()[:10]}.ogg", gr)
        if ref:
            item["audio"] = audio
        # dupa verificare, jos: textul grecesc, cum se citeste si traducerea (fara „De ce?”)
        ro_text = " ".join(arg["ro"][0]) if not isinstance(arg["ro"][0], str) else arg["ro"][0]
        item["fb"] = {"gr": gr, "pron": pronounce(gr), "mean": ro_text, "audio": audio}
        # aceeasi propozitie si ca „Ce auzi? Construiește propoziția”
        words = [tile_word(t) for t in split_words(gr)]
        extra = self._listen_extra(where, words, ref)
        heard = {"k": "listen_build", "t": "bank", "dir": "ro_gr", "ref": ref or "", "audio": audio,
                 "q": "Ce auzi? Construiește propoziția", "gr": "", "tokens": words + extra, "greekTokens": True,
                 "answers": [words], "why": (why + " " if why else "") + f"Propoziția: {gr}", "fb": item["fb"]}
        return [item, heard]

    def _listen_extra(self, where, words, ref):
        """O placuta in plus pentru „Ce auzi?”: un cuvant din acelasi verset sau unul deja invatat."""
        r = self.rng(where, "listen extra")
        have = {bare(w) for w in words}
        pool = []
        if ref:
            m = re.match(r"(\w+) (\d+):(\d+)", ref)
            _, _, ws = self.d.verse(m.group(1), int(m.group(2)), int(m.group(3)))
            learned = set(self.learned_keys())
            pool = [grave_to_acute(strip_punct(f) if self.d.lex(k)["name"] else strip_punct(f).lower())
                    for f, k, _ in ws if k in learned]
        pool = [w for w in pool if bare(w) not in have and len(bare(w)) > 2]
        if not pool:
            pool = [self.lemma_text(k) for k, _ in self.vocab_order if bare(self.lemma_text(k)) not in have]
        return self.pick(r, pool, set(), 1)

    def ex_mc(self, where, arg, allow, l, u):
        opts = [str(o) for o in arg["options"]]
        ans = str(arg["answer"])
        if ans not in opts:
            raise CompileError(f"{where}: răspunsul „{ans}” nu e printre opțiuni")
        for t in [arg.get("gr", "")] + opts:
            for w in split_words(str(t)):
                self.check_word(where, w, allow)
        item = {"k": "mc", "t": "mc", "q": arg["q"], "gr": nfc(arg.get("gr", "")), "sub": arg.get("sub", ""),
                "opts": [nfc(o) for o in opts], "ans": opts.index(ans), "why": arg.get("why", "").strip(),
                "greekOpts": all(is_greek_word(o) for o in opts), "fixedOrder": bool(arg.get("fixed", False))}
        if arg.get("audio"):
            item["audio"] = self.word_audio(nfc(arg["gr"]))
        return item
