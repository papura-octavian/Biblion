"""Genereaza audio-ul aplicatiei din tools/out/audio_list.json (scris de build_content.py).

  python tools/audio/generate.py                 # tot audio-ul aplicatiei (vocea joy)
  python tools/audio/generate.py --only lemma_G3056.ogg letter_alpha.ogg
  python tools/audio/generate.py --compare       # mostre cu toate vocile -> pagina de ascultare

De ce e complicat: vocile Piper (VITS) sunt antrenate pe propozitii. Un cuvant sau o
litera sintetizata singura iese stalcita („άλφα” se aude „α, ναι, ναι”). De aceea,
pentru textele scurte (1-2 cuvinte):
  1. cuvantul se sintetizeaza intr-o propozitie-purtator, intre virgule
     („Η λέξη, λόγος, είναι σωστή.”), unde vocea il pronunta natural;
  2. se decupeaza intre cele doua pauze lungi (virgulele);
  3. daca e instalat faster-whisper, fiecare candidat e transcris si comparat (ca
     pronuntie) cu textul asteptat; se pastreaza cel mai bun din mai multe incercari;
  4. scorurile ajung in tools/out/audio_check.json, iar pagina de ascultare
     marcheaza fisierele cu scor mic, de verificat cu urechea.
Propozitiile si versetele se sintetizeaza direct (acolo vocea merge bine).

Iesire: Opus in Ogg, mono, nume deterministe (ex. lemma_G3056.ogg, verse_jo_1_1.ogg),
in app/src/main/assets/audio/ + manifestul tools/out/audio_manifest.json.
"""
import argparse
import difflib
import glob
import json
import os
import re
import subprocess
import sys
import tempfile
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.dirname(HERE))
from greek import bare, pronounce_modern  # noqa: E402

LIST = os.path.join(ROOT, "tools", "out", "audio_list.json")
CHECK = os.path.join(ROOT, "tools", "out", "audio_check.json")
ASSETS = os.path.join(ROOT, "app", "src", "main", "assets", "audio")
COMPARE = os.path.join(ROOT, "tools", "out", "audio_compare")

VOICES = {
    "joy": {"engine": "piper", "model": "el_GR-joy-medium.onnx",
            "license": "Piper el_GR-joy-medium: vocea Chara Kaltsou, CC BY-NC 4.0 (folosire necomerciala, cu atribuire)"},
    # NU se foloseste: pe texte scurte produce zgomot de cateva secunde
    "rapunzelina": {"engine": "piper", "model": "el_GR-rapunzelina-low.onnx",
                    "license": "Piper el_GR-rapunzelina-low: set de date CC0 (Kaggle, Greek Single Speaker)"},
    "espeak": {"engine": "espeak", "license": "eSpeak-NG (GPL-3.0 pentru program; sunetul generat nu e acoperit de GPL)"},
}
# propozitii-purtator: cuvantul sta intre virgule, ca sa poata fi decupat la pauze
CARRIERS = [
    "Η λέξη, {w}, είναι σωστή.",
    "Λέμε, {w}, και συνεχίζουμε.",
    "Γράφουμε, {w}, στο χαρτί.",
    "Άκου, {w}, πολύ καθαρά.",
    "Η λέξη, {w}, είναι σωστή.",
    "Λέμε, {w}, και συνεχίζουμε.",
    "Είπε, {w}, και έφυγε.",
    "Διαβάζω, {w}, αργά.",
]
GOOD = 0.85     # scor de la care nu mai incercam alt candidat
WARN = 0.75     # sub acest scor fisierul e marcat pentru verificare manuala
SENTENCE_SPEED = 1.1
SR_OUT = 16000


def find(pattern):
    m = glob.glob(os.path.join(HERE, "bin", "**", pattern), recursive=True)
    if not m:
        sys.exit(f"Nu gasesc {pattern}. Ruleaza intai tools/audio/setup_audio.py")
    return m[0]


def is_short(text):
    return len(text.split()) <= 2


class Synth:
    def __init__(self, name):
        self.name = name
        self.cfg = VOICES[name]
        if self.cfg["engine"] == "piper":
            from piper import PiperVoice
            self.voice = PiperVoice.load(os.path.join(HERE, "models", self.cfg["model"]))
            self.sr = self.voice.config.sample_rate
        else:
            self.espeak = find("espeak-ng.exe")
            self.sr = 22050

    def raw(self, text, length_scale=1.0):
        """Sintetizeaza textul si intoarce semnalul (float, -1..1)."""
        if self.cfg["engine"] == "piper":
            from piper import SynthesisConfig
            conf = SynthesisConfig(length_scale=length_scale, noise_scale=0.5, noise_w_scale=0.5)
            return np.concatenate([c.audio_float_array for c in self.voice.synthesize(text, syn_config=conf)])
        with tempfile.TemporaryDirectory() as tmp:
            src, out = os.path.join(tmp, "in.txt"), os.path.join(tmp, "out.wav")
            open(src, "w", encoding="utf-8").write(text)  # prin fisier: altfel Windows strica UTF-8
            subprocess.run([self.espeak, "--path", os.path.dirname(self.espeak), "-b", "1", "-v", "el",
                            "-s", "125" if is_short(text) else "145", "-w", out, "-f", src], check=True)
            with wave.open(out) as w:
                self.sr = w.getframerate()
                return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768

    def cut_between_pauses(self, a, max_cs=300):
        """Decupeaza bucata dintre cele doua pauze lungi (virgulele din propozitia-purtator)."""
        hop = self.sr // 100
        e = np.array([np.sqrt(np.mean(a[i:i + hop] ** 2)) for i in range(0, len(a) - hop, hop)])
        on = e > e.max() * 0.03
        idx = np.where(on)[0]
        if len(idx) == 0:
            return None
        runs, s = [], None
        for i in range(idx[0], idx[-1] + 1):
            if not on[i] and s is None:
                s = i
            if on[i] and s is not None:
                if i - s >= 6:
                    runs.append((s, i))
                s = None
        if len(runs) < 2:
            return None
        p1, p2 = sorted(sorted(runs, key=lambda r: r[1] - r[0], reverse=True)[:2])
        start = max((p1[0] + p1[1]) // 2, p1[1] - 8)
        end = min((p2[0] + p2[1]) // 2, p2[0] + 8)
        clip = a[start * hop:end * hop]
        return clip if hop * 8 < len(clip) < hop * max_cs else None


class Judge:
    """Transcrie cu Whisper (offline) si compara pronuntia cu textul asteptat."""

    def __init__(self):
        from faster_whisper import WhisperModel
        self.m = WhisperModel("medium", device="cpu", compute_type="int8")

    def score(self, clip, sr, expected, original=""):
        x = np.linspace(0, len(clip) - 1, int(len(clip) * 16000 / sr))
        c = np.interp(x, np.arange(len(clip)), clip).astype(np.float32)
        gap = np.zeros(int(16000 * 0.6), dtype=np.float32)
        # repetat de 3 ori: Whisper recunoaste prost clipurile foarte scurte
        segs, _ = self.m.transcribe(np.concatenate([c, gap, c, gap, c]), language="el", beam_size=5)
        heard = " ".join(s.text for s in segs).strip()
        # Whisper aude greaca moderna: comparam in pronuntia moderna textul rescris (tts)
        target = bare(pronounce_modern(expected)).replace(" ", "")
        # Whisper „corecteaza” spre cuvinte reale (αγκάπε -> αγάπη): daca recunoaste cuvantul
        # original, clipul e clar, chiar daca vocalele sunt erasmice
        target2 = bare(pronounce_modern(original)).replace(" ", "") if original else target
        toks = re.sub(r"[«»,.!;:·?\-]", " ", heard).split()
        if not toks:
            return 0.0, heard
        letter = bare(expected)[0] if len(bare(expected)) > 2 else None
        sims = []
        for tok in toks:
            heard_p = bare(pronounce_modern(tok))
            sim = max(difflib.SequenceMatcher(None, heard_p, target).ratio(),
                      difflib.SequenceMatcher(None, heard_p, target2).ratio())
            if letter and bare(tok) == letter:
                sim = max(sim, 0.8)  # litera izolata transcrisa ca simbol (άλφα -> α)
            sims.append(sim)
        # media pe tot ce s-a auzit: resturile din propozitia-purtator scad scorul
        return sum(sims) / len(sims), heard


def write_opus(ffmpeg, clip, sr, out):
    with tempfile.TemporaryDirectory() as tmp:
        w = os.path.join(tmp, "x.wav")
        with wave.open(w, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sr)
            wf.writeframes((np.clip(clip, -1, 1) * 32767).astype(np.int16).tobytes())
        # 120 ms de liniste la inceput (unele telefoane taie primele milisecunde)
        subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-i", w,
                        "-af", "adelay=120,apad=pad_dur=0.1", "-ac", "1", "-c:a", "libopus",
                        "-b:a", "24k", "-application", "voip", out], check=True)


def make_clip(synth, judge, text, original=""):
    """Intoarce (semnal, scor, ce s-a auzit). Scor None = neverificat."""
    if not is_short(text) or synth.cfg["engine"] != "piper":
        clip = synth.raw(text, SENTENCE_SPEED)
        if judge and is_short(text):
            s, h = judge.score(clip, synth.sr, text, original)
            return clip, s, h
        return clip, None, ""
    best = (None, -1.0, "")
    for carrier in CARRIERS if judge else CARRIERS[:1]:
        # limita de durata: ~0,25 s + 0,12 s pe litera (in sutimi de secunda)
        clip = synth.cut_between_pauses(synth.raw(carrier.format(w=text)), max_cs=40 + 12 * len(text))
        if clip is None:
            continue
        if not judge:
            return clip, None, ""
        s, h = judge.score(clip, synth.sr, text, original)
        if s > best[1]:
            best = (clip, s, h)
        if s >= GOOD:
            break
    return best


def generate(items, synth, out_dir, ffmpeg, judge, force=False):
    os.makedirs(out_dir, exist_ok=True)
    check = json.load(open(CHECK, encoding="utf-8")) if os.path.exists(CHECK) and out_dir == ASSETS else {}
    done = 0
    for it in items:
        out = os.path.join(out_dir, it["file"])
        if os.path.exists(out) and not force:
            continue
        clip, score, heard = make_clip(synth, judge, it["tts"], it["text"])
        if clip is None:
            print("  NU am reusit:", it["file"], it["text"])
            continue
        write_opus(ffmpeg, clip, synth.sr, out)
        if score is not None:
            check[it["file"]] = {"text": it["text"], "score": round(score, 2), "heard": heard}
            if score < WARN:
                print(f"  de verificat: {it['file']} {it['text']} -> auzit „{heard}” ({score:.2f})")
        done += 1
        if done % 25 == 0:
            print(f"  {done} fisiere...", flush=True)
    if out_dir == ASSETS and check:
        json.dump(check, open(CHECK, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        low = [f for f, c in check.items() if c["score"] < WARN]
        print(f"verificate: {len(check)}; sub {WARN}: {len(low)} (vezi tools/out/audio_check.json)")
    return done


SAMPLE_FILES = ["letter_alpha.ogg", "letter_beta.ogg", "letter_gamma.ogg", "letter_theta.ogg", "letter_chi.ogg",
                "combo_alup.ogg", "combo_gaga.ogg", "lemma_G3056.ogg", "lemma_G2316.ogg", "lemma_G2424.ogg",
                "lemma_G5547.ogg", "lemma_G0444.ogg", "lemma_G2889.ogg", "lemma_G0026.ogg", "lemma_G0032.ogg",
                "verse_jo_1_1.ogg", "verse_jo_1_3.ogg", "verse_jo_1_5.ogg"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--voice", choices=VOICES, default="joy")
    ap.add_argument("--compare", action="store_true", help="mostre cu toate vocile, pentru pagina de ascultare")
    ap.add_argument("--force", action="store_true", help="regenereaza si fisierele existente")
    ap.add_argument("--only", nargs="+", help="doar aceste fisiere (implica --force)")
    ap.add_argument("--no-verify", action="store_true", help="fara verificarea cu Whisper (mai rapid, mai putin sigur)")
    a = ap.parse_args()
    items = json.load(open(LIST, encoding="utf-8"))
    ffmpeg = find("ffmpeg.exe")
    judge = None
    if not a.no_verify:
        try:
            judge = Judge()
        except ImportError:
            print("faster-whisper nu e instalat: generez fara verificare (pip install faster-whisper)")
    if a.compare:
        sample = [it for it in items if it["file"] in SAMPLE_FILES]
        for v in VOICES:
            print("voce:", v)
            generate(sample, Synth(v), os.path.join(COMPARE, v), ffmpeg, None, force=a.force)
        print("Acum ruleaza: python tools/audio/listen_page.py --compare")
        return
    if a.only:
        items = [it for it in items if it["file"] in set(a.only)]
        a.force = True
    print(f"voce: {a.voice}, {len(items)} texte")
    n = generate(items, Synth(a.voice), ASSETS, ffmpeg, judge, force=a.force)
    all_items = json.load(open(LIST, encoding="utf-8"))
    manifest = {"voice": a.voice, "license": VOICES[a.voice]["license"],
                "files": {it["file"]: it["text"] for it in all_items}}
    json.dump(manifest, open(os.path.join(ROOT, "tools", "out", "audio_manifest.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    keep = {it["file"] for it in all_items}
    for f in os.listdir(ASSETS):
        if f.endswith(".ogg") and f not in keep:
            os.remove(os.path.join(ASSETS, f))
    size = sum(os.path.getsize(os.path.join(ASSETS, f)) for f in os.listdir(ASSETS))
    print(f"generate acum: {n}; total in assets: {len(os.listdir(ASSETS))} fisiere, {size / 1e6:.1f} MB")
    print("Reconstruieste continutul ca sa lege audio-ul:  python tools/build_content.py --check-audio")


if __name__ == "__main__":
    main()
