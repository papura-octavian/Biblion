"""Pagina HTML locala pentru verificarea manuala a pronuntiei.

  python tools/audio/listen_page.py            # tot audio-ul din aplicatie
  python tools/audio/listen_page.py --compare  # aceleasi mostre cu fiecare voce, una langa alta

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
from greek import pronounce  # noqa: E402

OUT = os.path.join(ROOT, "tools", "out")
ASSETS = os.path.join(ROOT, "app", "src", "main", "assets", "audio")

STYLE = """
body{font-family:system-ui,sans-serif;max-width:1100px;margin:2em auto;padding:0 1em;background:#fbf7f1;color:#1f1b16}
h1{font-weight:600} table{border-collapse:collapse;width:100%} td,th{border-bottom:1px solid #ddd;padding:.4em;text-align:left;vertical-align:middle}
.gr{font-family:'Gentium Plus','Gentium Book Plus',serif;font-size:1.4em} .p{color:#7a4b1f} audio{height:32px;width:220px}
input{font-size:1em;padding:.4em;width:20em;margin-bottom:1em}
"""


def row_text(text):
    return f"<td class=gr>{html.escape(text)}</td><td class=p>{html.escape(pronounce(text))}</td>"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--compare", action="store_true")
    a = ap.parse_args()
    items = json.load(open(os.path.join(OUT, "audio_list.json"), encoding="utf-8"))
    by_file = {it["file"]: it for it in items}
    if a.compare:
        base = os.path.join(OUT, "audio_compare")
        voices = sorted(os.listdir(base))
        files = sorted({f for v in voices for f in os.listdir(os.path.join(base, v))})
        head = "".join(f"<th>{v}</th>" for v in voices)
        rows = []
        for f in files:
            cells = "".join(f'<td><audio controls preload=none src="audio_compare/{v}/{f}"></audio></td>' for v in voices)
            rows.append(f"<tr>{row_text(by_file[f]['text'])}{cells}</tr>")
        body = (f"<h1>Biblion: comparația vocilor</h1><p>Ascultă aceleași texte cu fiecare voce. "
                f"Licențele sunt descrise în README (secțiunea Audio).</p>"
                f"<table><tr><th>text</th><th>pronunția erasmică</th>{head}</tr>{''.join(rows)}</table>")
        out = os.path.join(OUT, "listen_compare.html")
    else:
        cp = os.path.join(OUT, "audio_check.json")
        check = json.load(open(cp, encoding="utf-8")) if os.path.exists(cp) else {}
        # fisierele cu scor mic primele: acelea trebuie ascultate
        items = sorted(items, key=lambda it: check.get(it["file"], {}).get("score", 2))
        rows = []
        for it in items:
            src = os.path.relpath(os.path.join(ASSETS, it["file"]), OUT).replace("\\", "/")
            ok = os.path.exists(os.path.join(ASSETS, it["file"]))
            player = f'<audio controls preload=none src="{src}"></audio>' if ok else "<b>lipsește</b>"
            c = check.get(it["file"])
            verdict = "" if not c else (
                f"<span style='color:{'#b3261e' if c['score'] < 0.75 else '#2e7d32'}'>{c['score']:.2f}</span> "
                f"<small>auzit: {html.escape(c['heard'])}</small>")
            rows.append(f"<tr>{row_text(it['text'])}<td>{player}</td><td>{verdict}</td><td><small>{it['file']}</small></td></tr>")
        body = (f"<h1>Biblion: audio din aplicație ({len(items)} fișiere)</h1>"
                "<input id=q placeholder='caută (greacă sau pronunție)' oninput=\"for(const r of document.querySelectorAll('tbody tr'))"
                "r.style.display=r.textContent.toLowerCase().includes(this.value.toLowerCase())?'':'none'\">"
                f"<p>Scorul vine din verificarea automată (Whisper): roșu = de ascultat cu atenție. Fișierele cu scor mic sunt primele.</p><table><thead><tr><th>text</th><th>pronunția erasmică</th><th>audio</th><th>verificare</th><th>fișier</th></tr></thead>"
                f"<tbody>{''.join(rows)}</tbody></table>")
        out = os.path.join(OUT, "listen.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(f"<!doctype html><meta charset=utf-8><title>Biblion audio</title><style>{STYLE}</style>{body}")
    print("scris:", out)


if __name__ == "__main__":
    main()
