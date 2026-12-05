"""Unde sta audio-ul fiecarei limbi: lista scrisa de build, verificarea, manifestul, folderul din aplicatie."""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "tools", "out")
ASSETS = os.path.join(ROOT, "app", "src", "main", "assets")


def paths(lang: str) -> dict:
    suffix = {"grc": "", "he": "_he"}[lang]
    return {
        "list": os.path.join(OUT, f"audio_list{suffix}.json"),
        "check": os.path.join(OUT, f"audio_check{suffix}.json"),
        "manifest": os.path.join(OUT, f"audio_manifest{suffix}.json"),
        "assets": os.path.join(ASSETS, f"audio{suffix}"),
        "listen": os.path.join(OUT, f"listen{suffix}.html"),
    }


def stale(folder: str, keep: set) -> list:
    """Fisierele .ogg din `folder` care nu mai sunt in lista (se sterg doar din folderul limbii)."""
    if not os.path.isdir(folder):
        return []
    return [os.path.join(folder, f) for f in sorted(os.listdir(folder)) if f.endswith(".ogg") and f not in keep]
