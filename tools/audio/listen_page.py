"""Pagina HTML locala pentru verificarea manuala a pronuntiei.

  python tools/audio/listen_page.py            # tot audio-ul din aplicatie
  python tools/audio/listen_page.py --compare  # aceleasi mostre cu fiecare voce, una langa alta
  python tools/audio/listen_page.py --lang he  # audio-ul ebraic (tools/out/listen_he.html)

Deschide fisierul generat (tools/out/listen.html) in browser.
"""
import argparse
import html
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
from greek import pronounce  # noqa: E402
import hebrew  # noqa: E402
from langs import paths  # noqa: E402

OUT = os.path.join(ROOT, "tools", "out")

STYLE = """
body{font-family:system-ui,sans-serif;max-width:1100px;margin:2em auto;padding:0 1em;background:#fbf7f1;color:#1f1b16}
h1{font-weight:600} table{border-collapse:collapse;width:100%} td,th{border-bottom:1px solid #ddd;padding:.4em;text-align:left;vertical-align:middle}
.gr{font-family:'Gentium Plus','Gentium Book Plus',serif;font-size:1.4em}
.he{font-family:'SBL Hebrew','Ezra SIL','Noto Serif Hebrew','Frank Ruehl CLM',serif;font-size:1.6em;direction:rtl;text-align:right} .p{color:#7a4b1f} audio{height:32px;width:220px}
input{font-size:1em;padding:.4em;width:20em;margin-bottom:1em}
"""


def row_text(text, he=False):
    if he:
        return f"<td class=he>{html.escape(text)}</td><td class=p>{html.escape(hebrew.pronounce(text))}</td>"
    return f"<td class=gr>{html.escape(text)}</td><td class=p>{html.escape(pronounce(text))}</td>"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--compare", action="store_true")
    ap.add_argument("--lang", choices=["grc", "he"], default="grc")
    a = ap.parse_args()
    he = a.lang == "he"
    P = paths(a.lang)
    assets = P["assets"]
    pron_head = "pronunția israeliană" if he else "pronunția erasmică"
    items = json.load(open(P["list"], encoding="utf-8"))
    by_file = {it["file"]: it for it in items}
    if a.compare:
        cdir = "audio_compare_he" if he else "audio_compare"
        base = os.path.join(OUT, cdir)
        voices = sorted(os.listdir(base))
        files = sorted({f for v in voices for f in os.listdir(os.path.join(base, v))})
        head = "".join(f"<th>{v}</th>" for v in voices)
        rows = []
        for f in files:
            cells = "".join(f'<td><audio controls preload=none src="{cdir}/{v}/{f}"></audio></td>' for v in voices)
            rows.append(f"<tr>{row_text(by_file[f]['text'], he)}{cells}</tr>")
        body = (f"<h1>Biblion: comparația vocilor</h1><p>Ascultă aceleași texte cu fiecare voce. "
                f"Licențele sunt descrise în README (secțiunea Audio).</p>"
                f"<table><tr><th>text</th><th>{pron_head}</th>{head}</tr>{''.join(rows)}</table>")
        out = os.path.join(OUT, "listen_compare_he.html" if he else "listen_compare.html")
    else:
        cp = P["check"]
        check = json.load(open(cp, encoding="utf-8")) if os.path.exists(cp) else {}
        # fisierele cu scor mic primele: acelea trebuie ascultate
        items = sorted(items, key=lambda it: check.get(it["file"], {}).get("score", 2))
        rows = []
        for it in items:
            src = os.path.relpath(os.path.join(assets, it["file"]), OUT).replace("\\", "/")
            ok = os.path.exists(os.path.join(assets, it["file"]))
            player = f'<audio controls preload=none src="{src}"></audio>' if ok else "<b>lipsește</b>"
            c = check.get(it["file"])
            verdict = "" if not c else (
                f"<span style='color:{'#b3261e' if c['score'] < 0.75 else '#2e7d32'}'>{c['score']:.2f}</span> "
                f"<small>auzit: {html.escape(c['heard'])}</small>")
            rows.append(f"<tr>{row_text(it['text'], he)}<td>{player}</td><td>{verdict}</td><td><small>{it['file']}</small></td></tr>")
        body = (f"<h1>Biblion: audio din aplicație ({len(items)} fișiere)</h1>"
                f"<input id=q placeholder='caută ({'ebraică' if he else 'greacă'} sau pronunție)' oninput=\"for(const r of document.querySelectorAll('tbody tr'))"
                "r.style.display=r.textContent.toLowerCase().includes(this.value.toLowerCase())?'':'none'\">"
                f"<p>Scorul vine din verificarea automată (Whisper): roșu = de ascultat cu atenție. Fișierele cu scor mic sunt primele.</p><table><thead><tr><th>text</th><th>{pron_head}</th><th>audio</th><th>verificare</th><th>fișier</th></tr></thead>"
                f"<tbody>{''.join(rows)}</tbody></table>")
        out = P["listen"]
    with open(out, "w", encoding="utf-8") as f:
        f.write(f"<!doctype html><meta charset=utf-8><title>Biblion audio</title><style>{STYLE}</style>{body}")
    print("scris:", out)


if __name__ == "__main__":
    main()
