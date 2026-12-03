"""Variante-capcana pentru exercitiile cu alegere (issue #2).

Raspunsurile gresite nu mai sunt doar cuvinte luate la intamplare: cel putin doua
seamana cu raspunsul si prind greselile tipice ale cuiva care abia invata alfabetul:

  - literele care arata ca litere latine: Λ ca A, η ca n, ν ca v, ρ ca p, χ ca x,
    ω ca w, υ ca y, γ ca y, ς ca c  (Λόγος -> „Aógos”, „Lóyoc”)
  - spiritul aspru uitat, pus unde nu e sau mutat  (ὁδός -> „odós”, „ohdós”)
  - e / ē si o / ō incurcate  (ἡμέρα -> „heméra”)
  - citirea din greaca moderna  (η -> i, β -> v, αι -> e, ει -> i)
  - diftongi si grupuri citite litera cu litera  (ου -> ou, γγ -> gg)
  - accentul pe alta silaba

Fiecare functie intoarce capcanele in ordinea preferata (cele mai „viclene” intai);
alegerea finala o face Course.with_traps din lessons.py.
"""
import unicodedata

from greek import (ACCENTS, COMBINING_ACUTE, COMBINING_CIRC, ROUGH, SMOOTH, IOTA_SUB, _mark, bare,
                   erasmian_units, nfc, pronounce_word, strip_punct)

# ------------------------------------------------------------------ literele care pacalesc ochiul
# litera mica -> (cum o citeste cine se ia dupa forma, explicatia)
LOOK_LOWER = {
    "η": ("n", "η arată ca un n, dar se citește ē"),
    "ν": ("v", "ν arată ca un v, dar se citește n"),
    "ρ": ("p", "ρ arată ca un p, dar se citește r"),
    "χ": ("x", "χ arată ca un x, dar se citește h"),
    "ω": ("w", "ω arată ca un w, dar se citește ō"),
    "υ": ("y", "υ arată ca un y, dar se citește ü"),
    "γ": ("y", "γ arată ca un y, dar se citește g"),
    "ς": ("c", "ς arată ca un c, dar e s (sigma de la sfârșit)"),
    "μ": ("u", "μ arată ca un u, dar se citește m"),
}
# majuscula de la inceputul cuvantului -> (citirea gresita, explicatia)
LOOK_UPPER = {
    "λ": ("A", "Λ arată ca un A, dar e lambda: se citește l"),
    "δ": ("A", "Δ arată ca un A, dar e delta: se citește d"),
    "η": ("H", "Η arată ca un H, dar e eta: se citește ē"),
    "ρ": ("P", "Ρ arată ca un P, dar e rho: se citește r"),
    "χ": ("X", "Χ arată ca un X, dar e hi: se citește h"),
    "υ": ("Y", "Υ arată ca un Y, dar e üpsilon: se citește ü"),
    "σ": ("E", "Σ arată ca un E, dar e sigma: se citește s"),
    "γ": ("R", "Γ arată ca un r întors, dar e gamma: se citește g"),
}
# sunet erasmic -> citirea din greaca moderna (pe care o fac si vocile TTS)
MODERN = {"ē": "i", "ü": "i", "ei": "i", "oi": "i", "üi": "i", "ai": "e", "b": "v", "au": "av", "eu": "ev"}
# grupuri citite litera cu litera
SPLIT = {"u": "ou", "ng": "gg", "nk": "gk", "nh": "gh", "nx": "gx"}
LENGTH = {"ē": "e", "ō": "o"}
_VOWEL_SND = set("aeiouēōü")


def _assemble(units, up):
    s = "".join(_mark(snd, acc) for _, snd, acc in units)
    return s[:1].upper() + s[1:] if up and s else s


def pron_traps(word):
    """Citiri gresite dar credibile ale cuvantului: [(text, explicatie)], cele mai bune intai."""
    word = strip_punct(word)
    units, up = erasmian_units(word)
    right = pronounce_word(word)
    by_kind = {k: [] for k in ("look", "breath", "length", "modern", "split", "accent")}

    def add(kind, us, note=""):
        t = _assemble(us, up)
        if t and t != right and t not in [x for v in by_kind.values() for x, _ in v]:
            by_kind[kind].append((t, note))

    has_h = bool(units) and units[0][0] == "῾"
    body = units[1:] if has_h else units
    # litere care arata ca litere latine: cate una, apoi toate odata („Aóyoc”)
    looks = []
    for i, (g, snd, acc) in enumerate(body):
        if len(g) != 1:
            continue
        if i == 0 and up and g in LOOK_UPPER:
            looks.append((i, *LOOK_UPPER[g]))
        elif g in LOOK_LOWER:
            looks.append((i, *LOOK_LOWER[g]))
    pre = units[:1] if has_h else []
    for i, fake, note in looks:
        us = body[:]
        us[i] = (us[i][0], fake, us[i][2])
        add("look", pre + us, note)
    if len(looks) >= 2:
        us = body[:]
        for i, fake, _ in looks:
            us[i] = (us[i][0], fake, us[i][2])
        add("look", pre + us, looks[0][2])
    # spiritul aspru: uitat, mutat dupa vocala sau pus pe un cuvant fara el
    if has_h:
        add("breath", body, "spiritul aspru (῾) de pe prima vocală se citește h, la începutul cuvântului")
        if body and body[0][1][:1] in _VOWEL_SND:
            add("breath", [body[0], ("", "h", False)] + body[1:],
                "h-ul spiritului aspru se pune înaintea vocalei, nu după ea")
    elif body and body[0][1][:1] in _VOWEL_SND:
        add("breath", [("", "h", False)] + body,
            "spiritul lin (᾿) nu se citește; doar cel aspru (῾) adaugă un h")
    for i, (g, snd, acc) in enumerate(units):
        if snd in LENGTH:
            us = units[:]
            us[i] = (g, LENGTH[snd], acc)
            add("length", us, f"{g} e vocală lungă: se citește {snd}")
        if snd in MODERN:
            us = units[:]
            us[i] = (g, MODERN[snd], acc)
            add("modern", us, f"în pronunția erasmică {g} se citește {snd}, nu {MODERN[snd]} ca în greaca de azi")
        if snd in SPLIT:
            us = units[:]
            us[i] = (g, SPLIT[snd], acc)
            add("split", us, f"{g} se citește {snd}")
    # accentul pe alta silaba (cea mai apropiata intai)
    vow = [i for i, (_, snd, _) in enumerate(units) if any(c in _VOWEL_SND for c in snd)]
    stressed = [i for i in vow if units[i][2]]
    if stressed and len(vow) > 1:
        s = stressed[0]
        for i in sorted((v for v in vow if v != s), key=lambda v: abs(v - s)):
            us = [(g, snd, k == i) for k, (g, snd, _) in enumerate(units)]
            add("accent", us)
    return by_kind


def pick_pron_traps(word, r, k=2):
    """Alege k capcane din categorii diferite: intai litere/spirit, apoi restul."""
    by_kind = pron_traps(word)
    first = [kd for kd in ("look", "breath") if by_kind[kd]]
    rest = [kd for kd in ("length", "modern", "split", "accent") if by_kind[kd]]
    r.shuffle(first)
    r.shuffle(rest)
    out = []
    for kd in first + rest:
        if len(out) >= k:
            break
        out.append(r.choice(by_kind[kd]))
    return out


# ------------------------------------------------------------------ greaca scrisa gresit
_VOWELS_GR = "αεηιουω"
_SWAP = {"ο": "ω", "ω": "ο", "ε": "η", "η": "ε", "ν": "υ", "υ": "ν", "κ": "χ", "χ": "κ"}
_NO_CIRC = set("εο")  # ε si ο nu pot avea circumflex


def _chars(word):
    """Litera de baza + semnele ei (NFD), ca lista de [baza, semne]."""
    out = []
    for ch in unicodedata.normalize("NFD", word):
        if unicodedata.combining(ch) and out:
            out[-1][1] += ch
        else:
            out.append([ch, ""])
    return out


def _join(cs):
    return nfc("".join(b + m for b, m in cs))


def spelling_traps(word, audible=False):
    """Cuvantul scris aproape corect: ο/ω, ε/η, ν/υ, κ/χ, spiritul, accentul, σ/ς.
    Cu audible=True raman doar variantele care se si aud altfel (pentru „Ascultă și alege”)."""
    word = nfc(strip_punct(word))
    right_pron = pronounce_word(word)
    cs = _chars(word)
    out = []

    def add(v):
        if v != word and bare(v) and v not in out and (not audible or pronounce_word(v) != right_pron):
            out.append(v)

    def in_diphthong(i):
        lo = cs[i][0].lower()
        nxt = cs[i + 1] if i + 1 < len(cs) else ["", ""]
        prv = cs[i - 1][0].lower() if i > 0 else ""
        first = lo in "αεοηυω" and bool(nxt[0]) and nxt[0].lower() in "ιυ" and "̈" not in nxt[1]
        second = lo in "ιυ" and bool(prv) and prv in "αεοηυω" and "̈" not in cs[i][1]
        return first or second

    for i, (b, m) in enumerate(cs):
        lo = b.lower()
        if in_diphthong(i):
            continue
        if lo in "νυκχ" and m:
            continue  # ν, κ, χ nu poarta accente sau spirite
        if lo in _SWAP:
            nb = _SWAP[lo]
            nm = m.replace(COMBINING_CIRC, COMBINING_ACUTE) if nb in _NO_CIRC else m
            if nb not in "αηω":
                nm = nm.replace(IOTA_SUB, "")
            v = [c[:] for c in cs]
            v[i] = [nb.upper() if b != lo else nb, nm]
            add(_join(v))
    # spiritul: aspru <-> lin
    for i, (b, m) in enumerate(cs[:2]):
        if ROUGH in m or SMOOTH in m:
            v = [c[:] for c in cs]
            v[i][1] = m.replace(ROUGH, "\0").replace(SMOOTH, ROUGH).replace("\0", SMOOTH)
            add(_join(v))
            break
    # accentul pe alta vocala (nu pe prima litera a unui diftong)
    acc_i = next((i for i, (_, m) in enumerate(cs) if any(a in m for a in ACCENTS)), None)
    if acc_i is not None:
        spots = []
        for i, (b, m) in enumerate(cs):
            lo = b.lower()
            nxt = cs[i + 1][0].lower() if i + 1 < len(cs) else ""
            if lo in _VOWELS_GR and i != acc_i and not (nxt in "ιυ" and lo in "αεοηυ" and lo + nxt != "υυ"):
                spots.append(i)
        for i in sorted(spots, key=lambda j: abs(j - acc_i))[:2]:
            v = [[b, "".join(ch for ch in m if ch not in ACCENTS)] for b, m in cs]
            v[i][1] += COMBINING_ACUTE
            add(_join(v))
    # sigma: ς la sfarsit -> σ (se vede, nu se aude)
    if cs and cs[-1][0] == "ς":
        v = [c[:] for c in cs]
        v[-1][0] = "σ"
        add(_join(v))
    return out


# ------------------------------------------------------------------ litere
# litera -> sunete-capcana (in ordinea preferata)
LETTER_SOUND_TRAPS = {
    "η": ["n", "e", "i"], "ν": ["v", "u"], "ρ": ["p"], "χ": ["x", "k"], "ω": ["w", "o"],
    "υ": ["y", "u", "i"], "γ": ["y"], "ς": ["c"], "σ": ["o"], "β": ["v"], "μ": ["u"],
    "ε": ["ē"], "ο": ["ō"], "θ": ["t", "f"], "π": ["n"], "ψ": ["y"], "ξ": ["z"], "ζ": ["dz"],
    "φ": ["th"], "κ": ["h"], "τ": ["th"], "δ": ["th"], "ι": ["l"], "λ": ["a"], "α": ["o"],
}
UPPER_SOUND_TRAPS = {
    "Η": ["h", "n"], "Ρ": ["p"], "Χ": ["x"], "Υ": ["y"], "Λ": ["a"], "Δ": ["a"], "Σ": ["e"],
    "Β": ["v"], "Γ": ["r"], "Ν": ["v"], "Ω": ["o"], "Ζ": ["dz"], "Ψ": ["y"], "Π": ["n"], "Θ": ["o"],
}
COMBO_TRAPS = {
    "αι": ["e", "a"], "ει": ["i", "e"], "οι": ["i", "o"], "υι": ["i", "ui"], "ου": ["ou", "o"],
    "αυ": ["av", "af"], "ευ": ["ev", "ef"], "γγ": ["gg", "g"], "γκ": ["gk", "k"],
    "γχ": ["gh", "h"], "γξ": ["gx", "x"],
}
# numele literelor care se aud la fel (pentru „Ascultă și alege litera”)
NAME_ALIKE = [["β", "ζ", "η", "θ"], ["μ", "ν"], ["ξ", "ψ", "φ", "χ", "π"], ["ο", "ω"], ["ε", "υ"],
              ["γ", "κ", "λ"], ["α", "δ"], ["ι", "ρ"], ["σ", "τ"]]
# majuscula -> litere mici care arata la fel (pentru „Care e litera mică?”)
UPPER_SHAPE_TRAPS = {
    "Η": ["ν", "ε"], "Ρ": ["π", "φ"], "Χ": ["κ", "ξ"], "Υ": ["ν", "γ"], "Ω": ["ο"], "Ε": ["η"],
    "Ο": ["ω", "θ"], "Λ": ["α", "δ"], "Δ": ["α", "λ"], "Ζ": ["ξ"], "Ξ": ["ζ"], "Ψ": ["φ", "υ"],
    "Φ": ["θ", "ψ"], "Θ": ["ο", "φ"], "Π": ["τ", "ν"], "Μ": ["ν"], "Ν": ["μ", "υ"], "Β": ["δ"],
    "Ι": ["λ"], "Κ": ["χ"], "Τ": ["γ"], "Α": ["λ", "δ"], "Γ": ["τ"], "Σ": ["ε"],
}


def name_alike(letter):
    for g in NAME_ALIKE:
        if letter in g:
            return [x for x in g if x != letter]
    return []


if __name__ == "__main__":
    import random
    for w in ["ὁδός", "Λόγος", "λόγος", "ἡμέρα", "οὐρανός", "ἄγγελος", "θεός", "ψυχή", "βασιλεία", "καί", "ἀγάπη",
              "χάρις", "νόμος", "ὕδωρ"]:
        r = random.Random(1)
        print(f"{w:10} {pronounce_word(w):12} pron: {[t for t, _ in pick_pron_traps(w, r, 3)]}")
        print(f"{'':10} {'':12} scris: {spelling_traps(w)[:5]}   auzit: {spelling_traps(w, True)[:4]}")
