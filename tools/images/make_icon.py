"""Iconul aplicatiei: cartea deschisa cu ת si β, contur negru pe alb.

  tools/.venv/Scripts/python tools/images/make_icon.py

Scrie app/src/main/res/drawable/ic_launcher_foreground.xml (vector, pentru iconul adaptiv).
Literele sunt contururile glifelor din Segoe UI Semibold (Windows), transformate in cai vectoriale,
ca iconul sa nu depinda de fonturi. Nevoie: pip install fonttools.

Desenul e facut pe o fata de 1024 de unitati; iconul adaptiv are 108dp, din care se vad cele 72dp
din mijloc, deci fata ocupa 1024 din 1536 de unitati, cu 256 de margine pe fiecare parte.
"""
import os

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "app", "src", "main", "res", "drawable", "ic_launcher_foreground.xml")
FONT = r"C:\Windows\Fonts\seguisb.ttf"
INK = "#FF111111"
K = 1.14            # cartea, putin marita fata de centrul fetei
PAD = 256           # margine pana la 1536


def T(x, y):
    return (round(512 + (x - 512) * K + PAD, 2), round(512 + (y - 512) * K + PAD, 2))


def p(*pts):
    return " ".join(f"{x},{y}" for x, y in (T(*q) for q in pts))


# pagina stanga: de la cotor (sus) spre margine, in jos, inapoi la cotor
left = (f"M{p((512, 368))} C{p((470, 340), (380, 328), (272, 338))} L{p((272, 640))} "
        f"C{p((380, 634), (470, 644), (512, 666))}")
right = (f"M{p((512, 368))} C{p((554, 340), (644, 328), (752, 338))} L{p((752, 640))} "
         f"C{p((644, 634), (554, 644), (512, 666))}")
spine = f"M{p((512, 368))} L{p((512, 666))}"
rx, ry = round(46 * K, 2), round(30 * K, 2)
cover = (f"M{p((272, 380))} L{p((232, 380))} L{p((232, 686))} L{p((466, 686))} "
         f"A{rx},{ry} 0 0 0 {p((558, 686))} L{p((792, 686))} L{p((792, 380))} L{p((752, 380))}")
stroke_w = round(28 * K, 2)


def glyph_path(font, ch, cx, cy, size):
    """Conturul literei, centrat ca in desenul de previzualizare (ancora „mm” din Pillow)."""
    gs = font.getGlyphSet()
    name = font.getBestCmap()[ord(ch)]
    g = gs[name]
    upem = font["head"].unitsPerEm
    s = size / upem
    hhea = font["hhea"]
    x0 = cx - g.width * s / 2
    base = cy + (hhea.ascent + hhea.descent) / 2 * s
    pen = SVGPathPen(gs, ntos=lambda v: f"{v:.2f}".rstrip("0").rstrip("."))
    g.draw(TransformPen(pen, (s, 0, 0, -s, x0, base)))
    return pen.getCommands()


font = TTFont(FONT)
hx, hy = T(392, 506)
bx, by = T(632, 500)
heb = glyph_path(font, "ת", hx, hy, int(170 * K))
beta = glyph_path(font, "β", bx, by, int(170 * K))

xml = f"""<?xml version="1.0" encoding="utf-8"?>
<!-- Generat de tools/images/make_icon.py: cartea deschisa cu ת si β. -->
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp" android:height="108dp" android:viewportWidth="1536" android:viewportHeight="1536">
    <path android:strokeColor="{INK}" android:strokeWidth="{stroke_w}" android:strokeLineCap="round"
        android:strokeLineJoin="round" android:fillColor="#00000000"
        android:pathData="{cover} {left} {right} {spine}" />
    <path android:fillColor="{INK}" android:pathData="{heb}" />
    <path android:fillColor="{INK}" android:pathData="{beta}" />
</vector>
"""
open(OUT, "w", encoding="utf-8").write(xml)
print("scris:", OUT, len(xml), "bytes")
