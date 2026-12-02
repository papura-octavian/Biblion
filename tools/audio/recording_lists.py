"""Scrie listele pentru inregistrarea unei voci reale (vezi issue #1):

  docs/audio-cuvinte.md          tot ce se aude in aplicatie: litere, cuvinte, propozitii, versete
  docs/voce-text-inregistrare.md un text de citit cu voce tare, pentru clonarea vocii

  tools\\.venv\\Scripts\\python tools\\build_content.py              (scrie tools/out/audio_list.json)
  tools\\.venv\\Scripts\\python tools\\audio\\recording_lists.py

Cuvintele care difera doar prin accentul grav (καὶ / καί) sau prin litera mare se citesc
la fel, deci apar o singura data, cu toate fisierele audio pe care le acopera.
"""
import json
import os
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.dirname(HERE))
from greek import pronounce_word, strip_punct  # noqa: E402
from vfdata import Data  # noqa: E402
from lessons import LETTERS  # noqa: E402

LIST = os.path.join(ROOT, "tools", "out", "audio_list.json")
DOCS = os.path.join(ROOT, "docs")

# pasajele pentru clonarea vocii: variate, cu toate sunetele, ~25-30 de minute citite
PASSAGES = [
    ("jo", 1, 1, 18, "Ioan 1:1-18"),
    ("mk", 1, 1, 15, "Marcu 1:1-15"),
    ("mt", 5, 1, 16, "Matei 5:1-16"),
    ("mt", 6, 9, 13, "Matei 6:9-13"),
    ("jo", 3, 1, 21, "Ioan 3:1-21"),
    ("jo", 14, 1, 14, "Ioan 14:1-14"),
    ("lk", 15, 11, 32, "Luca 15:11-32"),
    ("1co", 13, 1, 13, "1 Corinteni 13"),
    ("ph", 2, 5, 11, "Filipeni 2:5-11"),
    ("rm", 8, 28, 39, "Romani 8:28-39"),
]


def key(text):
    d = unicodedata.normalize("NFD", text).replace("̀", "́")
    return unicodedata.normalize("NFC", d).lower().strip(" .,;·:!?")


def read_line(text):
    return " ".join(pronounce_word(w) for w in (strip_punct(t) for t in text.split()) if w)


def words_doc(items):
    groups = {"letter": [], "word": [], "sent": [], "verse": []}
    seen = {}
    for a in items:
        f, t = a["file"], a["text"]
        g = "letter" if f.startswith("letter_") else "sent" if f.startswith("sent_") else \
            "verse" if f.startswith("verse_") else "word"
        k = (g if g in ("sent", "verse") else "w", key(t))
        if k in seen:
            seen[k][2].append(f)
            continue
        row = [t, read_line(t), [f]]
        seen[k] = row
        groups["letter" if g == "letter" else g].append(row)
    # literele raman in ordinea alfabetului, restul alfabetic
    order = "αβγδεζηθικλμνξοπρστυφχψω"
    names = {f"letter_{n}.ogg": i for i, n in enumerate(
        ["alpha", "beta", "gamma", "delta", "epsilon", "zeta", "eta", "theta", "iota", "kappa", "lambda", "mu",
         "nu", "xi", "omicron", "pi", "rho", "sigma", "tau", "upsilon", "phi", "chi", "psi", "omega"])}
    groups["letter"].sort(key=lambda r: names.get(r[2][0], len(order)))
    for g in ("word", "sent"):
        groups[g].sort(key=lambda r: key(r[0]))
    n_files = len(items)
    n_rec = sum(len(v) for v in groups.values())
    out = [
        "# Tot ce se aude în Biblion",
        "",
        "Lista fișierelor audio din aplicație, ca să vezi câte înregistrări ar fi dacă le citești pe toate.",
        "Se generează cu `tools/audio/recording_lists.py` din `tools/out/audio_list.json`.",
        "",
        "| ce | de înregistrat |",
        "|---|---|",
        f"| litere (numele lor) | {len(groups['letter'])} |",
        f"| cuvinte | {len(groups['word'])} |",
        f"| propoziții din lecții | {len(groups['sent'])} |",
        f"| versete (Ioan 1:1-5) | {len(groups['verse'])} |",
        f"| **total** | **{n_rec}** |",
        "",
        f"Aplicația are {n_files} de fișiere audio. Unele se citesc identic, de exemplu „καὶ” și „καί”",
        "(accentul grav nu schimbă pronunția) sau „Θεός” și „θεός”, așa că se înregistrează o singură dată.",
        "",
        "**Ce nu e aici:** textul din Citire. Noul Testament are în total peste 19.000 de forme diferite;",
        "dintre ele, aplicația are audio doar pentru cuvintele de mai jos. Propozițiile din lecții se",
        "generează din cuvintele învățate, deci lista se schimbă când se schimbă lecțiile.",
        "",
        "Coloana „se citește” e pronunția erasmică pe care o predă aplicația (ü = ü din germană, ē = e lung,",
        "ō = o lung; accentul arată silaba accentuată). Coloana „fișier” leagă înregistrarea de aplicație.",
        "",
    ]
    titles = {"letter": "Literele", "word": "Cuvintele", "sent": "Propozițiile din lecții", "verse": "Versetele"}
    for g in ("letter", "word", "sent", "verse"):
        out += [f"## {titles[g]} ({len(groups[g])})", "", "| # | greacă | se citește | fișier |", "|---|---|---|---|"]
        for i, (t, pron, files) in enumerate(groups[g], 1):
            out.append(f"| {i} | {t} | {pron} | {', '.join(f'`{f}`' for f in files)} |")
        out.append("")
    return "\n".join(out), n_rec


def voice_doc(d):
    out = [
        "# Text pentru clonarea vocii",
        "",
        "Textul de citit cu voce tare ca să facem o voce artificială după vocea ta (issue #1).",
        "Din înregistrări se antrenează o voce locală, care citește apoi orice cuvânt sau verset nou.",
        "",
        "## Cum înregistrezi",
        "",
        "- **Camera:** liniștită, fără ecou (o cameră cu mobilă, perdele, haine merge mai bine decât baia sau",
        "  o cameră goală). Fără muzică, televizor, alte voci, ventilator.",
        "- **Microfonul:** orice microfon bun sau telefonul, la 15-20 cm de gură, puțin în lateral (ca să nu",
        "  sufli în el la p, t, f). Aceeași poziție și același volum de la început până la sfârșit.",
        "- **Formatul:** WAV (sau FLAC), 44,1 sau 48 kHz, mono. Fără efecte, fără reducere de zgomot automată.",
        "- **Cum citești:** natural, calm, cu pronunția erasmică: citește rândul cu → de sub textul grecesc. Nu te grăbi.",
        "- **Partea 1 vs. versete:** în partea 1 (sunetele) spui cuvintele separat, cu o mică pauză între ele.",
        "  Versetele (de la partea 2) le citești **ca pe o propoziție**, legat, ca și cum ai citi cu voce tare",
        "  din Biblie: fără pauze între cuvinte, doar unde e virgulă sau punct. Dacă e greu, citește rândul o",
        "  dată în gând, apoi înregistrează-l.",
        "- **Pauze:** după fiecare rând numerotat fă o pauză de 2 secunde. Nu citi numerele. Așa pot tăia",
        "  automat înregistrarea pe rânduri.",
        "- **Greșeli:** dacă greșești, fă o pauză și citește tot rândul din nou. Păstrez varianta a doua.",
        "- **Fișiere:** o înregistrare pentru fiecare parte (`partea-1.wav`, `partea-2-ioan-1.wav` ...).",
        "  Poți face pauze între părți, chiar în zile diferite, dar cu același microfon și în același loc.",
        "",
        "Pentru o voce bună e nevoie de cel puțin 20-30 de minute de vorbire curată; textul de mai jos are",
        "cam atât. Mai mult (1-2 ore) dă o voce și mai bună: atunci continuăm cu alte capitole.",
        "",
        "## Partea 1: sunetele",
        "",
        "Fiecare rând o dată, rar și clar.",
        "",
    ]
    n = 0
    sounds = [
        # numele literelor exact ca in aplicatie (un cuvant fiecare: ἔψιλον, nu „ἒ ψιλόν”)
        *(" ".join(l[2] for l in LETTERS[i:i + 8]) for i in range(0, 24, 8)),
        "καί εἰμί οἶκος υἱός οὐρανός αὐτός εὐαγγέλιον",
        "ὁ ἡ οἱ αἱ ἁμαρτία ἡμέρα ὑμεῖς ὕδωρ υἱός ῥῆμα",
        "ἄγγελος ἐγγύς ἀνάγκη ἔλεγχος",
        "θεός χάρις φῶς ψυχή ξύλον ζωή",
        "λόγος λόγου λόγῳ λόγον λόγοι λόγων λόγοις λόγους",
        "ἀγάπη ἀγάπης ἀγάπῃ ἀγάπην",
        "λύω λύεις λύει λύομεν λύετε λύουσιν",
    ]
    for s in sounds:
        n += 1
        out += [f"{n}. {s}  ", f"   → *{read_line(s)}*", ""]
    for i, (ab, c, v1, v2, title) in enumerate(PASSAGES, 2):
        out += [f"## Partea {i}: {title}", ""]
        for v in range(v1, v2 + 1):
            r = d.verse(ab, c, v)
            if not r:
                continue
            gr = r[0]
            n += 1
            out += [f"{n}. {gr}  ", f"   → *{read_line(gr)}*", ""]
    out += [
        "## Ce faci cu înregistrările",
        "",
        "Pune fișierele într-un folder (de ex. `Documents/Biblion-voce/`) și spune-mi. Eu le tai pe rânduri,",
        "le potrivesc cu textul de aici și încerc vocea pe câteva cuvinte din aplicație, ca să auzi",
        "cum iese înainte să generăm tot audio-ul.",
        "",
        f"Total: {n} de rânduri.",
    ]
    return "\n".join(out), n


def main():
    items = json.load(open(LIST, encoding="utf-8"))
    os.makedirs(DOCS, exist_ok=True)
    text, n_rec = words_doc(items)
    open(os.path.join(DOCS, "audio-cuvinte.md"), "w", encoding="utf-8").write(text + "\n")
    text, n_lines = voice_doc(Data())
    open(os.path.join(DOCS, "voce-text-inregistrare.md"), "w", encoding="utf-8").write(text + "\n")
    print(f"audio-cuvinte.md: {n_rec} de înregistrări; voce-text-inregistrare.md: {n_lines} de rânduri")


if __name__ == "__main__":
    main()
