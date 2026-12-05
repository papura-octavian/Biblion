"""Cantarile din Scriptura: versurile autorului potrivite cu cuvintele textului biblic (WLC).

Fiecare cuvant cantat devine un cuvant WLC (forma cu vocale, versetul, pozitia), deci pe pagina
cantarii se poate apasa ca in Citire. Un cuvant care nu e in pasaj opreste build-ul.
"""
import os
import re

import yaml

from hebrew import MAQAF, PASEQ, SOF_PASUQ, is_letter, nfc, pronounce, strip_points

CONTENT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "content", "he")
SONGS = os.path.join(CONTENT, "songs.yaml")
_BASE = {"ך": "כ", "ם": "מ", "ן": "נ", "ף": "פ", "ץ": "צ"}
NAME = "יהוה"


def _key(s):
    """Literele, fara semne, cu formele finale ca cele obisnuite."""
    return "".join(_BASE.get(ch, ch) for ch in strip_points(nfc(s)) if is_letter(ch))


def _loose(k):
    # ebraica moderna scrie cu ו/י in plus (אלוהיך, גיבור): comparam si fara ele
    return k.replace("ו", "").replace("י", "")


def _clean(w):
    # fara accente si meteg (ca in lectii); vocalele, dagheș-ul si punctele raman
    return nfc("".join(ch for ch in w if not ("֑" <= ch <= "֯" or ch == "ֽ")))


def verse_words(gr):
    """Cuvintele versetului (ca split_words), fiecare cu semnul daca e legat prin maqaf de urmatorul."""
    out = []
    t = nfc(gr).replace(SOF_PASUQ, " ").replace(PASEQ, " ")
    for chunk in t.split():
        parts = [p for p in chunk.split(MAQAF) if any(is_letter(ch) for ch in p)]
        for j, p in enumerate(parts):
            out.append((_clean(p), j < len(parts) - 1))
    return out


def passage(db, ref):
    """„zp 3:14-17” -> lista cuvintelor pasajului: dict(v, i, gr, mq, k, p, key)."""
    m = re.fullmatch(r"(\w+) (\d+):(\d+)(?:-(\d+))?", ref.strip())
    if not m:
        raise ValueError(f"referința „{ref}” nu e de forma „zp 3:14-17”")
    ab, ch, a = m.group(1), int(m.group(2)), int(m.group(3))
    b = int(m.group(4) or a)
    out = []
    for v in range(a, b + 1):
        row = db.execute("SELECT v.gr, v.words FROM verse v JOIN book b ON b.id = v.book "
                         "WHERE b.abbrev = ? AND v.chapter = ? AND v.verse = ?", (ab, ch, v)).fetchone()
        if not row:
            raise ValueError(f"versetul {ab} {ch}:{v} nu există")
        words = verse_words(row[0])
        metas = [(w.split("|") + ["", ""])[:3] for w in row[1].split(" ")]
        if len(words) != len(metas):
            raise ValueError(f"{ab} {ch}:{v}: {len(words)} cuvinte în text, {len(metas)} în analiză")
        for i, ((gr, mq), (k, _, p)) in enumerate(zip(words, metas)):
            out.append({"v": f"{ab} {ch}:{v}", "i": i, "gr": gr, "mq": mq, "k": k, "p": p, "key": _key(gr)})
    return out


def _tokens(line):
    t = line.replace("ה׳", NAME).replace("ה'", NAME)
    return [w for w in re.split(r"[\s,;:.!?־\-]+", t) if any(is_letter(ch) for ch in w)]


def align(line, pas, start=0):
    """Cuvintele WLC pentru un rand cantat. `start`: de unde se cauta intai (dupa randul de dinainte).

    Intoarce dict(gr, v, i, mq, k, p, n), n = pozitia in pasaj. Ridica ValueError pentru un cuvant strain."""
    out = []
    cur = start
    order = lambda: list(range(cur, len(pas))) + list(range(0, cur))  # noqa: E731
    for tok in _tokens(line):
        k = _key(tok)
        found = None
        for f in (lambda x: x, _loose):
            # un cuvant
            for n in order():
                if f(pas[n]["key"]) == f(k):
                    found = [n]
                    break
            # doua cuvinte legate prin maqaf, cantate ca unul (הללויה = הַלְלוּ־יָהּ)
            if not found:
                for n in order():
                    if n + 1 < len(pas) and pas[n]["mq"] and f(pas[n]["key"] + pas[n + 1]["key"]) == f(k):
                        found = [n, n + 1]
                        break
            if found:
                break
        if not found:
            raise ValueError(f"cuvântul cântat „{tok}” nu e în pasaj")
        for n in found:
            w = pas[n]
            out.append({"gr": w["gr"], "v": w["v"], "i": w["i"], "mq": False, "k": w["k"], "p": w["p"], "n": n})
        cur = found[-1] + 1
    # maqaf-ul ramane doar intre doua cuvinte vecine in text si cantate unul dupa altul
    for a, b in zip(out, out[1:]):
        a["mq"] = pas[a["n"]]["mq"] and b["n"] == a["n"] + 1
    return out


def parse_lyrics(text):
    """[(titlu, repetari, [randuri])] din formatul autorului: „[Refren x2]”, apoi randurile."""
    out = []
    for raw in str(text).splitlines():
        line = raw.strip()
        if not line:
            continue
        m = re.fullmatch(r"\[(.+?)(?:\s*[x×](\d+))?\]", line)
        if m:
            out.append((m.group(1).strip(), int(m.group(2) or 1), []))
        elif out:
            out[-1][2].append(line)
        else:
            raise ValueError(f"rândul „{line}” e înainte de primul titlu („[Strofa 1]”)")
    return out


def _book_name(db, ab):
    row = db.execute("SELECT name FROM book WHERE abbrev = ?", (ab,)).fetchone()
    return row[0] if row else ab


def _verse_ro(db, ref):
    ab, cv = ref.split(" ")
    c, v = cv.split(":")
    row = db.execute("SELECT v.ro FROM verse v JOIN book b ON b.id = v.book WHERE b.abbrev = ? AND v.chapter = ? "
                     "AND v.verse = ?", (ab, int(c), int(v))).fetchone()
    return f"{_book_name(db, ab)} {c}:{v}", row[0] if row else ""


def load_songs(db, path=SONGS):
    """Cantarile din songs.yaml, cu fiecare rand potrivit in pasaj."""
    with open(path, encoding="utf-8") as f:
        items = yaml.safe_load(f) or []
    songs = []
    for s in items:
        sid = str(s["id"])
        pas = passage(db, str(s["passage"]))
        m = re.fullmatch(r"(\w+) (\d+):(\d+)(?:-(\d+))?", str(s["passage"]))
        ref = f"{_book_name(db, m.group(1))} {m.group(2)}:{m.group(3)}" + (f"–{m.group(4)}" if m.group(4) else "")
        sections, seen, audio_of, cur = [], {}, {}, 0
        for title, repeat, lines in parse_lyrics(s["lyrics"]):
            sig = (title, tuple(lines))
            if sig in seen:
                # refrenul (sau alta sectiune) deja scris: pe ecran doar titlul
                sections.append({"title": title, "repeat": repeat, "short": True, "lines": [], "verses": []})
                continue
            seen[sig] = True
            out_lines, refs = [], []
            for line in lines:
                try:
                    words = align(line, pas, cur)
                except ValueError as e:
                    raise ValueError(f"{sid}, {title}: {e}") from None
                cur = words[-1]["n"] + 1 if words else cur
                text = "".join(w["gr"] + ("־" if w["mq"] else " ") for w in words).strip()
                if text not in audio_of:
                    audio_of[text] = f"song_{sid}_{len(audio_of) + 1}.ogg"
                for w in words:
                    if w["v"] not in refs:
                        refs.append(w["v"])
                    w.pop("n")
                out_lines.append({"text": text, "pron": pronounce(text), "audio": audio_of[text], "words": words})
            refs.sort(key=lambda r: int(r.split(":")[1]))
            verses = [dict(zip(("ref", "ro"), _verse_ro(db, r))) for r in refs]
            sections.append({"title": title, "repeat": repeat, "short": False, "lines": out_lines, "verses": verses})
        first = next(sec["lines"][0]["text"] for sec in sections if sec["lines"])
        songs.append({"id": sid, "title": str(s["title"]), "artist": str(s.get("artist", "")), "ref": ref,
                      "youtube": str(s.get("youtube") or ""), "first": first, "sections": sections})
    return songs


def song_unit(songs):
    """Unitatea „Cântări din Scriptură”: cate o lectie pentru fiecare strofa / refren (scrise o data).

    `song["lesson"]` = prima lectie a cantarii (butonul „Învață versurile” de pe pagina ei)."""
    lessons = []
    for s in songs:
        for n, sec in enumerate(s["sections"]):
            if sec["short"]:
                continue
            lid = f"hs{len(lessons) + 1:02d}"
            s.setdefault("lesson", lid)
            lessons.append({"id": lid, "title": f"{s['title']}: {sec['title']}", "song": s, "section": n})
    return {"id": "hs", "title": "Cântări din Scriptură", "subtitle": "Versurile cântărilor, cuvânt cu cuvânt",
            "tag": "Cântări", "base_level": 0, "rounds": 2, "per_round": 12, "test": False, "lessons": lessons}
