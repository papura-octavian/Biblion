"""Ghidul de gramatica (ecranul Gramatica, sus): articole scurte cu tabele, pentru fiecare limba.

content/grammar.yaml (greaca) si content/he/grammar.yaml (ebraica):

  - id: cazuri
    title: Cazurile
    allow: [λύομεν]          # forme de paradigma care nu apar in text (optional)
    cards:
      - title: Ce e un caz
        body: |
          text in markdown (tabele cu |, liste cu -, citate cu >)

Fiecare cuvant grecesc / ebraic din text trebuie sa existe in text sau in lexicon (sau in `allow`).
Terminatiile se scriu cu „-” in fata (-ους) la greaca si cu ◌ in fata (◌ִים) la ebraica.
"""
import json
import re

import yaml

GUIDE_TABLE = "CREATE TABLE guide(id TEXT PRIMARY KEY, ord INTEGER NOT NULL, title TEXT NOT NULL, json TEXT NOT NULL)"


def load_guide(path):
    with open(path, encoding="utf-8") as f:
        items = yaml.safe_load(f) or []
    out = []
    for a in items:
        out.append({
            "id": str(a["id"]),
            "title": str(a["title"]),
            "allow": [str(x) for x in a.get("allow") or []],
            "cards": [{"title": str(c["title"]), "body": str(c["body"]).strip()} for c in a["cards"]],
        })
    return out


def write_guide(db, guide):
    for n, a in enumerate(guide):
        db.execute("INSERT INTO guide VALUES(?,?,?,?)",
                   (a["id"], n + 1, a["title"], json.dumps({"cards": a["cards"]}, ensure_ascii=False)))


def check_greek(course, guide):
    """Erorile pentru cuvintele grecesti din ghid (aceeasi verificare ca la teoria lectiilor)."""
    from greek import nfc
    before = len(course.errors)
    for a in guide:
        allow = {nfc(x) for x in a.get("allow", [])}
        for c in a["cards"]:
            scan = c["body"].replace("**", "")
            for m in re.finditer(r"[Ͱ-Ͽἀ-῿̀-ͯ’ʼ]+", scan):
                before_ch = scan[m.start() - 1:m.start()]
                after = scan[m.end():m.end() + 1]
                if before_ch == "-" or after in ("-", "_"):
                    continue  # terminatie (-ους) sau tema (λογ-)
                course.check_word(f"ghid „{a['title']}” ({c['title']})", m.group(0), allow)
    out = course.errors[before:]
    del course.errors[before:]
    return out


_HE_WORD = re.compile(r"[◌֑-ׇא-ת]+")


def check_hebrew(course, guide):
    """Erorile pentru cuvintele ebraice din ghid: fiecare forma exista in VT (WLC) sau e in `allow`."""
    from hebrew import is_letter
    from hebrew_lessons import clean
    course.candidates()  # umple course._form_key cu toate formele din VT
    errors = []
    for a in guide:
        allow = {clean(x) for x in a.get("allow", [])}
        for c in a["cards"]:
            # maqaf, paseq si sof pasuq despart cuvintele
            body = c["body"].replace("־", " ").replace("׀", " ").replace("׃", " ")
            for m in _HE_WORD.finditer(body):
                w = m.group(0)
                if w.startswith("◌") or sum(is_letter(ch) for ch in w) < 2:
                    continue  # terminatie (◌ִים), o litera sau un prefix (לְ, הַ)
                f = clean(w)
                if f in course._form_key or f in allow:
                    continue
                errors.append(f"ghid „{a['title']}” ({c['title']}): „{w}” nu apare în VT (WLC); "
                              "dacă e o formă de paradigmă, adaug-o la `allow:`")
    return errors
