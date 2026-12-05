"""Verificare automata a audio-ului: transcrie fisierele cu Whisper (offline) si
compara cu textul asteptat. Util cand autorul nu poate asculta tot.

  python tools/audio/check_asr.py [--lang he] [director] [fisier ...]
"""
import argparse, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
from greek import bare  # noqa: E402
from generate import WARN, score_he  # noqa: E402
from langs import paths  # noqa: E402
import glob, subprocess
import numpy as np
from faster_whisper import WhisperModel

FFMPEG = glob.glob(os.path.join(HERE, "bin", "**", "ffmpeg.exe"), recursive=True)[0]


def pcm(path):
    raw = subprocess.run([FFMPEG, "-loglevel", "error", "-i", path, "-f", "s16le", "-ac", "1", "-ar", "16000", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768

ap = argparse.ArgumentParser()
ap.add_argument("--lang", choices=["grc", "he"], default="grc")
ap.add_argument("dir", nargs="?")
ap.add_argument("files", nargs="*")
a = ap.parse_args()
P = paths(a.lang)
items = {it["file"]: it for it in json.load(open(P["list"], encoding="utf-8"))}
d = a.dir or P["assets"]
files = a.files or sorted(os.listdir(d))
m = WhisperModel("small", device="cpu", compute_type="int8")
for f in files:
    segs, _ = m.transcribe(pcm(os.path.join(d, f)), language="he" if a.lang == "he" else "el", beam_size=5)
    got = " ".join(s.text.strip() for s in segs)
    exp = items[f]["tts"] if f in items else "?"
    if a.lang == "he":
        ok = exp != "?" and score_he(got, exp, items[f]["text"]) >= WARN
    else:
        ok = bare(got).replace(" ", "").strip(".,") == bare(exp).replace(" ", "").strip(".,")
    print(f"{'OK ' if ok else '-- '} {f:28} asteptat: {exp:30} auzit: {got}")
