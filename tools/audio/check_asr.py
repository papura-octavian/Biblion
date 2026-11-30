"""Verificare automata a audio-ului: transcrie fisierele cu Whisper (offline) si
compara cu textul asteptat. Util cand autorul nu poate asculta tot.

  python tools/audio/check_asr.py [director] [fisier ...]
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.dirname(HERE))
from greek import bare  # noqa: E402
import glob, subprocess
import numpy as np
from faster_whisper import WhisperModel

FFMPEG = glob.glob(os.path.join(HERE, "bin", "**", "ffmpeg.exe"), recursive=True)[0]


def pcm(path):
    raw = subprocess.run([FFMPEG, "-loglevel", "error", "-i", path, "-f", "s16le", "-ac", "1", "-ar", "16000", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768

items = {it["file"]: it for it in json.load(open(os.path.join(ROOT, "tools", "out", "audio_list.json"), encoding="utf-8"))}
d = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "app", "src", "main", "assets", "audio")
files = sys.argv[2:] or sorted(os.listdir(d))
m = WhisperModel("small", device="cpu", compute_type="int8")
for f in files:
    segs, _ = m.transcribe(pcm(os.path.join(d, f)), language="el", beam_size=5)
    got = " ".join(s.text.strip() for s in segs)
    exp = items[f]["tts"] if f in items else "?"
    ok = bare(got).replace(" ", "").strip(".,") == bare(exp).replace(" ", "").strip(".,")
    print(f"{'OK ' if ok else '-- '} {f:28} asteptat: {exp:30} auzit: {got}")
