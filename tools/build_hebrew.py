"""Construieste continutul ebraic al aplicatiei: app/src/main/assets/content_he.db

  python tools/build_hebrew.py            # construieste + valideaza
  set VERSET_FINDER=D:\\alt\\folder          # (optional) alta cale catre Verset-Finder

Aceeasi schema ca la greaca (content_schema.py). Scrie si tools/out/report_he.md.
"""
import os
import re
import sqlite3
import sys
from collections import Counter

if __name__ == "__main__" and os.environ.get("PYTHONHASHSEED") != "0":
    # ca la greaca: aceeasi ordine la fiecare rulare
    import subprocess
    sys.exit(subprocess.run([sys.executable, *sys.argv], env={**os.environ, "PYTHONHASHSEED": "0"}).returncode)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import yaml  # noqa: E402

import hebrew_morph as HM  # noqa: E402
from content_schema import create  # noqa: E402
from hebrew import clean_lemma, ro_translit  # noqa: E402
from vfdata import hebrew_books  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTENT = os.path.join(ROOT, "content", "he")
ASSETS = os.path.join(ROOT, "app", "src", "main", "assets")
OUT = os.path.join(ROOT, "tools", "out")
# numele lui Dumnezeu se citeste „Adonai” (ca in traditie si in cantari)
PRON_FIX = {"H3068": "Adonai"}


def _yaml(name):
    with open(os.path.join(CONTENT, name), encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def build(out):
    """Scrie baza in `out`; intoarce (conexiunea deschisa, lista de erori)."""
    books, lexicon, problems = hebrew_books()
    glosses = {str(k): str(v) for k, v in _yaml("glosses.yaml").items()}
    errors = [f"aliniere: {p}" for p in problems]
    if os.path.exists(out):
        os.remove(out)
    db = sqlite3.connect(out)
    create(db)
    freq, morphs = Counter(), {}
    lemma_morphs = {}
    for bi, (ab, name, chapters) in enumerate(books):
        db.execute("INSERT INTO book VALUES(?,?,?,?)", (bi + 1, ab, name, len(chapters)))
        for ci, ch in enumerate(chapters):
            for vi, (text, ro, ws) in enumerate(ch):
                words = " ".join(f"{k}|{m}|{p}" for _, p, k, m in ws)
                db.execute("INSERT INTO verse VALUES(?,?,?,?,?,?,?)", (bi + 1, ci + 1, vi + 1, text, ro, words, None))
                for _, _, k, m in ws:
                    freq[k] += 1
                    lemma_morphs.setdefault(k, Counter())[m] += 1
                    morphs[m] = None
    for code in sorted(morphs):
        try:
            db.execute("INSERT INTO morph VALUES(?,?,?)", (code, HM.describe(code), 1 if HM.taught(code) else 0))
        except ValueError:
            errors.append(f"morfologie: codul {code} nu are explicație")
    no_ro = []
    for k in sorted(freq):
        e = lexicon.get(k)
        if not e:
            errors.append(f"lexicon: lema {k} lipsește din lexicon.json")
            continue
        gloss = glosses.get(k) or e[2] or ""
        if not gloss:
            no_ro.append(k)
        top = lemma_morphs[k].most_common(1)[0][0]
        # cuvantul e ultimul segment care nu e sufix (prefixele sunt in fata, sufixele „S…” la capat)
        segs = [g for g in top[1:].split("/") if g and not g.startswith("S")] if top else []
        pos = segs[-1][:1] if segs else ""
        lemma = clean_lemma(e[0])
        db.execute("INSERT INTO lemma VALUES(?,?,?,?,?,?,?,?,?)",
                   (k, lemma, PRON_FIX.get(k) or ro_translit(e[1] or ""), gloss,
                    (e[6] if len(e) > 6 else "") or "", freq[k], pos, lemma, None))
    # versetul zilei
    book_id = {ab: i + 1 for i, (ab, _, _) in enumerate(books)}
    chapters_of = {ab: chs for ab, _, chs in books}
    daily = _yaml("daily-verses.yaml") or []
    for i, ref in enumerate(daily):
        m = re.fullmatch(r"(\w+) (\d+):(\d+)", str(ref).strip())
        try:
            ab, c, v = m.group(1), int(m.group(2)), int(m.group(3))
            chapters_of[ab][c - 1][v - 1]
            db.execute("INSERT INTO daily VALUES(?,?,?,?)", (i, book_id[ab], c, v))
        except Exception:  # noqa: BLE001
            errors.append(f"versetul zilei: referința „{ref}” nu există")
    meta = {"version": "1", "language": "he", "source_ot": "WLC 4.20 (OSHB, CC BY 4.0)",
            "source_ro": "RCCV (Cornilescu corectat)", "lessons": "0", "exercises": "0"}
    for k, v in meta.items():
        db.execute("INSERT INTO meta VALUES(?,?)", (k, v))
    db.commit()
    stats = {"books": len(books), "verses": sum(len(c) for _, _, chs in books for c in chs),
             "lemmas": len(freq), "no_ro": no_ro, "lexicon": lexicon}
    build.stats = stats
    return db, errors


def main():
    os.makedirs(ASSETS, exist_ok=True)
    path = os.path.join(ASSETS, "content_he.db")
    tmp = path + ".tmp"
    db, errors = build(tmp)
    db.execute("VACUUM")
    db.close()
    os.replace(tmp, path)
    s = build.stats
    report = [
        "# Raport build conținut ebraic", "",
        f"- Cărți: {s['books']}, versete: {s['verses']}, leme folosite: {s['lemmas']}",
        f"- Leme fără sens în română: {len(s['no_ro'])}",
        f"- content_he.db: {os.path.getsize(path) / 1e6:.1f} MB",
        "", "## Leme fără sens în română (se completează în content/he/glosses.yaml)", "",
    ] + [f"- {k} {clean_lemma(s['lexicon'][k][0])}" for k in s["no_ro"]] + [
        "", "## Erori", ""] + [f"- {e}" for e in errors]
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "report_he.md"), "w", encoding="utf-8") as fo:
        fo.write("\n".join(report) + "\n")
    print("\n".join(report[:5]))
    if errors:
        print(f"\n{len(errors)} ERORI:")
        for e in errors[:80]:
            print(" -", e)
        return 1
    print("\nOK: validarea a trecut.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
