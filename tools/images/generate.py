"""Pozele cuvintelor: desene simple generate local, cu FLUX.2 [klein] 4B (Apache 2.0).

  tools/images/.venv/Scripts/python tools/images/generate.py            # toate cuvintele
  tools/images/.venv/Scripts/python tools/images/generate.py --only θύρα,ἄρτος --n 6
  tools/images/.venv/Scripts/python tools/images/generate.py --apply alegeri.txt

Pasul 1: pentru fiecare cuvant din content/images.yaml deseneaza cateva variante (implicit 4)
in tools/out/img_gen/ si scrie pagina tools/out/images_review.html. Autorul alege cate una
pe cuvant (sau „fără poză”) si apasa „Copiază alegerile”.

Pasul 2 (--apply): fisierul cu alegerile (linii „θύρα: 3”) -> pozele alese, 640x480, in
app/src/main/assets/img/<cheie>.webp. Pozele care nu mai sunt alese se sterg din aplicatie.
Samanta fiecarei poze alese se pastreaza in content/images-picks.yaml (ca sa poata fi refacuta).

Nevoie: placa video NVIDIA (merge pe 8 GB: modelul urca pe placa pe bucati) si ~24 GB RAM. Prima rulare descarca
modelul (~16 GB) in tools/images/models/.
"""
import argparse
import base64
import gc
import html
import io
import json
import os
import re
import sys

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.dirname(HERE))
from greek import nfc  # noqa: E402
from vfdata import Data  # noqa: E402

WORDS = os.path.join(ROOT, "content", "images.yaml")
PICKS = os.path.join(ROOT, "content", "images-picks.yaml")
OUT = os.path.join(ROOT, "tools", "out", "img_gen")
META = os.path.join(ROOT, "tools", "out", "img_gen.json")
REVIEW = os.path.join(ROOT, "tools", "out", "images_review.html")
ASSETS = os.path.join(ROOT, "app", "src", "main", "assets", "img")
MODELS = os.path.join(HERE, "models")
REPO = "black-forest-labs/FLUX.2-klein-4B"
W, H = 768, 576  # 4:3; in aplicatie ajung 640x480

STYLE = ("Simple flat illustration of {subject}. One clear subject, centered, plain warm off-white background, "
         "soft muted colors, clean simple shapes, minimal detail, friendly children's picture book style. "
         "No text, no letters, no words, no frame, no border.")
PEOPLE = re.compile(r"\b(person|people|man|woman|child|boy|girl|father|mother|brothers?|king|crowd)\b", re.I)
CLOTHED = (" Everyone wears long modest robes from biblical times, fully clothed, shoulders and arms covered. "
           "Wholesome, family friendly.")


def prompt_for(subject):
    p = STYLE.format(subject=subject)
    if PEOPLE.search(subject):
        p += CLOTHED
    return p


def words():
    raw = yaml.safe_load(open(WORDS, encoding="utf-8")) or {}
    return {nfc(k): str(v).strip() for k, v in raw.items()}


# ---------------------------------------------------------------- model

def model_path():
    from huggingface_hub import snapshot_download
    return snapshot_download(
        REPO, local_dir=os.path.join(MODELS, "flux2-klein-4b"),
        allow_patterns=["LICENSE.md", "model_index.json", "scheduler/*", "text_encoder/*", "tokenizer/*",
                        "transformer/*", "vae/*"])


def stream(module):
    """Greutatile stau in memoria calculatorului (bf16) si urca pe placa strat cu strat, cand e nevoie:
    modelul are ~16 GB, placa doar 8 GB."""
    import torch
    from diffusers.hooks import apply_group_offloading
    apply_group_offloading(module, onload_device=torch.device("cuda"), offload_device=torch.device("cpu"),
                           offload_type="block_level", num_blocks_per_group=1)


def load_pipeline(base, prompts):
    """Intai codifica toate textele, apoi deseneaza."""
    import torch
    from diffusers import Flux2KleinPipeline
    pipe = Flux2KleinPipeline.from_pretrained(base, torch_dtype=torch.bfloat16)
    pipe.set_progress_bar_config(disable=True)
    stream(pipe.text_encoder)
    emb = {}
    with torch.no_grad():
        for k, p in prompts.items():
            emb[k] = pipe.encode_prompt(prompt=p, device=torch.device("cuda"), max_sequence_length=256)[0].to("cpu")
    pipe.text_encoder = None
    gc.collect()
    torch.cuda.empty_cache()
    stream(pipe.transformer)
    pipe.vae.to("cuda")
    return pipe, emb


def generate(only, n, seed0):
    import torch
    d = Data()
    ws = words()
    if only:
        ws = {k: v for k, v in ws.items() if k in only}
    keys = {}
    for lemma in ws:
        key = d.resolve(lemma)
        if not key:
            print(f"  necunoscut în Nestle1904: {lemma}")
            continue
        keys[lemma] = key
    print("încarc modelul...")
    pipe, emb = load_pipeline(model_path(), {lemma: prompt_for(ws[lemma]) for lemma in keys})
    os.makedirs(OUT, exist_ok=True)
    meta = {}
    if os.path.exists(META):
        meta = {w["lemma"]: w for w in json.load(open(META, encoding="utf-8"))}
    for i, (lemma, key) in enumerate(keys.items(), 1):
        e = emb[lemma]
        cands = []
        for j in range(1, n + 1):
            seed = seed0 + j
            img = pipe(prompt_embeds=e.to("cuda"), width=W, height=H, num_inference_steps=4, guidance_scale=1.0,
                       generator=torch.Generator("cpu").manual_seed(seed)).images[0]
            fn = f"{key}_{j}.png"
            img.save(os.path.join(OUT, fn))
            cands.append({"file": fn, "seed": seed})
        meta[lemma] = {"lemma": lemma, "key": key, "gloss": (d.lex(key) or {}).get("ro", ""),
                       "subject": ws[lemma], "candidates": cands}
        print(f"{i:2}/{len(keys)} {lemma}")
    order = [w for w in words() if w in meta]
    result = [meta[w] for w in order]
    json.dump(result, open(META, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    write_review(result)


# ---------------------------------------------------------------- pagina de ales

def inline(fn):
    """Miniatura inclusa in pagina (data URI), ca pagina sa mearga oriunde, fara alte fisiere."""
    from PIL import Image
    im = Image.open(os.path.join(OUT, fn)).convert("RGB")
    im.thumbnail((320, 240))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=80)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def write_review(result):
    picks = yaml.safe_load(open(PICKS, encoding="utf-8")) if os.path.exists(PICKS) else {}
    picks = {nfc(k): v for k, v in (picks or {}).items()}
    rows = []
    for w in result:
        old = picks.get(w["lemma"])
        chosen = next((j for j, c in enumerate(w["candidates"], 1) if c["seed"] == old), 0)
        opts = [f'<label class="none"><input type="radio" name="{w["lemma"]}" value="0"'
                f'{" checked" if chosen == 0 else ""}> fără poză</label>']
        for j, c in enumerate(w["candidates"], 1):
            opts.append(
                f'<label><input type="radio" name="{w["lemma"]}" value="{j}"{" checked" if chosen == j else ""}>'
                f'<img src="{inline(c["file"])}"><small>{j}</small></label>')
        rows.append(f'<section><h2>{w["lemma"]} <span>„{html.escape(w["gloss"])}”</span></h2>'
                    f'<div class="grid">{"".join(opts)}</div></section>')
    page = f"""<!doctype html><meta charset="utf-8"><title>Biblion: alege pozele</title>
<style>
body{{font-family:system-ui,sans-serif;max-width:1200px;margin:2em auto;padding:0 1em;background:#fbf7f1;color:#1f1b16}}
h1{{font-weight:600}} h2{{font-family:'Gentium Plus',serif;font-weight:500;margin:1.4em 0 .4em}} h2 span{{font-size:.7em;color:#7a4b1f}}
.grid{{display:flex;flex-wrap:wrap;gap:10px}}
label{{display:flex;flex-direction:column;width:220px;border:2px solid #ddd;border-radius:10px;padding:6px;cursor:pointer;background:#fff}}
label:has(input:checked){{border-color:#7a4b1f;background:#f6dec2}}
label img{{width:100%;aspect-ratio:4/3;object-fit:cover;border-radius:6px}} label small{{color:#555;margin-top:4px}}
label.none{{justify-content:center;align-items:center;width:120px}}
#bar{{position:sticky;top:0;background:#fbf7f1;padding:.8em 0;border-bottom:1px solid #ddd;z-index:2}}
button{{font-size:1em;padding:.6em 1.2em;border-radius:8px;border:0;background:#7a4b1f;color:#fff;cursor:pointer}}
textarea{{width:100%;height:6em;margin-top:.6em}}
</style>
<h1>Alege câte un desen pentru fiecare cuvânt</h1>
<p>Desenele sunt generate pe calculator (FLUX.2 klein). Alege desenul care arată cel mai clar cuvântul
(sau „fără poză”), apoi apasă butonul și trimite-mi textul. Dacă la un cuvânt nu e bun niciunul, scrie-mi
ce să deseneze altfel.</p>
<div id="bar"><button onclick="copyChoices()">Copiază alegerile</button><textarea id="out" readonly></textarea></div>
{''.join(rows)}
<script>
function copyChoices(){{
  const names=[...new Set([...document.querySelectorAll('input[type=radio]')].map(i=>i.name))];
  const lines=names.map(n=>n+': '+document.querySelector('input[name="'+n+'"]:checked').value);
  const t=lines.join('\\n'); document.getElementById('out').value=t; navigator.clipboard&&navigator.clipboard.writeText(t);
}}
</script>"""
    open(REVIEW, "w", encoding="utf-8").write(page)
    print("scris:", REVIEW)


# ---------------------------------------------------------------- in aplicatie

def apply(choices_path):
    from PIL import Image
    result = {w["lemma"]: w for w in json.load(open(META, encoding="utf-8"))}
    picks = {}
    for line in open(choices_path, encoding="utf-8"):
        m = re.match(r"\s*(\S+)\s*:\s*(\d+)", line)
        if m:
            picks[nfc(m.group(1))] = int(m.group(2))
    os.makedirs(ASSETS, exist_ok=True)
    kept, seeds = set(), {}
    for lemma, j in picks.items():
        w = result.get(lemma)
        if not w or j == 0 or j > len(w["candidates"]):
            continue
        c = w["candidates"][j - 1]
        img = Image.open(os.path.join(OUT, c["file"])).convert("RGB").resize((640, 480), Image.LANCZOS)
        out = os.path.join(ASSETS, f"{w['key']}.webp")
        img.save(out, "WEBP", quality=80, method=6)
        kept.add(w["key"])
        seeds[lemma] = c["seed"]
        print(f"  {lemma} -> {os.path.basename(out)} ({os.path.getsize(out) // 1024} KB)")
    for f in os.listdir(ASSETS):
        if f.endswith(".webp") and f[:-5] not in kept:
            os.remove(os.path.join(ASSETS, f))
    yaml.safe_dump(seeds, open(PICKS, "w", encoding="utf-8"), allow_unicode=True, sort_keys=False)
    print(f"{len(kept)} poze în aplicație")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", help="doar aceste cuvinte, separate prin virgulă")
    ap.add_argument("--n", type=int, default=4, help="câte variante pe cuvânt")
    ap.add_argument("--seed", type=int, default=1000)
    ap.add_argument("--apply")
    a = ap.parse_args()
    if a.apply:
        apply(a.apply)
    else:
        generate({nfc(x.strip()) for x in a.only.split(",")} if a.only else None, a.n, a.seed)
