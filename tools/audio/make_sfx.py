"""Sunetele scurte pentru raspuns corect / gresit: app/src/main/assets/sfx/correct.ogg si wrong.ogg.

  python tools/audio/make_sfx.py          # converteste sunetele autorului din tools/audio/sfx-src/
  python tools/audio/make_sfx.py --synth  # alternativa: sunete sintetizate aici

Sursele (correct.mp3, wrong.mp3) din tools/audio/sfx-src/ sunt create de autorul Biblion.
"""
import glob
import os
import subprocess
import tempfile
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "app", "src", "main", "assets", "sfx")
SR = 44100


def tone(freq, dur, decay, harmonics=((1, 1.0), (2, 0.35), (3, 0.15))):
    t = np.arange(int(SR * dur)) / SR
    env = np.exp(-t * decay) * np.minimum(1, t / 0.004)  # atac scurt, stingere exponentiala
    return sum(a * np.sin(2 * np.pi * freq * h * t) for h, a in harmonics) * env


def correct():
    # „cha-ching”: doua note luminoase, a doua mai sus si mai lunga (E6 -> B6)
    a = tone(1318.5, 0.16, 18)
    b = tone(1975.5, 0.55, 6)
    out = np.zeros(int(SR * 0.75))
    out[:len(a)] += a
    start = int(SR * 0.09)
    out[start:start + len(b)] += b
    return out


def wrong():
    # doua note joase, coborand, moi (nu agresive)
    a = tone(311.1, 0.18, 10, ((1, 1.0), (2, 0.2)))
    b = tone(233.1, 0.32, 8, ((1, 1.0), (2, 0.2)))
    out = np.zeros(int(SR * 0.5))
    out[:len(a)] += a
    start = int(SR * 0.15)
    out[start:start + len(b)] += b
    return out


def save(sig, name, ffmpeg):
    sig = sig / np.max(np.abs(sig)) * 0.6
    with tempfile.TemporaryDirectory() as tmp:
        w = os.path.join(tmp, "x.wav")
        with wave.open(w, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(SR)
            wf.writeframes((sig * 32767).astype(np.int16).tobytes())
        subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-i", w, "-c:a", "libopus", "-b:a", "48k",
                        os.path.join(OUT, name)], check=True)


SRC = os.path.join(HERE, "sfx-src")


FADE_IN = 0.04    # secunde: fara „click” la pornire
FADE_OUT = 0.15   # secunde: stingere lina la final


def duration(ffmpeg, path):
    probe = os.path.join(os.path.dirname(ffmpeg), "ffprobe.exe")
    out = subprocess.run([probe, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                         capture_output=True, text=True, check=True).stdout
    return float(out.strip())


TRIM = "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.02"


def convert(ffmpeg, name):
    """MP3-ul autorului -> Opus mono: liniste taiata la capete (inregistrarile OBS au
    secunde de liniste), fade in / fade out si volumul normalizat (ca sa nu acopere vocea)."""
    src = os.path.join(SRC, name + ".mp3")
    with tempfile.TemporaryDirectory() as tmp:
        trimmed = os.path.join(tmp, "t.wav")
        # liniste taiata la inceput, apoi (pe semnalul intors) la sfarsit
        subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-i", src,
                        "-af", f"{TRIM},areverse,{TRIM},areverse", "-ac", "1", "-ar", "48000", trimmed], check=True)
        d = duration(ffmpeg, trimmed)
        fades = f"afade=t=in:st=0:d={FADE_IN},afade=t=out:st={max(0.0, d - FADE_OUT):.3f}:d={FADE_OUT}"
        subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-i", trimmed,
                        "-af", f"{fades},loudnorm=I=-18:TP=-2", "-ac", "1", "-ar", "48000",
                        "-c:a", "libopus", "-b:a", "64k", os.path.join(OUT, name + ".ogg")], check=True)


def main():
    import sys
    os.makedirs(OUT, exist_ok=True)
    ffmpeg = glob.glob(os.path.join(HERE, "bin", "**", "ffmpeg.exe"), recursive=True)[0]
    if "--synth" in sys.argv:
        save(correct(), "correct.ogg", ffmpeg)
        save(wrong(), "wrong.ogg", ffmpeg)
    else:
        convert(ffmpeg, "correct")
        convert(ffmpeg, "wrong")
    print("scris:", OUT)


if __name__ == "__main__":
    main()
