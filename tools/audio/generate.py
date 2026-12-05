"""Genereaza audio-ul aplicatiei din tools/out/audio_list.json (scris de build_content.py).

  python tools/audio/generate.py                 # tot audio-ul aplicatiei (vocea joy)
  python tools/audio/generate.py --only lemma_G3056.ogg letter_alpha.ogg
  python tools/audio/generate.py --compare       # mostre cu toate vocile -> pagina de ascultare
  python tools/audio/generate.py --lang he       # audio-ul ebraic (din tools/out/audio_list_he.json)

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
sys.path.insert(0, HERE)
from greek import bare, pronounce_modern  # noqa: E402
from hebrew import is_letter, strip_points  # noqa: E402
from langs import paths, stale  # noqa: E402

PHONIKUD_LICENSE = ("Phonikud TTS (Piper), {m}: CC BY-NC 4.0, doar pentru uz educațional și cercetare "
                    "(github.com/thewh1teagle/phonikud-tts); Kolani et al. 2025, „Phonikud”, arXiv:2506.12311")

VOICES = {
    "joy": {"engine": "piper", "model": "el_GR-joy-medium.onnx",
            "license": "Piper el_GR-joy-medium: vocea Chara Kaltsou, CC BY-NC 4.0 (folosire necomerciala, cu atribuire)"},
    # NU se foloseste: pe texte scurte produce zgomot de cateva secunde
    "rapunzelina": {"engine": "piper", "model": "el_GR-rapunzelina-low.onnx",
                    "license": "Piper el_GR-rapunzelina-low: set de date CC0 (Kaggle, Greek Single Speaker)"},
    "espeak": {"engine": "espeak", "license": "eSpeak-NG (GPL-3.0 pentru program; sunetul generat nu e acoperit de GPL)"},
    # ebraica: checkpoint-ul Phonikud model.onnx (huggingface.co/Phonikud/phonikud-tts-checkpoints);
    # ales dintre model/shaul/michael dupa scorul Whisper pe 20 de texte (0,945 / 0,778 / 0,94)
    "he-model": {"engine": "phonikud", "model": "model", "license": PHONIKUD_LICENSE.format(m="model.onnx")},
}
DEFAULT_VOICE = {"grc": "joy", "he": "he-model"}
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
# in ebraica, cu vocale (accentul e pe ultima silaba, unde vocea il pune singura)
CARRIERS_HE = [
    "הַמִּלָּה, {w}, נְכוֹנָה.",
    "אֲנִי אוֹמֵר, {w}, וּמַמְשִׁיךְ.",
    "שְׁמַע, {w}, בְּבַקָּשָׁה.",
    "הוּא אָמַר, {w}, וְהָלַךְ.",
    "אֲנִי קוֹרֵא, {w}, לְאַט.",
    "הַמִּלָּה, {w}, נְכוֹנָה.",
    "אֲנִי אוֹמֵר, {w}, וּמַמְשִׁיךְ.",
    "שְׁמַע, {w}, בְּבַקָּשָׁה.",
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
        self.carriers = CARRIERS
        if self.cfg["engine"] == "piper":
            from piper import PiperVoice
            self.voice = PiperVoice.load(os.path.join(HERE, "models", self.cfg["model"]))
            self.sr = self.voice.config.sample_rate
        elif self.cfg["engine"] == "phonikud":
            from hebrew_voice import HebrewVoice
            self.hv = HebrewVoice(self.cfg["model"])
            self.sr = self.hv.sr
            self.carriers = CARRIERS_HE
        else:
            self.espeak = find("espeak-ng.exe")
            self.sr = 22050

    def raw(self, text, length_scale=1.0):
        """Sintetizeaza textul si intoarce semnalul (float, -1..1)."""
        if self.cfg["engine"] == "phonikud":
            return self.hv.synth(text, length_scale)[0]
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

    def __init__(self, lang="grc"):
        from faster_whisper import WhisperModel
        self.m = WhisperModel("medium", device="cpu", compute_type="int8")
        self.lang = lang

    def score(self, clip, sr, expected, original=""):
        x = np.linspace(0, len(clip) - 1, int(len(clip) * 16000 / sr))
        c = np.interp(x, np.arange(len(clip)), clip).astype(np.float32)
        gap = np.zeros(int(16000 * 0.6), dtype=np.float32)
        # repetat de 3 ori: Whisper recunoaste prost clipurile foarte scurte
        segs, _ = self.m.transcribe(np.concatenate([c, gap, c, gap, c]),
                                    language="he" if self.lang == "he" else "el", beam_size=5)
        heard = " ".join(s.text for s in segs).strip()
        if self.lang == "he":
            return score_he(heard, expected, original), heard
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


def _he_letters(s):
    """Doar literele (formele finale ca cele obisnuite), fara vocale."""
    fin = {"ך": "כ", "ם": "מ", "ן": "נ", "ף": "פ", "ץ": "צ"}
    return "".join(fin.get(ch, ch) for ch in strip_points(s) if is_letter(ch))


def score_he(heard, expected, original=""):
    """Cat de aproape e ce a auzit Whisper de textul ebraic asteptat (se compara literele).

    Whisper scrie ebraica moderna, cu ו si י in plus (אלוהים pentru אֱלֹהִים): comparam si fara ele."""
    target = _he_letters(expected)
    toks = [t for t in (_he_letters(x) for x in heard.split()) if t]
    if not toks or not target:
        return 0.0

    def sim(a, b):
        r = difflib.SequenceMatcher(None, a, b).ratio()
        a2, b2 = a.replace("ו", "").replace("י", ""), b.replace("ו", "").replace("י", "")
        return max(r, difflib.SequenceMatcher(None, a2, b2).ratio() if a2 and b2 else 0)

    letter = _he_letters(original)[:1] if original and len(_he_letters(original)) == 1 else None
    sims = []
    for t in toks:
        s = sim(t, target)
        if letter and t[0] == letter:
            s = max(s, 0.8)  # litera sau silaba scrisa ca atare (בּ -> ב, בָּ -> בא)
        sims.append(s)
    return sum(sims) / len(sims)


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
    if not is_short(text) or synth.cfg["engine"] not in ("piper", "phonikud"):
        clip = synth.raw(text, SENTENCE_SPEED)
        if judge and is_short(text):
            s, h = judge.score(clip, synth.sr, text, original)
            return clip, s, h
        return clip, None, ""
    best = (None, -1.0, "")
    for carrier in synth.carriers if judge else synth.carriers[:1]:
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


def generate(items, synth, out_dir, ffmpeg, judge, force=False, check_path=None):
    """check_path: unde se scriu scorurile (doar pentru folderul din aplicatie)."""
    os.makedirs(out_dir, exist_ok=True)
    check = json.load(open(check_path, encoding="utf-8")) if check_path and os.path.exists(check_path) else {}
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
    if check_path and check:
        json.dump(check, open(check_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        low = [f for f, c in check.items() if c["score"] < WARN]
        print(f"verificate: {len(check)}; sub {WARN}: {len(low)} (vezi {os.path.relpath(check_path, ROOT)})")
    return done


SAMPLE_FILES_HE = ["letter_alef.ogg", "letter_bet.ogg", "letter_vet.ogg", "letter_ghimel.ogg", "letter_het.ogg",
                   "letter_tsadi.ogg", "letter_shin.ogg", "letter_sin.ogg", "letter_ain.ogg", "letter_resh.ogg",
                   "lemma_H0430.ogg", "lemma_H8064.ogg", "lemma_H0776.ogg", "lemma_H1254a.ogg", "lemma_H7225.ogg",
                   "lemma_H3068.ogg", "lemma_H1697.ogg", "verse_gn_1_1.ogg"]
SAMPLE_FILES = ["letter_alpha.ogg", "letter_beta.ogg", "letter_gamma.ogg", "letter_theta.ogg", "letter_chi.ogg",
                "combo_alup.ogg", "combo_gaga.ogg", "lemma_G3056.ogg", "lemma_G2316.ogg", "lemma_G2424.ogg",
                "lemma_G5547.ogg", "lemma_G0444.ogg", "lemma_G2889.ogg", "lemma_G0026.ogg", "lemma_G0032.ogg",
                "verse_jo_1_1.ogg", "verse_jo_1_3.ogg", "verse_jo_1_5.ogg"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", choices=["grc", "he"], default="grc")
    ap.add_argument("--voice", choices=VOICES, help="implicit: joy (greaca), he-model (ebraica)")
    ap.add_argument("--compare", action="store_true", help="mostre cu toate vocile, pentru pagina de ascultare")
    ap.add_argument("--force", action="store_true", help="regenereaza si fisierele existente")
    ap.add_argument("--only", nargs="+", help="doar aceste fisiere (implica --force)")
    ap.add_argument("--no-verify", action="store_true", help="fara verificarea cu Whisper (mai rapid, mai putin sigur)")
    a = ap.parse_args()
    P = paths(a.lang)
    he = a.lang == "he"
    voice = a.voice or DEFAULT_VOICE[a.lang]
    items = json.load(open(P["list"], encoding="utf-8"))
    ffmpeg = find("ffmpeg.exe")
    judge = None
    if not a.no_verify:
        try:
            judge = Judge(a.lang)
        except ImportError:
            print("faster-whisper nu e instalat: generez fara verificare (pip install faster-whisper)")
    if a.compare:
        sample = [it for it in items if it["file"] in (SAMPLE_FILES_HE if he else SAMPLE_FILES)]
        compare = os.path.join(ROOT, "tools", "out", "audio_compare_he" if he else "audio_compare")
        for v in VOICES:
            if (VOICES[v]["engine"] == "phonikud") != he:
                continue
            print("voce:", v)
            generate(sample, Synth(v), os.path.join(compare, v), ffmpeg, None, force=a.force)
        print("Acum ruleaza: python tools/audio/listen_page.py --compare" + (" --lang he" if he else ""))
        return
    if a.only:
        items = [it for it in items if it["file"] in set(a.only)]
        a.force = True
    assets = P["assets"]
    print(f"voce: {voice}, {len(items)} texte")
    n = generate(items, Synth(voice), assets, ffmpeg, judge, force=a.force, check_path=P["check"])
    all_items = json.load(open(P["list"], encoding="utf-8"))
    manifest = {"voice": voice, "license": VOICES[voice]["license"],
                "files": {it["file"]: it["text"] for it in all_items}}
    json.dump(manifest, open(P["manifest"], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for f in stale(assets, {it["file"] for it in all_items}):
        os.remove(f)
    size = sum(os.path.getsize(os.path.join(assets, f)) for f in os.listdir(assets))
    print(f"generate acum: {n}; total in assets: {len(os.listdir(assets))} fisiere, {size / 1e6:.1f} MB")
    print("Reconstruieste continutul ca sa lege audio-ul:  python tools/"
          + ("build_hebrew.py" if he else "build_content.py --check-audio"))


if __name__ == "__main__":
    main()
