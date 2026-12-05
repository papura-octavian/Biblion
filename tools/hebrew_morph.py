"""Codurile morfologice OSHB (ebraica si aramaica VT) explicate in romana.

Referinta: https://hb.openscriptures.org/parsing/HebrewMorphologyCodes.html
Un cod: limba (H / A) + segmente despartite de „/” (prefixe, cuvantul, sufixe),
ex. „HC/Vqw3ms” = conjunctie + verb Qal, imperfect consecutiv, pers. 3, masc., sg.
"""

STEMS_H = {
    "q": "Qal", "N": "Nifal", "p": "Piel", "P": "Pual", "h": "Hifil", "H": "Hofal", "t": "Hitpael",
    "o": "Polel", "O": "Polal", "r": "Hitpolel", "m": "Poel", "M": "Poal", "k": "Palel", "K": "Pulal",
    "Q": "Qal pasiv", "l": "Pilpel", "L": "Polpal", "f": "Hitpalpel", "D": "Nitpael", "j": "Pealal",
    "i": "Pilel", "u": "Hotpaal", "c": "Tifil", "v": "Hiștafel", "w": "Nitpalel", "y": "Nitpoel",
    "z": "Hitpoel",
}
STEMS_A = {
    "q": "Peal", "Q": "Peil", "u": "Hitpeel", "N": "Nifal", "p": "Pael", "P": "Itpaal", "M": "Hitpaal",
    "a": "Afel", "h": "Hafel", "s": "Șafel", "e": "Șafel", "H": "Hofal", "i": "Itpeel", "t": "Hiștafel",
    "v": "Iștafel", "w": "Hitafel", "o": "Polel", "z": "Itpoel", "r": "Hitpolel", "f": "Hitpalpel",
    "b": "Hefal", "c": "Tifel", "m": "Poel", "l": "Palpel", "L": "Itpalpel", "O": "Itpolel", "G": "Itafal",
    "k": "Palel", "K": "Pulal", "j": "Pealal", "D": "Nitpael",
}
VTYPE = {
    "p": "perfect", "q": "perfect consecutiv", "i": "imperfect", "w": "imperfect consecutiv",
    "h": "coortativ", "j": "jusiv", "v": "imperativ", "r": "participiu activ", "s": "participiu pasiv",
    "a": "infinitiv absolut", "c": "infinitiv construit",
}
PERSON = {"1": "persoana 1", "2": "persoana a 2-a", "3": "persoana a 3-a"}
GENDER = {"m": "masculin", "f": "feminin", "c": "comun", "b": "ambele genuri"}
NUMBER = {"s": "singular", "p": "plural", "d": "dual"}
STATE = {"a": "starea absolută", "c": "starea construită", "d": "starea determinată"}
NOUN = {"c": "substantiv comun", "g": "gentilic (nume de neam)", "p": "nume propriu", "x": "substantiv"}
ADJ = {"a": "adjectiv", "c": "numeral cardinal", "g": "adjectiv gentilic", "o": "numeral ordinal"}
PRON = {"d": "pronume demonstrativ", "f": "pronume nehotărât", "i": "pronume interogativ",
        "p": "pronume personal", "r": "pronume relativ"}
PARTICLE = {"": "particulă", "a": "particulă afirmativă", "d": "articol", "e": "particulă de îndemn",
            "i": "particulă interogativă", "j": "interjecție", "m": "particulă demonstrativă",
            "n": "negație", "o": "marca complementului direct", "r": "particulă relativă"}
SUFFIX = {"d": "he direcțional", "h": "he paragogic", "n": "nun paragogic", "p": "sufix pronominal"}


def _pick(table, ch, code):
    if ch == "x":
        return None  # nespecificat in date: nu se afiseaza
    if ch not in table:
        raise ValueError(code)
    return table[ch]


def _pgn(rest, code, person=True):
    """Persoana, genul, numarul (si starea, daca mai e o litera)."""
    out = []
    if person:
        out.append(_pick(PERSON, rest[0], code))
        rest = rest[1:]
    for table, ch in zip((GENDER, NUMBER, STATE), rest):
        out.append(_pick(table, ch, code))
    if len(rest) > 3:
        raise ValueError(code)
    return [x for x in out if x]


def _segment(seg, aramaic, code):
    pos, rest = seg[0], seg[1:]
    if pos == "C" and not rest:
        return ["conjuncție"]
    if pos == "D" and not rest:
        return ["adverb"]
    if pos == "R":
        if rest == "":
            return ["prepoziție"]
        if rest == "d":
            return ["prepoziție cu articol"]
    if pos == "T" and rest in PARTICLE:
        return [PARTICLE[rest]]
    if pos == "N" and rest:
        head = _pick(NOUN, rest[0], code) or "substantiv"
        return [head] + _pgn(rest[1:], code, person=False)
    if pos == "A" and rest:
        return [_pick(ADJ, rest[0], code)] + _pgn(rest[1:], code, person=False)
    if pos == "P" and rest:
        return [_pick(PRON, rest[0], code)] + (_pgn(rest[1:], code) if rest[1:] else [])
    if pos == "S" and rest:
        return [_pick(SUFFIX, rest[0], code)] + (_pgn(rest[1:], code) if rest[1:] else [])
    if pos == "V" and len(rest) >= 2:
        stem = _pick(STEMS_A if aramaic else STEMS_H, rest[0], code)
        vtype = _pick(VTYPE, rest[1], code)
        more = rest[2:]
        if rest[1] in "rs":  # participiu: gen, numar, stare
            tail = _pgn(more, code, person=False)
        elif rest[1] in "ac":  # infinitiv
            if more:
                raise ValueError(code)
            tail = []
        else:
            tail = _pgn(more, code) if more else []
        return [f"verb {stem}", vtype] + tail
    raise ValueError(code)


def describe(code: str) -> str:
    """Analiza in romana; ridica ValueError pentru un cod necunoscut."""
    if not code or code[0] not in "HA" or len(code) < 2:
        raise ValueError(code)
    aramaic = code[0] == "A"
    parts = [", ".join(_segment(s, aramaic, code)) for s in code[1:].split("/")]
    text = " + ".join(parts)
    return text + " (aramaică)" if aramaic else text


def taught(code: str) -> bool:
    """Ce s-a predat deja din morfologia ebraica (deocamdata nimic)."""
    return False
