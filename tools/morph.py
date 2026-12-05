"""Codurile morfologice Nestle1904 (sistemul Robinson) -> descrieri in romana.

Exemple:  N-GSM    -> substantiv, masculin, genitiv, singular
          V-PAI-3S -> verb, prezent, activ, indicativ, persoana a 3-a, singular
          P-1NS    -> pronume personal, persoana 1, nominativ, singular
"""

POS = {
    "N": "substantiv", "T": "articol hotărât", "A": "adjectiv", "P": "pronume personal",
    "R": "pronume relativ", "D": "pronume demonstrativ", "I": "pronume interogativ",
    "X": "pronume nehotărât", "F": "pronume reflexiv", "S": "pronume posesiv",
    "Q": "pronume corelativ", "K": "pronume corelativ", "C": "pronume reciproc",
    "V": "verb", "ADV": "adverb", "CONJ": "conjuncție", "COND": "conjuncție condițională",
    "PRT": "particulă", "PREP": "prepoziție", "INJ": "interjecție",
    "ARAM": "cuvânt aramaic", "HEB": "cuvânt ebraic",
}
CASE = {"N": "nominativ", "G": "genitiv", "D": "dativ", "A": "acuzativ", "V": "vocativ"}
NUM = {"S": "singular", "P": "plural"}
GEN = {"M": "masculin", "F": "feminin", "N": "neutru"}
TENSE = {"P": "prezent", "I": "imperfect", "F": "viitor", "A": "aorist", "R": "perfect",
         "L": "mai mult ca perfect"}
VOICE = {"A": "activ", "M": "mediu", "P": "pasiv", "E": "mediu sau pasiv",
         "D": "mediu (deponent)", "O": "pasiv (deponent)", "N": "mediu sau pasiv (deponent)",
         "Q": "activ impersonal", "X": "fără diateză"}
MOOD = {"I": "indicativ", "S": "conjunctiv", "O": "optativ", "M": "imperativ",
        "N": "infinitiv", "P": "participiu"}
SUFFIX = {"C": "comparativ", "S": "superlativ", "N": "negativ", "I": "interogativ",
          "K": "contras cu καί (crasis)", "ATT": "formă atică", "ABB": "abreviat",
          "LI": "literă, nedeclinabil", "NUI": "numeral nedeclinabil",
          "PRI": "nume propriu nedeclinabil", "OI": "nedeclinabil", "P": ""}
PERSON = {"1": "persoana 1", "2": "persoana a 2-a", "3": "persoana a 3-a"}


def clean(code: str) -> str:
    return (code or "").split("@@")[0].strip()


def _cng(s, out):
    """caz-numar-gen (ex. NSM) -> adauga gen, caz, numar."""
    if len(s) >= 3 and s[0] in CASE and s[1] in NUM and s[2] in GEN:
        out += [GEN[s[2]], CASE[s[0]], NUM[s[1]]]
        return True
    if len(s) == 2 and s[0] in CASE and s[1] in NUM:
        out += [CASE[s[0]], NUM[s[1]]]
        return True
    return False


def parse(code: str) -> dict:
    """Desface codul in campuri (folosite la exercitii si la 'De ce?')."""
    code = clean(code)
    parts = code.split("-")
    head = parts[0]
    d = {"code": code, "pos": head}
    if head == "V" and len(parts) >= 2:
        tvm = parts[1]
        second = tvm.startswith("2")
        if second:
            tvm = tvm[1:]
        if len(tvm) >= 3:
            d.update(tense=tvm[0], voice=tvm[1], mood=tvm[2], second=second)
        if len(parts) >= 3:
            p = parts[2]
            if len(p) == 2 and p[0] in PERSON:
                d.update(person=p[0], number=p[1])
            elif len(p) == 3:
                d.update(case=p[0], number=p[1], gender=p[2])
        return d
    rest = parts[1:]
    if head in ("P", "F", "S") and rest:
        p = rest[0]
        if p and p[0] in PERSON:
            d["person"] = p[0]
            p = p[1:]
            if head == "S" and p and p[0] in NUM:
                d["possessor_number"] = p[0]
                p = p[1:]
        rest = [p] + rest[1:]
    if rest:
        p = rest[0]
        if len(p) >= 2 and p[0] in CASE and p[1] in NUM:
            d["case"], d["number"] = p[0], p[1]
            if len(p) >= 3 and p[2] in GEN:
                d["gender"] = p[2]
        elif p in SUFFIX:
            d["suffix"] = p
        if len(rest) > 1 and rest[1] in SUFFIX:
            d["suffix"] = rest[1]
    return d


def describe(code: str) -> str:
    """Descrierea completa in romana, ex. 'substantiv, masculin, genitiv, singular'."""
    code = clean(code)
    if not code:
        return ""
    parts = code.split("-")
    head = parts[0]
    if head in ("ADV", "CONJ", "COND", "PRT", "PREP", "INJ", "ARAM", "HEB"):
        out = [POS[head]]
        if len(parts) > 1 and SUFFIX.get(parts[1]):
            out.append(SUFFIX[parts[1]])
        return ", ".join(out)
    if head not in POS:
        return code
    out = [POS[head]]
    if head == "V":
        if len(parts) < 2:
            return "verb"
        tvm = parts[1]
        second = tvm.startswith("2")
        if second:
            tvm = tvm[1:]
        if len(tvm) < 3 or tvm[0] not in TENSE or tvm[1] not in VOICE or tvm[2] not in MOOD:
            return "verb (" + code + ")"
        t = TENSE[tvm[0]]
        if second:
            t += " (forma a 2-a)"
        out += [t, VOICE[tvm[1]], MOOD[tvm[2]]]
        if len(parts) >= 3:
            p = parts[2]
            if len(p) == 2 and p[0] in PERSON and p[1] in NUM:
                out += [PERSON[p[0]], NUM[p[1]]]
            else:
                _cng(p, out)
            for extra in parts[3:]:
                if SUFFIX.get(extra):
                    out.append(SUFFIX[extra])
        return ", ".join(out)
    rest = parts[1:]
    if head in ("P", "F", "S") and rest and rest[0][:1] in PERSON:
        p = rest[0]
        out.append(PERSON[p[0]])
        p = p[1:]
        if head == "S" and p[:1] in NUM:
            out.append("posesor " + NUM[p[0]])
            p = p[1:]
        rest = [p] + rest[1:]
    for p in rest:
        if not p:
            continue
        if not _cng(p, out) and SUFFIX.get(p):
            out.append(SUFFIX[p])
    return ", ".join(out)


# Ce se preda in v1. Formele verbale din afara listei primesc in cititor
# mentiunea "o vei invata mai tarziu".
def taught(code: str, lemma_key: str = "") -> bool:
    d = parse(code)
    if d["pos"] != "V":
        return True
    # prezentul indicativ activ (βλέπω) si al verbelor deponente (ἔρχομαι: forma de mediu, sens activ)
    if d.get("mood") == "I" and d.get("tense") == "P" and d.get("voice") in ("A", "N", "D", "O"):
        return True
    return False


ARTICLE = {
    # (caz, numar, gen) -> articol
    ("N", "S", "M"): "ὁ", ("G", "S", "M"): "τοῦ", ("D", "S", "M"): "τῷ", ("A", "S", "M"): "τόν",
    ("N", "P", "M"): "οἱ", ("G", "P", "M"): "τῶν", ("D", "P", "M"): "τοῖς", ("A", "P", "M"): "τούς",
    ("N", "S", "F"): "ἡ", ("G", "S", "F"): "τῆς", ("D", "S", "F"): "τῇ", ("A", "S", "F"): "τήν",
    ("N", "P", "F"): "αἱ", ("G", "P", "F"): "τῶν", ("D", "P", "F"): "ταῖς", ("A", "P", "F"): "τάς",
    ("N", "S", "N"): "τό", ("G", "S", "N"): "τοῦ", ("D", "S", "N"): "τῷ", ("A", "S", "N"): "τό",
    ("N", "P", "N"): "τά", ("G", "P", "N"): "τῶν", ("D", "P", "N"): "τοῖς", ("A", "P", "N"): "τά",
}


if __name__ == "__main__":
    for c in ["N-GSM", "V-PAI-3S", "V-IAI-3S", "V-2ADI-3S", "P-1NS", "P-GSM", "T-NSM", "PREP",
              "S-1SNSM", "F-3GSF", "A-NSM-C", "V-PAP-NSM", "V-AAN", "ADV-I", "A-NUI", "CONJ-N", "2P@@V-PNM-2P"]:
        print(c, "->", describe(c), parse(c))
