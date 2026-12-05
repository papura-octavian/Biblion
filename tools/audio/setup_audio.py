"""Descarca uneltele pentru audio (o singura data), in tools/audio/ (ignorat de git):

  - vocile Piper pentru greaca (rhasspy/piper-voices pe Hugging Face)
  - vocea ebraica Phonikud (Phonikud/phonikud-tts-checkpoints pe Hugging Face), in models/he
  - eSpeak-NG pentru Windows (extras din MSI, fara instalare in sistem)
  - ffmpeg (BtbN/FFmpeg-Builds pe GitHub), pentru conversia in Opus

Rulare:  tools\\audio\\.venv\\Scripts\\python tools\\audio\\setup_audio.py
(motorul Piper se instaleaza separat:  pip install piper-tts  — vezi README)
"""
import os
import shutil
import subprocess
import sys
import urllib.request
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = os.path.join(HERE, "models")
BIN = os.path.join(HERE, "bin")

HF = "https://huggingface.co/rhasspy/piper-voices/resolve/main/el/el_GR"
VOICES = {
    "rapunzelina": f"{HF}/rapunzelina/low/el_GR-rapunzelina-low",
    "joy": f"{HF}/joy/medium/el_GR-joy-medium",
}
# vocea ebraica aleasa (vezi generate.py, DEFAULT_VOICE) si configuratia ei
HE_HF = "https://huggingface.co/Phonikud/phonikud-tts-checkpoints/resolve/main"
HE_FILES = ("model.onnx", "model.config.json")
ESPEAK_MSI = "https://github.com/espeak-ng/espeak-ng/releases/download/1.52.0/espeak-ng.msi"
FFMPEG_ZIP = "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-lgpl.zip"


def fetch(url, dest):
    if os.path.exists(dest):
        print("exista:", os.path.relpath(dest, HERE))
        return
    print("descarc:", url)
    tmp = dest + ".part"
    with urllib.request.urlopen(url) as r, open(tmp, "wb") as f:
        shutil.copyfileobj(r, f)
    os.replace(tmp, dest)


def main():
    os.makedirs(MODELS, exist_ok=True)
    os.makedirs(BIN, exist_ok=True)
    for name, base in VOICES.items():
        for ext in (".onnx", ".onnx.json"):
            fetch(base + ext, os.path.join(MODELS, os.path.basename(base) + ext))
    os.makedirs(os.path.join(MODELS, "he"), exist_ok=True)
    for f in HE_FILES:
        fetch(f"{HE_HF}/{f}", os.path.join(MODELS, "he", f))
    # eSpeak-NG: extragere administrativa din MSI (nu instaleaza nimic in Windows)
    espeak_dir = os.path.join(BIN, "espeak-ng")
    if not os.path.exists(espeak_dir):
        msi = os.path.join(BIN, "espeak-ng.msi")
        fetch(ESPEAK_MSI, msi)
        subprocess.run(["msiexec", "/a", msi, "/qn", f"TARGETDIR={espeak_dir}"], check=True)
    # ffmpeg
    ff_dir = os.path.join(BIN, "ffmpeg")
    if not os.path.exists(ff_dir):
        z = os.path.join(BIN, "ffmpeg.zip")
        fetch(FFMPEG_ZIP, z)
        with zipfile.ZipFile(z) as zf:
            zf.extractall(ff_dir)
        os.remove(z)
    print("gata.")


if __name__ == "__main__":
    sys.exit(main())
