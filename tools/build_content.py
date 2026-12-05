"""Construieste asset-ul de continut al aplicatiei: app/src/main/assets/content.db

  python tools/build_content.py            # construieste + valideaza
  set VERSET_FINDER=D:\\alt\\folder          # (optional) alta cale catre Verset-Finder

Scrie si:
  tools/out/audio_list.json   lista textelor care au nevoie de audio (pentru tools/audio)
  tools/out/report.md         raport: vocabular, lipsuri in date, dimensiuni
"""
import json
import os
import sqlite3
import sys
from collections import Counter

# ordinea seturilor de cuvinte depinde de PYTHONHASHSEED; fara el fixat, fiecare rulare alege
# alte propozitii si cere alt audio. Repornim scriptul cu seed-ul fixat.
if os.environ.get("PYTHONHASHSEED") != "0":
    import subprocess
    sys.exit(subprocess.run([sys.executable, *sys.argv], env={**os.environ, "PYTHONHASHSEED": "0"}).returncode)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from greek import pronounce_word, nfc, tts_respell, strip_punct  # noqa: E402
import morph as M  # noqa: E402
from vfdata import Data  # noqa: E402
from lessons import Course, LETTERS, LETTER_AUDIO, COMBOS, combo_audio, audio_lemma, audio_word, ROOT  # noqa: E402
from sentences import to_acute  # noqa: E402

ASSETS = os.path.join(ROOT, "app", "src", "main", "assets")
AUDIO_DIR = os.path.join(ASSETS, "audio")
OUT = os.path.join(ROOT, "tools", "out")
VOCAB_TOP = 150
READER_TARGET = [("jo", 1, v) for v in range(1, 6)]

SCHEMA = """
CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT) WITHOUT ROWID;
CREATE TABLE book(id INTEGER PRIMARY KEY, abbrev TEXT NOT NULL, name TEXT NOT NULL, chapters INTEGER NOT NULL);
CREATE TABLE verse(book INTEGER NOT NULL, chapter INTEGER NOT NULL, verse INTEGER NOT NULL,
                   gr TEXT NOT NULL, ro TEXT NOT NULL, words TEXT NOT NULL, audio TEXT,
                   PRIMARY KEY(book, chapter, verse)) WITHOUT ROWID;
CREATE TABLE lemma(key TEXT PRIMARY KEY, lemma TEXT NOT NULL, pron TEXT NOT NULL, gloss TEXT NOT NULL,
                   expl TEXT NOT NULL, freq INTEGER NOT NULL, pos TEXT NOT NULL, dict TEXT NOT NULL,
                   audio TEXT) WITHOUT ROWID;
CREATE TABLE morph(code TEXT PRIMARY KEY, ro TEXT NOT NULL, taught INTEGER NOT NULL) WITHOUT ROWID;
CREATE TABLE form(form TEXT PRIMARY KEY, pron TEXT NOT NULL, audio TEXT) WITHOUT ROWID;
CREATE TABLE note(key TEXT PRIMARY KEY, text TEXT NOT NULL) WITHOUT ROWID;
CREATE TABLE unit(id TEXT PRIMARY KEY, ord INTEGER NOT NULL, title TEXT NOT NULL, subtitle TEXT NOT NULL,
                  base_level INTEGER NOT NULL, tag TEXT NOT NULL) WITHOUT ROWID;
CREATE TABLE lesson(id TEXT PRIMARY KEY, unit TEXT NOT NULL, ord INTEGER NOT NULL, gord INTEGER NOT NULL,
                    title TEXT NOT NULL, base_level INTEGER NOT NULL, rounds INTEGER NOT NULL,
                    json TEXT NOT NULL) WITHOUT ROWID;
CREATE TABLE vocab(key TEXT PRIMARY KEY, lesson TEXT NOT NULL, ord INTEGER NOT NULL) WITHOUT ROWID;
CREATE TABLE daily(ord INTEGER PRIMARY KEY, book INTEGER NOT NULL, chapter INTEGER NOT NULL, verse INTEGER NOT NULL);
"""


def audio_exists(f):
    return os.path.exists(os.path.join(AUDIO_DIR, f))


def main(check_audio=False):
    d = Data()
    course = Course(d).load()
    report = []
    errors = list(course.errors)
    # ---------------------------------------------------- vocabular v1
    top = [k for k, _ in d.freq.most_common(VOCAB_TOP)]
    john = []
    for ab, c, v in READER_TARGET:
        for _, k, _ in d.verse(ab, c, v)[2]:
            if k not in john:
                john.append(k)
    required = list(dict.fromkeys(top + john))
    taught = {k for k, _ in course.vocab_order}
    # articolul ὁ se preda ca tabel (unitatea 5), nu ca vocabular
    implicit = {"G3588"}
    missing = [k for k in required if k not in taught and k not in implicit]
    for k in missing:
        errors.append(f"vocabular: lema {k} {d.lex(k)['lemma']} (frecv. {d.freq[k]}) nu e predată în nicio lecție")
    no_ro = [k for k in required if not course.gloss(k)]
    dup = [k for k, n in Counter(k for k, _ in course.vocab_order).items() if n > 1]
    for k in dup:
        errors.append(f"vocabular: lema {k} {d.lex(k)['lemma']} e introdusă de mai multe ori")

    # ---------------------------------------------------- audio
    for l in LETTERS:
        course.add_audio(LETTER_AUDIO[l[0]], l[2])
    for c, (_, _, example) in COMBOS.items():
        course.add_audio(combo_audio(c), example)
    for ab, c, v in READER_TARGET:
        text, _, ws = d.verse(ab, c, v)
        course.add_audio(f"verse_{ab}_{c}_{v}.ogg", text)
        for f, _, _ in ws:
            course.word_audio(f)
    # cuvintele grecesti care se pot atinge in lectii (variante, perechi, placute, poze) se aud
    # la atingere: fiecare forma din NT primeste audio (aplicatia potriveste si accentul grav)
    nt_forms = {f for _, _, chapters in d.books for ch in chapters for _, _, ws in ch for f, _, _ in ws}
    for u in course.units:
        for les in u["lessons"]:
            for e in les["exercises"]:
                texts = list(e.get("opts", [])) if e.get("greekOpts") else []
                texts += [p["l"] for p in e.get("pairs", []) if p.get("l")]
                texts += [p["r"] for p in e.get("pairs", []) if e.get("greekRight")]
                texts += list(e.get("tokens", [])) if e.get("greekTokens") else []
                texts += [p["label"] for p in e.get("pics", []) or [] if p.get("label")]
                for w in (w for t in texts for w in t.split()):
                    w = w.strip(".,;·:!?")
                    for cand in (w, to_acute(w)):
                        if cand in nt_forms:
                            course.word_audio(cand)
                            break
    audio_list = [{"file": f, "text": t, "tts": tts_respell(t)} for f, t in sorted(course.audio.items())]
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "audio_list.json"), "w", encoding="utf-8") as fo:
        json.dump(audio_list, fo, ensure_ascii=False, indent=1)
    missing_audio = [a["file"] for a in audio_list if not audio_exists(a["file"])]
    if check_audio and missing_audio:
        errors += [f"audio lipsă: {f}" for f in missing_audio]

    def aud(f):
        return f if audio_exists(f) else None

    # ---------------------------------------------------- baza de date
    os.makedirs(ASSETS, exist_ok=True)
    db_path = os.path.join(ASSETS, "content.db")
    tmp = db_path + ".tmp"
    if os.path.exists(tmp):
        os.remove(tmp)
    db = sqlite3.connect(tmp)
    db.executescript(SCHEMA)
    lemma_keys = set()
    form_set = {}
    for bi, (ab, name, chapters) in enumerate(d.books):
        db.execute("INSERT INTO book VALUES(?,?,?,?)", (bi + 1, ab, name, len(chapters)))
        for ci, ch in enumerate(chapters):
            for vi, (gr, ro, ws) in enumerate(ch):
                words = " ".join(f"{k}|{c}" for _, k, c in ws)
                va = aud(f"verse_{ab}_{ci+1}_{vi+1}.ogg")
                db.execute("INSERT INTO verse VALUES(?,?,?,?,?,?,?)", (bi + 1, ci + 1, vi + 1, gr, ro, words, va))
                for f, k, c in ws:
                    lemma_keys.add(k)
                    form_set[f] = None
    codes = set()
    for _, _, chapters in d.books:
        for ch in chapters:
            for _, _, ws in ch:
                for _, _, c in ws:
                    codes.add(c)
    for c in sorted(codes):
        db.execute("INSERT INTO morph VALUES(?,?,?)", (c, M.describe(c), 1 if M.taught(c) else 0))
    for k in sorted(lemma_keys):
        e = d.lex(k)
        if not e:
            report.append(f"- lema {k} lipsește din lexicon")
            continue
        pos = d.pos(k)
        dict_entry = course.dict_entry(k) if pos == "N" else e["lemma"]
        db.execute("INSERT INTO lemma VALUES(?,?,?,?,?,?,?,?,?)",
                   (k, e["lemma"], pronounce_word(e["lemma"]), course.gloss(k), e["expl"], d.freq[k], pos,
                    dict_entry, aud(audio_lemma(k))))
    for f in sorted(form_set):
        db.execute("INSERT INTO form VALUES(?,?,?)", (f, pronounce_word(f), aud(audio_word(f))))
    for key, text in (course.notes or {}).items():
        db.execute("INSERT INTO note VALUES(?,?)", (nfc(str(key)), str(text).strip()))
    g = 0
    for u in course.units:
        db.execute("INSERT INTO unit VALUES(?,?,?,?,?,?)",
                   (u["id"], u["ord"], u["title"], u["subtitle"], u["base_level"], u["tag"]))
        for l in u["lessons"]:
            g += 1
            db.execute("INSERT INTO lesson VALUES(?,?,?,?,?,?,?,?)",
                       (l["id"], u["id"], l["ord"], g, l["title"], l["base_level"], l["rounds"],
                        json.dumps(l, ensure_ascii=False)))
    import yaml
    # versetul zilei
    book_id = {ab: i + 1 for i, (ab, _, _) in enumerate(d.books)}
    dv = yaml.safe_load(open(os.path.join(ROOT, "content", "daily-verses.yaml"), encoding="utf-8")) or []
    for i, ref in enumerate(dv):
        try:
            ab, ch, vs = course.parse_ref(ref)
            d.verse(ab, ch, vs[0])
            db.execute("INSERT INTO daily VALUES(?,?,?,?)", (i, book_id[ab], ch, vs[0]))
        except Exception:  # noqa: BLE001
            errors.append(f"versetul zilei: referința „{ref}” nu există")
    for i, (k, lid) in enumerate(course.vocab_order):
        db.execute("INSERT OR IGNORE INTO vocab VALUES(?,?,?)", (k, lid, i))
    total_ex = sum(len(l["exercises"]) for u in course.units for l in u["lessons"])
    meta = {"version": "1", "lessons": str(g), "exercises": str(total_ex), "source_nt": "Nestle 1904",
            "source_ro": "RCCV (Cornilescu corectat)"}
    for k, v in meta.items():
        db.execute("INSERT INTO meta VALUES(?,?)", (k, v))
    db.commit()
    db.execute("VACUUM")
    db.close()
    os.replace(tmp, db_path)

    # ---------------------------------------------------- raport
    kinds = Counter(e["k"] for u in course.units for l in u["lessons"] for e in l["exercises"])
    report = [
        "# Raport build continut", "",
        f"- Unități: {len(course.units)}, lecții: {g}, exerciții: {total_ex}",
        f"- Tipuri de exerciții: " + ", ".join(f"{k} {n}" for k, n in sorted(kinds.items())),
        f"- Vocabular predat: {len(taught)} leme (cerute: top {VOCAB_TOP} + Ioan 1:1-5 = {len(required)})",
        f"- Fișiere audio cerute: {len(audio_list)}, lipsă: {len(missing_audio)}",
        f"- content.db: {os.path.getsize(db_path) / 1e6:.1f} MB",
        "", "## Leme din vocabularul v1 fără sens în română în Verset-Finder", "",
    ] + [f"- {k} {d.lex(k)['lemma']} (completat în content/glosses.yaml: {'da' if k in course.overrides or d.lex(k)['lemma'] in course.overrides else 'NU'})"
         for k in required if not d.lex(k)["ro"]] + report + [
        "", "## Avertismente", ""] + [f"- {w}" for w in course.warnings] + [
        "", "## Erori", ""] + [f"- {e}" for e in errors]
    with open(os.path.join(OUT, "report.md"), "w", encoding="utf-8") as fo:
        fo.write("\n".join(report) + "\n")
    print("\n".join(report[:8]))
    if errors:
        print(f"\n{len(errors)} ERORI:")
        for e in errors[:80]:
            print(" -", e)
        return 1
    print("\nOK: validarea a trecut.")
    return 0


if __name__ == "__main__":
    sys.exit(main(check_audio="--check-audio" in sys.argv))
