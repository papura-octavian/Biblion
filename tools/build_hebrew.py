"""Construieste continutul ebraic al aplicatiei: app/src/main/assets/content_he.db

  python tools/build_hebrew.py            # construieste + valideaza
  set VERSET_FINDER=D:\\alt\\folder          # (optional) alta cale catre Verset-Finder

Aceeasi schema ca la greaca (content_schema.py). Scrie si tools/out/report_he.md.
"""
import json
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
from hebrew_songs import load_songs, song_unit  # noqa: E402
from guide import GUIDE_TABLE, check_hebrew, load_guide, write_guide  # noqa: E402
from content_schema import create  # noqa: E402
from hebrew import clean_lemma, is_point, pronounce_word, ro_translit  # noqa: E402
from hebrew_lessons import HebrewCourse, form_audio  # noqa: E402
from vfdata import hebrew_books  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTENT = os.path.join(ROOT, "content", "he")
ASSETS = os.path.join(ROOT, "app", "src", "main", "assets")
OUT = os.path.join(ROOT, "tools", "out")
AUDIO = os.path.join(ASSETS, "audio_he")


def _yaml(name):
    with open(os.path.join(CONTENT, name), encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def _pron(lemma, translit):
    """Pronuntia lemei din vocale (יְהוָה -> „Adonai”); fara vocale, din transliterarea lexiconului."""
    return pronounce_word(lemma) if any(is_point(ch) for ch in lemma) else ro_translit(translit or "")


def _units(units_dir):
    if not os.path.isdir(units_dir):
        return []
    out = []
    for name in sorted(os.listdir(units_dir)):
        if name.endswith(".yaml"):
            with open(os.path.join(units_dir, name), encoding="utf-8") as f:
                out.append(yaml.safe_load(f))
    return out


SONG_TABLE = ("CREATE TABLE song(id TEXT PRIMARY KEY, ord INTEGER, title TEXT, artist TEXT, ref TEXT, "
              "youtube TEXT, lesson TEXT, first TEXT, json TEXT)")


def build(out, units_dir=None, audio_list=None, songs=None):
    """Scrie baza in `out`; intoarce (conexiunea deschisa, lista de erori).

    Lectiile vin din `units_dir` (implicit content/he/units); lista audio se scrie in `audio_list`, daca e dat."""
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
                   (k, lemma, _pron(lemma, e[1]), gloss,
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
    # lectiile
    stress = {k: e[0].split(",")[0].strip() for k, e in lexicon.items() if e and e[0]}
    units_in = _units(units_dir or os.path.join(CONTENT, "units"))
    db.execute(SONG_TABLE)
    song_list = []
    use_songs = units_dir is None if songs is None else songs  # cantarile cer tot blocul de citire
    if use_songs:
        try:
            song_list = load_songs(db)
            units_in.append(song_unit(song_list))
        except ValueError as e:
            errors.append(f"cântări: {e}")
    course = HebrewCourse(db, units_in, stress=stress)
    units, lesson_errors, warnings = course.compile()
    errors += lesson_errors
    # ghidul de gramatica (ecranul Gramatica, sus); doar la build-ul adevarat (nu la fixture)
    db.execute(GUIDE_TABLE)
    if units_dir is None:
        guide = load_guide(os.path.join(CONTENT, "grammar.yaml"))
        errors += check_hebrew(course, guide)
        write_guide(db, guide)

    def aud(f):
        return f if os.path.exists(os.path.join(AUDIO, f)) else None

    g = 0
    for u in units:
        db.execute("INSERT INTO unit VALUES(?,?,?,?,?,?)",
                   (u["id"], u["ord"], u["title"], u["subtitle"], u["base_level"], u["tag"]))
        for les in u["lessons"]:
            g += 1
            db.execute("INSERT INTO lesson VALUES(?,?,?,?,?,?,?,?)",
                       (les["id"], u["id"], les["ord"], g, les["title"], les["base_level"], les["rounds"],
                        json.dumps(les, ensure_ascii=False)))
    # cantarile: fisierele audio ale randurilor doar daca exista; lectia = prima lectie a cantarii
    for n, s in enumerate(song_list):
        for sec in s["sections"]:
            for ln in sec["lines"]:
                ln["audio"] = aud(ln["audio"])
                for w in ln["words"]:
                    w.pop("k", None)
                    w.pop("p", None)
        db.execute("INSERT INTO song VALUES(?,?,?,?,?,?,?,?,?)",
                   (s["id"], n + 1, s["title"], s["artist"], s["ref"], s["youtube"], s.get("lesson", ""), s["first"],
                    json.dumps({"sections": s["sections"]}, ensure_ascii=False)))
    for i, (k, lid) in enumerate(course.vocab_order):
        db.execute("INSERT OR IGNORE INTO vocab VALUES(?,?,?)", (k, lid, i))
    for f in sorted(course.forms):
        db.execute("INSERT OR IGNORE INTO form VALUES(?,?,?)", (f, pronounce_word(f), aud(form_audio(f))))
    for f in course.audio:
        if f.startswith("lemma_") and aud(f):
            db.execute("UPDATE lemma SET audio=? WHERE key=?", (f, f[len("lemma_"):-len(".ogg")]))
        m = re.fullmatch(r"verse_(\w+)_(\d+)_(\d+)\.ogg", f)
        if m and aud(f):
            db.execute("UPDATE verse SET audio=? WHERE book=? AND chapter=? AND verse=?",
                       (f, book_id[m.group(1)], int(m.group(2)), int(m.group(3))))
    audio = [{"file": f, "text": t, "tts": s} for f, (t, s) in sorted(course.audio.items())]
    if audio_list:
        os.makedirs(os.path.dirname(audio_list), exist_ok=True)
        with open(audio_list, "w", encoding="utf-8") as fo:
            json.dump(audio, fo, ensure_ascii=False, indent=1)
    n_ex = sum(len(les["exercises"]) for u in units for les in u["lessons"])
    meta = {"version": "1", "language": "he", "source_ot": "WLC 4.20 (OSHB, CC BY 4.0)",
            "source_ro": "RCCV (Cornilescu corectat)", "lessons": str(g), "exercises": str(n_ex)}
    for k, v in meta.items():
        db.execute("INSERT INTO meta VALUES(?,?)", (k, v))
    db.commit()
    stats = {"books": len(books), "verses": sum(len(c) for _, _, chs in books for c in chs),
             "lemmas": len(freq), "no_ro": no_ro, "lexicon": lexicon, "lessons": g, "exercises": n_ex,
             "audio": len(audio), "missing": [a["file"] for a in audio if not aud(a["file"])],
             "warnings": warnings}
    build.stats = stats
    return db, errors


def main():
    os.makedirs(ASSETS, exist_ok=True)
    path = os.path.join(ASSETS, "content_he.db")
    tmp = path + ".tmp"
    db, errors = build(tmp, audio_list=os.path.join(OUT, "audio_list_he.json"))
    db.execute("VACUUM")
    db.close()
    os.replace(tmp, path)
    s = build.stats
    report = [
        "# Raport build conținut ebraic", "",
        f"- Cărți: {s['books']}, versete: {s['verses']}, leme folosite: {s['lemmas']}",
        f"- Leme fără sens în română: {len(s['no_ro'])}",
        f"- Lecții: {s['lessons']}, exerciții: {s['exercises']}",
        f"- Fișiere audio cerute: {s['audio']}, lipsă: {len(s['missing'])}",
        f"- content_he.db: {os.path.getsize(path) / 1e6:.1f} MB",
        "", "## Avertismente", ""] + [f"- {w}" for w in s["warnings"]] + [
        "", "## Leme fără sens în română (se completează în content/he/glosses.yaml)", "",
    ] + [f"- {k} {clean_lemma(s['lexicon'][k][0])}" for k in s["no_ro"]] + [
        "", "## Erori", ""] + [f"- {e}" for e in errors]
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "report_he.md"), "w", encoding="utf-8") as fo:
        fo.write("\n".join(report) + "\n")
    print("\n".join(report[:7]))
    if errors:
        print(f"\n{len(errors)} ERORI:")
        for e in errors[:80]:
            print(" -", e)
        return 1
    print("\nOK: validarea a trecut.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
